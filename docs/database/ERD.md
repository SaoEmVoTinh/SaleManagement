# Entity-Relationship Diagram — Retail Intelligence Platform

**Version:** 1.0.0  
**Date:** 2026-11-24  
**Database:** PostgreSQL 15+  
**ORM:** SQLAlchemy 2.0 / Alembic  

---

## Table of Contents

1. [Overview](#1-overview)
2. [ER Diagram](#2-er-diagram)
3. [Entity Catalogue](#3-entity-catalogue)
4. [Relationship Matrix](#4-relationship-matrix)
5. [Key Design Decisions](#5-key-design-decisions)

---

## 1. Overview

The Retail Intelligence Platform database is organised around six functional domains:

| Domain | Tables | Purpose |
|--------|--------|---------|
| **Auth / RBAC** | `users`, `roles`, `audit_logs` | Identity, access control, immutable audit trail |
| **Product / Inventory** | `categories`, `products`, `product_variants`, `storage_locations`, `inventory`, `inventory_transactions` | Catalogue management and real-time stock tracking |
| **Supplier / Purchasing** | `suppliers`, `purchase_orders`, `purchase_order_items` | Procurement lifecycle |
| **Customer / CRM** | `customers`, `customer_interactions` | Customer master data and engagement history |
| **Sales / POS** | `sales_orders`, `sales_order_items`, `returns`, `return_items` | Point-of-sale transactions and returns |
| **Reporting metadata** | `reports`, `scheduled_reports` | Saved report definitions and scheduling |

All operational tables live in the default `public` schema. A separate `analytics` schema (populated by ETL jobs / Alembic migrations) is reserved for pre-aggregated warehouse tables and ML feature stores — it shares no foreign-key constraints with `public`.

---

## 2. ER Diagram

```mermaid
erDiagram

    %% ── Auth ──────────────────────────────────────────────────────────────
    roles {
        uuid id PK
        varchar name
        text description
        jsonb permissions
        timestamptz created_at
        timestamptz updated_at
    }

    users {
        uuid id PK
        varchar username
        varchar email
        varchar hashed_password
        varchar full_name
        uuid role_id FK
        boolean is_active
        boolean is_deleted
        timestamptz deleted_at
        timestamptz created_at
        timestamptz updated_at
    }

    audit_logs {
        uuid id PK
        uuid user_id FK
        varchar action
        varchar table_name
        varchar record_id
        jsonb old_values
        jsonb new_values
        inet ip_address
        timestamptz created_at
    }

    %% ── Product / Inventory ───────────────────────────────────────────────
    categories {
        uuid id PK
        varchar name
        uuid parent_id FK
        text description
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    products {
        uuid id PK
        varchar sku
        varchar barcode
        varchar name
        text description
        uuid category_id FK
        varchar unit_of_measure
        numeric cost_price
        numeric selling_price
        numeric tax_rate
        boolean is_active
        boolean is_deleted
        timestamptz deleted_at
        timestamptz created_at
        timestamptz updated_at
    }

    product_variants {
        uuid id PK
        uuid product_id FK
        varchar variant_name
        varchar sku_suffix
        numeric additional_cost
        boolean is_active
    }

    storage_locations {
        uuid id PK
        varchar name
        text description
        boolean is_active
    }

    inventory {
        uuid id PK
        uuid product_id FK
        uuid location_id FK
        numeric quantity_on_hand
        numeric quantity_reserved
        numeric reorder_point
        numeric reorder_quantity
        timestamptz last_counted_at
    }

    inventory_transactions {
        uuid id PK
        uuid product_id FK
        varchar transaction_type
        numeric quantity
        uuid reference_id
        varchar reference_type
        text notes
        uuid created_by FK
        timestamptz created_at
    }

    %% ── Supplier / Purchasing ─────────────────────────────────────────────
    suppliers {
        uuid id PK
        varchar name
        varchar contact_person
        varchar email
        varchar phone
        text address
        varchar payment_terms
        boolean is_active
        boolean is_deleted
        timestamptz deleted_at
        timestamptz created_at
        timestamptz updated_at
    }

    purchase_orders {
        uuid id PK
        uuid supplier_id FK
        varchar status
        date order_date
        date expected_date
        date received_date
        numeric total_amount
        text notes
        uuid created_by FK
        timestamptz created_at
        timestamptz updated_at
    }

    purchase_order_items {
        uuid id PK
        uuid po_id FK
        uuid product_id FK
        numeric quantity_ordered
        numeric quantity_received
        numeric unit_cost
        numeric subtotal
    }

    %% ── Customer / CRM ────────────────────────────────────────────────────
    customers {
        uuid id PK
        varchar code
        varchar first_name
        varchar last_name
        varchar email
        varchar phone
        text address
        date date_of_birth
        integer loyalty_points
        varchar tier
        text notes
        boolean is_deleted
        timestamptz deleted_at
        timestamptz created_at
        timestamptz updated_at
    }

    customer_interactions {
        uuid id PK
        uuid customer_id FK
        varchar interaction_type
        text notes
        uuid created_by FK
        timestamptz created_at
    }

    %% ── Sales / POS ───────────────────────────────────────────────────────
    sales_orders {
        uuid id PK
        varchar order_number
        uuid customer_id FK
        uuid cashier_id FK
        varchar status
        numeric subtotal
        numeric discount_amount
        numeric tax_amount
        numeric total_amount
        varchar payment_method
        varchar payment_reference
        text notes
        timestamptz created_at
        timestamptz updated_at
    }

    sales_order_items {
        uuid id PK
        uuid order_id FK
        uuid product_id FK
        numeric quantity
        numeric unit_price
        numeric discount_pct
        numeric tax_rate
        numeric subtotal
    }

    returns {
        uuid id PK
        uuid original_order_id FK
        uuid customer_id FK
        uuid processed_by FK
        text reason
        numeric total_refund
        varchar status
        timestamptz created_at
        timestamptz updated_at
    }

    return_items {
        uuid id PK
        uuid return_id FK
        uuid product_id FK
        numeric quantity
        numeric unit_price
        boolean restocked
    }

    %% ── Reporting ─────────────────────────────────────────────────────────
    reports {
        uuid id PK
        varchar name
        text description
        varchar report_type
        jsonb config
        uuid created_by FK
        boolean is_public
        timestamptz created_at
        timestamptz updated_at
    }

    scheduled_reports {
        uuid id PK
        uuid report_id FK
        varchar cron_expression
        jsonb recipients
        timestamptz last_run_at
        boolean is_active
    }

    %% ── Relationships ─────────────────────────────────────────────────────
    roles ||--o{ users : "grants"
    users ||--o{ audit_logs : "generates"
    users ||--o{ inventory_transactions : "records"
    users ||--o{ purchase_orders : "creates"
    users ||--o{ customer_interactions : "logs"
    users ||--o{ sales_orders : "processes"
    users ||--o{ returns : "processes"
    users ||--o{ reports : "owns"

    categories ||--o{ categories : "parent_of"
    categories ||--o{ products : "classifies"

    products ||--o{ product_variants : "has"
    products ||--o{ inventory : "tracked_in"
    products ||--o{ inventory_transactions : "subject_of"
    products ||--o{ purchase_order_items : "ordered_via"
    products ||--o{ sales_order_items : "sold_via"
    products ||--o{ return_items : "returned_as"

    storage_locations ||--o{ inventory : "stores"

    suppliers ||--o{ purchase_orders : "fulfils"
    purchase_orders ||--o{ purchase_order_items : "contains"

    customers ||--o{ sales_orders : "places"
    customers ||--o{ customer_interactions : "has"
    customers ||--o{ returns : "initiates"

    sales_orders ||--o{ sales_order_items : "contains"
    sales_orders ||--o{ returns : "originates"

    returns ||--o{ return_items : "contains"

    reports ||--o{ scheduled_reports : "scheduled_as"
```

---

## 3. Entity Catalogue

| # | Entity | Schema | Description |
|---|--------|--------|-------------|
| 1 | **roles** | public | Defines role types (Owner, Manager, Cashier, etc.) with a JSONB permissions map. |
| 2 | **users** | public | Platform user accounts linked to a single role. Soft-deletable. |
| 3 | **audit_logs** | public | Immutable event log recording every data-change operation with before/after snapshots. |
| 4 | **categories** | public | Hierarchical product category tree; self-referencing via `parent_id`. |
| 5 | **products** | public | Master product catalogue with pricing, tax, and unit-of-measure. Soft-deletable. |
| 6 | **product_variants** | public | Size/colour/flavour variants of a base product with optional SKU suffix and cost delta. |
| 7 | **storage_locations** | public | Named physical or logical storage zones (shelf, cold room, warehouse bay). |
| 8 | **inventory** | public | Real-time stock level per product × location. Tracks on-hand, reserved, and reorder thresholds. |
| 9 | **inventory_transactions** | public | Immutable ledger of every stock movement (receipt, sale, adjustment, transfer, write-off). |
| 10 | **suppliers** | public | Supplier master with contact details and payment terms. Soft-deletable. |
| 11 | **purchase_orders** | public | Procurement orders raised to a supplier with status lifecycle. |
| 12 | **purchase_order_items** | public | Line items on a purchase order with ordered vs. received quantities. |
| 13 | **customers** | public | Customer master data including loyalty points and tier classification. Soft-deletable. |
| 14 | **customer_interactions** | public | Log of calls, emails, complaints, and notes linked to a customer. |
| 15 | **sales_orders** | public | Point-of-sale or back-office sale transactions. Walk-in (no customer) or linked to a customer. |
| 16 | **sales_order_items** | public | Individual product lines within a sale with per-line pricing and tax. |
| 17 | **returns** | public | Return/refund transactions linked to an original sale order. |
| 18 | **return_items** | public | Individual items within a return including restock flag. |
| 19 | **reports** | public | Saved report definitions (filters, columns, groupings) stored as JSONB config. |
| 20 | **scheduled_reports** | public | Cron-based schedule for automatic report generation and email dispatch. |

---

## 4. Relationship Matrix

| Entity A | Cardinality | Entity B | Relationship Description |
|----------|-------------|----------|--------------------------|
| roles | 1 → N | users | A role is assigned to many users |
| users | 1 → N | audit_logs | Each audit event is generated by a user |
| users | 1 → N | inventory_transactions | A user records stock movements |
| users | 1 → N | purchase_orders | A user creates purchase orders |
| users | 1 → N | customer_interactions | A user logs CRM interactions |
| users | 1 → N | sales_orders | A cashier (user) processes sales |
| users | 1 → N | returns | A user processes return transactions |
| users | 1 → N | reports | A user owns/creates report definitions |
| categories | 0..1 → N | categories | Self-referencing parent–child hierarchy |
| categories | 1 → N | products | A category classifies many products |
| products | 1 → N | product_variants | A product has many variant options |
| products | 1 → N | inventory | A product is tracked across many locations |
| products | 1 → N | inventory_transactions | A product is subject to many stock events |
| products | 1 → N | purchase_order_items | A product appears on many PO lines |
| products | 1 → N | sales_order_items | A product appears on many sale lines |
| products | 1 → N | return_items | A product appears on many return lines |
| storage_locations | 1 → N | inventory | A location holds stock for many products |
| suppliers | 1 → N | purchase_orders | A supplier fulfils many orders |
| purchase_orders | 1 → N | purchase_order_items | A PO contains many line items |
| customers | 0..1 → N | sales_orders | A customer places many orders (nullable) |
| customers | 1 → N | customer_interactions | A customer has many interactions |
| customers | 0..1 → N | returns | A customer initiates returns |
| sales_orders | 1 → N | sales_order_items | An order contains many line items |
| sales_orders | 1 → N | returns | An order may generate many returns |
| returns | 1 → N | return_items | A return contains many line items |
| reports | 1 → N | scheduled_reports | A report definition may have many schedules |

---

## 5. Key Design Decisions

### 5.1 UUID Primary Keys

All tables use `UUID` (v4, generated by `gen_random_uuid()` in PostgreSQL) as primary keys rather than serial integers.

**Rationale:**
- **Multi-tenancy readiness:** UUIDs are globally unique, enabling future SaaS tenant isolation without key collisions when merging or sharding data.
- **Offline-first POS support:** Client devices can generate a UUID for a sale order before it reaches the server, enabling optimistic local commits at the POS terminal.
- **Security:** Sequential integer IDs expose record counts and enable enumeration attacks via REST endpoints.
- **Trade-off:** UUID index pages are less cache-friendly than sequential integers. This is mitigated by using `uuid_generate_v7()` (time-ordered UUIDs) where available in PG 17+, or by using ULID encoding stored as `UUID` to preserve insert ordering on `created_at`-clustered B-tree indexes.

### 5.2 Soft Deletes

Tables representing master data that may be referenced by historical transactions (`users`, `products`, `suppliers`, `customers`) use **soft delete** via:

```sql
is_deleted   BOOLEAN     NOT NULL DEFAULT FALSE,
deleted_at   TIMESTAMPTZ
```

**Rationale:**
- Preserves referential integrity: a deleted product still appears correctly on historical sales reports.
- Enables data recovery without restoring backups.
- Operational queries add `WHERE is_deleted = FALSE` — a partial index `WHERE is_deleted = FALSE` keeps this cost negligible.
- Tables that are purely transactional / append-only (`audit_logs`, `inventory_transactions`) have **no** soft-delete columns — rows are never deleted.

### 5.3 Audit Columns

Every mutable table carries:

```sql
created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
```

Higher-sensitivity tables additionally carry:

```sql
created_by  UUID REFERENCES users(id),
updated_by  UUID REFERENCES users(id),
```

A PostgreSQL trigger (`set_updated_at`) automatically sets `updated_at = NOW()` on every `UPDATE` statement, enforced at the database level to guard against ORM bypasses.

### 5.4 Separate Analytics Schema

```
public.*        — Operational OLTP tables (normalised, write-optimised)
analytics.*     — Pre-aggregated summaries, ML feature tables, data-mart views
```

**Rationale:**
- OLAP queries (GROUP BY across millions of rows) will not contend with OLTP writes.
- The `analytics` schema is refreshed by scheduled Alembic data migrations or Celery/APScheduler ETL jobs.
- Grants can be tightened: read-only `analyst` DB role has `USAGE` on `analytics` only.
- In Phase 2, the analytics schema can be migrated to a dedicated OLAP engine (DuckDB, ClickHouse) without changing the operational schema.

### 5.5 Enum Handling

The platform uses **PostgreSQL native `ENUM` types** for fields with a small, closed set of values that change rarely:

| Column | Enum Type | Values |
|--------|-----------|--------|
| `inventory_transactions.transaction_type` | `inv_transaction_type` | `RECEIPT`, `SALE`, `ADJUSTMENT`, `TRANSFER`, `WRITE_OFF`, `RETURN` |
| `purchase_orders.status` | `po_status` | `DRAFT`, `SUBMITTED`, `APPROVED`, `PARTIALLY_RECEIVED`, `RECEIVED`, `CANCELLED` |
| `sales_orders.status` | `order_status` | `PENDING`, `COMPLETED`, `VOIDED`, `REFUNDED` |
| `sales_orders.payment_method` | `payment_method` | `CASH`, `CARD`, `TRANSFER`, `VOUCHER`, `MIXED` |
| `customers.tier` | `customer_tier` | `STANDARD`, `SILVER`, `GOLD`, `PLATINUM` |
| `returns.status` | `return_status` | `PENDING`, `APPROVED`, `REJECTED`, `COMPLETED` |

**Rationale for native ENUMs over VARCHAR + CHECK:**
- Storage: 4 bytes vs. variable-length string storage.
- Constraint enforcement is in the type system, not per-column CHECK logic.
- Readable in `\dT` and auto-documented by introspection tools.

**Migration caveat:** Adding a new enum value requires `ALTER TYPE … ADD VALUE` (non-transactional before PG 12; transactional from PG 12+). Removing or renaming a value requires a table rewrite — handled via Alembic `op.execute()` migrations with downgrade stubs.

For fields whose valid values may expand frequently (e.g., `customer_interactions.interaction_type`), a `VARCHAR(50) NOT NULL` with a lookup table FK is preferred over a native enum.

### 5.6 Monetary Values

All monetary amounts (`cost_price`, `selling_price`, `unit_price`, `subtotal`, `total_amount`, etc.) are stored as `NUMERIC(12, 4)` — **not** `FLOAT` or `DOUBLE PRECISION` — to avoid IEEE 754 rounding errors in financial calculations.

### 5.7 Referential Integrity Strategy

Foreign keys use:
- `ON DELETE RESTRICT` for financial/transactional references (you cannot delete a product that has sales history).
- `ON DELETE CASCADE` for child lines that have no meaning without the parent (e.g., `sales_order_items` → `sales_orders`).
- `ON DELETE SET NULL` for optional references (e.g., `audit_logs.user_id` if the user is soft-deleted but the event must be preserved).
