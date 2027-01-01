# Từ điển trường dữ liệu RETAILCORE

**Ngày xuất:** 2026-11-25  
**Nguồn:** Cấu trúc live của schema `public` trên PostgreSQL/Supabase, đối chiếu metadata SQLAlchemy hiện có.  
**Phạm vi:** 30 bảng trong `public` (20 nghiệp vụ, 9 kho dữ liệu, 1 bảng migration). Không xuất dữ liệu bản ghi hoặc các schema nội bộ của Supabase.  
**Alembic revision:** `0f5721648376`

> `Default DB` là default được khai báo trực tiếp trong PostgreSQL. `Default ORM` là default do SQLAlchemy cung cấp ở phía ứng dụng; default ORM không đồng nghĩa với `DEFAULT` của PostgreSQL. `On update ORM` là hành vi cập nhật phía ứng dụng.
> `RLS: bật` chỉ cho biết Row-Level Security đang được bật trên bảng; quyền truy cập thực tế còn phụ thuộc vào policies và quyền database.
> Kiểu dữ liệu và ràng buộc được lấy từ database đang kết nối. Mô tả bảng dựa trên mục đích trong mã nguồn ứng dụng; database hiện không lưu comment mô tả cho từng cột.

## Mục lục

- [`categories`](#categories)
- [`customers`](#customers)
- [`roles`](#roles)
- [`storage_locations`](#storage-locations)
- [`suppliers`](#suppliers)
- [`products`](#products)
- [`users`](#users)
- [`audit_logs`](#audit-logs)
- [`customer_interactions`](#customer-interactions)
- [`inventory`](#inventory)
- [`inventory_transactions`](#inventory-transactions)
- [`product_variants`](#product-variants)
- [`purchase_orders`](#purchase-orders)
- [`reports`](#reports)
- [`sales_orders`](#sales-orders)
- [`purchase_order_items`](#purchase-order-items)
- [`returns`](#returns)
- [`sales_order_items`](#sales-order-items)
- [`scheduled_reports`](#scheduled-reports)
- [`return_items`](#return-items)
- [`dw_dim_date`](#dw-dim-date)
- [`dw_dim_product`](#dw-dim-product)
- [`dw_dim_customer`](#dw-dim-customer)
- [`dw_fact_sales`](#dw-fact-sales)
- [`dw_fact_inventory_snapshot`](#dw-fact-inventory-snapshot)
- [`dw_mart_daily_sales`](#dw-mart-daily-sales)
- [`dw_mart_product_performance`](#dw-mart-product-performance)
- [`dw_mart_customer_ltv`](#dw-mart-customer-ltv)
- [`dw_pipeline_runs`](#dw-pipeline-runs)
- [`alembic_version`](#alembic-version)

## Bảng nghiệp vụ

### Nghiệp vụ

#### `categories`

Danh mục sản phẩm phân cấp.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `name` | `VARCHAR(100)` | Không | — | — | — | UNIQUE; INDEX |
| `parent_id` | `UUID` | Có | — | — | — | INDEX; FK → `public.categories(id) ON DELETE SET NULL` |
| `description` | `VARCHAR(255)` | Có | — | — | — | — |
| `is_active` | `BOOLEAN` | Không | — | True | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |

**Index:**
- `ix_categories_name` (name) UNIQUE
- `ix_categories_parent_id` (parent_id)

#### `customers`

Hồ sơ khách hàng và chương trình thân thiết.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `code` | `VARCHAR(32)` | Không | — | — | — | UNIQUE; INDEX |
| `first_name` | `VARCHAR(100)` | Không | — | — | — | — |
| `last_name` | `VARCHAR(100)` | Không | — | — | — | — |
| `email` | `VARCHAR(255)` | Có | — | — | — | UNIQUE; INDEX |
| `phone` | `VARCHAR(50)` | Có | — | — | — | UNIQUE; INDEX |
| `address` | `VARCHAR(255)` | Có | — | — | — | — |
| `date_of_birth` | `DATE` | Có | — | — | — | — |
| `loyalty_points` | `INTEGER` | Không | — | 0 | — | — |
| `tier` | `customer_tier` | Không | — | 'BRONZE' | — | INDEX |
| `notes` | `TEXT` | Có | — | — | — | — |
| `is_active` | `BOOLEAN` | Không | — | True | — | INDEX |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |
| `is_deleted` | `BOOLEAN` | Không | — | False | — | INDEX |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |

**Index:**
- `ix_customers_active_not_deleted` (is_active, is_deleted)
- `ix_customers_code` (code) UNIQUE
- `ix_customers_email` (email) UNIQUE
- `ix_customers_is_deleted` (is_deleted)
- `ix_customers_phone` (phone) UNIQUE
- `ix_customers_tier` (tier)

#### `roles`

Vai trò và quyền truy cập RBAC.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `name` | `VARCHAR(50)` | Không | — | — | — | UNIQUE; INDEX |
| `description` | `VARCHAR(255)` | Có | — | — | — | — |
| `permissions` | `JSONB` | Không | — | dict() [client] | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |

**Index:**
- `ix_roles_name` (name) UNIQUE

#### `storage_locations`

Kho hoặc vị trí lưu trữ hàng.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `code` | `VARCHAR(32)` | Không | — | — | — | UNIQUE; INDEX |
| `name` | `VARCHAR(100)` | Không | — | — | — | — |
| `description` | `VARCHAR(255)` | Có | — | — | — | — |
| `is_active` | `BOOLEAN` | Không | — | True | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |

**Index:**
- `ix_storage_locations_code` (code) UNIQUE

#### `suppliers`

Thông tin nhà cung cấp.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `code` | `VARCHAR(32)` | Không | — | — | — | UNIQUE; INDEX |
| `name` | `VARCHAR(200)` | Không | — | — | — | INDEX |
| `contact_person` | `VARCHAR(100)` | Có | — | — | — | — |
| `email` | `VARCHAR(255)` | Có | — | — | — | — |
| `phone` | `VARCHAR(50)` | Có | — | — | — | — |
| `address` | `VARCHAR(255)` | Có | — | — | — | — |
| `payment_terms` | `VARCHAR(50)` | Không | — | 'NET30' | — | — |
| `is_active` | `BOOLEAN` | Không | — | True | — | INDEX |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |
| `is_deleted` | `BOOLEAN` | Không | — | False | — | INDEX |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |

**Index:**
- `ix_suppliers_active_not_deleted` (is_active, is_deleted)
- `ix_suppliers_code` (code) UNIQUE
- `ix_suppliers_is_deleted` (is_deleted)
- `ix_suppliers_name` (name)

#### `products`

Danh mục sản phẩm, SKU, giá và thuế.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `sku` | `VARCHAR(64)` | Không | — | — | — | UNIQUE; INDEX |
| `barcode` | `VARCHAR(64)` | Có | — | — | — | UNIQUE; INDEX |
| `name` | `VARCHAR(200)` | Không | — | — | — | INDEX |
| `description` | `TEXT` | Có | — | — | — | — |
| `category_id` | `UUID` | Có | — | — | — | INDEX; FK → `public.categories(id) ON DELETE SET NULL` |
| `unit_of_measure` | `VARCHAR(20)` | Không | — | 'unit' | — | — |
| `cost_price` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `selling_price` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `tax_rate` | `NUMERIC(5, 4)` | Không | — | 0.0 | — | — |
| `is_active` | `BOOLEAN` | Không | — | True | — | INDEX |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |
| `is_deleted` | `BOOLEAN` | Không | — | False | — | INDEX |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |

**Index:**
- `ix_products_active_not_deleted` (is_active, is_deleted)
- `ix_products_barcode` (barcode) UNIQUE
- `ix_products_category_id` (category_id)
- `ix_products_is_deleted` (is_deleted)
- `ix_products_name` (name)
- `ix_products_sku` (sku) UNIQUE

#### `users`

Tài khoản người dùng, trạng thái và vai trò.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `username` | `VARCHAR(50)` | Không | — | — | — | UNIQUE; INDEX |
| `email` | `VARCHAR(255)` | Không | — | — | — | UNIQUE; INDEX |
| `hashed_password` | `VARCHAR(255)` | Không | — | — | — | — |
| `full_name` | `VARCHAR(100)` | Không | — | — | — | — |
| `role_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.roles(id) ON DELETE RESTRICT` |
| `is_active` | `BOOLEAN` | Không | — | True | — | INDEX |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |
| `is_deleted` | `BOOLEAN` | Không | — | False | — | INDEX |
| `deleted_at` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |

**Index:**
- `ix_users_active_not_deleted` (is_active, is_deleted)
- `ix_users_email` (email) UNIQUE
- `ix_users_is_deleted` (is_deleted)
- `ix_users_role_id` (role_id)
- `ix_users_username` (username) UNIQUE

#### `audit_logs`

Nhật ký hoạt động và thay đổi dữ liệu.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `user_id` | `UUID` | Có | — | — | — | INDEX; FK → `public.users(id) ON DELETE SET NULL` |
| `action` | `VARCHAR(50)` | Không | — | — | — | INDEX |
| `table_name` | `VARCHAR(100)` | Không | — | — | — | INDEX |
| `record_id` | `VARCHAR(64)` | Có | — | — | — | INDEX |
| `old_values` | `JSONB` | Có | — | — | — | — |
| `new_values` | `JSONB` | Có | — | — | — | — |
| `ip_address` | `VARCHAR(45)` | Có | — | — | — | — |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | INDEX |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |

**Index:**
- `ix_audit_logs_action` (action)
- `ix_audit_logs_created_at` (created_at)
- `ix_audit_logs_record_id` (record_id)
- `ix_audit_logs_table_name` (table_name)
- `ix_audit_logs_user_id` (user_id)

#### `customer_interactions`

Lịch sử tương tác với khách hàng.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `customer_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.customers(id) ON DELETE CASCADE` |
| `interaction_type` | `interaction_type` | Không | — | 'NOTE' | — | — |
| `notes` | `TEXT` | Không | — | — | — | — |
| `created_by` | `UUID` | Có | — | — | — | FK → `public.users(id) ON DELETE SET NULL` |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | INDEX |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |

**Index:**
- `ix_customer_interactions_created_at` (created_at)
- `ix_customer_interactions_customer_id` (customer_id)

#### `inventory`

Số lượng tồn theo sản phẩm và vị trí.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `product_id` | `UUID` | Không | — | — | — | UNIQUE; INDEX; FK → `public.products(id) ON DELETE CASCADE` |
| `location_id` | `UUID` | Không | — | — | — | UNIQUE; INDEX; FK → `public.storage_locations(id) ON DELETE RESTRICT` |
| `quantity_on_hand` | `INTEGER` | Không | — | 0 | — | — |
| `quantity_reserved` | `INTEGER` | Không | — | 0 | — | — |
| `reorder_point` | `INTEGER` | Không | — | 10 | — | — |
| `reorder_quantity` | `INTEGER` | Không | — | 50 | — | — |
| `last_counted_at` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |

**Index:**
- `ix_inventory_location_id` (location_id)
- `ix_inventory_product_id` (product_id)
- `uq_inventory_product_location` (product_id, location_id) UNIQUE

**Unique constraints:**
- `uq_inventory_product_location` (product_id, location_id)

#### `inventory_transactions`

Sổ giao dịch biến động tồn kho.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `product_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.products(id) ON DELETE CASCADE` |
| `location_id` | `UUID` | Có | — | — | — | INDEX; FK → `public.storage_locations(id) ON DELETE RESTRICT` |
| `transaction_type` | `inv_transaction_type` | Không | — | — | — | INDEX |
| `quantity` | `INTEGER` | Không | — | — | — | — |
| `reference_id` | `VARCHAR(64)` | Có | — | — | — | INDEX |
| `reference_type` | `VARCHAR(50)` | Có | — | — | — | — |
| `notes` | `VARCHAR(255)` | Có | — | — | — | — |
| `created_by` | `UUID` | Có | — | — | — | FK → `public.users(id) ON DELETE SET NULL` |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | INDEX |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |

**Index:**
- `ix_inventory_transactions_created_at` (created_at)
- `ix_inventory_transactions_location_id` (location_id)
- `ix_inventory_transactions_product_id` (product_id)
- `ix_inventory_transactions_reference_id` (reference_id)
- `ix_inventory_transactions_transaction_type` (transaction_type)

#### `product_variants`

Biến thể của sản phẩm.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `product_id` | `UUID` | Không | — | — | — | UNIQUE; INDEX; FK → `public.products(id) ON DELETE CASCADE` |
| `variant_name` | `VARCHAR(100)` | Không | — | — | — | UNIQUE; INDEX |
| `sku_suffix` | `VARCHAR(32)` | Có | — | — | — | — |
| `additional_cost` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `additional_price` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `is_active` | `BOOLEAN` | Không | — | True | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |

**Index:**
- `ix_product_variants_product_id` (product_id)
- `uq_product_variant_name` (product_id, variant_name) UNIQUE

**Unique constraints:**
- `uq_product_variant_name` (product_id, variant_name)

#### `purchase_orders`

Đơn đặt hàng nhà cung cấp.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `po_number` | `VARCHAR(64)` | Không | — | — | — | UNIQUE; INDEX |
| `supplier_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.suppliers(id) ON DELETE RESTRICT` |
| `status` | `po_status` | Không | — | 'DRAFT' | — | INDEX |
| `order_date` | `DATE` | Không | — | date.today() [client] | — | — |
| `expected_date` | `DATE` | Có | — | — | — | — |
| `received_date` | `DATE` | Có | — | — | — | — |
| `total_amount` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `notes` | `TEXT` | Có | — | — | — | — |
| `created_by` | `UUID` | Có | — | — | — | FK → `public.users(id) ON DELETE SET NULL` |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |

**Index:**
- `ix_purchase_orders_po_number` (po_number) UNIQUE
- `ix_purchase_orders_status` (status)
- `ix_purchase_orders_supplier_id` (supplier_id)

#### `reports`

Cấu hình báo cáo đã lưu.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `name` | `VARCHAR(100)` | Không | — | — | — | INDEX |
| `description` | `VARCHAR(255)` | Có | — | — | — | — |
| `report_type` | `report_type` | Không | — | 'SALES' | — | INDEX |
| `config` | `JSONB` | Không | — | dict() [client] | — | — |
| `created_by` | `UUID` | Có | — | — | — | FK → `public.users(id) ON DELETE SET NULL` |
| `is_public` | `BOOLEAN` | Không | — | False | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |

**Index:**
- `ix_reports_name` (name)
- `ix_reports_report_type` (report_type)

#### `sales_orders`

Đơn bán hàng và thông tin thanh toán.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `order_number` | `VARCHAR(64)` | Không | — | — | — | UNIQUE; INDEX |
| `customer_id` | `UUID` | Có | — | — | — | INDEX; FK → `public.customers(id) ON DELETE SET NULL` |
| `cashier_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.users(id) ON DELETE RESTRICT` |
| `status` | `order_status` | Không | — | 'COMPLETED' | — | INDEX |
| `subtotal` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `discount_amount` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `tax_amount` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `total_amount` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `payment_method` | `payment_method` | Không | — | 'CASH' | — | INDEX |
| `payment_reference` | `VARCHAR(100)` | Có | — | — | — | — |
| `notes` | `VARCHAR(255)` | Có | — | — | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | INDEX |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |

**Index:**
- `ix_sales_orders_cashier_id` (cashier_id)
- `ix_sales_orders_created_at_status` (created_at, status)
- `ix_sales_orders_customer_id` (customer_id)
- `ix_sales_orders_order_number` (order_number) UNIQUE
- `ix_sales_orders_payment_method` (payment_method)
- `ix_sales_orders_status` (status)

#### `purchase_order_items`

Các dòng sản phẩm trong đơn mua.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `po_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.purchase_orders(id) ON DELETE CASCADE` |
| `product_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.products(id) ON DELETE RESTRICT` |
| `quantity_ordered` | `INTEGER` | Không | — | — | — | — |
| `quantity_received` | `INTEGER` | Không | — | 0 | — | — |
| `unit_cost` | `NUMERIC(12, 2)` | Không | — | — | — | — |
| `subtotal` | `NUMERIC(12, 2)` | Không | — | — | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |

**Index:**
- `ix_purchase_order_items_po_id` (po_id)
- `ix_purchase_order_items_product_id` (product_id)

#### `returns`

Phiếu trả hàng và hoàn tiền.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `return_number` | `VARCHAR(64)` | Không | — | — | — | UNIQUE; INDEX |
| `original_order_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.sales_orders(id) ON DELETE RESTRICT` |
| `customer_id` | `UUID` | Có | — | — | — | INDEX; FK → `public.customers(id) ON DELETE SET NULL` |
| `processed_by` | `UUID` | Không | — | — | — | INDEX; FK → `public.users(id) ON DELETE RESTRICT` |
| `reason` | `VARCHAR(255)` | Không | — | — | — | — |
| `total_refund` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `status` | `return_status` | Không | — | 'COMPLETED' | — | INDEX |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | INDEX |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |

**Index:**
- `ix_returns_created_at` (created_at)
- `ix_returns_customer_id` (customer_id)
- `ix_returns_original_order_id` (original_order_id)
- `ix_returns_processed_by` (processed_by)
- `ix_returns_return_number` (return_number) UNIQUE
- `ix_returns_status` (status)

#### `sales_order_items`

Các dòng sản phẩm trong đơn bán.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `order_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.sales_orders(id) ON DELETE CASCADE` |
| `product_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.products(id) ON DELETE RESTRICT` |
| `quantity` | `INTEGER` | Không | — | — | — | — |
| `unit_price` | `NUMERIC(12, 2)` | Không | — | — | — | — |
| `unit_cost` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `discount_pct` | `NUMERIC(5, 4)` | Không | — | 0.0 | — | — |
| `tax_rate` | `NUMERIC(5, 4)` | Không | — | 0.0 | — | — |
| `subtotal` | `NUMERIC(12, 2)` | Không | — | — | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |

**Index:**
- `ix_sales_order_items_order_id` (order_id)
- `ix_sales_order_items_product_id` (product_id)

#### `scheduled_reports`

Lịch chạy và người nhận báo cáo.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `report_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.reports(id) ON DELETE CASCADE` |
| `cron_expression` | `VARCHAR(50)` | Không | — | — | — | — |
| `recipients` | `JSONB` | Không | — | list() [client] | — | — |
| `last_run_at` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |
| `next_run_at` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |
| `is_active` | `BOOLEAN` | Không | — | True | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `updated_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | utc_now() [client] | — |

**Index:**
- `ix_scheduled_reports_report_id` (report_id)

#### `return_items`

Các dòng sản phẩm trong phiếu trả.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `return_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.returns(id) ON DELETE CASCADE` |
| `product_id` | `UUID` | Không | — | — | — | INDEX; FK → `public.products(id) ON DELETE RESTRICT` |
| `quantity` | `INTEGER` | Không | — | — | — | — |
| `unit_price` | `NUMERIC(12, 2)` | Không | — | — | — | — |
| `restocked` | `BOOLEAN` | Không | — | True | — | — |
| `id` | `UUID` | Không | — | uuid4() [client] | — | PK |

**Index:**
- `ix_return_items_product_id` (product_id)
- `ix_return_items_return_id` (return_id)

### Kho dữ liệu / Data Warehouse

#### `dw_dim_date`

Dimension ngày cho kho dữ liệu.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `date_key` | `INTEGER` | Không | nextval('"public".dw_dim_date_date_key_seq'::regclass) | — | — | PK |
| `full_date` | `DATE` | Không | — | — | — | UNIQUE; INDEX |
| `year` | `INTEGER` | Không | — | — | — | INDEX |
| `quarter` | `INTEGER` | Không | — | — | — | — |
| `month` | `INTEGER` | Không | — | — | — | INDEX |
| `week` | `INTEGER` | Không | — | — | — | — |
| `day_of_week` | `INTEGER` | Không | — | — | — | — |
| `is_weekend` | `BOOLEAN` | Không | — | False | — | — |

**Index:**
- `ix_dw_dim_date_full_date` (full_date) UNIQUE
- `ix_dw_dim_date_month` (month)
- `ix_dw_dim_date_year` (year)

#### `dw_dim_product`

Dimension sản phẩm, hỗ trợ lịch sử thuộc tính.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `product_key` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `product_id` | `UUID` | Không | — | — | — | INDEX |
| `sku` | `VARCHAR(64)` | Không | — | — | — | INDEX |
| `name` | `VARCHAR(200)` | Không | — | — | — | — |
| `category_name` | `VARCHAR(100)` | Có | — | — | — | — |
| `unit_of_measure` | `VARCHAR(20)` | Không | — | — | — | — |
| `effective_from` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `effective_to` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |
| `is_current` | `BOOLEAN` | Không | — | True | — | INDEX |

**Index:**
- `ix_dw_dim_product_is_current` (is_current)
- `ix_dw_dim_product_product_id` (product_id)
- `ix_dw_dim_product_sku` (sku)

#### `dw_dim_customer`

Dimension khách hàng, hỗ trợ lịch sử thuộc tính.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `customer_key` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `customer_id` | `UUID` | Không | — | — | — | INDEX |
| `code` | `VARCHAR(32)` | Không | — | — | — | — |
| `full_name` | `VARCHAR(200)` | Không | — | — | — | — |
| `tier` | `VARCHAR(32)` | Không | — | — | — | — |
| `effective_from` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `effective_to` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |
| `is_current` | `BOOLEAN` | Không | — | True | — | INDEX |

**Index:**
- `ix_dw_dim_customer_customer_id` (customer_id)
- `ix_dw_dim_customer_is_current` (is_current)

#### `dw_fact_sales`

Fact chi tiết doanh thu và lợi nhuận.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `sale_key` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `date_key` | `INTEGER` | Không | — | — | — | INDEX; FK → `public.dw_dim_date(date_key)` |
| `product_key` | `UUID` | Không | — | — | — | INDEX; FK → `public.dw_dim_product(product_key)` |
| `customer_key` | `UUID` | Có | — | — | — | INDEX; FK → `public.dw_dim_customer(customer_key)` |
| `order_id` | `UUID` | Không | — | — | — | INDEX |
| `order_item_id` | `UUID` | Không | — | — | — | UNIQUE; INDEX |
| `quantity` | `INTEGER` | Không | — | — | — | — |
| `unit_price` | `NUMERIC(12, 2)` | Không | — | — | — | — |
| `unit_cost` | `NUMERIC(12, 2)` | Không | — | — | — | — |
| `discount_amount` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `tax_amount` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `net_revenue` | `NUMERIC(12, 2)` | Không | — | — | — | — |
| `cost_amount` | `NUMERIC(12, 2)` | Không | — | — | — | — |
| `gross_profit` | `NUMERIC(12, 2)` | Không | — | — | — | — |

**Index:**
- `ix_dw_fact_sales_customer_key` (customer_key)
- `ix_dw_fact_sales_date_key` (date_key)
- `ix_dw_fact_sales_order_id` (order_id)
- `ix_dw_fact_sales_order_item_id` (order_item_id) UNIQUE
- `ix_dw_fact_sales_product_key` (product_key)

#### `dw_fact_inventory_snapshot`

Fact ảnh chụp tồn kho theo ngày.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `snapshot_key` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `date_key` | `INTEGER` | Không | — | — | — | INDEX; FK → `public.dw_dim_date(date_key)` |
| `product_key` | `UUID` | Không | — | — | — | INDEX; FK → `public.dw_dim_product(product_key)` |
| `location_code` | `VARCHAR(32)` | Không | — | — | — | — |
| `quantity_on_hand` | `INTEGER` | Không | — | — | — | — |
| `reorder_point` | `INTEGER` | Không | — | — | — | — |
| `inventory_value` | `NUMERIC(14, 2)` | Không | — | — | — | — |

**Index:**
- `ix_dw_fact_inventory_snapshot_date_key` (date_key)
- `ix_dw_fact_inventory_snapshot_product_key` (product_key)

#### `dw_mart_daily_sales`

Mart doanh thu tổng hợp theo ngày.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `date_key` | `INTEGER` | Không | nextval('"public".dw_mart_daily_sales_date_key_seq'::regclass) | — | — | PK |
| `sale_date` | `DATE` | Không | — | — | — | INDEX |
| `total_orders` | `INTEGER` | Không | — | 0 | — | — |
| `total_units_sold` | `INTEGER` | Không | — | 0 | — | — |
| `total_revenue` | `NUMERIC(14, 2)` | Không | — | 0.0 | — | — |
| `total_cost` | `NUMERIC(14, 2)` | Không | — | 0.0 | — | — |
| `total_gross_profit` | `NUMERIC(14, 2)` | Không | — | 0.0 | — | — |
| `avg_order_value` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |

**Index:**
- `ix_dw_mart_daily_sales_sale_date` (sale_date)

#### `dw_mart_product_performance`

Mart hiệu quả bán hàng theo sản phẩm.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `product_id` | `UUID` | Không | — | — | — | PK |
| `sku` | `VARCHAR(64)` | Không | — | — | — | INDEX |
| `product_name` | `VARCHAR(200)` | Không | — | — | — | — |
| `category_name` | `VARCHAR(100)` | Có | — | — | — | — |
| `total_sold_qty` | `INTEGER` | Không | — | 0 | — | — |
| `total_revenue` | `NUMERIC(14, 2)` | Không | — | 0.0 | — | — |
| `total_cost` | `NUMERIC(14, 2)` | Không | — | 0.0 | — | — |
| `total_gross_profit` | `NUMERIC(14, 2)` | Không | — | 0.0 | — | — |
| `gross_margin_pct` | `NUMERIC(6, 2)` | Không | — | 0.0 | — | — |

**Index:**
- `ix_dw_mart_product_performance_sku` (sku)

#### `dw_mart_customer_ltv`

Mart giá trị vòng đời khách hàng.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `customer_id` | `UUID` | Không | — | — | — | PK |
| `code` | `VARCHAR(32)` | Không | — | — | — | — |
| `full_name` | `VARCHAR(200)` | Không | — | — | — | — |
| `tier` | `VARCHAR(32)` | Không | — | — | — | — |
| `total_orders` | `INTEGER` | Không | — | 0 | — | — |
| `total_spend` | `NUMERIC(14, 2)` | Không | — | 0.0 | — | — |
| `avg_order_value` | `NUMERIC(12, 2)` | Không | — | 0.0 | — | — |
| `last_purchase_date` | `DATE` | Có | — | — | — | — |
| `rfm_recency_days` | `INTEGER` | Có | — | — | — | — |

#### `dw_pipeline_runs`

Lịch sử chạy pipeline ETL và kiểm tra chất lượng.

- Schema: `public`
- RLS: **bật**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `run_id` | `UUID` | Không | — | uuid4() [client] | — | PK |
| `pipeline_name` | `VARCHAR(100)` | Không | — | — | — | INDEX |
| `status` | `VARCHAR(20)` | Không | — | — | — | INDEX |
| `rows_processed` | `INTEGER` | Không | — | 0 | — | — |
| `quality_check_passed` | `BOOLEAN` | Không | — | True | — | — |
| `quality_notes` | `TEXT` | Có | — | — | — | — |
| `started_at` | `TIMESTAMP WITH TIME ZONE` | Không | — | utc_now() [client] | — | — |
| `completed_at` | `TIMESTAMP WITH TIME ZONE` | Có | — | — | — | — |
| `error_message` | `TEXT` | Có | — | — | — | — |

**Index:**
- `ix_dw_pipeline_runs_pipeline_name` (pipeline_name)
- `ix_dw_pipeline_runs_status` (status)

### Metadata migration

#### `alembic_version`

Phiên bản migration Alembic hiện tại.

- Schema: `public`
- RLS: **tắt**

| Cột | Kiểu PostgreSQL | Null | Default DB | Default ORM | On update ORM | Khóa / tham chiếu |
|---|---|:---:|---|---|---|---|
| `version_num` | `VARCHAR(32)` | Không | — | — | — | PK |

## Enum types

| Enum PostgreSQL | Các giá trị |
|---|---|
| `customer_tier` | `BRONZE`, `SILVER`, `GOLD`, `PLATINUM` |
| `interaction_type` | `CALL`, `EMAIL`, `IN_STORE`, `COMPLAINT`, `NOTE` |
| `inv_transaction_type` | `RECEIPT`, `SALE`, `ADJUSTMENT`, `TRANSFER`, `WRITE_OFF`, `RETURN` |
| `order_status` | `PENDING`, `COMPLETED`, `VOIDED`, `REFUNDED` |
| `payment_method` | `CASH`, `CREDIT_CARD`, `DEBIT_CARD`, `BANK_TRANSFER`, `LOYALTY_POINTS`, `MIXED` |
| `po_status` | `DRAFT`, `SUBMITTED`, `APPROVED`, `PARTIALLY_RECEIVED`, `RECEIVED`, `CANCELLED` |
| `report_type` | `SALES`, `INVENTORY`, `CUSTOMER`, `FINANCIAL`, `ML_ANALYTICS` |
| `return_status` | `PENDING`, `APPROVED`, `REJECTED`, `COMPLETED` |

## Ghi chú về độ chính xác

- Đây là bản xuất cấu trúc tại thời điểm ghi ở đầu tài liệu; nếu migration/schema thay đổi, hãy xuất lại để đồng bộ.
- `alembic_version` là bảng quản lý migration, không phải bảng nghiệp vụ.
- Các trường `JSONB` (`permissions`, `old_values`, `new_values`, `config`, `recipients`) có cấu trúc linh hoạt; nội dung JSON cụ thể phụ thuộc dữ liệu ứng dụng.
- Tài liệu này không chứa URL kết nối, credentials, dữ liệu cá nhân hay dữ liệu bản ghi.
