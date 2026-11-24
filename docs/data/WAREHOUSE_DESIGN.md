# Data Warehouse Architecture
## Retail Intelligence Platform — Phase 1

**Document Version:** 1.0  
**Status:** Draft  
**Last Updated:** 2026-11-24  
**Owner:** Data Engineering Team  

---

## Table of Contents

1. [Overview & Goals](#1-overview--goals)
2. [Architecture Diagram](#2-architecture-diagram)
3. [Schema Design](#3-schema-design)
4. [ETL/ELT Pipeline Design](#4-etlelt-pipeline-design)
5. [Data Quality Rules](#5-data-quality-rules)
6. [Reporting Layer](#6-reporting-layer)
7. [Future SaaS Expansion Path](#7-future-saas-expansion-path)
8. [Unresolved Design Questions](#8-unresolved-design-questions)

---

## 1. Overview & Goals

### 1.1 Purpose

The data warehouse layer provides a **read-optimized, analytics-ready view** of the operational data stored in the Retail Intelligence Platform's OLTP database. It is intentionally decoupled from transactional tables so that:

- Analytical queries (dashboards, reports, ML feature extraction) do not degrade POS or inventory write throughput.
- Historical snapshots and slowly-changing dimension history are preserved without polluting operational tables.
- Pre-aggregated mart tables allow sub-second dashboard rendering without full-table scans on raw data.
- A clean separation of concerns enables the warehouse layer to be migrated to a dedicated OLAP engine (DuckDB, ClickHouse) in Phase 2 without rewriting the reporting API.

### 1.2 Scope — Phase 1

| In Scope | Out of Scope |
|---|---|
| `analytics` schema inside the same PostgreSQL 15+ instance | Dedicated OLAP cluster (Phase 2) |
| Nightly batch ELT via Python + Celery | Real-time streaming pipeline |
| Dimension tables with SCD Type 2 history | Multi-tenant schema sharding |
| Fact tables: sales, inventory, purchases, returns | External data sources (market data, weather) |
| Pre-aggregated mart tables for dashboards | ML feature store (separate concern) |
| Redis-cached analytics API endpoints | Direct BI tool connectivity (Phase 2) |

### 1.3 Design Philosophy: ELT over ETL

Since both the operational and analytical layers reside in the **same PostgreSQL instance**, we adopt an **ELT (Extract → Load → Transform)** approach:

- **Extract:** Read from `public` schema operational tables using watermark-based incremental queries.
- **Load:** Insert raw snapshots into `analytics.staging_*` views / staging tables without transformation.
- **Transform:** Use SQL `INSERT … SELECT` statements and PostgreSQL CTEs to populate dimension and fact tables in-place. No data leaves the database engine for transformation — Pandas is used only for export and ML feature prep, not for core ETL transformation.

This eliminates serialisation overhead (no Python-side row-by-row processing), leverages the PostgreSQL query planner, and keeps the pipeline stateless.

### 1.4 Medallion-Like Layer Architecture (Single-DB Adaptation)

```
┌─────────────────────────────────────────────────────────────────┐
│  BRONZE / RAW LAYER          (analytics schema — staging tables)│
│  Append-only change-capture snapshots. No transformation.       │
├─────────────────────────────────────────────────────────────────┤
│  SILVER / STAGING LAYER      (analytics schema — staging views) │
│  Cleansed, deduplicated, type-cast views over bronze tables.    │
├─────────────────────────────────────────────────────────────────┤
│  GOLD / MART LAYER           (analytics schema — fact & mart)   │
│  Dimensional model (star schema). Pre-aggregated mart tables.   │
└─────────────────────────────────────────────────────────────────┘
```

| Layer | Storage | Refresh Strategy | Consumers |
|---|---|---|---|
| Bronze | Persistent tables | Append-only nightly | Silver transforms |
| Silver | SQL views (no extra storage) | Computed on query | Fact table loads |
| Gold — Dimensions | Persistent tables | SCD Type 2 upsert | Fact tables, API |
| Gold — Facts | Persistent tables | Incremental insert | Mart tables, API |
| Gold — Marts | Persistent tables | Full nightly refresh | FastAPI, Redis cache |

---

## 2. Architecture Diagram

### 2.1 End-to-End Data Flow

```mermaid
flowchart TD
    subgraph OLTP["PostgreSQL — public schema (OLTP)"]
        A1[users]
        A2[products]
        A3[customers]
        A4[sales_orders / sale_items]
        A5[inventory_items]
        A6[purchase_orders]
        A7[returns]
        A8[suppliers]
        A9[locations]
    end

    subgraph PIPELINE["ELT Pipeline — Python + Celery (nightly 02:00)"]
        B1["Watermark Reader\n(reads updated_at cursors)"]
        B2["Bronze Loader\n(INSERT INTO staging_*)"]
        B3["Silver Transformer\n(SQL views — cleanse & deduplicate)"]
        B4["Dimension Processor\n(SCD Type 2 upsert)"]
        B5["Fact Loader\n(incremental INSERT)"]
        B6["Mart Refresher\n(full TRUNCATE + INSERT)"]
        B7["Quality Checker\n(null checks, row counts)"]
    end

    subgraph DW["PostgreSQL — analytics schema (Warehouse)"]
        subgraph Bronze["Bronze Layer"]
            C1[staging_sales_orders]
            C2[staging_sale_items]
            C3[staging_inventory]
            C4[staging_purchases]
            C5[staging_returns]
        end
        subgraph Silver["Silver Layer (views)"]
            D1[stg_sales_v]
            D2[stg_inventory_v]
            D3[stg_purchases_v]
        end
        subgraph Dims["Dimension Tables"]
            E1[dim_date]
            E2[dim_product]
            E3[dim_customer]
            E4[dim_supplier]
            E5[dim_employee]
            E6[dim_location]
        end
        subgraph Facts["Fact Tables"]
            F1[fact_sales]
            F2[fact_inventory_snapshot]
            F3[fact_purchases]
            F4[fact_returns]
        end
        subgraph Marts["Mart Tables"]
            G1[mart_daily_sales_summary]
            G2[mart_product_performance]
            G3[mart_customer_ltv]
        end
    end

    subgraph API["Reporting Layer"]
        H1["FastAPI /analytics/* endpoints"]
        H2["Redis Cache (15-min TTL)"]
        H3["CSV / Excel Export"]
    end

    subgraph FUTURE["Future — Optional OLAP Migration"]
        I1["DuckDB\n(embedded OLAP)"]
        I2["ClickHouse\n(columnar cluster)"]
        I3["BigQuery\n(SaaS / multi-tenant)"]
    end

    OLTP -->|"nightly extract\nwatermark-based"| B1
    B1 --> B2
    B2 --> Bronze
    Bronze --> B3
    B3 --> Silver
    Silver --> B4
    B4 --> Dims
    Dims --> B5
    B5 --> Facts
    Facts --> B6
    B6 --> Marts
    Dims --> B7
    Facts --> B7
    B7 -->|"alert on failure"| PIPELINE

    Marts --> H1
    Facts --> H1
    H1 <-->|"cache reads/writes"| H2
    H1 --> H3

    DW -.->|"Phase 2 migration\nread replica / logical replication"| I1
    DW -.->|"Phase 2 migration"| I2
    DW -.->|"Phase 3 SaaS"| I3
```

### 2.2 Nightly Pipeline Sequence

```mermaid
sequenceDiagram
    participant Celery as Celery Beat (02:00)
    participant WM as Watermark Store
    participant PG_OLTP as PostgreSQL public
    participant PG_DW as PostgreSQL analytics
    participant Redis as Redis Cache

    Celery->>WM: Read last_run_at cursor per table
    Celery->>PG_OLTP: Extract rows WHERE updated_at > cursor
    PG_OLTP-->>Celery: Row batches (generator)
    Celery->>PG_DW: INSERT INTO staging_* (bronze load)
    Celery->>PG_DW: REFRESH silver views (auto — views)
    Celery->>PG_DW: Upsert dim_* tables (SCD Type 2)
    Celery->>PG_DW: INSERT INTO fact_* (incremental)
    Celery->>PG_DW: TRUNCATE + INSERT mart_* (full refresh)
    Celery->>WM: Update cursor to pipeline_start_time
    Celery->>Redis: FLUSHDB analytics namespace (invalidate cache)
    Celery-->>Celery: Log pipeline_run record
```

---

## 3. Schema Design

### 3.1 Schema Conventions

- All warehouse objects live in the `analytics` PostgreSQL schema (`CREATE SCHEMA IF NOT EXISTS analytics;`).
- Surrogate keys use `BIGINT GENERATED ALWAYS AS IDENTITY` (not UUID) for join performance on large fact tables.
- Natural/business keys (UUID from OLTP) are stored as separate columns for traceability.
- All dimension tables include `loaded_at TIMESTAMPTZ DEFAULT now()` for audit.
- All fact tables include `pipeline_run_id BIGINT` referencing `analytics.pipeline_runs(id)` for lineage.

### 3.2 Dimension Tables

#### `analytics.dim_date`

Pre-populated for the full range (2020-01-01 → 2035-12-31). Never updated by ELT — populated once at setup.

```sql
CREATE TABLE analytics.dim_date (
    date_key        INT             PRIMARY KEY,  -- YYYYMMDD integer e.g. 20240115
    full_date       DATE            NOT NULL UNIQUE,
    year            SMALLINT        NOT NULL,
    quarter         SMALLINT        NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    month           SMALLINT        NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name      VARCHAR(10)     NOT NULL,
    week_of_year    SMALLINT        NOT NULL,
    day_of_month    SMALLINT        NOT NULL,
    day_of_week     SMALLINT        NOT NULL CHECK (day_of_week BETWEEN 0 AND 6), -- 0=Sunday
    day_name        VARCHAR(10)     NOT NULL,
    is_weekend      BOOLEAN         NOT NULL,
    is_holiday      BOOLEAN         NOT NULL DEFAULT FALSE,
    holiday_name    VARCHAR(100),
    fiscal_year     SMALLINT,       -- configurable if fiscal year ≠ calendar year
    fiscal_quarter  SMALLINT
);

CREATE INDEX idx_dim_date_full_date ON analytics.dim_date (full_date);
CREATE INDEX idx_dim_date_year_month ON analytics.dim_date (year, month);
```

#### `analytics.dim_product` — SCD Type 2

```sql
CREATE TABLE analytics.dim_product (
    product_key     BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    product_id      UUID            NOT NULL,     -- business key from public.products
    sku             VARCHAR(100)    NOT NULL,
    name            VARCHAR(255)    NOT NULL,
    category        VARCHAR(100),
    subcategory     VARCHAR(100),
    unit_of_measure VARCHAR(50),
    cost_price      NUMERIC(12,4),
    selling_price   NUMERIC(12,4),
    effective_from  DATE            NOT NULL,
    effective_to    DATE,                         -- NULL = current record
    is_current      BOOLEAN         NOT NULL DEFAULT TRUE,
    loaded_at       TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_dim_product_id ON analytics.dim_product (product_id);
CREATE INDEX idx_dim_product_current ON analytics.dim_product (product_id) WHERE is_current;
```

**SCD Type 2 Upsert Logic:**  
On each nightly run, the pipeline compares hash of mutable fields (name, category, subcategory, unit_of_measure, selling_price). If changed:
1. `UPDATE analytics.dim_product SET effective_to = CURRENT_DATE - 1, is_current = FALSE WHERE product_id = $1 AND is_current = TRUE`
2. `INSERT INTO analytics.dim_product (...) VALUES (...)` with `effective_from = CURRENT_DATE`

#### `analytics.dim_customer` — SCD Type 2

```sql
CREATE TABLE analytics.dim_customer (
    customer_key    BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id     UUID            NOT NULL,
    full_name       VARCHAR(255)    NOT NULL,
    email           VARCHAR(255),
    phone           VARCHAR(50),
    tier            VARCHAR(50),    -- e.g. Bronze, Silver, Gold
    city            VARCHAR(100),
    province        VARCHAR(100),
    effective_from  DATE            NOT NULL,
    effective_to    DATE,
    is_current      BOOLEAN         NOT NULL DEFAULT TRUE,
    loaded_at       TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_dim_customer_id ON analytics.dim_customer (customer_id);
CREATE INDEX idx_dim_customer_current ON analytics.dim_customer (customer_id) WHERE is_current;
```

#### `analytics.dim_supplier` — SCD Type 2

```sql
CREATE TABLE analytics.dim_supplier (
    supplier_key    BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    supplier_id     UUID            NOT NULL,
    name            VARCHAR(255)    NOT NULL,
    contact_name    VARCHAR(255),
    payment_terms   VARCHAR(100),   -- e.g. NET30, COD
    lead_time_days  SMALLINT,
    effective_from  DATE            NOT NULL,
    effective_to    DATE,
    is_current      BOOLEAN         NOT NULL DEFAULT TRUE,
    loaded_at       TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_dim_supplier_id ON analytics.dim_supplier (supplier_id);
CREATE INDEX idx_dim_supplier_current ON analytics.dim_supplier (supplier_id) WHERE is_current;
```

#### `analytics.dim_employee` — SCD Type 2

```sql
CREATE TABLE analytics.dim_employee (
    employee_key    BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id         UUID            NOT NULL,
    full_name       VARCHAR(255)    NOT NULL,
    role            VARCHAR(100)    NOT NULL,   -- role at time of record
    department      VARCHAR(100),
    effective_from  DATE            NOT NULL,
    effective_to    DATE,
    is_current      BOOLEAN         NOT NULL DEFAULT TRUE,
    loaded_at       TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_dim_employee_user_id ON analytics.dim_employee (user_id);
CREATE INDEX idx_dim_employee_current ON analytics.dim_employee (user_id) WHERE is_current;
```

#### `analytics.dim_location` — SCD Type 1 (location attributes rarely change substantially)

```sql
CREATE TABLE analytics.dim_location (
    location_key    BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    location_id     UUID            NOT NULL UNIQUE,
    name            VARCHAR(255)    NOT NULL,
    location_type   VARCHAR(50),    -- e.g. store, warehouse
    address         TEXT,
    city            VARCHAR(100),
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    loaded_at       TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_dim_location_id ON analytics.dim_location (location_id);
```

### 3.3 Fact Tables

> [!IMPORTANT]
> Foreign keys to dimension tables are **not enforced at the database level** (no `REFERENCES`) in the warehouse schema to preserve load performance and allow late-arriving dimensions. Referential integrity is validated by the data quality pipeline before commit.

#### `analytics.fact_sales`

Grain: **one row per sale line item** (product × order).

```sql
CREATE TABLE analytics.fact_sales (
    sale_key            BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    -- Degenerate dimensions
    order_id            UUID            NOT NULL,
    order_date_key      INT             NOT NULL,   -- FK → dim_date.date_key
    -- Foreign keys to dimensions
    product_key         BIGINT          NOT NULL,
    customer_key        BIGINT,                     -- nullable (walk-in customer)
    employee_key        BIGINT,
    -- Measures
    quantity            NUMERIC(12,4)   NOT NULL,
    unit_price          NUMERIC(12,4)   NOT NULL,
    discount_amount     NUMERIC(12,4)   NOT NULL DEFAULT 0,
    tax_amount          NUMERIC(12,4)   NOT NULL DEFAULT 0,
    net_revenue         NUMERIC(14,4)   NOT NULL,   -- (unit_price * qty) - discount + tax
    cost_amount         NUMERIC(14,4),              -- unit_cost * qty at time of sale
    gross_profit        NUMERIC(14,4),              -- net_revenue - cost_amount
    -- Lineage
    pipeline_run_id     BIGINT          NOT NULL,
    source_updated_at   TIMESTAMPTZ     NOT NULL,
    loaded_at           TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_fact_sales_date ON analytics.fact_sales (order_date_key);
CREATE INDEX idx_fact_sales_product ON analytics.fact_sales (product_key);
CREATE INDEX idx_fact_sales_customer ON analytics.fact_sales (customer_key);
CREATE INDEX idx_fact_sales_order ON analytics.fact_sales (order_id);
CREATE INDEX idx_fact_sales_date_product ON analytics.fact_sales (order_date_key, product_key);
```

**Partitioning note:** When `fact_sales` exceeds ~5 million rows, apply `PARTITION BY RANGE (order_date_key)` with annual partitions. This can be done without breaking the reporting API.

#### `analytics.fact_inventory_snapshot`

Grain: **one row per product × location × date** (nightly snapshot).

```sql
CREATE TABLE analytics.fact_inventory_snapshot (
    snapshot_key        BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_key            INT             NOT NULL,
    product_key         BIGINT          NOT NULL,
    location_key        BIGINT          NOT NULL,
    -- Measures
    quantity_on_hand    NUMERIC(12,4)   NOT NULL DEFAULT 0,
    quantity_reserved   NUMERIC(12,4)   NOT NULL DEFAULT 0,
    quantity_available  NUMERIC(12,4)   GENERATED ALWAYS AS (quantity_on_hand - quantity_reserved) STORED,
    reorder_point       NUMERIC(12,4),
    inventory_value     NUMERIC(14,4),              -- quantity_on_hand * unit_cost
    -- Lineage
    pipeline_run_id     BIGINT          NOT NULL,
    loaded_at           TIMESTAMPTZ     NOT NULL DEFAULT now(),
    UNIQUE (date_key, product_key, location_key)
);

CREATE INDEX idx_fact_inv_date ON analytics.fact_inventory_snapshot (date_key);
CREATE INDEX idx_fact_inv_product ON analytics.fact_inventory_snapshot (product_key);
CREATE INDEX idx_fact_inv_product_date ON analytics.fact_inventory_snapshot (product_key, date_key DESC);
```

#### `analytics.fact_purchases`

Grain: **one row per purchase order line item**.

```sql
CREATE TABLE analytics.fact_purchases (
    purchase_key        BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_key            INT             NOT NULL,   -- PO creation date
    received_date_key   INT,                        -- nullable until received
    product_key         BIGINT          NOT NULL,
    supplier_key        BIGINT          NOT NULL,
    -- Degenerate dimension
    po_id               UUID            NOT NULL,
    -- Measures
    quantity_ordered    NUMERIC(12,4)   NOT NULL,
    quantity_received   NUMERIC(12,4)   NOT NULL DEFAULT 0,
    quantity_pending    NUMERIC(12,4)   GENERATED ALWAYS AS (quantity_ordered - quantity_received) STORED,
    unit_cost           NUMERIC(12,4)   NOT NULL,
    total_cost          NUMERIC(14,4)   NOT NULL,
    -- Lineage
    pipeline_run_id     BIGINT          NOT NULL,
    source_updated_at   TIMESTAMPTZ     NOT NULL,
    loaded_at           TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_fact_purchases_date ON analytics.fact_purchases (date_key);
CREATE INDEX idx_fact_purchases_product ON analytics.fact_purchases (product_key);
CREATE INDEX idx_fact_purchases_supplier ON analytics.fact_purchases (supplier_key);
CREATE INDEX idx_fact_purchases_po ON analytics.fact_purchases (po_id);
```

#### `analytics.fact_returns`

Grain: **one row per return line item**.

```sql
CREATE TABLE analytics.fact_returns (
    return_key          BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_key            INT             NOT NULL,
    product_key         BIGINT          NOT NULL,
    customer_key        BIGINT,
    -- Degenerate dimension
    return_id           UUID            NOT NULL,
    original_order_id   UUID,
    -- Measures
    quantity            NUMERIC(12,4)   NOT NULL,
    refund_amount       NUMERIC(14,4)   NOT NULL,
    restock_flag        BOOLEAN         NOT NULL DEFAULT TRUE,
    -- Lineage
    pipeline_run_id     BIGINT          NOT NULL,
    source_updated_at   TIMESTAMPTZ     NOT NULL,
    loaded_at           TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE INDEX idx_fact_returns_date ON analytics.fact_returns (date_key);
CREATE INDEX idx_fact_returns_product ON analytics.fact_returns (product_key);
CREATE INDEX idx_fact_returns_customer ON analytics.fact_returns (customer_key);
```

### 3.4 Aggregate / Mart Tables

Mart tables are **fully refreshed nightly** after facts are loaded. They are denormalized and optimized for direct API query without JOINs.

#### `analytics.mart_daily_sales_summary`

```sql
CREATE TABLE analytics.mart_daily_sales_summary (
    date_key            INT             NOT NULL,
    full_date           DATE            NOT NULL,
    total_orders        INT             NOT NULL DEFAULT 0,
    total_line_items    INT             NOT NULL DEFAULT 0,
    total_revenue       NUMERIC(16,4)   NOT NULL DEFAULT 0,
    total_gross_profit  NUMERIC(16,4)   NOT NULL DEFAULT 0,
    total_discount      NUMERIC(16,4)   NOT NULL DEFAULT 0,
    avg_order_value     NUMERIC(14,4),
    new_customers       INT             NOT NULL DEFAULT 0,
    units_sold          NUMERIC(16,4)   NOT NULL DEFAULT 0,
    total_returns       INT             NOT NULL DEFAULT 0,
    return_refund_total NUMERIC(16,4)   NOT NULL DEFAULT 0,
    refreshed_at        TIMESTAMPTZ     NOT NULL DEFAULT now(),
    PRIMARY KEY (date_key)
);
```

**Refresh SQL:**
```sql
INSERT INTO analytics.mart_daily_sales_summary
SELECT
    d.date_key,
    d.full_date,
    COUNT(DISTINCT fs.order_id)                             AS total_orders,
    COUNT(fs.sale_key)                                      AS total_line_items,
    COALESCE(SUM(fs.net_revenue), 0)                        AS total_revenue,
    COALESCE(SUM(fs.gross_profit), 0)                       AS total_gross_profit,
    COALESCE(SUM(fs.discount_amount), 0)                    AS total_discount,
    CASE WHEN COUNT(DISTINCT fs.order_id) > 0
         THEN SUM(fs.net_revenue) / COUNT(DISTINCT fs.order_id)
         ELSE NULL END                                      AS avg_order_value,
    -- new_customers: customers whose first order date_key = this date_key
    COUNT(DISTINCT CASE
        WHEN first_order.first_date_key = d.date_key THEN fs.customer_key
    END)                                                    AS new_customers,
    COALESCE(SUM(fs.quantity), 0)                           AS units_sold,
    COALESCE(COUNT(fr.return_key), 0)                       AS total_returns,
    COALESCE(SUM(fr.refund_amount), 0)                      AS return_refund_total,
    now()                                                   AS refreshed_at
FROM analytics.dim_date d
LEFT JOIN analytics.fact_sales fs ON fs.order_date_key = d.date_key
LEFT JOIN (
    SELECT customer_key, MIN(order_date_key) AS first_date_key
    FROM analytics.fact_sales
    GROUP BY customer_key
) first_order ON first_order.customer_key = fs.customer_key
LEFT JOIN analytics.fact_returns fr ON fr.date_key = d.date_key
WHERE d.full_date <= CURRENT_DATE
GROUP BY d.date_key, d.full_date
ON CONFLICT (date_key) DO UPDATE SET
    total_orders        = EXCLUDED.total_orders,
    total_line_items    = EXCLUDED.total_line_items,
    total_revenue       = EXCLUDED.total_revenue,
    total_gross_profit  = EXCLUDED.total_gross_profit,
    total_discount      = EXCLUDED.total_discount,
    avg_order_value     = EXCLUDED.avg_order_value,
    new_customers       = EXCLUDED.new_customers,
    units_sold          = EXCLUDED.units_sold,
    total_returns       = EXCLUDED.total_returns,
    return_refund_total = EXCLUDED.return_refund_total,
    refreshed_at        = now();
```

#### `analytics.mart_product_performance`

```sql
CREATE TABLE analytics.mart_product_performance (
    product_key         BIGINT          NOT NULL,
    period              VARCHAR(10)     NOT NULL,   -- 'ALL', '2024', '2024-Q1', '2024-01'
    total_sold_qty      NUMERIC(16,4)   NOT NULL DEFAULT 0,
    total_revenue       NUMERIC(16,4)   NOT NULL DEFAULT 0,
    total_cost          NUMERIC(16,4)   NOT NULL DEFAULT 0,
    total_returns       INT             NOT NULL DEFAULT 0,
    return_qty          NUMERIC(16,4)   NOT NULL DEFAULT 0,
    return_rate         NUMERIC(8,4),   -- return_qty / total_sold_qty
    gross_margin_pct    NUMERIC(8,4),   -- (revenue - cost) / revenue * 100
    refreshed_at        TIMESTAMPTZ     NOT NULL DEFAULT now(),
    PRIMARY KEY (product_key, period)
);
```

#### `analytics.mart_customer_ltv`

```sql
CREATE TABLE analytics.mart_customer_ltv (
    customer_key            BIGINT          NOT NULL PRIMARY KEY,
    total_orders            INT             NOT NULL DEFAULT 0,
    total_spend             NUMERIC(16,4)   NOT NULL DEFAULT 0,
    total_items_purchased   NUMERIC(16,4)   NOT NULL DEFAULT 0,
    avg_order_value         NUMERIC(14,4),
    first_purchase_date     DATE,
    last_purchase_date      DATE,
    days_since_last_purchase INT,
    days_as_customer        INT,
    purchase_frequency      NUMERIC(8,4),   -- orders per month
    ltv_estimate            NUMERIC(16,4),  -- avg_order_value * purchase_frequency * avg_lifespan_months
    rfm_recency_score       SMALLINT,       -- 1-5
    rfm_frequency_score     SMALLINT,       -- 1-5
    rfm_monetary_score      SMALLINT,       -- 1-5
    refreshed_at            TIMESTAMPTZ     NOT NULL DEFAULT now()
);
```

> [!NOTE]
> `ltv_estimate` uses a simple historical average model (avg_order_value × purchase_frequency × assumed 24-month lifespan) in Phase 1. The ML service will overwrite this column with its own prediction in Phase 2.

### 3.5 Pipeline Infrastructure Tables

```sql
-- Pipeline run log
CREATE TABLE analytics.pipeline_runs (
    id              BIGINT          GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_at          TIMESTAMPTZ     NOT NULL DEFAULT now(),
    triggered_by    VARCHAR(100),   -- 'celery-beat', 'manual', 'api'
    status          VARCHAR(20)     NOT NULL DEFAULT 'running',  -- running, success, failed
    tables_loaded   JSONB,
    rows_inserted   JSONB,
    errors          JSONB,
    duration_secs   NUMERIC(10,2),
    completed_at    TIMESTAMPTZ
);

-- Watermark store: last successfully loaded timestamp per source table
CREATE TABLE analytics.etl_watermarks (
    table_name      VARCHAR(100)    NOT NULL PRIMARY KEY,
    last_loaded_at  TIMESTAMPTZ     NOT NULL,
    last_run_id     BIGINT          NOT NULL
);
```

---

## 4. ETL/ELT Pipeline Design

### 4.1 Orchestration Architecture

```
app/
└── analytics/
    ├── pipeline/
    │   ├── __init__.py
    │   ├── runner.py          # Main pipeline entry point
    │   ├── watermark.py       # Watermark read/write helpers
    │   ├── bronze_loader.py   # Stage raw data into staging_* tables
    │   ├── dim_processor.py   # SCD Type 2 upsert for all dimensions
    │   ├── fact_loader.py     # Incremental fact table loads
    │   ├── mart_refresher.py  # Full mart table refresh
    │   ├── quality_checks.py  # Pre/post-load data quality assertions
    │   └── date_dimension.py  # One-time dim_date population
    ├── tasks.py               # Celery task definitions
    └── schemas/
        └── warehouse_ddl.sql  # All CREATE TABLE statements
```

**Celery task definition:**
```python
# app/analytics/tasks.py
from celery import shared_task
from celery.utils.log import get_task_logger
from app.analytics.pipeline.runner import run_nightly_pipeline

logger = get_task_logger(__name__)

@shared_task(
    bind=True,
    name="analytics.nightly_pipeline",
    max_retries=2,
    default_retry_delay=300,   # 5-minute retry delay
    acks_late=True,
    reject_on_worker_lost=True,
)
def nightly_pipeline_task(self):
    """
    Nightly ELT pipeline. Runs at 02:00 by default via Celery Beat.
    Idempotent: safe to retry on failure.
    """
    try:
        result = run_nightly_pipeline()
        logger.info("Pipeline completed: %s", result)
        return result
    except Exception as exc:
        logger.error("Pipeline failed: %s", exc, exc_info=True)
        raise self.retry(exc=exc)
```

**Celery Beat schedule:**
```python
# celery_config.py
from celery.schedules import crontab

beat_schedule = {
    "analytics-nightly-pipeline": {
        "task": "analytics.nightly_pipeline",
        "schedule": crontab(hour=2, minute=0),   # 02:00 local server time
        "options": {"queue": "analytics"},
    },
}
```

### 4.2 Pipeline Runner (Orchestration)

```python
# app/analytics/pipeline/runner.py
from datetime import datetime, timezone
from app.analytics.pipeline import (
    bronze_loader, dim_processor, fact_loader,
    mart_refresher, quality_checks, watermark
)
from app.db import get_analytics_engine

def run_nightly_pipeline() -> dict:
    engine = get_analytics_engine()
    run_start = datetime.now(timezone.utc)

    with engine.begin() as conn:
        run_id = _create_pipeline_run(conn, run_start)

    results = {}
    errors = []

    try:
        # Phase 1: Bronze — extract & stage
        wm = watermark.read_all(engine)
        bronze_loader.load_all(engine, watermarks=wm, run_id=run_id)

        # Phase 2: Silver — views are auto-refreshed on query (no action needed)

        # Phase 3: Gold — dimensions (SCD Type 2 upsert)
        dim_processor.upsert_all(engine, run_id=run_id)

        # Phase 4: Gold — facts (incremental)
        fact_counts = fact_loader.load_all(engine, watermarks=wm, run_id=run_id)
        results["facts"] = fact_counts

        # Phase 5: Gold — marts (full refresh)
        mart_refresher.refresh_all(engine, run_id=run_id)

        # Phase 6: Data quality checks
        quality_checks.run_all(engine, run_id=run_id)

        # Advance watermarks only on full success
        watermark.advance_all(engine, run_id=run_id, checkpoint=run_start)

        _complete_pipeline_run(conn, run_id, status="success", results=results)

    except Exception as exc:
        errors.append(str(exc))
        _complete_pipeline_run(conn, run_id, status="failed", errors=errors)
        raise

    return {"run_id": run_id, "status": "success", **results}
```

### 4.3 Incremental Load Strategy

| Table | Strategy | Watermark Column | Notes |
|---|---|---|---|
| `staging_sales_orders` | Incremental | `updated_at` | Append + update existing |
| `staging_sale_items` | Incremental | `updated_at` | Append-only (items don't change) |
| `staging_inventory` | Full nightly snapshot | `snapshot_date` | Point-in-time snapshot |
| `staging_purchases` | Incremental | `updated_at` | PO status changes |
| `staging_returns` | Incremental | `updated_at` | Append-mostly |
| `dim_*` | SCD Type 2 upsert | — | Based on attribute hash comparison |
| `fact_sales` | Incremental | `source_updated_at` | Insert new, skip existing |
| `fact_inventory_snapshot` | Full nightly | `date_key` | One snapshot per night per product/location |
| `fact_purchases` | Incremental | `source_updated_at` | Update received quantities |
| `fact_returns` | Incremental | `source_updated_at` | Append-only |
| `mart_*` | Full refresh | — | TRUNCATE + re-INSERT each night |

**Watermark-based extraction pattern:**
```python
# bronze_loader.py — example for sales_orders
def _load_sales_orders(conn, watermark: datetime, run_id: int) -> int:
    sql = text("""
        INSERT INTO analytics.staging_sales_orders (
            order_id, customer_id, employee_id, status,
            created_at, updated_at, pipeline_run_id
        )
        SELECT
            id, customer_id, created_by, status,
            created_at, updated_at, :run_id
        FROM public.sales_orders
        WHERE updated_at > :watermark
        ON CONFLICT (order_id, pipeline_run_id) DO NOTHING
    """)
    result = conn.execute(sql, {"watermark": watermark, "run_id": run_id})
    return result.rowcount
```

### 4.4 Date Dimension Population Script

Run once at setup (and to extend the range):

```python
# app/analytics/pipeline/date_dimension.py
from datetime import date, timedelta
import holidays

def populate_dim_date(engine, start_date: date, end_date: date):
    """
    Populate analytics.dim_date for the given range.
    Idempotent: uses INSERT ... ON CONFLICT DO NOTHING.
    """
    vn_holidays = holidays.Vietnam()  # pip install holidays
    rows = []
    current = start_date

    while current <= end_date:
        date_key = int(current.strftime("%Y%m%d"))
        is_holiday = current in vn_holidays
        rows.append({
            "date_key":      date_key,
            "full_date":     current,
            "year":          current.year,
            "quarter":       (current.month - 1) // 3 + 1,
            "month":         current.month,
            "month_name":    current.strftime("%B"),
            "week_of_year":  current.isocalendar()[1],
            "day_of_month":  current.day,
            "day_of_week":   current.weekday(),   # 0=Monday per ISO
            "day_name":      current.strftime("%A"),
            "is_weekend":    current.weekday() >= 5,
            "is_holiday":    is_holiday,
            "holiday_name":  vn_holidays.get(current),
        })
        current += timedelta(days=1)

    with engine.begin() as conn:
        conn.execute(text("""
            INSERT INTO analytics.dim_date (
                date_key, full_date, year, quarter, month, month_name,
                week_of_year, day_of_month, day_of_week, day_name,
                is_weekend, is_holiday, holiday_name
            )
            VALUES (
                :date_key, :full_date, :year, :quarter, :month, :month_name,
                :week_of_year, :day_of_month, :day_of_week, :day_name,
                :is_weekend, :is_holiday, :holiday_name
            )
            ON CONFLICT (date_key) DO NOTHING
        """), rows)

    return len(rows)
```

### 4.5 Error Handling and Idempotency

**Idempotency guarantees:**

| Mechanism | Implementation |
|---|---|
| Watermarks not advanced until pipeline completes fully | `watermark.advance_all()` called after all phases succeed |
| Bronze inserts use `ON CONFLICT DO NOTHING` with `(order_id, pipeline_run_id)` | Duplicate runs insert 0 rows, not duplicates |
| Fact inserts use `ON CONFLICT DO NOTHING` on natural key | Re-runs are safe |
| Mart refresh uses `ON CONFLICT (pk) DO UPDATE` | Idempotent upsert |
| `dim_*` SCD Type 2 checks hash before writing | No spurious SCD records |

**Error handling pattern:**
```python
class PipelineError(Exception):
    """Raised when a pipeline phase fails. Causes watermark rollback."""
    pass

class DataQualityError(PipelineError):
    """Raised when a quality check assertion fails."""
    pass
```

All exceptions bubble up to `run_nightly_pipeline()` which:
1. Marks the `pipeline_runs` record as `failed`.
2. Does NOT advance the watermark (next run will re-process the same window).
3. Re-raises the exception so Celery can retry up to `max_retries=2`.
4. After exhausting retries, sends a failure notification via the application's alert system.

---

## 5. Data Quality Rules

### 5.1 Pre-Load Checks (run before fact inserts)

| Check | Implementation | Action on Failure |
|---|---|---|
| Null FK in `fact_sales.product_key` | `SELECT COUNT(*) WHERE product_key IS NULL` | Abort pipeline |
| Null FK in `fact_sales.order_date_key` | Same pattern | Abort pipeline |
| All `order_date_key` values exist in `dim_date` | `NOT EXISTS (SELECT 1 FROM dim_date WHERE date_key = fs.order_date_key)` | Abort pipeline |
| All `product_key` values resolve to `is_current=TRUE` dimension record | Anti-join check | Log warning, quarantine rows |
| All `customer_key` values resolve to dimension record | Anti-join check | Allow NULL (walk-in) |

### 5.2 Post-Load Reconciliation (run after fact inserts)

```python
# quality_checks.py
def check_sales_row_count(conn, run_id: int, watermark: datetime):
    """Source vs target row count must match within tolerance."""
    source_count = conn.execute(text("""
        SELECT COUNT(*) FROM public.sale_items si
        JOIN public.sales_orders so ON so.id = si.order_id
        WHERE so.updated_at > :watermark
    """), {"watermark": watermark}).scalar()

    target_count = conn.execute(text("""
        SELECT COUNT(*) FROM analytics.fact_sales
        WHERE pipeline_run_id = :run_id
    """), {"run_id": run_id}).scalar()

    tolerance = 0  # expect exact match
    if abs(source_count - target_count) > tolerance:
        raise DataQualityError(
            f"fact_sales row count mismatch: source={source_count}, "
            f"target={target_count}, delta={source_count - target_count}"
        )
```

### 5.3 Deduplication Strategy

| Scenario | Strategy |
|---|---|
| Same source row extracted twice (e.g., watermark boundary overlap) | `ON CONFLICT (order_id, pipeline_run_id) DO NOTHING` in bronze; natural key unique constraint on facts |
| SCD dimension creates duplicate current records | Atomic `UPDATE existing + INSERT new` in single transaction with `WHERE is_current = TRUE` guard |
| Mart refresh idempotency | `TRUNCATE analytics.mart_* CASCADE` before INSERT avoids accumulation |

### 5.4 Data Quality Dashboard

The `analytics.pipeline_runs` table stores per-run quality metrics in the `errors` JSONB column, enabling a simple admin panel to show:
- Last successful run timestamp
- Rows inserted per table
- Quality violations (count + example rows)
- Pipeline duration trend

---

## 6. Reporting Layer

### 6.1 FastAPI Analytics Endpoints

The `analytics` schema is queried directly by FastAPI via SQLAlchemy (read-only connection pool, `pool_size=5`). Mart tables are the primary target — fact tables are queried only for drill-down reports.

```
GET /api/v1/analytics/dashboard/summary          → mart_daily_sales_summary (last 30d)
GET /api/v1/analytics/sales/trend?period=monthly → mart_daily_sales_summary (GROUP BY month)
GET /api/v1/analytics/products/performance       → mart_product_performance
GET /api/v1/analytics/customers/ltv              → mart_customer_ltv
GET /api/v1/analytics/inventory/snapshot?date=X  → fact_inventory_snapshot + dim_product
GET /api/v1/analytics/purchases/summary          → fact_purchases + dim_supplier
```

**Example endpoint:**
```python
# app/routers/analytics.py
@router.get("/dashboard/summary")
async def dashboard_summary(
    days: int = 30,
    db: AsyncSession = Depends(get_analytics_db),
    cache: Redis = Depends(get_redis),
):
    cache_key = f"analytics:dashboard:summary:{days}"
    cached = await cache.get(cache_key)
    if cached:
        return orjson.loads(cached)

    result = await db.execute(
        text("""
            SELECT *
            FROM analytics.mart_daily_sales_summary
            WHERE full_date >= CURRENT_DATE - :days
            ORDER BY full_date
        """),
        {"days": days}
    )
    data = [dict(row) for row in result.mappings()]

    await cache.setex(cache_key, 900, orjson.dumps(data))  # 15-min TTL
    return data
```

### 6.2 Redis Caching Strategy

| Cache Key Pattern | TTL | Invalidation Trigger |
|---|---|---|
| `analytics:dashboard:summary:*` | 900s (15 min) | Pipeline completion |
| `analytics:products:performance:*` | 900s | Pipeline completion |
| `analytics:customers:ltv:*` | 900s | Pipeline completion |
| `analytics:inventory:snapshot:*` | 1800s (30 min) | Pipeline completion |

**Cache invalidation on pipeline completion:**
```python
async def invalidate_analytics_cache(redis: Redis):
    """Called by the pipeline runner after a successful run."""
    keys = await redis.keys("analytics:*")
    if keys:
        await redis.delete(*keys)
```

> [!TIP]
> Use Redis `SCAN` instead of `KEYS` in production to avoid blocking the Redis event loop on large keyspaces.

### 6.3 Export Capability

```python
# app/analytics/export.py
import pandas as pd
from sqlalchemy import text
from io import BytesIO

def export_to_csv(engine, query: str, params: dict) -> BytesIO:
    df = pd.read_sql(text(query), engine, params=params)
    buf = BytesIO()
    df.to_csv(buf, index=False, encoding="utf-8-sig")  # BOM for Excel compat
    buf.seek(0)
    return buf

def export_to_excel(engine, query: str, params: dict, sheet_name: str = "Report") -> BytesIO:
    df = pd.read_sql(text(query), engine, params=params)
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name=sheet_name, index=False)
        # Auto-fit columns
        ws = writer.sheets[sheet_name]
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = min(max_len + 2, 60)
    buf.seek(0)
    return buf
```

FastAPI export endpoint returns a `StreamingResponse` with appropriate `Content-Disposition` header.

---

## 7. Future SaaS Expansion Path

### 7.1 Multi-Tenant Schema Isolation

For a future SaaS offering where multiple retail businesses share one deployment, the warehouse adopts a **schema-per-tenant** approach:

```
analytics_tenant_<tenant_id>/
  ├── dim_date          (shared — global schema)
  ├── dim_product       (tenant-specific)
  ├── fact_sales        (tenant-specific)
  ├── mart_*            (tenant-specific)
```

**Migration path:**
1. Add `tenant_id` column to all existing `analytics.*` tables.
2. Backfill existing data with `tenant_id = 'default'`.
3. Create PostgreSQL Row-Level Security (RLS) policies on `analytics.*` tables filtered by `current_setting('app.tenant_id')`.
4. Optionally move to separate schemas per tenant when tenant count exceeds ~20 (schema-per-tenant avoids RLS overhead at the cost of schema proliferation).

### 7.2 DuckDB Migration (Embedded OLAP)

DuckDB can be introduced as a local in-process OLAP engine without infrastructure changes:

```
PostgreSQL (OLTP) → nightly pg_dump / COPY → DuckDB file (analytics.duckdb)
                                                      ↑
                                               FastAPI reads DuckDB
                                               via duckdb Python client
```

**Benefits:** Column-store compression, vectorised execution, 10–100× faster on analytical queries. No separate server required.  
**Migration effort:** Medium — replace SQLAlchemy analytics reads with DuckDB client. DDL ported from PostgreSQL (minor syntax changes).

### 7.3 ClickHouse Migration (Columnar Cluster)

For high query concurrency (100+ simultaneous dashboard users) or very large datasets (100M+ rows):

```
PostgreSQL → Kafka / logical replication → ClickHouse (ReplacingMergeTree)
```

**Benefits:** Sub-second queries on billions of rows, horizontal scaling.  
**Migration effort:** High — requires Kafka or ClickHouse Kafka table engine, schema redesign (no JOINs in ClickHouse style), dedicated infrastructure.

### 7.4 Migration Decision Matrix

| Trigger | Recommended Move |
|---|---|
| `fact_sales` > 10M rows AND query latency > 2s | Migrate to DuckDB |
| Concurrent dashboard users > 50 AND DuckDB insufficient | Migrate to ClickHouse |
| Multi-tenant SaaS with > 100 tenants | Schema-per-tenant + ClickHouse |
| Budget for managed infra available | BigQuery / Snowflake (Phase 3) |

---

## 8. Unresolved Design Questions

### Q1: Single-DB vs Dedicated OLAP Engine

| Dimension | Single PostgreSQL DB (Phase 1 choice) | Dedicated OLAP (Phase 2+) |
|---|---|---|
| Infrastructure complexity | Low — no extra services | Medium–High — extra server/service |
| Query performance | Good for < 5M fact rows | Excellent for any scale |
| Operational cost | None | Server + ops time |
| Data freshness | Nightly batch (same latency either way) | Same unless streaming added |
| Recommendation | ✅ Phase 1 (< 2 years of data) | Migrate when query p95 > 1s |

**Decision needed:** Define the target table row count threshold that triggers a migration review (suggested: 5M rows in `fact_sales`).

---

### Q2: Real-Time vs Nightly Batch

| Dimension | Nightly Batch (Phase 1 choice) | Near-Real-Time (CDC) |
|---|---|---|
| Complexity | Low — Celery Beat + SQL | High — Debezium/Kafka + stream processing |
| Infrastructure | None extra | Kafka, Debezium, additional workers |
| Dashboard freshness | Data is 0–24h stale | Data is 0–60s stale |
| Business impact | Acceptable for daily reports | Required for live POS dashboards |
| Cost | Low | Medium–High |
| Recommendation | ✅ Phase 1 | Evaluate if "live sales board" is a requirement |

**Decision needed:** Does the business need a live "today's sales" counter that updates within minutes? If yes, a lightweight incremental pipeline every 15 minutes (instead of nightly) can be enabled with minimal code change — no CDC infrastructure required.

---

### Q3: SCD Type 1 vs Type 2 for Dimensions

| Dimension Table | Current Choice | Rationale | Alternative |
|---|---|---|---|
| `dim_product` | Type 2 | Price/category changes should not retroactively alter historical revenue | Type 1: simpler, loses history |
| `dim_customer` | Type 2 | Tier changes (Bronze → Gold) affect LTV segmentation history | Type 1: simpler, tier history lost |
| `dim_supplier` | Type 2 | Payment terms changes affect purchase cost analysis | Type 1: acceptable if terms rarely change |
| `dim_employee` | Type 2 | Role changes affect sales attribution | Type 1: simpler |
| `dim_location` | Type 1 | Location attributes (address) change rarely; no historical analysis needed | Type 2: overkill |

**Trade-offs:**
- **SCD Type 2** preserves full history but increases dimension table size (one row per version), complicates `is_current = TRUE` filter, and requires surrogate keys in fact tables. This is the correct choice for any attribute used in historical comparison.
- **SCD Type 1** (overwrite) is simpler but destroys history. Use only when analysts explicitly confirm they never need "what was the product category when this sale occurred."
- **SCD Type 3** (add a `previous_value` column) is a middle ground but is rarely used in practice.

**Decision needed:** Confirm with analysts whether employee role history matters for attribution. If not, `dim_employee` can be downgraded to Type 1 to reduce complexity.

---

## Appendix A: Setup Checklist

```bash
# 1. Create analytics schema
psql -d retail_db -c "CREATE SCHEMA IF NOT EXISTS analytics;"

# 2. Apply DDL
psql -d retail_db -f docs/data/schemas/warehouse_ddl.sql

# 3. Populate date dimension (run once)
python -m app.analytics.pipeline.date_dimension \
    --start 2020-01-01 \
    --end 2035-12-31

# 4. Run initial full pipeline (backfill historical data)
python -m app.analytics.pipeline.runner --full-backfill

# 5. Verify row counts
psql -d retail_db -c "
  SELECT schemaname, tablename, n_live_tup
  FROM pg_stat_user_tables
  WHERE schemaname = 'analytics'
  ORDER BY n_live_tup DESC;
"
```

## Appendix B: Index Strategy Summary

| Table | Index | Type | Rationale |
|---|---|---|---|
| `dim_product` | `(product_id) WHERE is_current` | Partial B-tree | Fast current-record lookup during SCD upsert |
| `fact_sales` | `(order_date_key)` | B-tree | Date-range queries (most dashboard filters) |
| `fact_sales` | `(product_key, order_date_key)` | Composite | Product trend queries |
| `fact_sales` | `(order_id)` | B-tree | Drill-down from order to line items |
| `fact_inventory_snapshot` | `(product_key, date_key DESC)` | Composite | Latest snapshot per product |
| `mart_daily_sales_summary` | PK `(date_key)` | B-tree | Covered by PRIMARY KEY |
| `mart_customer_ltv` | PK `(customer_key)` | B-tree | Covered by PRIMARY KEY |

> [!NOTE]
> Run `ANALYZE analytics.*;` after the initial data load and after any bulk operation to give the query planner accurate statistics.

---

*Document maintained by the Data Engineering Team. Update this document when schema changes are applied via Alembic migrations.*
