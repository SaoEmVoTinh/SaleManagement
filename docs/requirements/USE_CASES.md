# Use Case Descriptions
## Retail Intelligence Platform — Phase 1

**Document Version:** 1.0  
**Date:** 2026-11-24  
**Status:** Draft  
**Prepared By:** Business Analysis Team  

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Actors & System Boundary](#2-actors--system-boundary)
3. [Use Case Diagram](#3-use-case-diagram)
4. [Use Case Index](#4-use-case-index)
5. [Detailed Use Cases](#5-detailed-use-cases)
   - [UC-001: User Login & Authentication](#uc-001-user-login--authentication)
   - [UC-002: Process a Sale (POS)](#uc-002-process-a-sale-pos)
   - [UC-003: Process a Return / Refund](#uc-003-process-a-return--refund)
   - [UC-004: Add / Edit Product](#uc-004-add--edit-product)
   - [UC-005: Receive Stock from Supplier](#uc-005-receive-stock-from-supplier)
   - [UC-006: Adjust Stock (Manual Correction)](#uc-006-adjust-stock-manual-correction)
   - [UC-007: Generate Low-Stock Alert](#uc-007-generate-low-stock-alert)
   - [UC-008: Create / Edit Customer Profile](#uc-008-create--edit-customer-profile)
   - [UC-009: Apply Loyalty Points](#uc-009-apply-loyalty-points)
   - [UC-010: Create Purchase Order to Supplier](#uc-010-create-purchase-order-to-supplier)
   - [UC-011: Approve & Receive Purchase Order](#uc-011-approve--receive-purchase-order)
   - [UC-012: Generate Sales Report](#uc-012-generate-sales-report)
   - [UC-013: Generate Inventory Valuation Report](#uc-013-generate-inventory-valuation-report)
   - [UC-014: View Dashboard KPIs](#uc-014-view-dashboard-kpis)
   - [UC-015: Export Data (CSV/Excel)](#uc-015-export-data-csvexcel)
   - [UC-016: Manage Users & Roles](#uc-016-manage-users--roles)
   - [UC-017: Configure System Settings](#uc-017-configure-system-settings)
   - [UC-018: Backup & Restore Database](#uc-018-backup--restore-database)
   - [UC-019: View ML Demand Forecast](#uc-019-view-ml-demand-forecast)
   - [UC-020: View Customer Segmentation](#uc-020-view-customer-segmentation)
6. [Business Rules Reference](#6-business-rules-reference)

---

## 1. Introduction

### 1.1 Purpose
This document provides detailed use case descriptions for the **Retail Intelligence Platform (RIP)** — Phase 1. It serves as the primary reference for understanding how different actors interact with the system to accomplish business goals.

### 1.2 Scope
The use cases described herein cover all major functional modules of the platform:
- Point of Sale (POS) & Sales Management
- Inventory & Stock Management
- Customer Relationship Management (CRM)
- Supplier & Purchasing Management
- Reporting, Business Intelligence & Dashboard
- Machine Learning / AI Analytics
- System Administration & Security

### 1.3 Definitions

| Term | Definition |
|------|-----------|
| **POS** | Point of Sale — the hardware/software system used to process customer purchases |
| **SKU** | Stock Keeping Unit — a unique identifier for a product variant |
| **RBAC** | Role-Based Access Control — permissions assigned by role, not individual |
| **Reorder Point** | Minimum stock level that triggers a low-stock alert |
| **Loyalty Points** | Reward points earned by customers on purchases |
| **Purchase Order (PO)** | A formal document sent to a supplier requesting goods |
| **GRN** | Goods Received Note — confirmation that ordered goods have arrived |
| **KPI** | Key Performance Indicator |
| **ML** | Machine Learning |
| **JWT** | JSON Web Token — used for stateless authentication |

---

## 2. Actors & System Boundary

### 2.1 Primary Actors

| Actor | Description | Typical Permissions |
|-------|-------------|---------------------|
| **Owner** | Business owner with full system access | All modules, all reports, user management, system config |
| **Store Manager** | Day-to-day operations manager | POS, inventory, customers, purchasing, reports (read) |
| **Cashier** | Frontline sales staff at POS terminal | POS transactions, customer lookup, basic product search |
| **Warehouse Staff** | Manages physical stock and receiving | Inventory, stock adjustments, GRN processing |
| **Data Analyst** | Generates reports and interprets ML insights | Reports, dashboards, ML features (read-only) |
| **System Administrator** | Manages technical configuration and infrastructure | User management, system settings, backup/restore |

### 2.2 Secondary Actors (External)

| Actor | Description |
|-------|-------------|
| **Supplier** | External vendor providing goods (interacts via PO documents) |
| **System Clock** | Triggers time-based events (alerts, scheduled backups) |

---

## 3. Use Case Diagram

```mermaid
flowchart TD
    subgraph Actors
        OW([Owner])
        SM([Store Manager])
        CS([Cashier])
        WS([Warehouse Staff])
        DA([Data Analyst])
        SA([System Admin])
        SYS([System Clock])
    end

    subgraph POS["POS & Sales"]
        UC001[UC-001: Login]
        UC002[UC-002: Process Sale]
        UC003[UC-003: Process Return]
    end

    subgraph INV["Inventory Management"]
        UC004[UC-004: Add/Edit Product]
        UC005[UC-005: Receive Stock]
        UC006[UC-006: Adjust Stock]
        UC007[UC-007: Low-Stock Alert]
    end

    subgraph CRM["Customer & CRM"]
        UC008[UC-008: Customer Profile]
        UC009[UC-009: Loyalty Points]
    end

    subgraph PUR["Purchasing"]
        UC010[UC-010: Create PO]
        UC011[UC-011: Approve & Receive PO]
    end

    subgraph RPT["Reports & BI"]
        UC012[UC-012: Sales Report]
        UC013[UC-013: Inventory Valuation]
        UC014[UC-014: Dashboard KPIs]
        UC015[UC-015: Export Data]
    end

    subgraph ML["ML & Analytics"]
        UC019[UC-019: Demand Forecast]
        UC020[UC-020: Customer Segmentation]
    end

    subgraph ADM["Administration"]
        UC016[UC-016: Manage Users & Roles]
        UC017[UC-017: System Settings]
        UC018[UC-018: Backup & Restore]
    end

    OW --> UC001
    SM --> UC001
    CS --> UC001
    WS --> UC001
    DA --> UC001
    SA --> UC001

    CS --> UC002
    SM --> UC002
    CS --> UC003
    SM --> UC003

    SM --> UC004
    WS --> UC005
    WS --> UC006
    SYS --> UC007

    CS --> UC008
    SM --> UC008
    CS --> UC009
    SM --> UC009

    SM --> UC010
    SM --> UC011
    WS --> UC011

    SM --> UC012
    DA --> UC012
    OW --> UC012
    SM --> UC013
    DA --> UC013
    OW --> UC014
    SM --> UC014
    DA --> UC014
    DA --> UC015
    SM --> UC015

    DA --> UC019
    OW --> UC019
    DA --> UC020
    OW --> UC020

    SA --> UC016
    OW --> UC016
    SA --> UC017
    OW --> UC017
    SA --> UC018
    OW --> UC018
```

---

## 4. Use Case Index

| ID | Name | Module | Primary Actor(s) | Priority |
|----|------|--------|-----------------|----------|
| UC-001 | User Login & Authentication | Security | All Actors | High |
| UC-002 | Process a Sale (POS) | POS & Sales | Cashier, Store Manager | High |
| UC-003 | Process a Return / Refund | POS & Sales | Cashier, Store Manager | High |
| UC-004 | Add / Edit Product | Inventory | Store Manager | High |
| UC-005 | Receive Stock from Supplier | Inventory | Warehouse Staff | High |
| UC-006 | Adjust Stock (Manual Correction) | Inventory | Warehouse Staff, Store Manager | Medium |
| UC-007 | Generate Low-Stock Alert | Inventory | System Clock, Store Manager | High |
| UC-008 | Create / Edit Customer Profile | CRM | Cashier, Store Manager | Medium |
| UC-009 | Apply Loyalty Points | CRM | Cashier | Medium |
| UC-010 | Create Purchase Order to Supplier | Purchasing | Store Manager | High |
| UC-011 | Approve & Receive Purchase Order | Purchasing | Store Manager, Warehouse Staff | High |
| UC-012 | Generate Sales Report | Reporting | Store Manager, Data Analyst, Owner | High |
| UC-013 | Generate Inventory Valuation Report | Reporting | Data Analyst, Store Manager | Medium |
| UC-014 | View Dashboard KPIs | Reporting | Owner, Store Manager, Data Analyst | High |
| UC-015 | Export Data (CSV/Excel) | Reporting | Data Analyst, Store Manager | Medium |
| UC-016 | Manage Users & Roles | Administration | System Administrator, Owner | High |
| UC-017 | Configure System Settings | Administration | System Administrator | Medium |
| UC-018 | Backup & Restore Database | Administration | System Administrator | High |
| UC-019 | View ML Demand Forecast | ML/Analytics | Data Analyst, Owner, Store Manager | Medium |
| UC-020 | View Customer Segmentation | ML/Analytics | Data Analyst, Owner | Low |

---

## 5. Detailed Use Cases

---

### UC-001: User Login & Authentication

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-001 |
| **Name** | User Login & Authentication |
| **Module** | Security / Access Control |
| **Primary Actor(s)** | All Actors (Owner, Store Manager, Cashier, Warehouse Staff, Data Analyst, System Administrator) |
| **Priority** | High |

#### Preconditions
- The Retail Intelligence Platform web application is running and accessible via browser.
- The actor has a valid, active user account provisioned in the system.
- The actor's role has been assigned by a System Administrator or Owner.

#### Main Flow
1. Actor navigates to the platform login URL (e.g., `http://[host]:3000`).
2. System displays the Login page with fields for **Username/Email** and **Password**.
3. Actor enters their credentials and clicks **Sign In**.
4. System validates the credentials against the stored hashed password (bcrypt).
5. System checks that the account is active and not locked.
6. System issues a signed **JWT access token** (short-lived, e.g., 15 min) and a **refresh token** (long-lived, e.g., 7 days).
7. System stores the refresh token server-side (database) and sends it as an `HttpOnly` cookie.
8. System redirects the actor to their **role-based default dashboard**.
9. System records a successful login event in the **audit log** (timestamp, user ID, IP address).

#### Alternative Flows

**A1 — Remember Me Enabled:**
- At step 3, actor checks "Remember Me."
- At step 6, the refresh token TTL is extended (e.g., 30 days).
- Subsequent visits auto-refresh the session without re-login.

**A2 — Session Refresh:**
- When the access token expires, the frontend silently sends the refresh token to `POST /auth/refresh`.
- System validates the refresh token, issues a new access token, and the actor continues uninterrupted.

#### Exception Flows

**E1 — Invalid Credentials:**
- At step 4, if credentials do not match, system increments the failed-attempt counter.
- System displays: *"Invalid username or password. [X] attempts remaining."*
- After **5 consecutive failures**, the account is **temporarily locked for 15 minutes** (BR-SEC-02).
- System records the failed attempt in the audit log.

**E2 — Account Locked:**
- At step 5, if the account is locked, system displays: *"Account locked. Please try again after 15 minutes or contact your administrator."*
- System Administrator can manually unlock the account (see UC-016).

**E3 — Account Deactivated:**
- At step 5, if the account is deactivated, system displays: *"Your account has been deactivated. Please contact your administrator."*

**E4 — Server Unavailable:**
- System displays a generic error page; actor retries or contacts IT support.

#### Postconditions
- **Success:** Actor is authenticated, holds a valid JWT, and is redirected to the appropriate dashboard for their role.
- **Failure:** Actor remains on the login page with an error message; failed attempts are logged.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-SEC-01 | Passwords must be hashed using bcrypt (cost factor ≥ 12) |
| BR-SEC-02 | Account locked after 5 consecutive failed login attempts for 15 minutes |
| BR-SEC-03 | All authentication events (success and failure) must be recorded in the audit log |
| BR-SEC-04 | JWT access tokens expire after 15 minutes; refresh tokens after 7 days |
| BR-SEC-05 | Each role has a predefined set of permissions enforced at API level |

---

### UC-002: Process a Sale (POS)

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-002 |
| **Name** | Process a Sale (POS) |
| **Module** | Point of Sale & Sales |
| **Primary Actor(s)** | Cashier, Store Manager |
| **Priority** | High |

#### Preconditions
- Actor is logged in with **Cashier** or **Store Manager** role.
- Products are configured in the system with valid prices and stock > 0.
- POS terminal session is open.

#### Main Flow
1. Actor opens the **POS screen** from the navigation menu.
2. System displays the POS interface: product search bar, cart panel, and payment panel.
3. Actor searches for a product by **name, SKU, or barcode**.
4. System returns matching products with current price and available stock.
5. Actor selects the product and enters the quantity (default: 1).
6. System adds the item to the **cart** and recalculates the subtotal.
7. Actor repeats steps 3–6 for additional items.
8. Actor optionally looks up a **customer** to associate with the sale (triggers UC-009 if loyalty applies).
9. Actor selects **payment method**: Cash, Card, or Mixed.
10. Actor enters the amount tendered (for cash payments).
11. System calculates change (if cash) and displays the total.
12. Actor confirms and clicks **Complete Sale**.
13. System:
    - Creates a **Sale record** with line items, amounts, taxes, actor ID, and timestamp.
    - **Deducts stock** for each item sold from the inventory.
    - Calculates and credits **loyalty points** to the customer (if associated).
    - Generates a unique **Receipt/Invoice number**.
14. System displays the receipt on-screen and optionally prints it.
15. System refreshes the POS screen for the next transaction.

#### Alternative Flows

**A1 — Barcode Scanner Input:**
- At step 3, actor scans a barcode.
- System instantly identifies the product and adds it to cart (skipping manual search).

**A2 — Apply Discount:**
- At step 7 or 8, actor applies a **line-item discount** (percentage or fixed amount) or a **cart-level discount code**.
- System validates the discount against BR-SALES-02 and recalculates totals.

**A3 — Mixed Payment:**
- At step 9, actor selects "Mixed."
- Actor enters the card amount; system calculates remaining cash amount.

**A4 — Hold Transaction:**
- Actor clicks **Hold** to pause the current cart.
- System saves the cart state; actor can process other transactions and resume later.

#### Exception Flows

**E1 — Insufficient Stock:**
- At step 5, if requested quantity exceeds available stock, system warns: *"Only [N] units available."*
- Actor adjusts quantity or removes the item.

**E2 — Product Not Found:**
- At step 4, if no matching product exists, system displays: *"No product found. Check SKU or add a new product."*

**E3 — Payment Processing Failure:**
- At step 12, if card payment fails (future gateway integration), system notifies actor and reverts to payment selection.

**E4 — Printer Offline:**
- At step 14, if receipt printer is offline, system displays the digital receipt and logs the print failure.

#### Postconditions
- A new Sale record exists in the database.
- Inventory levels are updated for all sold items.
- Loyalty points are credited to the associated customer (if applicable).
- An audit trail entry is created for the transaction.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-SALES-01 | Tax is applied based on system-configured tax rate per product category |
| BR-SALES-02 | Discounts may not exceed the maximum discount threshold per role (Cashier: 5%, Manager: 20%) |
| BR-SALES-03 | Sales cannot be processed if cart is empty |
| BR-SALES-04 | Stock deduction occurs atomically with sale creation; partial failures roll back |
| BR-SALES-05 | Receipt number is auto-generated in format `RCP-YYYYMMDD-NNNN` |

---

### UC-003: Process a Return / Refund

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-003 |
| **Name** | Process a Return / Refund |
| **Module** | POS & Sales |
| **Primary Actor(s)** | Cashier, Store Manager |
| **Priority** | High |

#### Preconditions
- Actor is logged in with Cashier or Store Manager role.
- The original sale exists in the system (identified by receipt number or sale ID).
- Return is within the allowed return window (BR-RET-01).

#### Main Flow
1. Actor navigates to **Returns** from the POS screen or Sales History.
2. Actor enters the original **Receipt Number** or searches by customer name/date.
3. System retrieves and displays the original sale details: items, quantities, prices, and date.
4. Actor selects the item(s) to be returned and specifies the quantity being returned.
5. Actor selects the **return reason** from a predefined list (e.g., Defective, Wrong Item, Customer Changed Mind).
6. Actor selects the **refund method**: Original Payment Method, Store Credit, or Exchange.
7. System calculates the refund amount, deducting any applicable restocking fee (BR-RET-03).
8. Actor reviews and confirms the return.
9. System:
    - Creates a **Return record** linked to the original sale.
    - **Increments stock** for the returned items (if item is resalable).
    - Processes the **refund** via the selected method.
    - **Deducts loyalty points** that were earned from the returned items.
10. System prints/displays the **Return Receipt**.

#### Alternative Flows

**A1 — Partial Return:**
- Actor selects only a subset of items from the original sale.
- System processes the partial return and calculates proportionate loyalty point deduction.

**A2 — Exchange:**
- At step 6, actor selects "Exchange."
- System initiates a new sale (UC-002) for the replacement item, crediting the return amount.

**A3 — No Receipt:**
- Actor searches by customer phone number and purchase date.
- System finds likely matches and actor selects the correct original sale.

#### Exception Flows

**E1 — Return Window Expired:**
- At step 3, if the sale date exceeds the return window (default: 30 days), system warns the actor.
- Only a Store Manager can override and approve the out-of-window return.

**E2 — Item Already Returned:**
- At step 4, if the requested item/quantity was already returned, system displays an error and prevents duplicate return.

**E3 — Non-Returnable Item:**
- Certain product categories (e.g., perishables, digital goods) are flagged as non-returnable (BR-RET-02).
- System displays: *"This item is non-returnable per store policy."*

#### Postconditions
- A Return record is linked to the original sale.
- Inventory is updated for resalable returned items.
- Refund or store credit is processed.
- Loyalty points are adjusted.
- Audit log records the return with actor ID and reason.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-RET-01 | Returns accepted within 30 days of purchase (configurable) |
| BR-RET-02 | Certain product categories are marked non-returnable |
| BR-RET-03 | Restocking fee of up to 10% may apply (configurable per category) |
| BR-RET-04 | Cashier can process returns within policy; Manager override required for exceptions |

---

### UC-004: Add / Edit Product

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-004 |
| **Name** | Add / Edit Product |
| **Module** | Inventory Management |
| **Primary Actor(s)** | Store Manager |
| **Priority** | High |

#### Preconditions
- Actor is logged in with Store Manager or Owner role.
- Product categories exist in the system (at least one).

#### Main Flow — Add Product
1. Actor navigates to **Inventory → Products → Add New Product**.
2. System displays the product creation form.
3. Actor fills in required fields:
   - **Product Name** (required)
   - **SKU** (required; auto-generated if left blank)
   - **Barcode / UPC** (optional)
   - **Category** (required; selected from list)
   - **Unit of Measure** (e.g., piece, kg, liter)
   - **Selling Price** (required)
   - **Cost Price** (required; used for margin and valuation)
   - **Tax Rate / Category** (required)
   - **Reorder Point** (minimum stock before alert triggers)
   - **Reorder Quantity** (suggested quantity to order)
   - **Initial Stock Quantity**
   - **Supplier** (optional; default supplier for PO)
   - **Description / Notes** (optional)
   - **Product Image** (optional; upload)
4. Actor clicks **Save Product**.
5. System validates all required fields and uniqueness of SKU.
6. System creates the product record and an initial stock record.
7. System displays a success confirmation.

#### Main Flow — Edit Product
1. Actor navigates to **Inventory → Products**, searches for the product.
2. Actor clicks **Edit** on the product card/row.
3. System loads the product form pre-filled with current data.
4. Actor modifies the desired fields.
5. Actor clicks **Save Changes**.
6. System validates and saves updates.
7. System logs the change in the audit trail (old value → new value, actor, timestamp).

#### Alternative Flows

**A1 — Bulk Import via CSV:**
- Actor clicks **Import Products** and uploads a CSV file.
- System validates the CSV structure and previews the import.
- Actor confirms; system creates/updates products in bulk.

**A2 — Duplicate SKU Auto-Resolve:**
- If actor enters a duplicate SKU, system suggests an auto-incremented alternative (e.g., `SKU-001-A`).

#### Exception Flows

**E1 — Duplicate SKU:**
- System displays: *"SKU already exists. Please use a unique SKU."*

**E2 — Invalid Price (Zero or Negative):**
- System displays: *"Selling price and cost price must be positive values."*

**E3 — Required Field Missing:**
- System highlights the missing field with a validation message.

#### Postconditions
- Product record exists in the database with all specified attributes.
- If initial stock > 0, a corresponding inventory transaction is created.
- Audit log records the create/update action.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-INV-01 | SKU must be unique across all products |
| BR-INV-02 | Selling price must be greater than zero |
| BR-INV-03 | Cost price must be greater than zero (used for margin calculation) |
| BR-INV-04 | Reorder point triggers low-stock alert (UC-007) |
| BR-INV-05 | Price changes are audit-logged |

---

### UC-005: Receive Stock from Supplier

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-005 |
| **Name** | Receive Stock from Supplier (GRN Processing) |
| **Module** | Inventory Management |
| **Primary Actor(s)** | Warehouse Staff |
| **Priority** | High |

#### Preconditions
- Actor is logged in with Warehouse Staff or Store Manager role.
- An approved Purchase Order (PO) exists in the system (see UC-011).
- Physical goods have arrived at the warehouse/store.

#### Main Flow
1. Actor navigates to **Purchasing → Purchase Orders → Approved**.
2. Actor locates the relevant PO by PO number, supplier, or expected delivery date.
3. Actor clicks **Receive Goods** on the PO.
4. System displays the PO line items with expected quantities.
5. For each line item, actor enters the **actual received quantity**.
6. Actor notes any **discrepancies** (damaged goods, short shipment) with a reason.
7. Actor enters the **Received Date** (defaults to today).
8. Actor clicks **Confirm Receipt**.
9. System:
    - Creates a **Goods Received Note (GRN)** linked to the PO.
    - Updates inventory: **adds received quantities** to current stock for each product.
    - Marks the PO as **Fully Received** or **Partially Received** (if discrepancies).
    - Triggers low-stock re-evaluation (may resolve outstanding alerts for restocked items).
10. System displays the GRN summary and confirmation.

#### Alternative Flows

**A1 — Partial Shipment:**
- Supplier delivers only part of the PO.
- Actor enters actual quantities (less than ordered).
- System marks PO as "Partially Received" and keeps it open for the remainder.

**A2 — Over-Delivery:**
- Actor enters quantities greater than ordered.
- System warns: *"Received quantity exceeds PO quantity. Confirm acceptance?"*
- Actor confirms; system accepts the extra units and flags the GRN for manager review.

#### Exception Flows

**E1 — PO Not Found:**
- System displays: *"No approved PO found for this reference. Check PO number."*

**E2 — All Items Damaged:**
- Actor marks all items as damaged with zero accepted quantity.
- System marks PO as "Received with Issues" and notifies the Store Manager.

**E3 — System Stock Update Failure:**
- If the database transaction fails, system rolls back all changes and displays an error.

#### Postconditions
- GRN record is created and linked to the PO.
- Inventory quantities are increased for all accepted items.
- PO status updated to Fully Received, Partially Received, or Received with Issues.
- Audit log records the GRN with actor ID, quantities, and timestamp.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-PUR-05 | Stock is updated only upon GRN confirmation, not PO approval |
| BR-PUR-06 | Over-deliveries exceeding 10% of PO quantity require manager approval |
| BR-INV-06 | Each stock movement creates an inventory transaction record |

---

### UC-006: Adjust Stock (Manual Correction)

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-006 |
| **Name** | Adjust Stock (Manual Correction) |
| **Module** | Inventory Management |
| **Primary Actor(s)** | Warehouse Staff, Store Manager |
| **Priority** | Medium |

#### Preconditions
- Actor is logged in with Warehouse Staff or Store Manager role.
- Product exists in the system.
- A valid reason for adjustment exists (physical count discrepancy, damage, theft, expiry).

#### Main Flow
1. Actor navigates to **Inventory → Stock Adjustments → New Adjustment**.
2. Actor searches for and selects the product to adjust.
3. System displays the **current stock level** for the product.
4. Actor selects the **adjustment type**:
   - **Addition** (e.g., found extra units)
   - **Subtraction** (e.g., damaged, expired, stolen)
   - **Set to Exact Count** (after physical stocktake)
5. Actor enters the **adjustment quantity** (or the new exact count).
6. Actor selects the **reason** from a predefined list:
   - Physical Count Correction
   - Damaged / Spoiled
   - Theft / Shrinkage
   - Supplier Error
   - System Error Correction
   - Other (requires free-text note)
7. Actor enters optional **additional notes**.
8. Actor clicks **Submit Adjustment**.
9. System validates that the resulting stock level will not be negative (BR-INV-07).
10. System:
    - Updates the product's current stock quantity.
    - Creates an **inventory adjustment transaction** with quantity delta, reason, actor, and timestamp.
11. System displays the updated stock level and confirmation.

#### Alternative Flows

**A1 — Bulk Stocktake:**
- Actor imports a stocktake CSV with product SKUs and physical counts.
- System calculates adjustments (delta) for each product and presents a preview.
- Actor approves; system applies all adjustments in a single batch transaction.

#### Exception Flows

**E1 — Negative Stock Result:**
- If the adjustment would cause stock to go below zero, system warns and blocks submission.
- Actor must correct the quantity or add a note explaining the discrepancy.

**E2 — Unauthorized Adjustment:**
- Cashiers are not permitted to perform stock adjustments; system denies access with RBAC enforcement.

#### Postconditions
- Product stock level is updated.
- An inventory adjustment record exists in the database.
- Audit log captures: actor, product, previous quantity, new quantity, reason, timestamp.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-INV-06 | Every stock movement (sale, receive, adjust) creates an immutable transaction record |
| BR-INV-07 | Stock quantity cannot be set below zero |
| BR-INV-08 | Stock adjustments reducing stock by more than 20 units require manager role |

---

### UC-007: Generate Low-Stock Alert

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-007 |
| **Name** | Generate Low-Stock Alert |
| **Module** | Inventory Management |
| **Primary Actor(s)** | System Clock (automated), Store Manager (views/acts) |
| **Priority** | High |

#### Preconditions
- Product records exist with a configured **Reorder Point** (> 0).
- Background alert service is running.

#### Main Flow — Automated Trigger
1. The system's background scheduler runs the **low-stock check** at a configured interval (default: every 15 minutes or on every stock-deduction event).
2. System queries all products where `current_stock ≤ reorder_point`.
3. For each qualifying product, system checks if an **unresolved alert already exists** to avoid duplicates.
4. For products without an existing active alert, system creates a **Low-Stock Alert record** containing:
   - Product name and SKU
   - Current stock level
   - Reorder point threshold
   - Suggested reorder quantity
   - Timestamp of alert creation
5. System updates the **Dashboard notification badge** (bell icon) for Store Managers and Owners.
6. System optionally sends an **in-app notification** to logged-in managers.

#### Main Flow — Manager Reviews Alert
1. Store Manager logs in and sees the notification badge on the dashboard.
2. Manager navigates to **Inventory → Low-Stock Alerts**.
3. System displays a list of all active alerts sorted by urgency (most critical first: stock = 0 at top).
4. Manager reviews each alert and takes one of the following actions:
   - **Create PO** — links directly to UC-010 to order from the default supplier.
   - **Dismiss** — marks the alert as acknowledged with a note (e.g., "Discontinuing this product").
   - **Snooze** — temporarily dismisses for a specified duration.

#### Alternative Flows

**A1 — Out-of-Stock (Zero Units):**
- When stock reaches exactly 0, the alert severity is escalated to **Critical**.
- Alert appears prominently in the POS screen warning the cashier that the item is out of stock.

#### Exception Flows

**E1 — Reorder Point Not Set:**
- Products without a reorder point configured are excluded from alert checks.
- Dashboard may show a recommendation to configure reorder points.

**E2 — Alert Service Down:**
- System logs an error; fallback is a manual check by the manager via the Inventory module.

#### Postconditions
- Alert records exist for all products at or below reorder point.
- Managers are notified in-app.
- Alert status transitions: `Active → Acknowledged / Snoozed → Resolved` (resolved when stock exceeds reorder point after restocking).

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-INV-04 | Low-stock alert fires when current_stock ≤ reorder_point |
| BR-INV-09 | Duplicate alerts for the same product are suppressed until the existing alert is resolved |
| BR-INV-10 | Zero-stock alerts are escalated to Critical priority |

---

### UC-008: Create / Edit Customer Profile

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-008 |
| **Name** | Create / Edit Customer Profile |
| **Module** | Customer Relationship Management (CRM) |
| **Primary Actor(s)** | Cashier, Store Manager |
| **Priority** | Medium |

#### Preconditions
- Actor is logged in with Cashier or Store Manager role.
- For editing: the customer record already exists.

#### Main Flow — Create Customer
1. Actor navigates to **CRM → Customers → Add Customer**, or clicks **New Customer** from the POS screen.
2. System displays the customer registration form.
3. Actor fills in:
   - **Full Name** (required)
   - **Phone Number** (required; used as unique identifier)
   - **Email Address** (optional)
   - **Date of Birth** (optional; for birthday promotions)
   - **Address** (optional)
   - **Notes / Tags** (optional)
4. Actor clicks **Save Customer**.
5. System validates uniqueness of phone number.
6. System creates the customer record and initializes a **loyalty points balance of 0**.
7. System displays the customer profile with their unique **Customer ID**.

#### Main Flow — Edit Customer
1. Actor searches for the customer by name, phone, or customer ID.
2. Actor clicks **Edit** on the customer record.
3. Actor modifies desired fields.
4. Actor clicks **Save Changes**.
5. System validates and updates the record; logs the change in the audit trail.

#### Alternative Flows

**A1 — Quick Register at POS:**
- During a sale (UC-002), actor clicks **New Customer**.
- A minimal registration modal appears (name + phone only).
- After saving, the customer is auto-linked to the current sale.

**A2 — Merge Duplicate Customers:**
- Store Manager identifies two records for the same person.
- Manager uses **Merge Customers** to combine loyalty points and purchase history.

#### Exception Flows

**E1 — Duplicate Phone Number:**
- System displays: *"A customer with this phone number already exists."* and shows the existing record.

**E2 — Invalid Email Format:**
- System displays inline validation: *"Please enter a valid email address."*

#### Postconditions
- Customer record exists with a unique ID and phone number.
- Loyalty points account initialized at 0 for new customers.
- Customer is searchable by name, phone, and customer ID.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-CRM-01 | Phone number is the unique identifier for customers |
| BR-CRM-02 | Customer data is stored locally (self-hosted); no external CRM sync in Phase 1 |
| BR-CRM-03 | Customer records are soft-deleted (never hard-deleted) to preserve purchase history |

---

### UC-009: Apply Loyalty Points

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-009 |
| **Name** | Apply Loyalty Points |
| **Module** | Customer Relationship Management (CRM) |
| **Primary Actor(s)** | Cashier |
| **Priority** | Medium |

#### Preconditions
- Actor is logged in with Cashier or Store Manager role.
- A POS transaction is in progress (UC-002).
- Customer profile is associated with the current sale.
- Loyalty program is enabled in System Settings (UC-017).

#### Main Flow — Earning Points
1. During UC-002 step 8, actor associates the customer with the sale.
2. System displays the customer's current **loyalty points balance**.
3. After sale completion, system calculates points earned:
   - Formula: `points_earned = floor(sale_total / points_earning_rate)` (e.g., 1 point per $10 spent).
4. System adds the earned points to the customer's balance.
5. Receipt shows: *"You earned [N] points. Total balance: [X] points."*

#### Main Flow — Redeeming Points
1. During UC-002, after associating a customer, actor clicks **Redeem Points**.
2. System displays the customer's redeemable point balance and the redemption value.
3. Actor enters the **number of points to redeem** (up to the maximum available).
4. System calculates the **discount amount** (e.g., 100 points = $5 discount).
5. System applies the discount to the cart total.
6. After sale completion, system deducts the redeemed points from the customer's balance.

#### Alternative Flows

**A1 — Points Redemption Exceeds Cart Total:**
- System caps redemption so the discount cannot exceed the cart total.
- Remaining points stay in the customer's balance.

#### Exception Flows

**E1 — Insufficient Points for Redemption:**
- System displays: *"Insufficient points. Minimum [N] points required to redeem."*

**E2 — Loyalty Program Disabled:**
- System hides the loyalty points UI entirely; no points are earned or redeemed.

**E3 — Points Reversal on Return:**
- When a sale with loyalty points is returned (UC-003), system automatically deducts the earned points.
- If customer has already spent those points, balance may go negative temporarily (flagged for manager review).

#### Postconditions
- Customer's loyalty points balance is updated (increased for purchases, decreased for redemptions/returns).
- Sale record includes the loyalty transaction reference.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-CRM-04 | Points earning rate is configurable (default: 1 point per $10) |
| BR-CRM-05 | Points redemption rate is configurable (default: 100 points = $5) |
| BR-CRM-06 | Minimum redeemable threshold is configurable (default: 100 points) |
| BR-CRM-07 | Points earned are reversed proportionally on item returns |

---

### UC-010: Create Purchase Order to Supplier

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-010 |
| **Name** | Create Purchase Order to Supplier |
| **Module** | Supplier & Purchasing Management |
| **Primary Actor(s)** | Store Manager |
| **Priority** | High |

#### Preconditions
- Actor is logged in with Store Manager or Owner role.
- At least one **Supplier** record exists in the system.
- Products to be ordered exist in the system.

#### Main Flow
1. Actor navigates to **Purchasing → Purchase Orders → Create New PO**.
2. System displays the PO creation form.
3. Actor selects the **Supplier** from the dropdown.
4. System auto-populates the supplier's contact information and payment terms.
5. Actor sets the **Expected Delivery Date**.
6. Actor adds line items:
   a. Actor searches for a product by name or SKU.
   b. Actor enters the **quantity to order**.
   c. Actor confirms or overrides the **unit cost** (pre-filled from product's cost price).
   d. Actor repeats for additional products.
7. System calculates line totals and the **PO grand total**.
8. Actor adds optional **notes/instructions** for the supplier.
9. Actor clicks **Save as Draft** or **Submit for Approval**.
10. If submitted:
    - System changes PO status to **Pending Approval**.
    - System notifies the approver (Owner or senior Manager).
11. System assigns a unique **PO Number** (format: `PO-YYYYMMDD-NNNN`).

#### Alternative Flows

**A1 — Auto-Generate PO from Low-Stock Alert:**
- From UC-007, Manager clicks **Create PO** on an alert.
- System pre-fills a PO with the alerted product, its default supplier, and suggested reorder quantity.
- Manager reviews and submits.

**A2 — Copy Existing PO:**
- Actor opens a previous PO and clicks **Duplicate**.
- System creates a new draft PO with the same line items for quick re-ordering.

#### Exception Flows

**E1 — No Supplier Selected:**
- System prevents saving: *"Please select a supplier."*

**E2 — Zero Quantity Line Item:**
- System prevents saving: *"All line items must have a quantity greater than zero."*

**E3 — Expected Delivery Date in the Past:**
- System warns the actor but allows saving as a draft (not submission).

#### Postconditions
- PO record exists in the database with status Draft or Pending Approval.
- PO number is assigned.
- If submitted, the approver is notified.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-PUR-01 | PO must have at least one line item to be submitted |
| BR-PUR-02 | PO total above a configurable threshold requires Owner approval |
| BR-PUR-03 | PO numbers are auto-generated and unique |
| BR-PUR-04 | Draft POs can be edited; submitted POs require cancellation to modify |

---

### UC-011: Approve & Receive Purchase Order

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-011 |
| **Name** | Approve & Receive Purchase Order |
| **Module** | Supplier & Purchasing Management |
| **Primary Actor(s)** | Store Manager (Approve), Warehouse Staff (Receive) |
| **Priority** | High |

#### Preconditions
- A PO exists with status **Pending Approval** (for approval flow).
- A PO exists with status **Approved** (for receiving flow).
- Actor has appropriate role: Owner/Manager for approval; Warehouse Staff/Manager for receiving.

#### Main Flow — Approval
1. Approver navigates to **Purchasing → Purchase Orders → Pending Approval**.
2. System lists all POs awaiting approval.
3. Approver clicks on a PO to view details: supplier, line items, quantities, costs, total.
4. Approver reviews the PO and selects:
   - **Approve** — PO proceeds to Approved status.
   - **Reject** — PO is declined with a mandatory reason.
   - **Request Changes** — PO is sent back to draft with comments.
5. System updates the PO status.
6. System notifies the PO creator of the decision.

#### Main Flow — Receiving (see also UC-005)
1. After goods arrive, Warehouse Staff navigates to **Purchasing → Purchase Orders → Approved**.
2. Staff selects the PO and clicks **Receive Goods**.
3. Staff enters actual received quantities per line item (see UC-005 for full flow).
4. System creates a GRN and updates inventory.
5. PO transitions to **Fully Received** or **Partially Received**.

#### Exception Flows

**E1 — PO Rejected:**
- PO creator is notified with the rejection reason.
- PO status changes to Rejected; creator can amend and resubmit.

**E2 — PO Cancelled After Approval:**
- Only an Owner or Manager can cancel an approved PO.
- System records the cancellation reason.
- If goods have already partially arrived, partial GRN is finalized first.

#### Postconditions
- PO status is updated to Approved, Rejected, Fully Received, or Partially Received.
- Inventory is updated upon receiving (via UC-005).
- All status changes are audit-logged.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-PUR-02 | POs above threshold require Owner approval |
| BR-PUR-05 | Stock update only upon GRN confirmation |
| BR-PUR-07 | Rejected POs require a mandatory reason |

---

### UC-012: Generate Sales Report

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-012 |
| **Name** | Generate Sales Report |
| **Module** | Reporting & Business Intelligence |
| **Primary Actor(s)** | Store Manager, Data Analyst, Owner |
| **Priority** | High |

#### Preconditions
- Actor is logged in with Store Manager, Data Analyst, or Owner role.
- Sales data exists in the system for the requested period.

#### Main Flow
1. Actor navigates to **Reports → Sales Report**.
2. Actor configures report parameters:
   - **Date Range** (preset: Today, This Week, This Month, Custom)
   - **Group By**: Day / Week / Month / Product / Category / Cashier
   - **Filter By**: Product category, specific product, cashier, payment method
3. Actor clicks **Generate Report**.
4. System queries the sales database with the specified filters.
5. System displays the report containing:
   - **Summary metrics**: Total Revenue, Total Orders, Average Order Value, Total Items Sold
   - **Top Products** by revenue and by quantity
   - **Sales trend chart** (line chart by date)
   - **Payment method breakdown** (pie chart)
   - **Detailed transaction table** (paginated)
6. Actor optionally exports the report (UC-015).

#### Alternative Flows

**A1 — Comparison Mode:**
- Actor selects two date ranges to compare performance (e.g., this month vs. last month).
- System shows side-by-side metrics with percentage change indicators.

#### Exception Flows

**E1 — No Data for Period:**
- System displays: *"No sales data found for the selected period."*

**E2 — Report Takes Too Long:**
- For large date ranges, system shows a loading indicator and processes asynchronously.
- Actor is notified when the report is ready.

#### Postconditions
- Report is displayed on-screen.
- Optionally exported to CSV/Excel (UC-015).

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-RPT-01 | Reports are always generated from committed transaction data |
| BR-RPT-02 | Cashier role cannot access revenue reports; only their own sales summary |
| BR-RPT-03 | Report data reflects the system's configured timezone |

---

### UC-013: Generate Inventory Valuation Report

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-013 |
| **Name** | Generate Inventory Valuation Report |
| **Module** | Reporting & Business Intelligence |
| **Primary Actor(s)** | Data Analyst, Store Manager, Owner |
| **Priority** | Medium |

#### Preconditions
- Actor is logged in with Data Analyst, Store Manager, or Owner role.
- Products exist with valid cost prices in the system.

#### Main Flow
1. Actor navigates to **Reports → Inventory Valuation**.
2. Actor selects the valuation **method**:
   - **Current Snapshot**: Values inventory at the current moment.
   - **As of Date**: Values inventory as it stood at a specified past date.
3. Actor optionally filters by **product category** or **supplier**.
4. Actor clicks **Generate Report**.
5. System calculates for each product:
   - Current quantity on hand
   - Unit cost price
   - **Total value** = quantity × cost price
   - **Retail value** = quantity × selling price
   - **Potential margin** = retail value − cost value
6. System displays:
   - **Total inventory cost value** (grand total)
   - **Total inventory retail value**
   - **Overall potential margin and margin %**
   - Product-level detail table (sortable by value, category, supplier)
7. Actor exports if needed (UC-015).

#### Exception Flows

**E1 — Products with No Cost Price:**
- System lists products with missing cost prices as a warning.
- Those products are excluded from the valuation total; actor is prompted to update them.

**E2 — Historical Date Before System Go-Live:**
- System displays: *"No inventory data available before [go-live date]."*

#### Postconditions
- Valuation report is displayed with accurate totals.
- Products with missing data are flagged for correction.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-INV-03 | Cost price is mandatory for inventory valuation |
| BR-RPT-01 | Reports generated from committed data only |

---

### UC-014: View Dashboard KPIs

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-014 |
| **Name** | View Dashboard KPIs |
| **Module** | Reporting & Business Intelligence |
| **Primary Actor(s)** | Owner, Store Manager, Data Analyst |
| **Priority** | High |

#### Preconditions
- Actor is logged in with Owner, Store Manager, or Data Analyst role.
- At least some transactional data exists in the system.

#### Main Flow
1. Actor logs in; system automatically loads the **Dashboard** as the default landing page.
2. System fetches and renders the KPI widgets:
   - **Today's Revenue** (with comparison to same day last week)
   - **Today's Transactions** count
   - **Average Order Value** (today)
   - **Low-Stock Alerts** count (clickable, links to UC-007)
   - **Pending Purchase Orders** count
   - **Top 5 Products Today** (by revenue)
   - **Recent Transactions** list (last 10)
   - **Hourly Sales Chart** (today's sales by hour)
   - **Monthly Revenue Trend** (last 30 days)
3. Actor can switch the dashboard period: **Today / This Week / This Month**.
4. Each widget is clickable and navigates to the corresponding detailed report.
5. Actor can **customize widget layout** (drag and drop to reorder).

#### Alternative Flows

**A1 — Role-Specific Dashboard:**
- Cashier sees only their own shift summary (transactions, revenue, items sold).
- Warehouse Staff sees only inventory alerts and pending GRNs.

#### Exception Flows

**E1 — No Data Available:**
- Empty state widgets show: *"No data for this period."* with a prompt to start processing transactions.

**E2 — API Latency:**
- Widgets load independently; slow widgets show a spinner while fast ones render immediately.

#### Postconditions
- Dashboard KPIs are displayed and reflect real-time data (within the last refresh interval).
- Actor can navigate to detailed reports from dashboard widgets.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-RPT-04 | Dashboard data refreshes every 5 minutes (configurable) |
| BR-RPT-05 | Dashboard widgets are role-sensitive |

---

### UC-015: Export Data (CSV/Excel)

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-015 |
| **Name** | Export Data (CSV / Excel) |
| **Module** | Reporting & Business Intelligence |
| **Primary Actor(s)** | Data Analyst, Store Manager, Owner |
| **Priority** | Medium |

#### Preconditions
- Actor is logged in with appropriate role (Store Manager, Data Analyst, or Owner).
- A report has been generated or a data view is active.

#### Main Flow
1. Actor generates a report (UC-012, UC-013, or views a data grid).
2. Actor clicks the **Export** button (usually in the report header or toolbar).
3. System displays an export options dialog:
   - **Format**: CSV or Excel (.xlsx)
   - **Data scope**: Current view (filtered) or All data for period
   - **Include charts**: Yes / No (Excel only)
4. Actor selects options and clicks **Export**.
5. System generates the file server-side:
   - For CSV: UTF-8 encoded, comma-delimited.
   - For Excel: Formatted workbook with headers, data rows, and optionally chart sheets.
6. System initiates the **file download** in the browser.
7. Actor saves the file locally.

#### Alternative Flows

**A1 — Scheduled Export:**
- Actor configures a **recurring export** (e.g., daily sales CSV at 11 PM).
- System generates and stores the file, notifying the actor when ready.

#### Exception Flows

**E1 — Export Too Large:**
- If the export exceeds 100,000 rows, system warns the actor and suggests narrowing the date range or applying filters.

**E2 — Server Error During Generation:**
- System displays an error message; actor retries.

#### Postconditions
- File is downloaded to the actor's local device.
- Export event is logged (actor, report type, format, row count, timestamp).

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-RPT-06 | Exports include only data the actor has permission to view |
| BR-RPT-07 | Sensitive financial data exports are logged in the audit trail |

---

### UC-016: Manage Users & Roles

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-016 |
| **Name** | Manage Users & Roles |
| **Module** | System Administration |
| **Primary Actor(s)** | System Administrator, Owner |
| **Priority** | High |

#### Preconditions
- Actor is logged in with System Administrator or Owner role.

#### Main Flow — Create User
1. Actor navigates to **Administration → User Management → Add User**.
2. Actor fills in:
   - **Full Name** (required)
   - **Username** (required; unique)
   - **Email** (required)
   - **Role** (required; selected from: Owner, Store Manager, Cashier, Warehouse Staff, Data Analyst, System Administrator)
   - **Temporary Password** (system-generated or manually set)
   - **Status**: Active / Inactive
3. Actor clicks **Create User**.
4. System creates the user account with the hashed password.
5. System sends (or displays) the **onboarding credentials** for the new user.
6. System records the creation in the audit log.

#### Main Flow — Edit User / Change Role
1. Actor searches for the user by name or username.
2. Actor clicks **Edit**.
3. Actor modifies desired fields (name, email, role, status).
4. Actor clicks **Save Changes**.
5. System updates the record and logs the change with old/new values.

#### Main Flow — Deactivate / Reactivate User
1. Actor locates the user and clicks **Deactivate** (or **Activate**).
2. System sets the account status accordingly.
3. If deactivated, any active sessions for that user are **immediately invalidated**.

#### Alternative Flows

**A1 — Reset Password:**
- Actor clicks **Reset Password** on a user record.
- System generates a new temporary password and displays it to the admin.
- User is required to change password on next login.

**A2 — Unlock Account:**
- Actor clicks **Unlock** on a locked account (locked by BR-SEC-02).
- System clears the failed-attempt counter and re-enables login.

#### Exception Flows

**E1 — Duplicate Username:**
- System displays: *"Username already taken. Please choose another."*

**E2 — Cannot Deactivate Own Account:**
- System prevents an administrator from deactivating their own account.

**E3 — Last Owner Account:**
- System prevents deactivating the last active Owner account to prevent lockout.

#### Postconditions
- User account is created/updated/deactivated as requested.
- Role permissions take effect immediately on next API call.
- All changes are audit-logged.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-SEC-01 | Passwords stored as bcrypt hashes |
| BR-SEC-05 | Permissions enforced at API level per role |
| BR-SEC-06 | Only Owner and System Admin can create/modify user accounts |
| BR-SEC-07 | At least one active Owner account must exist at all times |

---

### UC-017: Configure System Settings

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-017 |
| **Name** | Configure System Settings |
| **Module** | System Administration |
| **Primary Actor(s)** | System Administrator |
| **Priority** | Medium |

#### Preconditions
- Actor is logged in with System Administrator or Owner role.

#### Main Flow
1. Actor navigates to **Administration → System Settings**.
2. System displays the settings panel organized into tabs:
   - **General**: Business name, address, logo, currency, timezone, language.
   - **POS**: Tax rate(s), receipt header/footer, default payment method, barcode format.
   - **Inventory**: Default reorder point, reorder quantity, stock alert interval.
   - **Loyalty Program**: Enable/disable, earning rate, redemption rate, minimum threshold.
   - **Returns Policy**: Return window (days), non-returnable categories, restocking fee %.
   - **Security**: Session timeout, password policy, failed login limit.
   - **Notifications**: Dashboard refresh interval, alert email recipients.
   - **Backup**: Backup schedule, backup retention period, backup storage path.
3. Actor modifies the desired settings.
4. Actor clicks **Save Settings**.
5. System validates all values (e.g., tax rate between 0–100%, positive numeric values).
6. System applies the new settings; some changes take effect immediately, others on next restart.
7. System logs all setting changes in the audit trail with before/after values.

#### Alternative Flows

**A1 — Reset to Defaults:**
- Actor clicks **Reset to Default** on a specific settings group.
- System restores factory defaults for that group after confirmation.

#### Exception Flows

**E1 — Invalid Setting Value:**
- System highlights the invalid field with a descriptive message (e.g., *"Tax rate must be between 0 and 100."*).

**E2 — Conflict Between Settings:**
- System detects incompatible settings (e.g., loyalty enabled but rates set to 0) and warns the actor.

#### Postconditions
- Settings are saved to the database and active immediately (or on restart where noted).
- Audit log records all changed settings.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-SYS-01 | System settings changes are audit-logged |
| BR-SYS-02 | Currency setting affects all monetary displays system-wide |
| BR-SYS-03 | Timezone setting affects all timestamps in reports |

---

### UC-018: Backup & Restore Database

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-018 |
| **Name** | Backup & Restore Database |
| **Module** | System Administration |
| **Primary Actor(s)** | System Administrator |
| **Priority** | High |

#### Preconditions
- Actor is logged in with System Administrator role.
- The system has sufficient disk space for the backup.
- For restore: a valid backup file exists.

#### Main Flow — Manual Backup
1. Actor navigates to **Administration → Backup & Restore**.
2. System displays the backup status: last backup time, backup file list, configured schedule.
3. Actor clicks **Create Backup Now**.
4. System initiates a **PostgreSQL `pg_dump`** operation.
5. System creates a compressed backup file (`.sql.gz`) named with the timestamp.
6. System stores the backup in the configured backup directory.
7. System displays: *"Backup completed successfully. File: backup_YYYYMMDD_HHMMSS.sql.gz"*
8. System logs the backup event.

#### Main Flow — Scheduled Backup
1. The system scheduler triggers at the configured backup time (default: 02:00 AM daily).
2. System performs steps 4–8 automatically.
3. System applies the **retention policy**: deletes backup files older than the configured retention period (default: 30 days).

#### Main Flow — Restore
1. Actor navigates to **Backup & Restore → Restore**.
2. System displays a list of available backup files with timestamps and file sizes.
3. Actor selects the backup file to restore from.
4. System displays a prominent warning: *"Restoring will OVERWRITE all current data. This action cannot be undone."*
5. Actor types **"CONFIRM RESTORE"** in the confirmation field and clicks **Proceed**.
6. System:
    - Puts the application into **maintenance mode** (blocks all user logins).
    - Runs `pg_restore` with the selected backup file.
    - Restarts application services.
    - Exits maintenance mode.
7. System displays restore completion status.
8. Actor verifies that data is as expected.

#### Alternative Flows

**A1 — External Backup Storage:**
- Actor configures an NFS share or S3-compatible path for backup storage.
- System writes backup files to the external location.

#### Exception Flows

**E1 — Backup Fails (Disk Full):**
- System logs the error and sends an in-app alert to the System Administrator.
- System retains the most recent successful backup.

**E2 — Restore File Corrupted:**
- System detects corruption during `pg_restore` and aborts.
- System displays the error log and rolls back to the pre-restore state if possible.

**E3 — Restore While Users Are Active:**
- System detects active sessions and warns: *"[N] users are currently logged in. Proceeding will disconnect them."*

#### Postconditions
- **Backup:** A new backup file exists on disk; backup event is logged.
- **Restore:** Database reflects the state from the selected backup point.
- Both operations are recorded in the system audit log.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-SYS-04 | Automated backups run on the configured schedule (default: daily at 02:00 AM) |
| BR-SYS-05 | Backup files are retained for 30 days (configurable) |
| BR-SYS-06 | Restore operations require explicit text confirmation to prevent accidental data loss |
| BR-SYS-07 | Restore puts the system into maintenance mode to prevent concurrent data writes |

---

### UC-019: View ML Demand Forecast

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-019 |
| **Name** | View ML Demand Forecast |
| **Module** | Machine Learning / Analytics |
| **Primary Actor(s)** | Data Analyst, Owner, Store Manager |
| **Priority** | Medium |

#### Preconditions
- Actor is logged in with Data Analyst, Owner, or Store Manager role.
- Minimum historical sales data exists (at least 60 days of sales records per product for meaningful predictions).
- The ML model has been trained (either automatically or manually triggered).

#### Main Flow
1. Actor navigates to **Analytics → Demand Forecast**.
2. System displays the forecast dashboard.
3. Actor optionally filters by:
   - **Product** or **Category**
   - **Forecast horizon**: Next 7 / 14 / 30 days
4. Actor clicks **View Forecast**.
5. System retrieves the latest forecast results from the ML pipeline (pre-computed).
6. System displays for each product:
   - **Predicted demand** (units) for each forecast day
   - **Confidence interval** (upper/lower bounds)
   - **Historical vs. Predicted** chart (time-series line chart)
   - **Suggested Reorder Quantity** based on forecast + current stock + lead time
7. Actor can click **Create PO** next to a product to initiate a purchase order pre-filled with the suggested quantity (links to UC-010).
8. Actor can download the forecast data (links to UC-015).

#### Alternative Flows

**A1 — Trigger Model Retrain:**
- Actor (Data Analyst only) clicks **Retrain Model**.
- System queues the ML training job in the background.
- Actor is notified when retraining completes.

**A2 — Seasonal Override:**
- Actor manually applies a seasonal multiplier (e.g., +30% for a holiday week).
- System adjusts the displayed forecast accordingly.

#### Exception Flows

**E1 — Insufficient Data:**
- For products with fewer than 60 days of sales history, system displays: *"Not enough data to generate a reliable forecast. Continue recording sales."*

**E2 — Model Not Yet Trained:**
- System displays: *"Demand forecast model has not been trained yet. Please trigger the first training run."*

**E3 — Stale Forecast:**
- If the forecast is more than 7 days old without retraining, system displays a warning badge.

#### Postconditions
- Forecast data is displayed.
- Actor can use forecast to inform purchasing decisions.
- Suggested reorder quantities are linked to PO creation.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-ML-01 | Forecast model uses LightGBM/XGBoost on historical sales time-series data |
| BR-ML-02 | Model retrains automatically on a weekly schedule (configurable) |
| BR-ML-03 | Forecast results are stored and versioned; each retrain creates a new model version |
| BR-ML-04 | Minimum 60 days of sales data required per product for forecast generation |

---

### UC-020: View Customer Segmentation

| Field | Detail |
|-------|--------|
| **Use Case ID** | UC-020 |
| **Name** | View Customer Segmentation |
| **Module** | Machine Learning / Analytics |
| **Primary Actor(s)** | Data Analyst, Owner |
| **Priority** | Low |

#### Preconditions
- Actor is logged in with Data Analyst or Owner role.
- Customer profiles exist with associated purchase history.
- Minimum of 50 customers with at least 2 purchases each for meaningful segmentation.
- Segmentation model has been run.

#### Main Flow
1. Actor navigates to **Analytics → Customer Segmentation**.
2. System displays the segmentation overview dashboard.
3. System shows the **RFM Analysis** (Recency, Frequency, Monetary) segments:
   - **Champions** — bought recently, buy often, spent most
   - **Loyal Customers** — buy regularly, responsive to promotions
   - **Potential Loyalists** — recent customers with moderate frequency
   - **At-Risk Customers** — bought frequently but long ago
   - **Lost Customers** — haven't purchased in a long time
4. System displays for each segment:
   - **Customer count** and **% of total**
   - **Average Revenue**, **Average Frequency**, **Average Recency**
   - **Segment trend** (growing / shrinking vs. last period)
5. Actor clicks on a segment to see the **customer list** within that segment.
6. Actor can drill into individual customer profiles from the list.
7. Actor can export the segment list (links to UC-015).

#### Alternative Flows

**A1 — Trigger Segmentation Re-run:**
- Actor (Data Analyst) clicks **Re-run Segmentation**.
- System queues the clustering job.
- Actor is notified when complete.

**A2 — Custom Segment Filter:**
- Actor applies custom filters (e.g., by geography, product category preference) to explore sub-segments.

#### Exception Flows

**E1 — Insufficient Customer Data:**
- System displays: *"Not enough customer data for segmentation. At least 50 customers with 2+ purchases required."*

**E2 — Segmentation Not Run:**
- System displays: *"Customer segmentation has not been run yet. Click 'Run Segmentation' to begin."*

#### Postconditions
- Segmentation results are displayed with customer lists per segment.
- Actor can use segment insights to design promotions, loyalty campaigns, and re-engagement strategies.
- Segment data can be exported for use in external email or marketing tools.

#### Business Rules Referenced
| Rule ID | Description |
|---------|-------------|
| BR-ML-05 | Segmentation uses RFM analysis with K-means clustering |
| BR-ML-06 | Segmentation re-runs automatically on a monthly schedule |
| BR-ML-07 | Customer data used for segmentation is processed locally; no external transmission |
| BR-ML-08 | Minimum 50 active customers required for the segmentation model |

---

## 6. Business Rules Reference

This section consolidates all business rules referenced across the use cases.

### Security Rules (BR-SEC)

| Rule ID | Description |
|---------|-------------|
| BR-SEC-01 | Passwords must be hashed using bcrypt (cost factor ≥ 12); plain-text passwords are never stored |
| BR-SEC-02 | Account locked for 15 minutes after 5 consecutive failed login attempts |
| BR-SEC-03 | All authentication events (success and failure) must be recorded in the audit log |
| BR-SEC-04 | JWT access tokens expire after 15 minutes; refresh tokens expire after 7 days |
| BR-SEC-05 | Permissions are enforced at the FastAPI route/dependency level for every request |
| BR-SEC-06 | Only Owner and System Administrator roles can create or modify user accounts |
| BR-SEC-07 | At least one active Owner account must exist in the system at all times |

### Sales Rules (BR-SALES)

| Rule ID | Description |
|---------|-------------|
| BR-SALES-01 | Tax is applied per product category based on the system-configured tax rate |
| BR-SALES-02 | Maximum discount thresholds: Cashier 5%, Store Manager 20%, Owner unlimited |
| BR-SALES-03 | A sale cannot be completed with an empty cart |
| BR-SALES-04 | Stock deduction and sale creation occur in a single atomic database transaction |
| BR-SALES-05 | Receipt numbers follow the format `RCP-YYYYMMDD-NNNN` and are unique |

### Returns Rules (BR-RET)

| Rule ID | Description |
|---------|-------------|
| BR-RET-01 | Returns accepted within 30 days of purchase (configurable in system settings) |
| BR-RET-02 | Certain product categories may be marked non-returnable |
| BR-RET-03 | A restocking fee of up to 10% may be applied (configurable per category) |
| BR-RET-04 | Cashiers process standard returns; Manager approval required for policy exceptions |

### Inventory Rules (BR-INV)

| Rule ID | Description |
|---------|-------------|
| BR-INV-01 | Product SKU must be unique across all products in the system |
| BR-INV-02 | Selling price must be a positive value greater than zero |
| BR-INV-03 | Cost price must be a positive value greater than zero |
| BR-INV-04 | Low-stock alert fires when current_stock ≤ reorder_point |
| BR-INV-05 | Price changes are captured in the product audit log |
| BR-INV-06 | Every stock movement creates an immutable inventory transaction record |
| BR-INV-07 | Stock quantity cannot be set below zero via any operation |
| BR-INV-08 | Stock reductions of more than 20 units via manual adjustment require Store Manager role |
| BR-INV-09 | Duplicate low-stock alerts for the same product are suppressed until resolved |
| BR-INV-10 | Zero-stock alerts are escalated to Critical priority |

### CRM Rules (BR-CRM)

| Rule ID | Description |
|---------|-------------|
| BR-CRM-01 | Phone number is the unique identifier for customer records |
| BR-CRM-02 | Customer data is stored locally; no external CRM synchronization in Phase 1 |
| BR-CRM-03 | Customer records are soft-deleted (marked inactive) to preserve purchase history |
| BR-CRM-04 | Loyalty points earning rate: 1 point per $10 spent (configurable) |
| BR-CRM-05 | Loyalty points redemption rate: 100 points = $5 discount (configurable) |
| BR-CRM-06 | Minimum redeemable threshold: 100 points (configurable) |
| BR-CRM-07 | Loyalty points earned on a purchase are reversed proportionally on item returns |

### Purchasing Rules (BR-PUR)

| Rule ID | Description |
|---------|-------------|
| BR-PUR-01 | A Purchase Order must have at least one line item to be submitted |
| BR-PUR-02 | POs exceeding a configurable total threshold require Owner-level approval |
| BR-PUR-03 | PO numbers are auto-generated in format `PO-YYYYMMDD-NNNN` and are unique |
| BR-PUR-04 | Submitted POs cannot be edited; they must be cancelled and recreated |
| BR-PUR-05 | Inventory is updated only upon GRN confirmation, not PO approval |
| BR-PUR-06 | Over-deliveries exceeding 10% of ordered quantity require manager approval |
| BR-PUR-07 | Rejected Purchase Orders require a mandatory rejection reason |

### Reporting Rules (BR-RPT)

| Rule ID | Description |
|---------|-------------|
| BR-RPT-01 | Reports are generated from committed (finalized) transaction data only |
| BR-RPT-02 | Cashier role may only view their own sales summary, not store-wide revenue |
| BR-RPT-03 | Report timestamps reflect the system-configured timezone |
| BR-RPT-04 | Dashboard KPI data refreshes every 5 minutes (configurable) |
| BR-RPT-05 | Dashboard widgets displayed are sensitive to the actor's role |
| BR-RPT-06 | Exported data includes only records the exporting actor has permission to view |
| BR-RPT-07 | Financial data exports are logged in the system audit trail |

### System Administration Rules (BR-SYS)

| Rule ID | Description |
|---------|-------------|
| BR-SYS-01 | All system settings changes are recorded in the audit log with before/after values |
| BR-SYS-02 | Currency setting affects all monetary values displayed system-wide |
| BR-SYS-03 | Timezone setting affects all timestamps in reports and audit logs |
| BR-SYS-04 | Automated database backups run on the configured schedule (default: daily 02:00 AM) |
| BR-SYS-05 | Backup files are retained for 30 days by default (configurable) |
| BR-SYS-06 | Database restore operations require explicit text confirmation (`CONFIRM RESTORE`) |
| BR-SYS-07 | Restore operations activate maintenance mode to prevent concurrent data writes |

### Machine Learning Rules (BR-ML)

| Rule ID | Description |
|---------|-------------|
| BR-ML-01 | Demand forecast uses LightGBM or XGBoost on historical sales time-series data |
| BR-ML-02 | Forecast model retrains automatically on a weekly schedule (configurable) |
| BR-ML-03 | Forecast results are versioned; each retrain creates a new named model version |
| BR-ML-04 | Minimum 60 days of product sales history required for demand forecast generation |
| BR-ML-05 | Customer segmentation uses RFM analysis with K-means clustering |
| BR-ML-06 | Segmentation re-runs automatically on a monthly schedule |
| BR-ML-07 | All ML processing is performed locally; no customer data leaves the system |
| BR-ML-08 | Minimum 50 customers with 2+ purchases required for segmentation model |

---

*End of Document — Retail Intelligence Platform Use Cases v1.0*
