# Business Requirements Document (BRD)
## RETAILCORE — Enterprise Retail Intelligence — Phase 1

| Field | Value |
|---|---|
| Document ID | BRD-RETAILCORE-001 |
| Version | 1.0.0 |
| Status | Draft |
| Date | 2026-11-24 |
| Author | Product & Business Analysis Team |
| Reviewed By | — |
| Approved By | — |

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Business Context & Problem Statement](#2-business-context--problem-statement)
3. [Business Objectives](#3-business-objectives)
4. [Stakeholders & Actors](#4-stakeholders--actors)
5. [Business Rules](#5-business-rules)
6. [Core Business Workflows](#6-core-business-workflows)
7. [Out-of-Scope (Phase 1)](#7-out-of-scope-phase-1)
8. [Success Metrics & KPIs](#8-success-metrics--kpis)
9. [Assumptions and Constraints](#9-assumptions-and-constraints)
10. [Risk Register](#10-risk-register)

---

## 1. Executive Summary

**RETAILCORE (Enterprise Retail Intelligence)** is a self-hosted, all-in-one business management and analytics solution designed for independent retail businesses with 1–50 staff. It consolidates Point-of-Sale (POS), Inventory Management, Customer Relationship Management (CRM), Supplier/Purchasing, Reporting & Business Intelligence, and Machine-Learning-driven analytics into a single unified platform.

Unlike cloud-only SaaS competitors, RETAILCORE is deployed on the retailer's own infrastructure via Docker Compose, ensuring complete data sovereignty: no customer data leaves the premises by default. The platform is built on a modern, maintainable stack (React + TypeScript, Python/FastAPI, PostgreSQL) that can be maintained and extended by a small technical team.

Phase 1 delivers a fully functional core system covering all six modules, role-based access control, and an initial suite of ML/AI analytics capabilities. It is targeted for production release within **6 months** of project kick-off.

---

## 2. Business Context & Problem Statement

### 2.1 Industry Landscape

Independent retail shops (grocery stores, boutiques, hardware stores, pharmacies, etc.) generate billions in annual revenue yet remain largely underserved by enterprise software. Many rely on:

- Paper-based or spreadsheet-based inventory tracking
- Standalone POS terminals with no inventory integration
- Manual purchase order management
- No customer analytics or loyalty programs
- Ad-hoc reporting with significant manual effort

### 2.2 Core Pain Points

| # | Pain Point | Business Impact |
|---|---|---|
| P-01 | No single source of truth for stock levels | Stockouts, overstocking, lost sales, write-offs |
| P-02 | POS and inventory are disconnected | Double-entry errors, stock discrepancies, theft exposure |
| P-03 | No visibility into customer purchasing patterns | Inability to tailor promotions, poor loyalty retention |
| P-04 | Manual purchase order and supplier management | Late reorders, emergency buys at premium prices |
| P-05 | Reporting is reactive and time-consuming | Decisions made on stale or incomplete data |
| P-06 | No demand forecasting | Over- or under-ordering, capital tied up in slow stock |
| P-07 | Cloud SaaS solutions are cost-prohibitive or require data sharing | Privacy risk, recurring subscription cost |

### 2.3 Opportunity

A self-hosted RETAILCORE platform that integrates all operational workflows, provides real-time dashboards, and embeds predictive analytics can:

- Reduce operational costs by automating manual processes
- Increase revenue through data-driven promotions and demand forecasting
- Improve inventory health (shrink, stockouts, over-stock)
- Provide a competitive edge to independent retailers who cannot afford enterprise ERP systems

---

## 3. Business Objectives

All objectives follow the **SMART** framework (Specific, Measurable, Achievable, Relevant, Time-bound).

| ID | Objective | Target | Timeline |
|---|---|---|---|
| OBJ-01 | Reduce stock discrepancy rate from manual tracking to system-managed tracking | ≤ 2% variance between system stock and physical count | Within 3 months of go-live |
| OBJ-02 | Eliminate manual purchase order paperwork | 100% of purchase orders created and tracked digitally | At go-live |
| OBJ-03 | Reduce time spent on daily/weekly sales reporting | Report generation time ≤ 5 minutes (from ~2–4 hours manually) | At go-live |
| OBJ-04 | Increase cashier throughput at POS | Process a standard 10-item transaction in ≤ 90 seconds | At go-live |
| OBJ-05 | Build a customer database for CRM and loyalty | ≥ 60% of repeat transactions linked to a registered customer profile | Within 6 months of go-live |
| OBJ-06 | Implement demand forecasting to reduce stockouts | Stockout events reduced by ≥ 30% compared to baseline | Within 6 months of go-live |
| OBJ-07 | Provide owner/manager with real-time business dashboard | Key KPIs visible within 30 seconds of login, refreshed ≤ 1 minute | At go-live |
| OBJ-08 | Achieve full self-hosted deployment | Zero external data transmission by default; deployable on commodity hardware | At go-live |

---

## 4. Stakeholders & Actors

### 4.1 Stakeholder Map

| Stakeholder | Role Type | Interest | Influence |
|---|---|---|---|
| Retail Shop Owner | Primary User / Decision Maker | ROI, full visibility, data ownership | High |
| Store Manager | Primary User | Operational efficiency, staff oversight | High |
| Cashier | Primary User | Fast, error-free POS transactions | Medium |
| Warehouse Staff | Primary User | Accurate stock, easy receiving | Medium |
| Data Analyst | Power User | ML insights, exportable data, BI dashboards | Medium |
| System Administrator | Technical User | Deployment, uptime, backup, user management | High |
| Project Sponsor | Stakeholder | Budget, timelines, strategic alignment | High |
| Development Team | Internal | Clear requirements, testable acceptance criteria | High |

### 4.2 Actor Descriptions

#### 4.2.1 Shop Owner
The business owner holds the highest access level. Responsibilities include:
- Reviewing financial performance and profitability dashboards
- Setting business rules (pricing tiers, discount policies, return policies)
- Approving large purchase orders and supplier agreements
- Accessing all reports and ML analytics

#### 4.2.2 Store Manager
Day-to-day operations oversight. Responsibilities include:
- Managing staff roles and shift scheduling (Phase 2)
- Approving purchase orders within defined limits
- Monitoring inventory, stock alerts, and reorder triggers
- Handling escalated customer complaints and return approvals

#### 4.2.3 Cashier
Front-line POS operator. Responsibilities include:
- Processing sales transactions (cash, card, mixed payment)
- Applying discounts and promotional codes
- Initiating basic customer lookups and linking transactions to profiles
- Processing exchanges and refunds (within policy limits)

#### 4.2.4 Warehouse Staff
Back-of-house stock management. Responsibilities include:
- Receiving goods against purchase orders (GRN)
- Performing stock counts and inventory adjustments
- Flagging damaged or discrepant goods
- Moving stock between locations (if multi-location)

#### 4.2.5 Data Analyst
Analytics and reporting power user. Responsibilities include:
- Building custom reports and dashboards
- Exporting datasets for external analysis
- Interpreting and acting on ML model outputs (demand forecasts, customer segmentation)
- Monitoring model performance and flagging anomalies

#### 4.2.6 System Administrator
Technical operator. Responsibilities include:
- Deploying and maintaining the Docker Compose stack
- Managing database backups and restoration
- Monitoring system health, logs, and uptime
- Creating/deactivating user accounts and assigning roles
- Applying software updates

---

## 5. Business Rules

### 5.1 Pricing Rules

| ID | Rule |
|---|---|
| BR-PR-01 | Every product must have exactly one base selling price at any given time. |
| BR-PR-02 | Price changes must be recorded with effective date, actor, and previous price (audit trail). |
| BR-PR-03 | Selling price must be ≥ cost price unless an explicit override is approved by Manager/Owner. |
| BR-PR-04 | Bulk/volume pricing tiers may be defined per product (e.g., 1–9 units = $X, 10+ = $Y). |
| BR-PR-05 | Tax-inclusive and tax-exclusive pricing modes are supported; mode is set at store configuration level. |

### 5.2 Discount Rules

| ID | Rule |
|---|---|
| BR-DC-01 | Discounts may be applied at item level or transaction level. |
| BR-DC-02 | Maximum item-level discount percentage is configurable per role (e.g., Cashier ≤ 10%, Manager ≤ 30%, Owner ≤ 100%). |
| BR-DC-03 | Promotional codes must be defined in advance with start date, end date, and usage limit. |
| BR-DC-04 | A transaction cannot have both a promotional code discount and a manual override discount applied simultaneously (unless explicitly enabled by Owner). |
| BR-DC-05 | All discounts must be recorded with the approving actor on the receipt and in the audit log. |

### 5.3 Inventory & Stock Alert Rules

| ID | Rule |
|---|---|
| BR-IN-01 | Each product has a configurable reorder point (ROP) and reorder quantity. |
| BR-IN-02 | When stock on hand falls at or below the ROP, the system must generate a low-stock alert visible to Manager and Owner. |
| BR-IN-03 | Stock levels can only be adjusted through one of: sale transaction, purchase order receipt, inventory adjustment (with reason code), or return processing. |
| BR-IN-04 | Negative stock is not permitted unless the store configuration explicitly allows backorders. |
| BR-IN-05 | All stock adjustments must carry a reason code (Received, Sold, Damaged, Expired, Theft, Count Correction, Return). |
| BR-IN-06 | Inventory counts (stock-takes) lock affected product records for editing during the count period. |

### 5.4 Return & Refund Policy

| ID | Rule |
|---|---|
| BR-RT-01 | Returns are permitted within a configurable window (default: 30 days from purchase date). |
| BR-RT-02 | A valid original transaction reference or customer account is required to process a return. |
| BR-RT-03 | Refund method must match the original payment method by default; override requires Manager approval. |
| BR-RT-04 | Returned items must be inspected; condition is recorded (Resalable, Damaged, Expired). |
| BR-RT-05 | Resalable returned items automatically increment stock on hand upon return confirmation. |
| BR-RT-06 | Returns beyond the policy window require Manager or Owner approval. |

### 5.5 Purchasing Rules

| ID | Rule |
|---|---|
| BR-PO-01 | A purchase order (PO) must reference at least one known supplier. |
| BR-PO-02 | POs above a configurable threshold require Manager or Owner approval before submission. |
| BR-PO-03 | Partial deliveries are supported; a PO remains open until fully received or explicitly closed. |
| BR-PO-04 | Goods Received Notes (GRN) must match the PO line items; discrepancies are flagged for review. |
| BR-PO-05 | Supplier payment terms (net 30, etc.) are recorded on the PO and trigger AP aging reports. |

### 5.6 Customer & Loyalty Rules

| ID | Rule |
|---|---|
| BR-CRM-01 | Customer records require at minimum: a unique identifier (phone or email). |
| BR-CRM-02 | Loyalty points are accrued at a configurable rate per currency unit spent (e.g., 1 point per $1). |
| BR-CRM-03 | Points redemption requires a minimum balance and is subject to redemption rules set by Owner. |
| BR-CRM-04 | Customer PII (name, phone, email) must be stored only on the local server and never transmitted to third parties without explicit consent. |

---

## 6. Core Business Workflows

### 6.1 Sales Transaction Workflow

```
Cashier opens POS session
    → Scan / search products (by barcode or name)
    → System fetches price, checks stock availability
    → Apply item discounts (if any)
    → Apply promotional code (optional)
    → Link to customer profile (optional)
    → Select payment method (cash / card / split)
    → Confirm payment → System records transaction
    → Stock levels decremented in real time
    → Receipt printed / displayed
    → Loyalty points accrued (if customer linked)
    → POS session closed at end of shift (Z-report generated)
```

### 6.2 Purchase Order & Receiving Workflow

```
Manager/Owner identifies reorder need (manual or via low-stock alert / ML recommendation)
    → Create Purchase Order: select supplier, add line items (product, qty, cost)
    → PO submitted for approval (if above threshold)
    → Approver reviews and approves/rejects PO
    → Approved PO sent to supplier (email PDF export)
    → Supplier delivers goods
    → Warehouse Staff creates GRN against PO
    → GRN quantities matched against PO
    → Discrepancies flagged → Manager resolves
    → GRN confirmed → Stock levels incremented
    → Supplier invoice recorded; AP aging updated
```

### 6.3 Return Processing Workflow

```
Cashier initiates return at POS
    → Look up original transaction (receipt number / customer account)
    → Select items for return; specify quantity
    → System validates return window and policy
    → If within policy: proceed; else require Manager approval
    → Inspect item condition: Resalable / Damaged / Expired
    → Confirm return
    → Refund issued (original payment method by default)
    → If Resalable: stock incremented; if Damaged/Expired: stock written off with reason code
    → Return event recorded in audit log and transaction history
```

### 6.4 Inventory Adjustment Workflow

```
Warehouse Staff / Manager initiates adjustment
    → Select product and location
    → Enter adjustment quantity (positive or negative)
    → Select reason code (Damaged / Expired / Theft / Count Correction)
    → Requires Manager approval if adjustment exceeds configurable threshold (units or value)
    → Approval granted → Stock updated
    → Adjustment logged in audit trail with actor, timestamp, reason
```

### 6.5 Customer Registration & Loyalty Workflow

```
Cashier offers loyalty enrollment at POS
    → Enter customer name, phone / email
    → System checks for duplicate record
    → Customer record created / located
    → Transaction linked to customer profile
    → Loyalty points calculated and added to balance
    → Customer receives points summary on receipt
    → (Redemption) Customer requests to redeem points
        → System validates minimum balance
        → Discount applied to transaction value
        → Points deducted from balance
```

---

## 7. Out-of-Scope (Phase 1)

The following capabilities are explicitly **excluded** from Phase 1 to maintain focus and delivery timelines:

| # | Out-of-Scope Item | Planned Phase |
|---|---|---|
| OS-01 | Multi-store / multi-branch management | Phase 2 |
| OS-02 | E-commerce / online sales channel integration | Phase 2 |
| OS-03 | Payroll and HR management | Phase 3 |
| OS-04 | Accounts payable / full accounting general ledger | Phase 3 |
| OS-05 | Native mobile applications (iOS / Android) | Phase 2 |
| OS-06 | Real-time cloud synchronization or cloud-hosted option | Phase 2 |
| OS-07 | Third-party payment gateway integration (Stripe, etc.) | Phase 2 |
| OS-08 | Advanced promotion engine (BOGO, bundle deals) | Phase 2 |
| OS-09 | Supplier portal / EDI integration | Phase 3 |
| OS-10 | Customer-facing loyalty mobile app | Phase 3 |
| OS-11 | Automated email/SMS marketing campaigns | Phase 2 |
| OS-12 | Biometric authentication | Phase 2 |

---

## 8. Success Metrics & KPIs

### 8.1 Operational KPIs (measured at 3 and 6 months post go-live)

| KPI | Baseline (Pre-System) | Phase 1 Target |
|---|---|---|
| Stock variance (physical vs. system) | > 5% | ≤ 2% |
| Average transaction time (10-item cart) | > 3 minutes | ≤ 90 seconds |
| Purchase order cycle time (create to receive) | > 48 hours | ≤ 24 hours |
| Daily sales report generation time | 2–4 hours | ≤ 5 minutes |
| Stockout events per month | Baseline measured at go-live | ≥ 30% reduction by month 6 |
| Customer profile linkage rate (repeat transactions) | 0% (no CRM) | ≥ 60% |

### 8.2 System Quality KPIs

| KPI | Target |
|---|---|
| System uptime | ≥ 99.5% (excluding planned maintenance) |
| POS page load time | ≤ 2 seconds |
| API response time (p95) | ≤ 500 ms |
| Concurrent user capacity | ≥ 50 simultaneous users without degradation |
| Automated backup success rate | 100% (alerts on failure) |
| Automated test coverage | ≥ 80% (unit + integration) |

### 8.3 Business Value KPIs

| KPI | Target |
|---|---|
| User adoption rate | ≥ 90% of staff using system within 30 days of go-live |
| Reduction in manual data entry hours per week | ≥ 50% |
| Inventory carrying cost reduction | ≥ 10% by month 6 |
| Return processing time | ≤ 3 minutes per return transaction |

---

## 9. Assumptions and Constraints

### 9.1 Assumptions

| ID | Assumption |
|---|---|
| A-01 | The retail business has access to a server or PC capable of running Docker Compose (minimum: 4-core CPU, 8 GB RAM, 100 GB SSD). |
| A-02 | Products are identified by EAN-13 / UPC barcodes or manual SKU codes. |
| A-03 | The business operates a single store location in Phase 1. |
| A-04 | Internet connectivity is not required for day-to-day POS operations (local-first architecture). |
| A-05 | The business has at least one staff member capable of basic server administration. |
| A-06 | All prices and transactions are in a single currency. |
| A-07 | Tax rules are simple (single tax rate or exempt); complex multi-jurisdiction tax is out of scope. |
| A-08 | Existing product data can be imported via CSV or entered manually during onboarding. |
| A-09 | The retail shop operates standard business hours; 24/7 unattended operation is not required in Phase 1. |

### 9.2 Constraints

| ID | Constraint |
|---|---|
| C-01 | The system must be deployable via Docker Compose on commodity Linux or Windows Server hardware. |
| C-02 | No customer data may leave the local server network by default. |
| C-03 | The Phase 1 budget and timeline constrain the feature set to the modules listed in Section 2. |
| C-04 | The system must support a minimum of 50 concurrent users on recommended hardware. |
| C-05 | All user interfaces must be accessible via modern web browsers (Chrome, Firefox, Edge — latest 2 versions). |
| C-06 | The tech stack is fixed: React+TypeScript, FastAPI+Python, PostgreSQL, Docker Compose. |
| C-07 | GDPR and local data-protection laws apply; PII must be handled per regulatory requirements. |
| C-08 | The ML models must run inference on-premises; no cloud ML API calls by default. |

---

## 10. Risk Register

| Risk ID | Risk Description | Category | Likelihood | Impact | Risk Score | Mitigation Strategy | Owner |
|---|---|---|---|---|---|---|---|
| R-01 | **Data migration failure** — Existing product and customer data imported incorrectly or incompletely, leading to incorrect stock levels at go-live | Data | Medium | High | High | Provide validated CSV import templates; run dry-run import in staging; require Owner sign-off on import validation report before go-live | Project Lead |
| R-02 | **Hardware underspecification** — Retailer's on-premise server fails to meet minimum spec, causing performance degradation under real workload | Infrastructure | Medium | High | High | Define and document minimum hardware requirements; provide a pre-deployment capacity check script; offer hardware procurement guidance | System Admin |
| R-03 | **Low user adoption** — Staff resistance to changing from paper/spreadsheet habits; system not used consistently, undermining data quality | Change Management | High | High | Critical | Conduct hands-on training workshops before go-live; appoint an internal champion; provide quick-reference cards; track adoption KPIs in first 30 days | Store Manager |
| R-04 | **ML model accuracy issues** — Demand forecasting or anomaly detection models produce inaccurate predictions due to insufficient historical data at launch | ML/AI | High | Medium | High | Train models on minimum 90-day history; provide confidence scores on predictions; fall back to rule-based reorder triggers when model confidence is low | Data Analyst |
| R-05 | **Security breach / unauthorized access** — Weak credentials or misconfigured network allows unauthorized access to PII and financial data | Security | Low | Critical | High | Enforce strong password policy; require HTTPS; implement RBAC; provide network hardening guide; enable audit logging; backup encryption at rest | System Admin |
| R-06 | **Scope creep** — Stakeholders request features beyond Phase 1 scope mid-development, extending timeline and budget | Project | High | Medium | High | Maintain a formal change control process; document out-of-scope items in BRD; use a backlog for Phase 2 requests; require sponsor approval for scope changes | Project Manager |
| R-07 | **Backup and recovery failure** — Automated backups silently fail; data loss event occurs with no recoverable backup | Infrastructure | Low | Critical | High | Implement backup health monitoring with alerts; test restore procedure monthly; store backups in a separate location (external drive or separate volume) | System Admin |
| R-08 | **Integration complexity with existing POS hardware** — Barcode scanners, receipt printers, or cash drawers fail to integrate with browser-based POS | Hardware | Medium | Medium | Medium | Test with common hardware models during development; provide supported hardware compatibility list; design POS to work with keyboard-wedge scanners as minimum | Development Team |
