# Software Requirements Specification (SRS)
## RETAILCORE — Enterprise Retail Intelligence — Phase 1

| Field | Value |
|---|---|
| Document ID | SRS-RETAILCORE-001 |
| Version | 1.0.0 |
| Status | Draft |
| Date | 2026-11-24 |
| Author | Software Engineering Team |
| Reviewed By | — |
| Approved By | — |
| Related Document | BRD-RETAILCORE-001 |

---

## Table of Contents

1. [Introduction](#1-introduction)
2. [Definitions, Acronyms, and Abbreviations](#2-definitions-acronyms-and-abbreviations)
3. [System Overview](#3-system-overview)
4. [Functional Requirements](#4-functional-requirements)
   - 4.1 [Authentication & RBAC](#41-authentication--rbac)
   - 4.2 [Point of Sale (POS) & Sales](#42-point-of-sale-pos--sales)
   - 4.3 [Inventory & Stock Management](#43-inventory--stock-management)
   - 4.4 [Customer & CRM](#44-customer--crm)
   - 4.5 [Supplier & Purchasing](#45-supplier--purchasing)
   - 4.6 [Reporting & Dashboard](#46-reporting--dashboard)
   - 4.7 [Data Export & Integration](#47-data-export--integration)
   - 4.8 [ML/AI Features](#48-mlai-features)
   - 4.9 [System Administration](#49-system-administration)
5. [Non-Functional Requirements](#5-non-functional-requirements)
6. [System Interfaces](#6-system-interfaces)
7. [Data Requirements](#7-data-requirements)

---

## 1. Introduction

### 1.1 Purpose

This Software Requirements Specification (SRS) defines the complete functional and non-functional requirements for **RETAILCORE — Enterprise Retail Intelligence, Phase 1**. It is intended for use by:

- Software development engineers implementing the system
- QA engineers designing test cases and acceptance criteria
- System architects validating technical design decisions
- Project managers tracking scope and delivery
- Business stakeholders verifying that requirements match business intent

This document is derived from and must be read in conjunction with the Business Requirements Document **BRD-RETAILCORE-001**.

### 1.2 Scope

RETAILCORE Phase 1 encompasses:

- A **React + TypeScript** single-page application (SPA) serving as the primary user interface, accessible via modern web browsers
- A **Python + FastAPI** RESTful backend providing all business logic and data access
- A **PostgreSQL** relational database as the system of record, managed via **SQLAlchemy ORM** and **Alembic** migrations
- **ML/AI analytics** layer powered by Pandas, NumPy, scikit-learn, LightGBM, and XGBoost, running entirely on-premises
- **Docker Compose** orchestration for deployment on Linux or Windows Server hosts

**In-Scope Modules:** Authentication & RBAC, POS & Sales, Inventory & Stock Management, Customer & CRM, Supplier & Purchasing, Reporting & BI, Data Export, ML/AI Analytics, System Administration.

**Out-of-Scope:** As defined in BRD-RETAILCORE-001 Section 7 (multi-store, e-commerce, payroll, cloud sync, etc.).

### 1.3 Document Conventions

- **FR-XXX** — Functional Requirement identifier
- **NFR-XXX** — Non-Functional Requirement identifier
- **Priority levels:** `MUST` (mandatory), `SHOULD` (high value, deliver in Phase 1 if feasible), `COULD` (nice-to-have)
- **Role abbreviations:** OWN = Owner, MGR = Manager, CSH = Cashier, WHS = Warehouse Staff, ANA = Analyst, ADM = System Admin

---

## 2. Definitions, Acronyms, and Abbreviations

| Term / Acronym | Definition |
|---|---|
| **API** | Application Programming Interface |
| **RBAC** | Role-Based Access Control — a security model where user permissions are assigned via roles |
| **POS** | Point of Sale — the system and interface used to process retail sales transactions |
| **SKU** | Stock Keeping Unit — a unique identifier for a product variant |
| **UPC / EAN** | Universal Product Code / European Article Number — barcode standards |
| **GRN** | Goods Received Note — a record confirming goods have been received against a purchase order |
| **PO** | Purchase Order — a formal document sent to a supplier requesting goods |
| **COGS** | Cost of Goods Sold — the direct cost of products sold in a period |
| **CRM** | Customer Relationship Management |
| **BI** | Business Intelligence — reporting and analytics that support decisions |
| **ML** | Machine Learning |
| **SPA** | Single-Page Application — a web app that dynamically updates the page without full reloads |
| **ORM** | Object-Relational Mapper — SQLAlchemy maps Python classes to database tables |
| **JWT** | JSON Web Token — a compact token format used for authentication |
| **HTTPS** | HyperText Transfer Protocol Secure |
| **p95** | 95th percentile latency — 95% of requests complete within this time |
| **SLA** | Service Level Agreement |
| **ROP** | Reorder Point — the stock level that triggers a reorder alert |
| **AR / AP** | Accounts Receivable / Accounts Payable |
| **PII** | Personally Identifiable Information |
| **GDPR** | General Data Protection Regulation |
| **CSV** | Comma-Separated Values |
| **FIFO / FEFO** | First In First Out / First Expired First Out — stock valuation / rotation methods |
| **LightGBM / XGBoost** | Gradient boosting ML frameworks used for demand forecasting |
| **Alembic** | Database schema migration tool for SQLAlchemy |
| **Docker Compose** | A tool for defining and running multi-container Docker applications |
| **FastAPI** | A modern, high-performance Python web framework for building APIs |

---

## 3. System Overview

### 3.1 Architecture Summary

RETAILCORE follows a **layered, service-oriented architecture** deployed as a set of Docker Compose services:

```
┌─────────────────────────────────────────────────────────────────┐
│                        CLIENT LAYER                             │
│          React + TypeScript SPA (Browser)                       │
│          Served via Nginx reverse proxy (HTTPS)                 │
└─────────────────────┬───────────────────────────────────────────┘
                      │ HTTPS/REST (JSON)
┌─────────────────────▼───────────────────────────────────────────┐
│                     API LAYER                                   │
│            Python 3.11+ / FastAPI                               │
│    - Auth (JWT)    - POS     - Inventory                        │
│    - CRM           - Purchasing  - Reporting                    │
│    - Admin         - ML Inference Service                       │
└──────────────┬──────────────────┬──────────────────────────────┘
               │ SQLAlchemy ORM   │ Pandas/Numpy/sklearn
┌──────────────▼──────┐  ┌───────▼──────────────────────────────┐
│   PostgreSQL DB     │  │       ML Pipeline Service             │
│   (Primary Store)   │  │   (LightGBM / XGBoost / sklearn)      │
│   Alembic Migrations│  │   Scheduled batch jobs                │
└─────────────────────┘  └──────────────────────────────────────┘
```

### 3.2 Docker Compose Services

| Service | Image / Technology | Purpose |
|---|---|---|
| `frontend` | Node 20 / Nginx | Serve compiled React SPA; reverse proxy to API |
| `api` | Python 3.11 + FastAPI + Uvicorn | Business logic and REST endpoints |
| `db` | PostgreSQL 16 | Relational data store |
| `ml-worker` | Python 3.11 + scikit-learn/LightGBM | Batch ML training and inference jobs |
| `redis` *(optional)* | Redis 7 | Caching and background task queue (Celery) |

### 3.3 Key Design Principles

1. **Local-first / Offline-capable POS** — POS transactions should be processable even if the ML worker is unavailable
2. **Data sovereignty** — No outbound network calls to external services by default
3. **Modularity** — Each business domain is encapsulated in its own API router and database schema namespace
4. **Auditability** — All state-changing operations produce an audit log entry
5. **Incremental ML** — ML models are retrained on a schedule; real-time inference uses the latest available model artifact

---

## 4. Functional Requirements

> Requirements marked `MUST` are mandatory for Phase 1 acceptance. `SHOULD` are strongly desired. `COULD` are deferred to Phase 2 if capacity is constrained.

---

### 4.1 Authentication & RBAC

| ID | Requirement | Priority | Roles |
|---|---|---|---|
| FR-001 | The system MUST provide username/password-based authentication. Passwords MUST be hashed using bcrypt (minimum work factor 12). | MUST | All |
| FR-002 | The system MUST issue a signed JWT access token (expiry: 15 minutes) and a refresh token (expiry: 7 days) upon successful login. | MUST | All |
| FR-003 | The system MUST define the following roles: **Owner, Manager, Cashier, Warehouse Staff, Data Analyst, System Admin**. | MUST | ADM |
| FR-004 | The system MUST enforce role-based access control on all API endpoints. Attempts to access unauthorized endpoints MUST return HTTP 403. | MUST | All |
| FR-005 | The system MUST support per-role permission configuration for key actions (e.g., maximum discount percentage, return approval limit). | MUST | OWN, ADM |
| FR-006 | The system MUST log every login attempt (success and failure) with timestamp, username, and IP address. | MUST | ADM |
| FR-007 | The system MUST lock a user account after 5 consecutive failed login attempts; unlocking requires Admin action. | MUST | ADM |
| FR-008 | The system SHOULD support session invalidation (force logout) by a System Admin. | SHOULD | ADM |
| FR-009 | The system MUST allow Admin to create, deactivate, and edit user accounts without deleting their historical audit data. | MUST | ADM |
| FR-010 | All API endpoints MUST require a valid JWT (except the `/auth/login` and `/health` endpoints). | MUST | All |

---

### 4.2 Point of Sale (POS) & Sales

| ID | Requirement | Priority | Roles |
|---|---|---|---|
| FR-011 | The POS interface MUST support product lookup by barcode scan (keyboard-wedge input) and by name/SKU text search. | MUST | CSH |
| FR-012 | The system MUST display product name, unit price, available stock, and applicable tax on the POS screen for each scanned item. | MUST | CSH |
| FR-013 | The system MUST support adding multiple line items to a single transaction, with quantity editing and line item removal. | MUST | CSH |
| FR-014 | The system MUST support payment methods: **Cash** (with change calculation), **Card** (manual entry of amount tendered), and **Split Payment** (multiple methods on one transaction). | MUST | CSH |
| FR-015 | The system MUST apply item-level discounts (percentage or fixed amount) subject to the role-defined maximum discount limit. | MUST | CSH, MGR |
| FR-016 | The system MUST support promotional code redemption at the transaction level. Codes must be validated for expiry date, usage limit, and minimum cart value. | MUST | CSH |
| FR-017 | The system MUST optionally link a sales transaction to a registered customer profile; transactions may also be recorded as "walk-in" (no profile). | MUST | CSH |
| FR-018 | Upon transaction confirmation, the system MUST: (a) decrement stock for all sold items, (b) accrue loyalty points if a customer is linked, (c) generate a printable/displayable receipt with transaction ID, items, taxes, discounts, and payment details. | MUST | CSH |
| FR-019 | The system MUST support POS session management: opening a session (start float), and closing a session (Z-report with expected vs. actual cash totals). | MUST | CSH, MGR |
| FR-020 | The system MUST allow a Cashier to initiate a return/refund from the POS, referencing the original transaction number. | MUST | CSH |
| FR-021 | The system MUST prevent stock from going negative on a sale unless the store configuration has backorders enabled. The POS MUST display a clear warning if stock is insufficient. | MUST | CSH |
| FR-022 | The system SHOULD support a "hold transaction" feature to park a partially-entered transaction and resume it later in the same POS session. | SHOULD | CSH |
| FR-023 | The system MUST maintain a complete, immutable sales transaction log. Transactions cannot be deleted; voids are recorded as offsetting entries. | MUST | MGR, OWN |

---

### 4.3 Inventory & Stock Management

| ID | Requirement | Priority | Roles |
|---|---|---|---|
| FR-024 | The system MUST maintain a product catalog with the following attributes per product: SKU, name, description, category, unit of measure, barcode(s), cost price, selling price, tax rate, reorder point, reorder quantity, supplier (default), and active/inactive status. | MUST | MGR, WHS |
| FR-025 | The system MUST track real-time stock on hand (SOH) for each product. SOH MUST be updated immediately upon: sale, return, GRN confirmation, or inventory adjustment. | MUST | All |
| FR-026 | The system MUST generate a low-stock alert (visible on the dashboard and notification area) when SOH ≤ reorder point for a product. | MUST | MGR, OWN |
| FR-027 | The system MUST support inventory adjustments with mandatory selection of a reason code from: Damaged, Expired, Theft, Count Correction, Supplier Error, Write-off. Adjustments above a configurable threshold MUST require Manager/Owner approval. | MUST | WHS, MGR |
| FR-028 | The system MUST support stock-take (physical inventory count) sessions: initiate, record counts per product, generate variance report (system vs. counted), and post approved adjustments in bulk. | MUST | WHS, MGR |
| FR-029 | The system MUST support product categorization in a two-level hierarchy (Category → Sub-category). | MUST | MGR |
| FR-030 | The system MUST support bulk product import via CSV template (fields: SKU, name, category, cost price, selling price, barcode, reorder point). | MUST | ADM, MGR |
| FR-031 | The system SHOULD support FIFO-based cost of goods sold calculation for inventory valuation reporting. | SHOULD | ANA |
| FR-032 | The system MUST provide a product search/filter interface with filters: category, supplier, stock status (in-stock / low-stock / out-of-stock), active status. | MUST | WHS, MGR |

---

### 4.4 Customer & CRM

| ID | Requirement | Priority | Roles |
|---|---|---|---|
| FR-033 | The system MUST allow creation of customer records with the following fields: first name, last name, phone number (unique), email address, date of birth (optional), address (optional), registration date, and notes. | MUST | CSH, MGR |
| FR-034 | The system MUST detect and prevent duplicate customer records based on phone number and/or email address. | MUST | CSH, MGR |
| FR-035 | The system MUST maintain a full purchase history per customer, accessible by Manager and Owner. Cashiers may view the customer's total spend and points balance. | MUST | CSH, MGR, OWN |
| FR-036 | The system MUST implement a configurable loyalty points program: accrual rate (points per currency unit), minimum redemption balance, redemption value (points per currency unit). | MUST | MGR, OWN |
| FR-037 | The system MUST display a customer's current loyalty points balance on the POS during transaction entry. | MUST | CSH |
| FR-038 | The system MUST allow loyalty points redemption during a POS transaction, applying a discount equivalent to the redeemed points' cash value. | MUST | CSH |
| FR-039 | The system SHOULD support customer segmentation based on purchase frequency and total spend (RFM model — Recency, Frequency, Monetary), viewable in the reporting module. | SHOULD | ANA, MGR |
| FR-040 | The system MUST NOT transmit any customer PII to external services. All customer data remains within the local server environment. | MUST | All |

---

### 4.5 Supplier & Purchasing

| ID | Requirement | Priority | Roles |
|---|---|---|---|
| FR-041 | The system MUST maintain a supplier directory with: supplier name, contact name, phone, email, address, payment terms (net days), and active status. | MUST | MGR |
| FR-042 | The system MUST allow creation of Purchase Orders (POs) with: supplier reference, PO date, expected delivery date, and one or more line items (product, ordered quantity, agreed unit cost). | MUST | MGR, OWN |
| FR-043 | The system MUST enforce a PO approval workflow: POs above a configurable value threshold are set to "Pending Approval" status and require Manager or Owner action before being marked "Approved". | MUST | MGR, OWN |
| FR-044 | The system MUST support PO status lifecycle: Draft → Pending Approval → Approved → Partially Received → Fully Received → Closed / Cancelled. | MUST | MGR, WHS |
| FR-045 | The system MUST generate a PDF export of an approved PO, formatted for email to the supplier. | MUST | MGR |
| FR-046 | The system MUST support Goods Received Note (GRN) creation against an open PO: select PO, enter received quantities per line item (may differ from ordered), and add a discrepancy note if needed. | MUST | WHS |
| FR-047 | Upon GRN confirmation, the system MUST automatically increment stock on hand for all received products by the confirmed quantities. | MUST | WHS |
| FR-048 | The system MUST flag GRN lines where received quantity differs from ordered quantity and require a discrepancy reason. These are visible to the Manager for follow-up. | MUST | MGR |
| FR-049 | The system MUST track supplier payment status per PO (Unpaid, Partially Paid, Paid) and display an Accounts Payable aging summary. | SHOULD | MGR, OWN |
| FR-050 | The system SHOULD provide a supplier performance report: average lead time, fill rate (ordered vs. received), and pricing accuracy per supplier. | SHOULD | MGR, ANA |

---

### 4.6 Reporting & Dashboard

| ID | Requirement | Priority | Roles |
|---|---|---|---|
| FR-051 | The system MUST provide an **Executive Dashboard** visible to Owner and Manager immediately upon login, displaying: total sales today, total revenue today, gross profit margin (today), top 5 selling products (by revenue), active low-stock alerts, and pending PO approvals. | MUST | OWN, MGR |
| FR-052 | The system MUST provide a **Sales Summary Report** filterable by date range, product category, and cashier, showing: total transactions, total revenue, total discounts, total tax collected, net revenue, and average transaction value. | MUST | MGR, OWN, ANA |
| FR-053 | The system MUST provide a **Product Performance Report** showing per-product: units sold, revenue, gross profit, gross margin %, return rate, and current SOH. | MUST | MGR, OWN, ANA |
| FR-054 | The system MUST provide an **Inventory Valuation Report** showing: total SKUs, total units on hand, total cost value, total retail value, and potential gross profit. | MUST | OWN, ANA |
| FR-055 | The system MUST provide a **Stock Movement Report** per product: all in and out events (sales, returns, GRNs, adjustments) over a selected date range. | MUST | WHS, MGR |
| FR-056 | The system MUST provide a **Purchase Order Report** showing: open POs by supplier, total value on order, overdue POs (expected delivery date passed), and purchase history by date range. | MUST | MGR, OWN |
| FR-057 | The system MUST provide a **Customer Report** showing: total registered customers, new customers in period, top customers by spend, and RFM segment distribution. | SHOULD | MGR, OWN, ANA |
| FR-058 | The system MUST provide a **POS Session / Cash Management Report**: daily Z-reports per cashier session showing opening float, cash sales, cash collected, expected close, and actual close. | MUST | MGR |
| FR-059 | The system SHOULD provide an interactive chart library in the dashboard (line charts for sales trend, bar charts for product comparison, pie/donut for category mix). | SHOULD | All |
| FR-060 | All reports MUST support date range filtering and CSV/Excel export. | MUST | MGR, OWN, ANA |

---

### 4.7 Data Export & Integration

| ID | Requirement | Priority | Roles |
|---|---|---|---|
| FR-061 | The system MUST support CSV export for: sales transactions, product catalog, inventory movements, customer list, purchase orders, and GRNs. | MUST | MGR, ANA, ADM |
| FR-062 | The system MUST support Excel (.xlsx) export for all reports in the Reporting module. | MUST | MGR, ANA |
| FR-063 | The system MUST support PDF export for: individual sales receipts, purchase orders, inventory count variance reports, and GRNs. | MUST | CSH, MGR |
| FR-064 | The system MUST provide a RESTful API with OpenAPI 3.0 documentation (auto-generated by FastAPI) so that future integrations or custom scripts can interact with the platform. | MUST | ADM, ANA |
| FR-065 | The system SHOULD provide a bulk product import endpoint and UI for CSV-formatted product data. | SHOULD | ADM, MGR |
| FR-066 | The system COULD expose a webhook configuration interface for future integrations (e.g., notify an external system on low-stock event). | COULD | ADM |

---

### 4.8 ML/AI Features

| ID | Requirement | Priority | Roles |
|---|---|---|---|
| FR-067 | The system MUST implement a **Demand Forecasting** model that predicts expected sales quantity per product for a configurable future horizon (default: 7 and 30 days) based on historical sales data. Model algorithm: LightGBM or XGBoost. | MUST | MGR, ANA |
| FR-068 | The system MUST display demand forecasts alongside current SOH and reorder point to generate **ML-assisted reorder recommendations** (suggested order quantity and urgency). | MUST | MGR |
| FR-069 | The system MUST implement an **Anomaly Detection** module that flags unusual sales patterns (e.g., sudden spike or drop in a product's sales) and unusual inventory movements (potential theft/shrink). Algorithm: Isolation Forest or statistical z-score. | MUST | MGR, OWN, ANA |
| FR-070 | The system MUST implement **Customer Segmentation** using an RFM (Recency, Frequency, Monetary) scoring model, assigning each customer to a segment (e.g., Champions, Loyal, At Risk, Lost). | SHOULD | MGR, ANA |
| FR-071 | The system SHOULD implement a **Product Affinity / Market Basket Analysis** that identifies frequently co-purchased product pairs or sets, enabling bundling or cross-sell recommendations. Algorithm: Apriori or FP-Growth (via MLxtend). | SHOULD | ANA, MGR |
| FR-072 | ML models MUST be retrained on a configurable schedule (default: nightly) using the latest available sales and inventory data. | MUST | ADM |
| FR-073 | Each ML prediction visible to users MUST display a **confidence score or uncertainty indicator** to prevent over-reliance on low-confidence predictions. | MUST | MGR, ANA |
| FR-074 | The system MUST fall back to **rule-based reorder triggers** (reorder point) when ML model artifacts are unavailable or model confidence is below a threshold (configurable, default: 60%). | MUST | System |
| FR-075 | ML model training MUST be performed by the `ml-worker` service and MUST NOT block the API service. Training jobs run as background tasks. | MUST | ADM |
| FR-076 | The system SHOULD provide a **Model Performance Dashboard** for Data Analysts, showing: model training date, mean absolute error (MAE), root mean squared error (RMSE), and feature importance for the demand forecast model. | SHOULD | ANA |

---

### 4.9 System Administration

| ID | Requirement | Priority | Roles |
|---|---|---|---|
| FR-077 | The system MUST provide a System Admin interface for: user account management (create, edit, deactivate, role assignment), store configuration (name, address, currency, tax rate, logo), and backup management. | MUST | ADM |
| FR-078 | The system MUST provide a **Store Configuration** panel where Owner/Admin can set: store name, address, phone, logo, currency symbol, default tax rate, loyalty program settings, and discount limits per role. | MUST | OWN, ADM |
| FR-079 | The system MUST implement an **Audit Log** that records every state-changing API operation (create, update, delete, approve) with: timestamp, user ID, role, action, affected resource, and before/after values (JSON diff). | MUST | ADM, OWN |
| FR-080 | The system MUST support automated database backups on a configurable schedule (default: nightly). Backup files MUST be stored in a configured local path. Backup success/failure MUST be logged and alerted on failure. | MUST | ADM |
| FR-081 | The system MUST provide a manual backup trigger and a restore wizard (restore from a selected backup file) in the Admin UI. | MUST | ADM |
| FR-082 | The system MUST expose a `/health` API endpoint returning system status (API, DB connectivity, ML worker status, disk space, last backup timestamp) for monitoring use. | MUST | ADM |
| FR-083 | The system SHOULD provide an in-app notification center that surfaces: low-stock alerts, pending PO approvals, ML anomaly detections, failed backup alerts, and account lockouts. | SHOULD | ADM, MGR, OWN |
| FR-084 | The system MUST support Alembic-based schema migration, executable with a single command on deployment/upgrade, with rollback capability. | MUST | ADM |

---

## 5. Non-Functional Requirements

### 5.1 Performance

| ID | Requirement | Metric | Priority |
|---|---|---|---|
| NFR-P-01 | Page load time for all primary views (POS, Dashboard, Inventory) | ≤ 2 seconds (Time to Interactive) on recommended hardware | MUST |
| NFR-P-02 | API response time (95th percentile) for all read endpoints | ≤ 500 ms under nominal load | MUST |
| NFR-P-03 | API response time for transaction write endpoints (sale, GRN confirm) | ≤ 1 second p95 | MUST |
| NFR-P-04 | Concurrent user capacity without performance degradation | ≥ 50 simultaneous active users | MUST |
| NFR-P-05 | POS barcode scan to price display time | ≤ 300 ms | MUST |
| NFR-P-06 | Report generation time for standard date ranges (≤ 90 days) | ≤ 10 seconds | MUST |
| NFR-P-07 | ML demand forecast API response (inference only, model pre-loaded) | ≤ 2 seconds p95 | SHOULD |

**Recommended Minimum Hardware:**

| Component | Specification |
|---|---|
| CPU | 4-core x86-64 (e.g., Intel Core i5 or AMD Ryzen 5) |
| RAM | 8 GB (16 GB recommended for ML workloads) |
| Storage | 100 GB SSD (NVMe preferred) |
| Network | 100 Mbps LAN |
| OS | Ubuntu 22.04 LTS or Windows Server 2019+ |

---

### 5.2 Security

| ID | Requirement | Priority |
|---|---|---|
| NFR-S-01 | All HTTP traffic MUST be served over HTTPS. The Nginx reverse proxy MUST enforce TLS (minimum TLS 1.2). Self-signed certificates are acceptable for local deployments; a Let's Encrypt option SHOULD be documented. | MUST |
| NFR-S-02 | Passwords MUST be hashed using bcrypt with a minimum work factor of 12. Plaintext passwords MUST NEVER be stored or logged. | MUST |
| NFR-S-03 | JWT tokens MUST be signed using HS256 or RS256 with a secret/key ≥ 256 bits in length. The secret MUST be configurable via environment variable. | MUST |
| NFR-S-04 | All API endpoints (except `/auth/login` and `/health`) MUST require a valid JWT access token. | MUST |
| NFR-S-05 | Role-Based Access Control MUST be enforced server-side on every protected endpoint; front-end role checks are UI-only and MUST NOT be the sole enforcement mechanism. | MUST |
| NFR-S-06 | The audit log (FR-079) MUST be append-only. Audit log records MUST NOT be editable or deletable through the application interface, even by System Admin. | MUST |
| NFR-S-07 | All database credentials, API secrets, and ML signing keys MUST be passed via environment variables or Docker secrets; they MUST NOT be hard-coded in source code or committed to version control. | MUST |
| NFR-S-08 | The system MUST implement SQL injection prevention (via SQLAlchemy ORM parameterized queries) and input validation (via Pydantic models on all API request bodies). | MUST |
| NFR-S-09 | CORS policy MUST be configured to allow requests only from the configured frontend origin (not wildcard `*` in production). | MUST |
| NFR-S-10 | Account lockout (FR-007) MUST be enforced: 5 failed attempts results in a locked account requiring Admin unlock. | MUST |
| NFR-S-11 | Customer PII fields MUST NOT appear in application logs. Log sanitization MUST mask or omit phone numbers, email addresses, and payment amounts. | MUST |

---

### 5.3 Reliability & Availability

| ID | Requirement | Priority |
|---|---|---|
| NFR-R-01 | The system MUST achieve ≥ 99.5% uptime during business hours (measured monthly), excluding planned maintenance windows. | MUST |
| NFR-R-02 | Automated database backups MUST run on a nightly schedule. Backup failure MUST trigger an in-app alert (FR-083) and a log entry. | MUST |
| NFR-R-03 | The system MUST support point-in-time restoration from any available backup within 4 hours RTO (Recovery Time Objective). | MUST |
| NFR-R-04 | POS transaction writes MUST be atomic and durable; a system crash immediately after transaction confirmation MUST NOT result in a lost or partial transaction. | MUST |
| NFR-R-05 | Docker containers MUST have restart policies (`restart: unless-stopped`) to auto-recover from unexpected process crashes. | MUST |
| NFR-R-06 | The system SHOULD perform DB connection pooling to handle burst traffic without exhausting connections. | SHOULD |

---

### 5.4 Scalability

| ID | Requirement | Priority |
|---|---|---|
| NFR-SC-01 | The backend API MUST be stateless (session state stored in JWT / DB) so that multiple API container instances can run behind a load balancer without sticky sessions. | MUST |
| NFR-SC-02 | The database schema MUST be designed with appropriate indexing on high-query columns (product SKU, barcode, transaction date, customer phone/email). | MUST |
| NFR-SC-03 | The Docker Compose configuration MUST be structured so the API service can be scaled to multiple replicas via `docker compose up --scale api=N` without code changes. | SHOULD |
| NFR-SC-04 | ML training jobs MUST be isolated to the `ml-worker` service and MUST NOT affect API availability during training runs. | MUST |

---

### 5.5 Maintainability

| ID | Requirement | Priority |
|---|---|---|
| NFR-M-01 | The backend codebase MUST achieve ≥ 80% test coverage (unit + integration tests) measured by pytest-cov. | MUST |
| NFR-M-02 | The frontend codebase MUST achieve ≥ 70% test coverage (unit tests via Vitest + React Testing Library). | SHOULD |
| NFR-M-03 | All database schema changes MUST be managed via Alembic migrations; direct DDL changes to the production database are prohibited. | MUST |
| NFR-M-04 | The backend MUST follow a modular package structure: one Python package per domain module (auth, pos, inventory, crm, purchasing, reporting, ml, admin). | MUST |
| NFR-M-05 | API request/response schemas MUST be defined using Pydantic v2 models, ensuring self-documenting OpenAPI output. | MUST |
| NFR-M-06 | Code style MUST be enforced via pre-commit hooks: `black` + `isort` + `flake8` for Python; `ESLint` + `Prettier` for TypeScript. | SHOULD |
| NFR-M-07 | All public API endpoints MUST have corresponding integration tests in the test suite. | MUST |
| NFR-M-08 | The system MUST maintain a `CHANGELOG.md` updated with each release, following Keep-a-Changelog conventions. | SHOULD |

---

### 5.6 Portability

| ID | Requirement | Priority |
|---|---|---|
| NFR-PT-01 | The entire platform MUST be deployable via a single `docker compose up -d` command on any host with Docker Engine 24+ and Docker Compose v2 installed. | MUST |
| NFR-PT-02 | The system MUST run on **Linux** (Ubuntu 22.04 LTS, Debian 12) and **Windows Server 2019+** (with Docker Desktop or Docker Engine on WSL2). | MUST |
| NFR-PT-03 | No OS-specific paths or platform-dependent code MUST exist in the application layer; all runtime configuration MUST use environment variables. | MUST |
| NFR-PT-04 | The frontend SPA MUST function correctly on the latest two major versions of: **Google Chrome, Mozilla Firefox, Microsoft Edge**. Safari (macOS) SHOULD also be supported. | MUST |
| NFR-PT-05 | The Docker images MUST be pinned to specific versions (e.g., `postgres:16.2`, `python:3.11-slim`) to ensure reproducible deployments. | MUST |

---

## 6. System Interfaces

### 6.1 User Interfaces

| Interface | Description |
|---|---|
| **POS Screen** | Full-screen transaction entry view optimized for touchscreen and barcode scanner input. Must be operable with keyboard only. |
| **Executive Dashboard** | Card + chart layout showing real-time KPIs. Auto-refreshes every 60 seconds. |
| **Inventory Management** | Searchable product table with inline edit, bulk import, and adjustment workflow. |
| **CRM / Customer** | Customer list with search, profile detail view, purchase history timeline, loyalty balance. |
| **Purchase Orders** | PO creation wizard, approval inbox, GRN entry form. |
| **Reports** | Tabbed report viewer with date picker, filter panel, chart visualization, and export buttons. |
| **Admin Panel** | User management table, store settings form, audit log viewer, backup management. |
| **Notification Center** | Slide-in notification drawer accessible from the top nav bar; shows categorized alerts. |

### 6.2 Hardware Interfaces

| Interface | Description |
|---|---|
| **Barcode Scanner** | Keyboard-wedge HID scanners (EAN-13/UPC-A) supported by default. No proprietary SDK required. |
| **Receipt Printer** | Web browsers support printing via `window.print()`. ESC/POS network printers SHOULD be supported via a lightweight print server sidecar in Phase 2. |
| **Cash Drawer** | Triggered via receipt printer in Phase 2. Phase 1: manual cash management. |
| **Card Payment Terminal** | Phase 1: manual card amount entry. Phase 2: payment gateway integration. |

### 6.3 Software & External Interfaces

| Interface | Type | Description |
|---|---|---|
| **PostgreSQL 16** | Internal DB | Backend connects via SQLAlchemy async engine + asyncpg driver |
| **Redis 7** *(optional)* | Internal Cache | Used by Celery for background ML job scheduling and API response caching |
| **FastAPI OpenAPI Docs** | Internal API | Swagger UI at `/docs` and ReDoc at `/redoc`, available only in the development environment |
| **Nginx** | Reverse Proxy | Terminates TLS, serves static frontend, proxies `/api/*` to FastAPI |
| **SMTP** *(Phase 2)* | External | Email delivery for PO PDFs and alerts. Not active in Phase 1. |

### 6.4 Communication Interfaces

| Interface | Protocol | Notes |
|---|---|---|
| Frontend ↔ API | HTTPS / REST (JSON) | JWT Bearer token in Authorization header |
| API ↔ Database | TCP (PostgreSQL wire protocol) | Internal Docker network; not exposed externally |
| API ↔ ML Worker | Celery + Redis or shared volume | ML tasks submitted as async jobs; results stored in DB |
| Admin ↔ Host OS | Docker CLI / Docker Compose | Deployment, scaling, backup triggers via compose commands |

---

## 7. Data Requirements

### 7.1 Core Data Entities

| Entity | Key Attributes | Relationships |
|---|---|---|
| **User** | id, username, password_hash, role, is_active, created_at | Many-to-many with Role/Permission; One-to-many with AuditLog |
| **Product** | id, sku, barcode, name, description, category_id, cost_price, sell_price, tax_rate, reorder_point, reorder_qty, supplier_id, is_active | Many-to-one with Category, Supplier; One-to-many with StockMovement, SaleLineItem |
| **Category** | id, name, parent_id (self-referencing for sub-category) | One-to-many with Product |
| **StockMovement** | id, product_id, quantity_delta, movement_type, reason_code, reference_id, actor_id, created_at | Many-to-one with Product, User |
| **SaleTransaction** | id, transaction_no, session_id, customer_id (nullable), cashier_id, subtotal, discount_total, tax_total, total, payment_method, status, created_at | One-to-many with SaleLineItem, Payment; Many-to-one with Customer, User |
| **SaleLineItem** | id, transaction_id, product_id, quantity, unit_price, discount_pct, discount_amt, tax_amt, line_total | Many-to-one with SaleTransaction, Product |
| **Return** | id, original_transaction_id, return_date, cashier_id, approver_id, reason, refund_method, total_refunded | One-to-many with ReturnLineItem |
| **Customer** | id, first_name, last_name, phone (unique), email (unique nullable), dob, address, loyalty_points, segment, created_at | One-to-many with SaleTransaction |
| **Supplier** | id, name, contact_name, phone, email, address, payment_terms_days, is_active | One-to-many with PurchaseOrder, Product |
| **PurchaseOrder** | id, po_number, supplier_id, status, order_date, expected_date, total_value, approver_id, created_by | One-to-many with POLineItem, GoodsReceivedNote |
| **POLineItem** | id, po_id, product_id, ordered_qty, agreed_unit_cost, received_qty | Many-to-one with PurchaseOrder, Product |
| **GoodsReceivedNote** | id, po_id, grn_number, received_by, received_date, notes | One-to-many with GRNLineItem |
| **GRNLineItem** | id, grn_id, po_line_id, received_qty, discrepancy_note | Many-to-one with GoodsReceivedNote, POLineItem |
| **LoyaltyTransaction** | id, customer_id, transaction_id, points_delta, reason, created_at | Many-to-one with Customer, SaleTransaction |
| **AuditLog** | id, user_id, role, action, resource_type, resource_id, diff_json, ip_address, created_at | Many-to-one with User |
| **MLModelArtifact** | id, model_type, version, trained_at, mae, rmse, artifact_path, is_active | — |
| **MLPrediction** | id, model_id, product_id, prediction_date, predicted_qty, confidence_score, horizon_days | Many-to-one with MLModelArtifact, Product |

### 7.2 Data Retention

| Data Type | Retention Period | Notes |
|---|---|---|
| Sales Transactions | Indefinite (archived after 7 years) | Legal / tax requirement |
| Audit Logs | Minimum 2 years | Compliance |
| Inventory Movements | 3 years | Operational analysis |
| POS Session Logs | 2 years | Financial reconciliation |
| ML Model Artifacts | Last 5 versions | Roll-back capability |
| Automated Backups | Last 30 daily + last 12 monthly | Configurable |

### 7.3 Data Integrity Requirements

| ID | Requirement |
|---|---|
| DI-01 | All foreign key relationships MUST be enforced at the database level via PostgreSQL foreign key constraints. |
| DI-02 | All monetary values MUST be stored as `NUMERIC(12, 2)` to avoid floating-point rounding errors. |
| DI-03 | All timestamps MUST be stored in UTC (timezone-aware) using PostgreSQL `TIMESTAMPTZ`. |
| DI-04 | Stock on hand MUST be maintained as an integer (whole units) unless unit of measure is configured as decimal (e.g., kg). |
| DI-05 | Product SKU and barcode MUST be unique within the product catalog (enforced by DB unique constraint). |
| DI-06 | Customer phone number MUST be unique (after normalization — strip whitespace and formatting). |
| DI-07 | Sale transaction numbers MUST be generated as sequential, human-readable codes (e.g., `TXN-20261124-00001`) and MUST be unique. |

### 7.4 Database Migration & Versioning

- All schema changes are managed by **Alembic** in the `alembic/versions/` directory.
- Each migration file MUST include both `upgrade()` and `downgrade()` functions.
- Migrations are applied automatically on container start via `alembic upgrade head`.
- Seed data (roles, reason codes, default store config) MUST be loaded via a dedicated seed migration or Alembic data migration, not via raw SQL scripts.

---

*End of Software Requirements Specification — SRS-RETAILCORE-001 v1.0.0*
