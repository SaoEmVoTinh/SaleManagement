# Database Schema — RETAILCORE (Enterprise Retail Intelligence)

**Version:** 1.0.0  
**Date:** 2026-11-24  
**Database:** PostgreSQL 15+  
**ORM:** SQLAlchemy 2.0  
**Migration tool:** Alembic  

---

## Table of Contents

1. [PostgreSQL Extensions & Setup](#1-postgresql-extensions--setup)
2. [Custom Types (ENUMs)](#2-custom-types-enums)
3. [Shared Trigger: set_updated_at](#3-shared-trigger-set_updated_at)
4. [Schema: Auth / RBAC](#4-schema-auth--rbac)
   - 4.1 roles
   - 4.2 users
   - 4.3 audit_logs
5. [Schema: Product / Inventory](#5-schema-product--inventory)
   - 5.1 categories
   - 5.2 products
   - 5.3 product_variants
   - 5.4 storage_locations
   - 5.5 inventory
   - 5.6 inventory_transactions
6. [Schema: Supplier / Purchasing](#6-schema-supplier--purchasing)
   - 6.1 suppliers
   - 6.2 purchase_orders
   - 6.3 purchase_order_items
7. [Schema: Customer / CRM](#7-schema-customer--crm)
   - 7.1 customers
   - 7.2 customer_interactions
8. [Schema: Sales / POS](#8-schema-sales--pos)
   - 8.1 sales_orders
   - 8.2 sales_order_items
   - 8.3 returns
   - 8.4 return_items
9. [Schema: Reporting Metadata](#9-schema-reporting-metadata)
   - 9.1 reports
   - 9.2 scheduled_reports
10. [Index Strategy Summary](#10-index-strategy-summary)
11. [Migration Strategy (Alembic)](#11-migration-strategy-alembic)
12. [PostgreSQL-Specific Features](#12-postgresql-specific-features)
13. [Partitioning Considerations](#13-partitioning-considerations)

---

## 1. PostgreSQL Extensions & Setup

```sql
-- Enable UUID generation (built-in since PG 13 via gen_random_uuid())
CREATE EXTENSION IF NOT EXISTS "pgcrypto";   -- for gen_random_uuid() on PG < 13
CREATE EXTENSION IF NOT EXISTS "pg_trgm";    -- trigram indexes for fuzzy text search
CREATE EXTENSION IF NOT EXISTS "btree_gin";  -- GIN index support for composite JSONB queries

-- Operational schema (default)
-- CREATE SCHEMA public;  -- already exists

-- Analytics / warehouse schema (populated by ETL, not by OLTP writes)
CREATE SCHEMA IF NOT EXISTS analytics;

-- Read-only analyst role (data team, BI tools)
CREATE ROLE analyst_readonly;
GRANT USAGE ON SCHEMA analytics TO analyst_readonly;
GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO analyst_readonly;
ALTER DEFAULT PRIVILEGES IN SCHEMA analytics GRANT SELECT ON TABLES TO analyst_readonly;
```

---

## 2. Custom Types (ENUMs)

```sql
-- Inventory
CREATE TYPE inv_transaction_type AS ENUM (
    'RECEIPT',       -- goods received from supplier
    'SALE',          -- deducted by a sale
    'ADJUSTMENT',    -- manual stock correction
    'TRANSFER',      -- moved between storage locations
    'WRITE_OFF',     -- damaged / expired goods
    'RETURN'         -- returned from a customer and restocked
);

-- Purchasing
CREATE TYPE po_status AS ENUM (
    'DRAFT',
    'SUBMITTED',
    'APPROVED',
    'PARTIALLY_RECEIVED',
    'RECEIVED',
    'CANCELLED'
);

-- Sales
CREATE TYPE order_status AS ENUM (
    'PENDING',
    'COMPLETED',
    'VOIDED',
    'REFUNDED'
);

CREATE TYPE payment_method AS ENUM (
    'CASH',
    'CARD',
    'TRANSFER',
    'VOUCHER',
    'MIXED'
);

-- Customer tier
CREATE TYPE customer_tier AS ENUM (
    'STANDARD',
    'SILVER',
    'GOLD',
    'PLATINUM'
);

-- Returns
CREATE TYPE return_status AS ENUM (
    'PENDING',
    'APPROVED',
    'REJECTED',
    'COMPLETED'
);
```

> [!NOTE]
> Adding a new ENUM value: `ALTER TYPE <type_name> ADD VALUE 'NEW_VALUE';` (runs inside a transaction on PG 12+).  
> Renaming or removing values requires a full Alembic data migration (see §11).

---

## 3. Shared Trigger: set_updated_at

```sql
-- Function called by triggers on every mutable table
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;
```

This trigger is attached to each mutable table in the DDL sections below.

---

## 4. Schema: Auth / RBAC

### 4.1 `roles`

Stores role definitions with a JSONB permissions map rather than a normalised permission table, trading strict relational integrity for flexibility (new permissions require no DDL change).

```sql
CREATE TABLE roles (
    id          UUID        NOT NULL DEFAULT gen_random_uuid(),
    name        VARCHAR(50) NOT NULL,
    description TEXT,
    permissions JSONB       NOT NULL DEFAULT '{}',
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT roles_pkey          PRIMARY KEY (id),
    CONSTRAINT roles_name_unique   UNIQUE (name)
);

CREATE TRIGGER trg_roles_updated_at
    BEFORE UPDATE ON roles
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_roles_name ON roles (name);
CREATE INDEX idx_roles_permissions ON roles USING GIN (permissions);
```

**Columns:**

| Column | Type | Nullable | Default | Notes |
|--------|------|----------|---------|-------|
| id | UUID | NOT NULL | gen_random_uuid() | PK |
| name | VARCHAR(50) | NOT NULL | — | Unique role name, e.g. `OWNER`, `MANAGER` |
| description | TEXT | NULL | — | Human-readable description |
| permissions | JSONB | NOT NULL | `{}` | Map of permission keys → boolean/scope |
| created_at | TIMESTAMPTZ | NOT NULL | NOW() | Record creation time |
| updated_at | TIMESTAMPTZ | NOT NULL | NOW() | Last modification time (auto-updated) |

---

### 4.2 `users`

Platform user accounts. Soft-deleted via `is_deleted` / `deleted_at` to preserve foreign key references in audit logs and transaction history.

```sql
CREATE TABLE users (
    id              UUID        NOT NULL DEFAULT gen_random_uuid(),
    username        VARCHAR(50) NOT NULL,
    email           VARCHAR(255) NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(150),
    role_id         UUID        NOT NULL,
    is_active       BOOLEAN     NOT NULL DEFAULT TRUE,
    is_deleted      BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT users_pkey             PRIMARY KEY (id),
    CONSTRAINT users_username_unique  UNIQUE (username),
    CONSTRAINT users_email_unique     UNIQUE (email),
    CONSTRAINT users_role_fk          FOREIGN KEY (role_id)
                                      REFERENCES roles(id) ON DELETE RESTRICT
);

CREATE TRIGGER trg_users_updated_at
    BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_users_role_id    ON users (role_id);
CREATE INDEX idx_users_email      ON users (email);
CREATE INDEX idx_users_active     ON users (is_active) WHERE is_deleted = FALSE;
-- Partial index: active users only (the common query path)
CREATE INDEX idx_users_active_nd  ON users (username, email) WHERE is_deleted = FALSE;
```

**Columns:**

| Column | Type | Nullable | Default | Notes |
|--------|------|----------|---------|-------|
| id | UUID | NOT NULL | gen_random_uuid() | PK |
| username | VARCHAR(50) | NOT NULL | — | Unique login handle |
| email | VARCHAR(255) | NOT NULL | — | Unique; used for password reset |
| hashed_password | VARCHAR(255) | NOT NULL | — | bcrypt hash (never plaintext) |
| full_name | VARCHAR(150) | NULL | — | Display name |
| role_id | UUID | NOT NULL | — | FK → roles |
| is_active | BOOLEAN | NOT NULL | TRUE | FALSE = account suspended (can still login to view own data) |
| is_deleted | BOOLEAN | NOT NULL | FALSE | Soft-delete flag |
| deleted_at | TIMESTAMPTZ | NULL | — | Set when is_deleted = TRUE |
| created_at | TIMESTAMPTZ | NOT NULL | NOW() | — |
| updated_at | TIMESTAMPTZ | NOT NULL | NOW() | Auto-updated by trigger |

---

### 4.3 `audit_logs`

Immutable event log. **No UPDATE or DELETE** should ever be issued against this table (enforced via a PostgreSQL rule or application-layer permission). Rows are inserted by a SQLAlchemy event listener (`after_flush`) or a PostgreSQL trigger on monitored tables.

```sql
CREATE TABLE audit_logs (
    id          UUID        NOT NULL DEFAULT gen_random_uuid(),
    user_id     UUID,                           -- NULL if system/batch job
    action      VARCHAR(20) NOT NULL,           -- INSERT | UPDATE | DELETE
    table_name  VARCHAR(100) NOT NULL,
    record_id   VARCHAR(36) NOT NULL,           -- target row PK as text
    old_values  JSONB,                          -- NULL for INSERT
    new_values  JSONB,                          -- NULL for DELETE
    ip_address  INET,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT audit_logs_pkey      PRIMARY KEY (id),
    CONSTRAINT audit_logs_user_fk   FOREIGN KEY (user_id)
                                    REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT audit_logs_action_chk CHECK (action IN ('INSERT','UPDATE','DELETE'))
);

-- Indexes
CREATE INDEX idx_audit_logs_user_id    ON audit_logs (user_id);
CREATE INDEX idx_audit_logs_table      ON audit_logs (table_name);
CREATE INDEX idx_audit_logs_record     ON audit_logs (record_id);
CREATE INDEX idx_audit_logs_created    ON audit_logs (created_at DESC);
-- GIN index for querying changed values
CREATE INDEX idx_audit_logs_new_values ON audit_logs USING GIN (new_values);
```

> [!TIP]
> For high-volume deployments, partition `audit_logs` by `created_at` (monthly range partitions) to keep old audit data cold without deleting it.

**Columns:**

| Column | Type | Nullable | Default | Notes |
|--------|------|----------|---------|-------|
| id | UUID | NOT NULL | gen_random_uuid() | PK |
| user_id | UUID | NULL | — | FK → users (SET NULL on user delete) |
| action | VARCHAR(20) | NOT NULL | — | INSERT / UPDATE / DELETE |
| table_name | VARCHAR(100) | NOT NULL | — | Affected table |
| record_id | VARCHAR(36) | NOT NULL | — | Affected row PK stringified |
| old_values | JSONB | NULL | — | Pre-change snapshot |
| new_values | JSONB | NULL | — | Post-change snapshot |
| ip_address | INET | NULL | — | Client IP from request context |
| created_at | TIMESTAMPTZ | NOT NULL | NOW() | Immutable event timestamp |

---

## 5. Schema: Product / Inventory

### 5.1 `categories`

Self-referencing hierarchy (unlimited depth). The application enforces a maximum depth (e.g., 4 levels) to avoid unbounded recursion.

```sql
CREATE TABLE categories (
    id          UUID        NOT NULL DEFAULT gen_random_uuid(),
    name        VARCHAR(100) NOT NULL,
    parent_id   UUID,
    description TEXT,
    is_active   BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT categories_pkey       PRIMARY KEY (id),
    CONSTRAINT categories_parent_fk  FOREIGN KEY (parent_id)
                                     REFERENCES categories(id) ON DELETE RESTRICT,
    CONSTRAINT categories_name_unique UNIQUE (parent_id, name)  -- unique name within sibling group
);

CREATE TRIGGER trg_categories_updated_at
    BEFORE UPDATE ON categories
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_categories_parent_id ON categories (parent_id);
CREATE INDEX idx_categories_active    ON categories (is_active) WHERE is_active = TRUE;
```

---

### 5.2 `products`

Master product catalogue. `sku` is the operational unique identifier used at POS and in integrations. `barcode` supports EAN-13 / UPC-A scanning.

```sql
CREATE TABLE products (
    id              UUID            NOT NULL DEFAULT gen_random_uuid(),
    sku             VARCHAR(100)    NOT NULL,
    barcode         VARCHAR(50),
    name            VARCHAR(255)    NOT NULL,
    description     TEXT,
    category_id     UUID,
    unit_of_measure VARCHAR(20)     NOT NULL DEFAULT 'PCS',
    cost_price      NUMERIC(12,4)   NOT NULL DEFAULT 0,
    selling_price   NUMERIC(12,4)   NOT NULL DEFAULT 0,
    tax_rate        NUMERIC(5,4)    NOT NULL DEFAULT 0,  -- e.g. 0.1000 = 10%
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,
    is_deleted      BOOLEAN         NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    CONSTRAINT products_pkey         PRIMARY KEY (id),
    CONSTRAINT products_sku_unique   UNIQUE (sku),
    CONSTRAINT products_cat_fk       FOREIGN KEY (category_id)
                                     REFERENCES categories(id) ON DELETE RESTRICT,
    CONSTRAINT products_cost_nn      CHECK (cost_price >= 0),
    CONSTRAINT products_price_nn     CHECK (selling_price >= 0),
    CONSTRAINT products_tax_range    CHECK (tax_rate BETWEEN 0 AND 1)
);

CREATE TRIGGER trg_products_updated_at
    BEFORE UPDATE ON products
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_products_sku          ON products (sku);
CREATE INDEX idx_products_barcode      ON products (barcode) WHERE barcode IS NOT NULL;
CREATE INDEX idx_products_category     ON products (category_id);
CREATE INDEX idx_products_active_nd    ON products (name) WHERE is_deleted = FALSE AND is_active = TRUE;
-- Trigram index for product name search
CREATE INDEX idx_products_name_trgm    ON products USING GIN (name gin_trgm_ops);
```

---

### 5.3 `product_variants`

Optional sub-SKU variants (size, colour, flavour). Each variant inherits the parent product's base price plus an optional `additional_cost`.

```sql
CREATE TABLE product_variants (
    id              UUID            NOT NULL DEFAULT gen_random_uuid(),
    product_id      UUID            NOT NULL,
    variant_name    VARCHAR(100)    NOT NULL,
    sku_suffix      VARCHAR(20),
    additional_cost NUMERIC(12,4)   NOT NULL DEFAULT 0,
    is_active       BOOLEAN         NOT NULL DEFAULT TRUE,

    CONSTRAINT product_variants_pkey       PRIMARY KEY (id),
    CONSTRAINT product_variants_product_fk FOREIGN KEY (product_id)
                                           REFERENCES products(id) ON DELETE CASCADE,
    CONSTRAINT product_variants_name_unique UNIQUE (product_id, variant_name)
);

-- Indexes
CREATE INDEX idx_product_variants_product ON product_variants (product_id);
```

---

### 5.4 `storage_locations`

Named storage zones within the store or warehouse (e.g., "Main Shelf", "Cold Room", "Receiving Bay").

```sql
CREATE TABLE storage_locations (
    id          UUID        NOT NULL DEFAULT gen_random_uuid(),
    name        VARCHAR(100) NOT NULL,
    description TEXT,
    is_active   BOOLEAN     NOT NULL DEFAULT TRUE,

    CONSTRAINT storage_locations_pkey        PRIMARY KEY (id),
    CONSTRAINT storage_locations_name_unique UNIQUE (name)
);
```

---

### 5.5 `inventory`

Real-time stock level snapshot per product × location. This is a **summary table**; the authoritative ledger is `inventory_transactions`. Stock is computed by summing transactions and cached here for performance.

```sql
CREATE TABLE inventory (
    id                  UUID            NOT NULL DEFAULT gen_random_uuid(),
    product_id          UUID            NOT NULL,
    location_id         UUID            NOT NULL,
    quantity_on_hand    NUMERIC(12,4)   NOT NULL DEFAULT 0,
    quantity_reserved   NUMERIC(12,4)   NOT NULL DEFAULT 0,  -- allocated to pending orders
    reorder_point       NUMERIC(12,4)   NOT NULL DEFAULT 0,
    reorder_quantity    NUMERIC(12,4)   NOT NULL DEFAULT 0,
    last_counted_at     TIMESTAMPTZ,

    CONSTRAINT inventory_pkey           PRIMARY KEY (id),
    CONSTRAINT inventory_product_loc_uk UNIQUE (product_id, location_id),
    CONSTRAINT inventory_product_fk     FOREIGN KEY (product_id)
                                        REFERENCES products(id) ON DELETE RESTRICT,
    CONSTRAINT inventory_location_fk    FOREIGN KEY (location_id)
                                        REFERENCES storage_locations(id) ON DELETE RESTRICT,
    CONSTRAINT inventory_on_hand_nn     CHECK (quantity_on_hand >= 0),
    CONSTRAINT inventory_reserved_nn    CHECK (quantity_reserved >= 0)
);

-- Indexes
CREATE INDEX idx_inventory_product     ON inventory (product_id);
CREATE INDEX idx_inventory_location    ON inventory (location_id);
-- Alert query: find products below reorder point
CREATE INDEX idx_inventory_reorder     ON inventory (product_id)
    WHERE quantity_on_hand <= reorder_point;
```

---

### 5.6 `inventory_transactions`

Immutable append-only ledger. Every stock movement creates a row; rows are **never** updated or deleted. `reference_id` + `reference_type` link to the originating document (sale order, purchase order, manual adjustment).

```sql
CREATE TABLE inventory_transactions (
    id              UUID                    NOT NULL DEFAULT gen_random_uuid(),
    product_id      UUID                    NOT NULL,
    location_id     UUID,                           -- NULL if not location-specific
    transaction_type inv_transaction_type   NOT NULL,
    quantity        NUMERIC(12,4)           NOT NULL,  -- positive = in, negative = out
    reference_id    UUID,
    reference_type  VARCHAR(50),                    -- 'sales_order' | 'purchase_order' | 'adjustment'
    notes           TEXT,
    created_by      UUID,
    created_at      TIMESTAMPTZ             NOT NULL DEFAULT NOW(),

    CONSTRAINT inv_txn_pkey         PRIMARY KEY (id),
    CONSTRAINT inv_txn_product_fk   FOREIGN KEY (product_id)
                                    REFERENCES products(id) ON DELETE RESTRICT,
    CONSTRAINT inv_txn_location_fk  FOREIGN KEY (location_id)
                                    REFERENCES storage_locations(id) ON DELETE RESTRICT,
    CONSTRAINT inv_txn_user_fk      FOREIGN KEY (created_by)
                                    REFERENCES users(id) ON DELETE SET NULL
);

-- Indexes
CREATE INDEX idx_inv_txn_product     ON inventory_transactions (product_id, created_at DESC);
CREATE INDEX idx_inv_txn_type        ON inventory_transactions (transaction_type);
CREATE INDEX idx_inv_txn_reference   ON inventory_transactions (reference_id, reference_type)
    WHERE reference_id IS NOT NULL;
CREATE INDEX idx_inv_txn_created     ON inventory_transactions (created_at DESC);
```

---

## 6. Schema: Supplier / Purchasing

### 6.1 `suppliers`

Supplier master data. Soft-deleted; existing purchase orders remain valid after soft-delete.

```sql
CREATE TABLE suppliers (
    id              UUID        NOT NULL DEFAULT gen_random_uuid(),
    name            VARCHAR(255) NOT NULL,
    contact_person  VARCHAR(150),
    email           VARCHAR(255),
    phone           VARCHAR(30),
    address         TEXT,
    payment_terms   VARCHAR(100),               -- e.g. 'Net 30', 'COD'
    is_active       BOOLEAN     NOT NULL DEFAULT TRUE,
    is_deleted      BOOLEAN     NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT suppliers_pkey          PRIMARY KEY (id),
    CONSTRAINT suppliers_email_unique  UNIQUE (email)
);

CREATE TRIGGER trg_suppliers_updated_at
    BEFORE UPDATE ON suppliers
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_suppliers_active_nd ON suppliers (name) WHERE is_deleted = FALSE;
CREATE INDEX idx_suppliers_email     ON suppliers (email) WHERE email IS NOT NULL;
-- Trigram search
CREATE INDEX idx_suppliers_name_trgm ON suppliers USING GIN (name gin_trgm_ops);
```

---

### 6.2 `purchase_orders`

Procurement order lifecycle. Status is managed as a state machine: `DRAFT → SUBMITTED → APPROVED → PARTIALLY_RECEIVED → RECEIVED` (or `CANCELLED` from any state).

```sql
CREATE TABLE purchase_orders (
    id              UUID        NOT NULL DEFAULT gen_random_uuid(),
    supplier_id     UUID        NOT NULL,
    status          po_status   NOT NULL DEFAULT 'DRAFT',
    order_date      DATE        NOT NULL DEFAULT CURRENT_DATE,
    expected_date   DATE,
    received_date   DATE,
    total_amount    NUMERIC(14,4) NOT NULL DEFAULT 0,
    notes           TEXT,
    created_by      UUID,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT purchase_orders_pkey         PRIMARY KEY (id),
    CONSTRAINT purchase_orders_supplier_fk  FOREIGN KEY (supplier_id)
                                            REFERENCES suppliers(id) ON DELETE RESTRICT,
    CONSTRAINT purchase_orders_user_fk      FOREIGN KEY (created_by)
                                            REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT purchase_orders_total_nn     CHECK (total_amount >= 0)
);

CREATE TRIGGER trg_purchase_orders_updated_at
    BEFORE UPDATE ON purchase_orders
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_po_supplier     ON purchase_orders (supplier_id);
CREATE INDEX idx_po_status       ON purchase_orders (status);
CREATE INDEX idx_po_order_date   ON purchase_orders (order_date DESC);
CREATE INDEX idx_po_created_by   ON purchase_orders (created_by);
```

---

### 6.3 `purchase_order_items`

Line items within a purchase order. `quantity_received` is updated incrementally as goods arrive (supporting partial receipts).

```sql
CREATE TABLE purchase_order_items (
    id                  UUID            NOT NULL DEFAULT gen_random_uuid(),
    po_id               UUID            NOT NULL,
    product_id          UUID            NOT NULL,
    quantity_ordered    NUMERIC(12,4)   NOT NULL,
    quantity_received   NUMERIC(12,4)   NOT NULL DEFAULT 0,
    unit_cost           NUMERIC(12,4)   NOT NULL,
    subtotal            NUMERIC(14,4)   NOT NULL,

    CONSTRAINT po_items_pkey          PRIMARY KEY (id),
    CONSTRAINT po_items_po_fk         FOREIGN KEY (po_id)
                                      REFERENCES purchase_orders(id) ON DELETE CASCADE,
    CONSTRAINT po_items_product_fk    FOREIGN KEY (product_id)
                                      REFERENCES products(id) ON DELETE RESTRICT,
    CONSTRAINT po_items_po_product_uk UNIQUE (po_id, product_id),
    CONSTRAINT po_items_qty_ordered   CHECK (quantity_ordered > 0),
    CONSTRAINT po_items_qty_received  CHECK (quantity_received >= 0),
    CONSTRAINT po_items_unit_cost     CHECK (unit_cost >= 0)
);

-- Indexes
CREATE INDEX idx_po_items_po_id      ON purchase_order_items (po_id);
CREATE INDEX idx_po_items_product_id ON purchase_order_items (product_id);
```

---

## 7. Schema: Customer / CRM

### 7.1 `customers`

Customer master with loyalty programme. `code` is a human-readable identifier (e.g., `CUST-00001`) generated by the application. Walk-in customers are recorded as anonymous sales (`customer_id IS NULL` on `sales_orders`).

```sql
CREATE TABLE customers (
    id              UUID            NOT NULL DEFAULT gen_random_uuid(),
    code            VARCHAR(20)     NOT NULL,
    first_name      VARCHAR(100)    NOT NULL,
    last_name       VARCHAR(100)    NOT NULL,
    email           VARCHAR(255),
    phone           VARCHAR(30),
    address         TEXT,
    date_of_birth   DATE,
    loyalty_points  INTEGER         NOT NULL DEFAULT 0,
    tier            customer_tier   NOT NULL DEFAULT 'STANDARD',
    notes           TEXT,
    is_deleted      BOOLEAN         NOT NULL DEFAULT FALSE,
    deleted_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    CONSTRAINT customers_pkey         PRIMARY KEY (id),
    CONSTRAINT customers_code_unique  UNIQUE (code),
    CONSTRAINT customers_email_unique UNIQUE (email),
    CONSTRAINT customers_loyalty_nn   CHECK (loyalty_points >= 0)
);

CREATE TRIGGER trg_customers_updated_at
    BEFORE UPDATE ON customers
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_customers_email     ON customers (email) WHERE email IS NOT NULL;
CREATE INDEX idx_customers_phone     ON customers (phone) WHERE phone IS NOT NULL;
CREATE INDEX idx_customers_tier      ON customers (tier);
CREATE INDEX idx_customers_active_nd ON customers (last_name, first_name) WHERE is_deleted = FALSE;
-- Trigram search for name lookup at POS
CREATE INDEX idx_customers_name_trgm ON customers USING GIN ((first_name || ' ' || last_name) gin_trgm_ops);
```

---

### 7.2 `customer_interactions`

Append-only log of CRM touchpoints. `interaction_type` is a VARCHAR rather than an enum to allow dynamic extension without DDL migrations (values stored in a `interaction_types` lookup table in Phase 2).

```sql
CREATE TABLE customer_interactions (
    id               UUID         NOT NULL DEFAULT gen_random_uuid(),
    customer_id      UUID         NOT NULL,
    interaction_type VARCHAR(50)  NOT NULL,  -- e.g. 'CALL', 'EMAIL', 'IN_STORE', 'COMPLAINT'
    notes            TEXT,
    created_by       UUID,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW(),

    CONSTRAINT cust_interactions_pkey          PRIMARY KEY (id),
    CONSTRAINT cust_interactions_customer_fk   FOREIGN KEY (customer_id)
                                               REFERENCES customers(id) ON DELETE CASCADE,
    CONSTRAINT cust_interactions_user_fk       FOREIGN KEY (created_by)
                                               REFERENCES users(id) ON DELETE SET NULL
);

-- Indexes
CREATE INDEX idx_cust_interactions_customer ON customer_interactions (customer_id, created_at DESC);
CREATE INDEX idx_cust_interactions_type     ON customer_interactions (interaction_type);
CREATE INDEX idx_cust_interactions_created  ON customer_interactions (created_at DESC);
```

---

## 8. Schema: Sales / POS

### 8.1 `sales_orders`

Central sales transaction table. `customer_id` is nullable (walk-in / anonymous sales). `order_number` is a human-readable sequential code generated by the application (e.g., `SO-20261124-0001`).

```sql
CREATE TABLE sales_orders (
    id                  UUID            NOT NULL DEFAULT gen_random_uuid(),
    order_number        VARCHAR(30)     NOT NULL,
    customer_id         UUID,                           -- NULL = walk-in
    cashier_id          UUID,
    status              order_status    NOT NULL DEFAULT 'PENDING',
    subtotal            NUMERIC(14,4)   NOT NULL DEFAULT 0,
    discount_amount     NUMERIC(14,4)   NOT NULL DEFAULT 0,
    tax_amount          NUMERIC(14,4)   NOT NULL DEFAULT 0,
    total_amount        NUMERIC(14,4)   NOT NULL DEFAULT 0,
    payment_method      payment_method  NOT NULL DEFAULT 'CASH',
    payment_reference   VARCHAR(100),               -- card auth code, transfer ref, etc.
    notes               TEXT,
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    CONSTRAINT sales_orders_pkey             PRIMARY KEY (id),
    CONSTRAINT sales_orders_order_num_unique UNIQUE (order_number),
    CONSTRAINT sales_orders_customer_fk      FOREIGN KEY (customer_id)
                                             REFERENCES customers(id) ON DELETE RESTRICT,
    CONSTRAINT sales_orders_cashier_fk       FOREIGN KEY (cashier_id)
                                             REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT sales_orders_subtotal_nn      CHECK (subtotal >= 0),
    CONSTRAINT sales_orders_discount_nn      CHECK (discount_amount >= 0),
    CONSTRAINT sales_orders_tax_nn           CHECK (tax_amount >= 0),
    CONSTRAINT sales_orders_total_nn         CHECK (total_amount >= 0)
);

CREATE TRIGGER trg_sales_orders_updated_at
    BEFORE UPDATE ON sales_orders
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_so_customer_id    ON sales_orders (customer_id) WHERE customer_id IS NOT NULL;
CREATE INDEX idx_so_cashier_id     ON sales_orders (cashier_id);
CREATE INDEX idx_so_status         ON sales_orders (status);
CREATE INDEX idx_so_created_at     ON sales_orders (created_at DESC);
CREATE INDEX idx_so_order_number   ON sales_orders (order_number);
-- Composite for daily/period reporting
CREATE INDEX idx_so_created_status ON sales_orders (created_at DESC, status);
```

---

### 8.2 `sales_order_items`

Line items. `discount_pct` is stored as a decimal fraction (0.10 = 10% discount) rather than a money amount to avoid rounding ambiguity at calculation time.

```sql
CREATE TABLE sales_order_items (
    id          UUID            NOT NULL DEFAULT gen_random_uuid(),
    order_id    UUID            NOT NULL,
    product_id  UUID            NOT NULL,
    quantity    NUMERIC(12,4)   NOT NULL,
    unit_price  NUMERIC(12,4)   NOT NULL,
    discount_pct NUMERIC(5,4)   NOT NULL DEFAULT 0,  -- 0.0000 – 1.0000
    tax_rate    NUMERIC(5,4)    NOT NULL DEFAULT 0,
    subtotal    NUMERIC(14,4)   NOT NULL,

    CONSTRAINT so_items_pkey          PRIMARY KEY (id),
    CONSTRAINT so_items_order_fk      FOREIGN KEY (order_id)
                                      REFERENCES sales_orders(id) ON DELETE CASCADE,
    CONSTRAINT so_items_product_fk    FOREIGN KEY (product_id)
                                      REFERENCES products(id) ON DELETE RESTRICT,
    CONSTRAINT so_items_qty_nn        CHECK (quantity > 0),
    CONSTRAINT so_items_price_nn      CHECK (unit_price >= 0),
    CONSTRAINT so_items_discount_range CHECK (discount_pct BETWEEN 0 AND 1),
    CONSTRAINT so_items_tax_range     CHECK (tax_rate BETWEEN 0 AND 1)
);

-- Indexes
CREATE INDEX idx_so_items_order_id   ON sales_order_items (order_id);
CREATE INDEX idx_so_items_product_id ON sales_order_items (product_id);
```

---

### 8.3 `returns`

Return / refund transactions. Always linked to an original sale order. `customer_id` is denormalised from the original order for fast CRM queries.

```sql
CREATE TABLE returns (
    id                  UUID            NOT NULL DEFAULT gen_random_uuid(),
    original_order_id   UUID            NOT NULL,
    customer_id         UUID,
    processed_by        UUID,
    reason              TEXT,
    total_refund        NUMERIC(14,4)   NOT NULL DEFAULT 0,
    status              return_status   NOT NULL DEFAULT 'PENDING',
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),

    CONSTRAINT returns_pkey            PRIMARY KEY (id),
    CONSTRAINT returns_order_fk        FOREIGN KEY (original_order_id)
                                       REFERENCES sales_orders(id) ON DELETE RESTRICT,
    CONSTRAINT returns_customer_fk     FOREIGN KEY (customer_id)
                                       REFERENCES customers(id) ON DELETE SET NULL,
    CONSTRAINT returns_processed_by_fk FOREIGN KEY (processed_by)
                                       REFERENCES users(id) ON DELETE SET NULL,
    CONSTRAINT returns_refund_nn       CHECK (total_refund >= 0)
);

CREATE TRIGGER trg_returns_updated_at
    BEFORE UPDATE ON returns
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_returns_order_id    ON returns (original_order_id);
CREATE INDEX idx_returns_customer_id ON returns (customer_id) WHERE customer_id IS NOT NULL;
CREATE INDEX idx_returns_status      ON returns (status);
CREATE INDEX idx_returns_created     ON returns (created_at DESC);
```

---

### 8.4 `return_items`

Individual items within a return. `restocked` indicates whether the item was added back to inventory (a corresponding `inventory_transactions` row of type `RETURN` is created when TRUE).

```sql
CREATE TABLE return_items (
    id          UUID            NOT NULL DEFAULT gen_random_uuid(),
    return_id   UUID            NOT NULL,
    product_id  UUID            NOT NULL,
    quantity    NUMERIC(12,4)   NOT NULL,
    unit_price  NUMERIC(12,4)   NOT NULL,
    restocked   BOOLEAN         NOT NULL DEFAULT FALSE,

    CONSTRAINT return_items_pkey        PRIMARY KEY (id),
    CONSTRAINT return_items_return_fk   FOREIGN KEY (return_id)
                                        REFERENCES returns(id) ON DELETE CASCADE,
    CONSTRAINT return_items_product_fk  FOREIGN KEY (product_id)
                                        REFERENCES products(id) ON DELETE RESTRICT,
    CONSTRAINT return_items_qty_nn      CHECK (quantity > 0),
    CONSTRAINT return_items_price_nn    CHECK (unit_price >= 0)
);

-- Indexes
CREATE INDEX idx_return_items_return_id  ON return_items (return_id);
CREATE INDEX idx_return_items_product_id ON return_items (product_id);
```

---

## 9. Schema: Reporting Metadata

### 9.1 `reports`

Saved report definitions. `config` stores filter parameters, selected columns, grouping, sort order, and chart preferences as a flexible JSONB document — avoiding a rigid column-per-parameter schema.

```sql
CREATE TABLE reports (
    id          UUID        NOT NULL DEFAULT gen_random_uuid(),
    name        VARCHAR(200) NOT NULL,
    description TEXT,
    report_type VARCHAR(50) NOT NULL,     -- 'SALES', 'INVENTORY', 'CUSTOMER', 'CUSTOM'
    config      JSONB       NOT NULL DEFAULT '{}',
    created_by  UUID,
    is_public   BOOLEAN     NOT NULL DEFAULT FALSE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    CONSTRAINT reports_pkey         PRIMARY KEY (id),
    CONSTRAINT reports_user_fk      FOREIGN KEY (created_by)
                                    REFERENCES users(id) ON DELETE SET NULL
);

CREATE TRIGGER trg_reports_updated_at
    BEFORE UPDATE ON reports
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Indexes
CREATE INDEX idx_reports_created_by  ON reports (created_by);
CREATE INDEX idx_reports_type        ON reports (report_type);
CREATE INDEX idx_reports_public      ON reports (is_public) WHERE is_public = TRUE;
CREATE INDEX idx_reports_config_gin  ON reports USING GIN (config);
```

---

### 9.2 `scheduled_reports`

Cron-based scheduling for automatic report dispatch. `recipients` is a JSONB array of email addresses (or user IDs for in-app delivery).

```sql
CREATE TABLE scheduled_reports (
    id              UUID        NOT NULL DEFAULT gen_random_uuid(),
    report_id       UUID        NOT NULL,
    cron_expression VARCHAR(100) NOT NULL,          -- e.g. '0 8 * * 1' (every Monday 08:00)
    recipients      JSONB       NOT NULL DEFAULT '[]',  -- ["user@example.com", ...]
    last_run_at     TIMESTAMPTZ,
    is_active       BOOLEAN     NOT NULL DEFAULT TRUE,

    CONSTRAINT sched_reports_pkey       PRIMARY KEY (id),
    CONSTRAINT sched_reports_report_fk  FOREIGN KEY (report_id)
                                        REFERENCES reports(id) ON DELETE CASCADE
);

-- Indexes
CREATE INDEX idx_sched_reports_report   ON scheduled_reports (report_id);
CREATE INDEX idx_sched_reports_active   ON scheduled_reports (is_active) WHERE is_active = TRUE;
```

---

## 10. Index Strategy Summary

| Strategy | Implementation | Rationale |
|----------|---------------|-----------|
| **B-tree on FK columns** | All `*_fk` indexes | Required for JOIN performance and FK validation |
| **Partial indexes on soft-delete** | `WHERE is_deleted = FALSE` | Keeps index small; common query path only touches active rows |
| **DESC on timestamp columns** | `ORDER BY created_at DESC` | Most queries retrieve recent records first |
| **GIN on JSONB** | `permissions`, `config`, `new_values` | Efficient containment (`@>`) and key-existence (`?`) queries |
| **GIN trigram on text** | `name gin_trgm_ops` on products/customers/suppliers | ILIKE / fuzzy search at POS without full-text overhead |
| **Composite indexes for reporting** | `(created_at DESC, status)` on sales_orders | Avoids index scans + filter passes for the most common dashboard query |
| **Partial index for reorder alerts** | `WHERE quantity_on_hand <= reorder_point` | Lightweight scheduled job can SEQSCAN this tiny partial index |

> [!TIP]
> Run `EXPLAIN (ANALYZE, BUFFERS)` after loading representative data (using `pgbench` or a data seed script) to validate that all planner choices use the intended indexes. Add `pg_stat_user_indexes` monitoring to detect unused indexes and drop them.

---

## 11. Migration Strategy (Alembic)

### 11.1 Initialisation

```bash
# Install
pip install alembic sqlalchemy psycopg2-binary

# Initialise in project root
alembic init alembic

# alembic.ini — set sqlalchemy.url
sqlalchemy.url = postgresql+psycopg2://user:pass@localhost:5432/retail_db
```

### 11.2 Directory Layout

```
alembic/
├── env.py                  # Import all SQLAlchemy models for autogenerate
├── script.py.mako
└── versions/
    ├── 0001_create_enums_and_extensions.py
    ├── 0002_create_auth_tables.py
    ├── 0003_create_product_inventory_tables.py
    ├── 0004_create_supplier_purchasing_tables.py
    ├── 0005_create_customer_crm_tables.py
    ├── 0006_create_sales_pos_tables.py
    ├── 0007_create_reporting_tables.py
    └── 0008_seed_default_roles.py
```

### 11.3 Naming Convention

```python
# alembic/env.py — enforce naming conventions in SQLAlchemy MetaData
from sqlalchemy import MetaData

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "%(table_name)s_%(column_0_name)s_unique",
    "ck": "%(table_name)s_%(constraint_name)s_chk",
    "fk": "%(table_name)s_%(column_0_name)s_fk",
    "pk": "%(table_name)s_pkey",
}

metadata = MetaData(naming_convention=NAMING_CONVENTION)
```

### 11.4 Adding ENUM Values

```python
# Example Alembic migration: add new payment method
def upgrade():
    op.execute("ALTER TYPE payment_method ADD VALUE IF NOT EXISTS 'CRYPTO'")

def downgrade():
    # Cannot remove an ENUM value safely in PG without table rewrite.
    # Document as a no-op downgrade and handle via deploy strategy.
    pass
```

### 11.5 CI/CD Integration

```yaml
# Example GitHub Actions step
- name: Run Alembic migrations
  run: |
    alembic upgrade head
  env:
    DATABASE_URL: ${{ secrets.DATABASE_URL }}
```

Migrations run automatically in the deployment pipeline:
1. `alembic upgrade head` before starting the application.
2. Each migration is wrapped in a transaction (DDL is transactional in PostgreSQL).
3. The `alembic_version` table tracks the applied revision.

---

## 12. PostgreSQL-Specific Features

| Feature | Usage | Benefit |
|---------|-------|---------|
| **`gen_random_uuid()`** | Default for all UUID PKs | Built-in since PG 13; no extension needed |
| **`JSONB`** | `roles.permissions`, `reports.config`, `audit_logs.*_values`, `scheduled_reports.recipients` | Binary JSON with GIN indexing; supports containment queries |
| **Native ENUM types** | 6 enum types defined in §2 | Type safety, compact storage (4 bytes), documented via `\dT` |
| **`INET`** | `audit_logs.ip_address` | Native IP address storage with subnet operators |
| **`NUMERIC(p,s)`** | All monetary columns | Exact decimal arithmetic; no float rounding errors |
| **Partial indexes** | Soft-delete, reorder alerts, public reports | Smaller index footprint; faster scans on filtered subsets |
| **`pg_trgm` GIN indexes** | Product/customer/supplier name search | Sub-millisecond ILIKE on millions of rows |
| **Triggers (`BEFORE UPDATE`)** | `set_updated_at()` on all mutable tables | Database-level enforcement of audit timestamps |
| **`TIMESTAMPTZ`** | All timestamp columns | Timezone-aware; stored as UTC internally |
| **`ON DELETE CASCADE`** | Child line-item tables | Automatic child cleanup when parent is deleted |
| **`ON DELETE SET NULL`** | Optional FK references | Preserves records when referenced entity is soft-deleted |
| **Schema separation** | `public` / `analytics` | Isolates OLTP and OLAP workloads; independent grant management |

---

## 13. Partitioning Considerations

### 13.1 When to Partition

Consider partitioning `sales_orders` and `inventory_transactions` when:
- `sales_orders` exceeds ~5 million rows **OR** queries consistently scan >30 days of data.
- Table bloat or VACUUM performance degrades noticeably.
- Monthly archival of old orders is required for compliance.

### 13.2 Partitioning Strategy for `sales_orders`

```sql
-- Declarative range partitioning by created_at (monthly)
CREATE TABLE sales_orders (
    id                  UUID            NOT NULL DEFAULT gen_random_uuid(),
    order_number        VARCHAR(30)     NOT NULL,
    customer_id         UUID,
    cashier_id          UUID,
    status              order_status    NOT NULL DEFAULT 'PENDING',
    subtotal            NUMERIC(14,4)   NOT NULL DEFAULT 0,
    discount_amount     NUMERIC(14,4)   NOT NULL DEFAULT 0,
    tax_amount          NUMERIC(14,4)   NOT NULL DEFAULT 0,
    total_amount        NUMERIC(14,4)   NOT NULL DEFAULT 0,
    payment_method      payment_method  NOT NULL DEFAULT 'CASH',
    payment_reference   VARCHAR(100),
    notes               TEXT,
    created_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ     NOT NULL DEFAULT NOW()
) PARTITION BY RANGE (created_at);

-- Create partitions for each month (automated via pg_partman extension)
CREATE TABLE sales_orders_2026_01 PARTITION OF sales_orders
    FOR VALUES FROM ('2026-01-01') TO ('2026-02-01');

CREATE TABLE sales_orders_2026_02 PARTITION OF sales_orders
    FOR VALUES FROM ('2026-02-01') TO ('2026-03-01');

-- ... and so on; automate with pg_partman
```

### 13.3 `pg_partman` Automation

```sql
-- Use pg_partman for automatic partition creation
CREATE EXTENSION IF NOT EXISTS pg_partman;

SELECT partman.create_parent(
    p_parent_table   => 'public.sales_orders',
    p_control        => 'created_at',
    p_type           => 'range',
    p_interval       => 'monthly',
    p_premake        => 3           -- create 3 months ahead
);
```

### 13.4 UNIQUE Constraint Limitation

> [!WARNING]
> PostgreSQL range partitioning does not support global UNIQUE constraints across all partitions. The `order_number UNIQUE` constraint must be enforced at the **application layer** (e.g., a unique sequence prefix + advisory lock pattern) or by moving `order_number` into a separate lightweight lookup table with a true UNIQUE index.

### 13.5 Partitioning for `inventory_transactions`

Apply the same monthly RANGE partitioning on `created_at`. Old partitions (> 2 years) can be detached and archived to cold storage (or a read-only tablespace) while remaining queryable via partition pruning.

### 13.6 Alembic Compatibility

Alembic's autogenerate does **not** natively handle partitioned tables. Partitioning migrations must be written manually using `op.execute()`:

```python
def upgrade():
    op.execute("""
        ALTER TABLE sales_orders PARTITION BY RANGE (created_at)
    """)
    # Create initial partitions ...
```

---

*End of Database Schema Document*
