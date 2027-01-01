# System Architecture — RETAILCORE (Enterprise Retail Intelligence)
**Document Version:** 1.0  
**Phase:** Phase 1 (MVP)  
**Last Updated:** 2026-11-24  
**Status:** Approved for Development

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [System Context Diagram](#2-system-context-diagram)
3. [Component Architecture Diagram](#3-component-architecture-diagram)
4. [Layered Architecture](#4-layered-architecture)
5. [Module Dependencies](#5-module-dependencies)
6. [Request Flow — Typical API Call](#6-request-flow--typical-api-call)
7. [Authentication & Authorization](#7-authentication--authorization)
8. [File Storage Strategy](#8-file-storage-strategy)
9. [Logging & Monitoring](#9-logging--monitoring)
10. [API Versioning Strategy](#10-api-versioning-strategy)
11. [Design Decisions & Trade-offs](#11-design-decisions--trade-offs)
12. [Future SaaS Expansion Design](#12-future-saas-expansion-design)

---

## 1. Architecture Overview

RETAILCORE is designed as a **layered modular monolith** for Phase 1. This approach deliberately avoids distributed-system complexity while maintaining clean internal boundaries between business domains, allowing the system to be decomposed into microservices or deployed as a SaaS product in a future phase with minimal rework.

### Core Principles

| Principle | Description |
|-----------|-------------|
| **Modularity** | Business logic is organised into independent domain modules (sales, inventory, CRM, purchasing, analytics) with explicit interfaces; no cross-module direct database queries |
| **Separation of Concerns** | Strict layer boundaries: Presentation → API → Business Logic → Data Access → Database |
| **Self-Contained Deployment** | Entire stack ships as a Docker Compose bundle; no external SaaS dependencies required at runtime |
| **Data Privacy by Default** | No telemetry or data leaves the host machine unless explicitly configured by the operator |
| **Evolutionary Architecture** | Interfaces and boundaries are defined so the monolith can be "strangled" into services without rewriting business logic |
| **Single-Tenant First** | Phase 1 serves one tenant per installation; the data model carries `tenant_id` columns from day one to avoid a costly migration in Phase 2 |

### Deployment Topology

```
┌─────────────────── Docker Compose Network ───────────────────────────┐
│                                                                        │
│  ┌──────────┐    ┌──────────┐    ┌──────────────┐    ┌────────────┐  │
│  │  Nginx   │───▶│ FastAPI  │───▶│  PostgreSQL  │    │   Redis    │  │
│  │ :80/443  │    │ :8000    │    │  :5432       │    │  :6379     │  │
│  └──────────┘    └──────────┘    └──────────────┘    └────────────┘  │
│       ▲               │                                    ▲          │
│       │               ▼                                    │          │
│  React SPA      ┌──────────┐                        ┌────────────┐   │
│  (static files) │  Celery  │────────────────────────│  Celery    │   │
│                 │  Worker  │                        │  Beat      │   │
│                 └──────────┘                        └────────────┘   │
│                      │                                                │
│                      ▼                                                │
│               ┌──────────────┐    ┌──────────────────────────────┐   │
│               │ ML Inference │    │  Local File Storage          │   │
│               │ (in-process) │    │  /data/exports, /data/models │   │
│               └──────────────┘    └──────────────────────────────┘   │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. System Context Diagram

```mermaid
flowchart TD
    subgraph Actors
        U["👤 Store Staff\n(Browser / LAN)"]
        A["👤 System Admin\n(Browser / LAN)"]
        EXT["📦 External System\n(Future: supplier EDI,\ne-commerce sync)"]
    end

    subgraph DockerHost["Docker Host (On-Premise Server)"]
        NGINX["Nginx\nReverse Proxy + Static Files\n:80 / :443"]
        API["FastAPI Application\n:8000\n/api/v1/..."]
        CELERY["Celery Worker\n(Async Jobs)"]
        BEAT["Celery Beat\n(Scheduled Tasks)"]
        REDIS["Redis\nMessage Broker + Cache"]
        PG["PostgreSQL 15\nPrimary Database"]
        FS["Local File Storage\n/data/exports\n/data/models\n/data/backups"]
    end

    U -->|HTTPS| NGINX
    A -->|HTTPS| NGINX
    NGINX -->|HTTP proxy /api/*| API
    NGINX -->|Serve static| NGINX
    API -->|SQLAlchemy ORM| PG
    API -->|Enqueue tasks| REDIS
    API -->|Read/Write files| FS
    CELERY -->|Dequeue tasks| REDIS
    CELERY -->|DB queries| PG
    CELERY -->|Write exports/models| FS
    BEAT -->|Trigger scheduled jobs| REDIS
    EXT -.->|Future REST/webhook| API

    style DockerHost fill:#f0f4ff,stroke:#4a6fa5
    style PG fill:#336791,color:#fff
    style REDIS fill:#cc0000,color:#fff
    style NGINX fill:#009900,color:#fff
```

---

## 3. Component Architecture Diagram

```mermaid
flowchart LR
    subgraph Frontend["Presentation Layer (React SPA)"]
        UI["UI Components\n(React 18 + Tailwind)"]
        STATE["State Management\n(React Query + Zustand)"]
        ROUTER["Routing\n(React Router v6)"]
        CHARTS["Charts\n(Recharts)"]
    end

    subgraph Gateway["API Gateway Layer (Nginx + FastAPI)"]
        RProxy["Nginx Reverse Proxy\nTLS termination\nRate limiting"]
        ROUTES["FastAPI Routers\n/api/v1/{module}/*"]
        MIDWARE["Middleware Stack\nAuth · CORS · Logging\nRequest ID · Tracing"]
    end

    subgraph BL["Business Logic Layer"]
        SALES["Sales Module\nsales_service.py"]
        INV["Inventory Module\ninventory_service.py"]
        CRM["CRM Module\ncrm_service.py"]
        PURCH["Purchasing Module\npurchasing_service.py"]
        RPT["Reporting Module\nreporting_service.py"]
        ML["ML/Analytics Module\nanalytics_service.py"]
        AUTH["Auth Module\nauth_service.py"]
        ADMIN["Admin Module\nadmin_service.py"]
    end

    subgraph DAL["Data Access Layer"]
        REPO["Repository Pattern\nBaseRepository[T]"]
        ORM["SQLAlchemy 2.0\n(Async Sessions)"]
        SCHEMA["Pydantic v2\nRequest/Response Schemas"]
    end

    subgraph DB["Database Layer"]
        PG["PostgreSQL 15\nMain Schema"]
        REDIS2["Redis\nCache + Sessions\n+ Celery Broker"]
    end

    subgraph BG["Background Job Layer"]
        CELERY2["Celery Workers\nAsync Task Execution"]
        BEAT2["Celery Beat\nScheduled Jobs"]
    end

    subgraph MLLayer["ML Inference Layer"]
        MODELS["Trained Models\n(Joblib .pkl files)"]
        SKLEARN["scikit-learn\nLightGBM / XGBoost"]
        PANDAS["Pandas / NumPy\nFeature Engineering"]
    end

    UI --> STATE
    STATE --> ROUTES
    ROUTER --> UI
    CHARTS --> UI

    RProxy --> ROUTES
    ROUTES --> MIDWARE
    MIDWARE --> SALES & INV & CRM & PURCH & RPT & ML & AUTH & ADMIN

    SALES & INV & CRM & PURCH & RPT & ML & AUTH & ADMIN --> REPO
    REPO --> ORM
    ORM --> PG
    ORM --> REDIS2

    SALES & RPT --> CELERY2
    CELERY2 --> PG
    BEAT2 --> CELERY2

    ML --> SKLEARN
    SKLEARN --> MODELS
    SKLEARN --> PANDAS
```

---

## 4. Layered Architecture

### 4.1 Presentation Layer

**Technology:** React 18 + TypeScript 5, served as a static SPA via Nginx

| Responsibility | Implementation |
|---------------|---------------|
| User Interface rendering | React functional components + Tailwind CSS utility classes |
| Client-side routing | React Router v6 (lazy-loaded route chunks) |
| Server state management | React Query v5 (caching, background refresh, optimistic updates) |
| UI state management | Zustand (lightweight global store for auth token, cart, settings) |
| Data visualisation | Recharts (responsive SVG charts for dashboards) |
| HTTP communication | Axios with request/response interceptors for token injection and 401 handling |
| Form validation | React Hook Form + Zod schema validation |
| Build tooling | Vite 5 (sub-second HMR, ES module native bundling) |

**Directory structure (frontend):**
```
frontend/
├── src/
│   ├── api/              # Axios instances and typed API clients per module
│   ├── components/       # Reusable UI components (Button, Table, Modal…)
│   ├── features/         # Feature slices (pos/, inventory/, crm/…)
│   │   └── pos/
│   │       ├── components/
│   │       ├── hooks/
│   │       └── pages/
│   ├── hooks/            # Shared custom hooks
│   ├── layouts/          # App shell, sidebar, auth layout
│   ├── lib/              # Utilities, constants, validators
│   ├── store/            # Zustand stores
│   └── types/            # Shared TypeScript types / DTOs
└── public/
```

### 4.2 API Layer

**Technology:** FastAPI 0.110+ with async/await throughout

| Responsibility | Implementation |
|---------------|---------------|
| HTTP routing | FastAPI `APIRouter` per domain module, registered under `/api/v1/` prefix |
| Request validation | Pydantic v2 models (automatic JSON Schema generation for OpenAPI docs) |
| Response serialisation | Pydantic response models with `model_config = ConfigDict(from_attributes=True)` |
| Dependency injection | FastAPI `Depends()` for DB sessions, auth context, pagination params |
| OpenAPI documentation | Swagger UI at `/docs`, ReDoc at `/redoc`, and schema at `/openapi.json`; available only in the development environment |
| CORS | `CORSMiddleware` restricted to configured frontend origin |
| Rate limiting | `slowapi` (Limits library) on sensitive endpoints |
| Request tracing | Custom middleware injects `X-Request-ID` header; propagated through logs |

**Router registration pattern:**
```python
# app/main.py
from app.api.v1 import sales, inventory, crm, purchasing, reporting, analytics, auth, admin

app = FastAPI(title="RETAILCORE — Enterprise Retail Intelligence", version="1.0.0")

for router in [auth.router, sales.router, inventory.router, crm.router,
               purchasing.router, reporting.router, analytics.router, admin.router]:
    app.include_router(router, prefix="/api/v1")
```

**URL structure:**
```
/api/v1/auth/         — login, refresh, logout, me
/api/v1/sales/        — transactions, line items, returns
/api/v1/inventory/    — products, categories, stock levels, adjustments
/api/v1/crm/          — customers, loyalty, segments
/api/v1/purchasing/   — suppliers, purchase orders, receipts
/api/v1/reports/      — parameterised report endpoints
/api/v1/analytics/    — ML predictions, forecasts, insights
/api/v1/admin/        — users, roles, settings, backups
```

### 4.3 Business Logic Layer

Each domain module is a self-contained Python package:

```
backend/app/
├── modules/
│   ├── auth/
│   │   ├── service.py      # AuthService — token issuance, validation, refresh
│   │   ├── models.py       # SQLAlchemy User, Role, Permission models
│   │   ├── schemas.py      # Pydantic LoginRequest, TokenResponse, UserOut
│   │   └── router.py       # FastAPI router
│   ├── sales/
│   ├── inventory/
│   ├── crm/
│   ├── purchasing/
│   ├── reporting/
│   ├── analytics/
│   └── admin/
├── core/
│   ├── config.py           # Settings (pydantic-settings BaseSettings)
│   ├── security.py         # JWT helpers, password hashing
│   ├── database.py         # Async engine, session factory
│   └── dependencies.py     # Shared FastAPI dependencies
└── tasks/
    ├── celery_app.py        # Celery application instance
    ├── export_tasks.py      # CSV/Excel export background jobs
    └── ml_tasks.py          # Model training/retraining jobs
```

**Inter-module rules:**
- Modules communicate only through **service interfaces**, never by importing another module's repository or ORM model directly.
- Shared domain events (e.g., `StockReducedEvent` triggered by a sale) are published via a lightweight in-process event bus (`app/core/events.py`) backed by a simple list of subscribers.

### 4.4 Data Access Layer

**Technology:** SQLAlchemy 2.0 (async) + Repository Pattern

```python
# app/core/repository.py
from typing import Generic, TypeVar, Type
from sqlalchemy.ext.asyncio import AsyncSession

ModelType = TypeVar("ModelType")

class BaseRepository(Generic[ModelType]):
    def __init__(self, model: Type[ModelType], session: AsyncSession):
        self.model = model
        self.session = session

    async def get_by_id(self, id: int) -> ModelType | None: ...
    async def list(self, filters: dict, skip: int, limit: int) -> list[ModelType]: ...
    async def create(self, obj_in: dict) -> ModelType: ...
    async def update(self, id: int, obj_in: dict) -> ModelType | None: ...
    async def delete(self, id: int) -> bool: ...
```

Each domain module extends `BaseRepository` with module-specific query methods. Business services receive repository instances via FastAPI dependency injection — no direct ORM access outside the DAL.

### 4.5 Database Layer

**Technology:** PostgreSQL 15+

#### Schema Organisation

For Phase 1 (single-tenant), all tables live in the `public` schema. Each table carries a `tenant_id UUID NOT NULL DEFAULT '00000000-0000-0000-0000-000000000001'` for future multi-tenancy without migration.

```sql
-- Core schema groups
-- auth:        users, roles, permissions, role_permissions, user_roles, audit_log
-- inventory:   products, categories, suppliers, stock_levels, stock_movements
-- sales:       transactions, transaction_items, returns, return_items, discounts
-- crm:         customers, loyalty_points, loyalty_transactions, customer_segments
-- purchasing:  purchase_orders, po_items, supplier_receipts, receipt_items
-- reporting:   report_definitions, report_runs (cached results metadata)
-- system:      settings, scheduled_jobs, background_job_log
```

#### Key PostgreSQL Features Used

| Feature | Purpose |
|---------|---------|
| JSONB columns | Flexible product attributes, receipt metadata, ML feature vectors |
| Partial indexes | Active-only product queries (`WHERE is_active = TRUE`) |
| Table partitioning | `transactions` partitioned by month (Phase 2 optimisation, schema-ready) |
| `pg_trgm` extension | Full-text product/customer name search |
| `uuid-ossp` extension | UUID primary key generation |
| Row-level security (Phase 2) | Foundation for multi-tenant isolation |

#### Migration Strategy

Alembic manages all schema changes. Migrations are:
- Always forward-only in production (no destructive downgrade scripts)
- Named with a semantic prefix: `YYYYMMDD_description.py`
- Run automatically at application startup via a startup hook that calls `alembic upgrade head`

### 4.6 Background Job Layer

**Technology:** Celery 5 + Redis 7

| Job Type | Trigger | Description |
|----------|---------|-------------|
| Data Export (CSV/Excel) | User request | Generates large exports asynchronously; result stored in `/data/exports/`; user polls status endpoint |
| Report Pre-computation | Celery Beat (nightly) | Materialises expensive dashboard aggregations into `report_cache` table |
| ML Model Training | Celery Beat (weekly) or manual | Retrains forecast/segmentation models on latest data; persists updated `.pkl` files |
| Database Backup | Celery Beat (daily) | Runs `pg_dump`, compresses, stores in `/data/backups/` |
| Loyalty Point Expiry | Celery Beat (daily) | Marks expired loyalty points as void |
| Low-Stock Notification | Post-sale event | Checks thresholds, writes alerts to `notifications` table |

**Task result tracking:**
```
POST /api/v1/reports/export  →  202 Accepted  {task_id: "abc123"}
GET  /api/v1/tasks/abc123    →  {status: "PENDING"|"SUCCESS"|"FAILURE", result_url: ...}
```

### 4.7 ML Inference Layer

**Technology:** scikit-learn, LightGBM, XGBoost, Pandas, Joblib

ML inference runs **in-process** within the FastAPI/Celery workers in Phase 1. No separate model serving infrastructure is required.

| Model | Algorithm | Purpose | Retrain Frequency |
|-------|-----------|---------|------------------|
| Demand Forecasting | LightGBM (time-series features) | Predict next 7/30-day sales per SKU | Weekly |
| Customer Segmentation | K-Means + RFM features | Segment customers by value/behaviour | Weekly |
| Reorder Point Calculator | Statistical (Gaussian lead-time model) | Suggest reorder quantities | On demand |
| Sales Anomaly Detector | Isolation Forest | Flag unusual transaction patterns | Daily |
| Price Elasticity Estimator | XGBoost regression | Estimate demand sensitivity to price | Monthly |

**Model lifecycle:**
```
Training (Celery task)
  → Pandas feature engineering from PostgreSQL
  → Model fit / cross-validation
  → Joblib dump to /data/models/{model_name}_v{timestamp}.pkl
  → Atomic symlink swap: /data/models/{model_name}_latest.pkl → new file
  → Old model retained for 30 days

Inference (FastAPI endpoint)
  → Load model at startup into module-level cache (lazy, thread-safe)
  → Reload on SIGHUP or version mismatch detected
```

---

## 5. Module Dependencies

```mermaid
flowchart TD
    AUTH["auth\n(Authentication & RBAC)"]
    ADMIN["admin\n(Users, Settings, Backup)"]
    INV["inventory\n(Products, Stock)"]
    SALES["sales\n(POS, Transactions)"]
    CRM["crm\n(Customers, Loyalty)"]
    PURCH["purchasing\n(Suppliers, POs)"]
    RPT["reporting\n(Reports, Dashboard)"]
    ML["analytics\n(ML, Forecasts)"]
    CORE["core\n(Config, DB, Security, Events)"]

    AUTH --> CORE
    ADMIN --> CORE
    ADMIN --> AUTH
    INV --> CORE
    INV --> AUTH
    SALES --> CORE
    SALES --> AUTH
    SALES --> INV
    SALES --> CRM
    CRM --> CORE
    CRM --> AUTH
    PURCH --> CORE
    PURCH --> AUTH
    PURCH --> INV
    RPT --> CORE
    RPT --> AUTH
    RPT --> SALES
    RPT --> INV
    RPT --> CRM
    RPT --> PURCH
    ML --> CORE
    ML --> AUTH
    ML --> SALES
    ML --> INV
    ML --> CRM

    style CORE fill:#2d6a9f,color:#fff
    style AUTH fill:#5a4a8a,color:#fff
```

> **Dependency rule:** Arrows point in the direction of dependency (A → B means A uses B). The `core` module has no dependencies on any domain module. Domain modules may only depend on `core` and `auth`; cross-domain dependencies (e.g., `sales → inventory`) are permitted but must go through service interfaces, never raw repository calls.

---

## 6. Request Flow — Typical API Call

The sequence below traces a **POST /api/v1/sales/transactions** (create a sale) end to end.

```mermaid
sequenceDiagram
    participant Browser as Browser (React SPA)
    participant Nginx as Nginx
    participant FastAPI as FastAPI App
    participant AuthMW as Auth Middleware
    participant SalesSvc as SalesService
    participant InvSvc as InventoryService
    participant Repo as Repository / ORM
    participant PG as PostgreSQL
    participant Redis as Redis (Celery)
    participant Celery as Celery Worker

    Browser->>Nginx: POST /api/v1/sales/transactions\nAuthorization: Bearer <JWT>
    Nginx->>FastAPI: Proxied request (X-Request-ID injected)
    FastAPI->>AuthMW: Extract & validate JWT
    AuthMW->>PG: Load user + roles (cached 60s in Redis)
    AuthMW-->>FastAPI: auth_context (user_id, tenant_id, permissions)
    FastAPI->>SalesSvc: create_transaction(payload, auth_context)
    SalesSvc->>InvSvc: check_stock_availability(items)
    InvSvc->>Repo: StockRepository.get_levels(sku_ids)
    Repo->>PG: SELECT stock_levels WHERE sku_id IN (...)
    PG-->>Repo: stock rows
    Repo-->>InvSvc: StockLevel[]
    InvSvc-->>SalesSvc: availability_map

    SalesSvc->>Repo: TransactionRepository.create(transaction_data)
    Repo->>PG: BEGIN; INSERT transactions; INSERT transaction_items;\nUPDATE stock_levels; COMMIT
    PG-->>Repo: transaction record
    Repo-->>SalesSvc: Transaction

    SalesSvc->>Redis: Enqueue "post_sale_hooks" task\n(loyalty points, low-stock check)
    Redis-->>SalesSvc: task_id

    SalesSvc-->>FastAPI: TransactionResponse (Pydantic)
    FastAPI-->>Nginx: 201 Created JSON
    Nginx-->>Browser: Response

    Note over Celery,PG: Async (after response)
    Celery->>PG: Update loyalty_points for customer
    Celery->>PG: Check stock threshold → insert notification if below
```

---

## 7. Authentication & Authorization

### 7.1 Authentication — JWT

| Property | Value |
|----------|-------|
| Algorithm | HS256 (Phase 1); RS256 available via config for Phase 2 SSO |
| Access token TTL | 15 minutes |
| Refresh token TTL | 7 days (stored in `refresh_tokens` table, single-use) |
| Token storage (client) | `httpOnly` cookie (preferred) or `localStorage` (configurable) |
| Password hashing | bcrypt, cost factor 12 (via `passlib[bcrypt]`) |
| Brute-force protection | 5 failed login attempts → 15-minute account lockout |

**Token flow:**
```
POST /api/v1/auth/login     → {access_token, refresh_token, expires_in}
POST /api/v1/auth/refresh   → {access_token, expires_in}  (rotates refresh token)
POST /api/v1/auth/logout    → revokes refresh token from DB
GET  /api/v1/auth/me        → current user profile
```

### 7.2 Authorization — RBAC

```mermaid
flowchart LR
    USER["User"] -->|assigned| ROLE["Role\n(Owner, Manager,\nCashier, Warehouse,\nAnalyst, Admin)"]
    ROLE -->|has many| PERM["Permission\n(resource:action)\ne.g. sales:create\ninventory:write\nreports:export"]
    PERM -->|guards| ENDPOINT["API Endpoint"]
```

**Built-in roles and default permissions:**

| Role | Permissions |
|------|------------|
| **Owner** | All permissions (read + write + delete + admin) |
| **Store Manager** | All except system admin (backup, user management) |
| **Cashier** | `sales:create`, `sales:read`, `crm:read`, `inventory:read` |
| **Warehouse Staff** | `inventory:read`, `inventory:write`, `purchasing:read`, `purchasing:write` |
| **Data Analyst** | `reports:read`, `reports:export`, `analytics:read`, all data reads |
| **System Admin** | `admin:*` + all reads |

**FastAPI permission guard:**
```python
# Usage on any endpoint
@router.post("/transactions", dependencies=[Depends(require_permission("sales:create"))])
async def create_transaction(...): ...
```

### 7.3 Audit Logging

Every state-changing API call writes an `audit_log` record:
```sql
CREATE TABLE audit_log (
    id          BIGSERIAL PRIMARY KEY,
    tenant_id   UUID NOT NULL,
    user_id     INT NOT NULL REFERENCES users(id),
    action      TEXT NOT NULL,          -- e.g. "sales.create_transaction"
    resource    TEXT NOT NULL,          -- e.g. "transactions/42"
    payload     JSONB,                  -- sanitised request body (no PII/passwords)
    ip_address  INET,
    request_id  UUID,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 8. File Storage Strategy

All file I/O uses local filesystem paths mounted as Docker volumes. No object storage (S3/GCS) dependency in Phase 1.

```
/data/                          ← Docker volume mount point
├── exports/                    ← User-triggered CSV/Excel exports
│   └── {tenant_id}/{date}/     ← Partitioned by tenant and date
├── models/                     ← Trained ML model files
│   └── {model_name}_latest.pkl ← Symlink to current version
│   └── {model_name}_v{ts}.pkl  ← Versioned backups (30-day retention)
├── backups/                    ← pg_dump compressed archives
│   └── {date}/backup.sql.gz
├── uploads/                    ← User-uploaded files (product images, docs)
│   └── {tenant_id}/
└── logs/                       ← Application log files (if file sink enabled)
```

**Key design decisions:**
- File paths are **never stored as absolute paths** in the database — always relative to the volume root, resolved at runtime via `settings.DATA_ROOT`.
- Export files are signed with a short-lived token for download via `/api/v1/files/download?token=...` — no direct filesystem exposure.
- Phase 2 migration path: replace `LocalFileStorage` class with `S3FileStorage` implementing the same interface without touching business logic.

```python
class FileStorageService(Protocol):
    async def save(self, path: str, data: bytes) -> str: ...
    async def read(self, path: str) -> bytes: ...
    async def delete(self, path: str) -> None: ...
    async def signed_url(self, path: str, ttl_seconds: int) -> str: ...
```

---

## 9. Logging & Monitoring

### 9.1 Structured Logging

All application logs are emitted as **JSON** to stdout (captured by Docker logging driver). Format:

```json
{
  "timestamp": "2026-11-24T12:00:00.000Z",
  "level": "INFO",
  "logger": "app.modules.sales.service",
  "message": "Transaction created",
  "request_id": "7f3a1b2c-...",
  "tenant_id": "00000000-...",
  "user_id": 42,
  "transaction_id": 1234,
  "duration_ms": 48
}
```

Library: `structlog` (Python) with `python-json-logger` formatter.  
Log levels: DEBUG (dev), INFO (production default), WARNING/ERROR/CRITICAL.

### 9.2 Metrics (Optional — Phase 1.5)

Prometheus metrics exposed at `/metrics` (behind internal network, not exposed via Nginx to public):

| Metric | Type | Description |
|--------|------|-------------|
| `http_requests_total` | Counter | Requests by method, path, status code |
| `http_request_duration_seconds` | Histogram | Latency distribution by endpoint |
| `celery_tasks_total` | Counter | Tasks by name, state (success/failure) |
| `db_query_duration_seconds` | Histogram | SQLAlchemy query timing |
| `ml_inference_duration_seconds` | Histogram | Model prediction latency |
| `active_users_total` | Gauge | Currently authenticated sessions |

**Grafana dashboards** (pre-built, included in repo under `monitoring/grafana/dashboards/`):
- System Overview (CPU, memory, request rate, error rate)
- API Performance (p50/p95/p99 latency per endpoint)
- Business Metrics (sales per hour, active transactions, inventory events)
- Celery Queue Depth and Worker Status

### 9.3 Health Endpoints

```
GET /health/live    → 200 OK if process is running (Kubernetes liveness equivalent)
GET /health/ready   → 200 OK if DB + Redis reachable (readiness probe)
GET /health/full    → Detailed component status JSON (admin only)
```

---

## 10. API Versioning Strategy

### Approach: URL Path Versioning

All routes are prefixed with `/api/v1/`. This is the simplest strategy for a Phase 1 monolith and is compatible with standard API gateway routing.

**Rules:**
1. **v1 is stable.** Breaking changes (removed fields, changed types, restructured responses) require a new version (`/api/v2/`).
2. **Additive changes** (new optional fields, new endpoints) may be deployed to v1 without a version bump.
3. **Deprecation policy:** A version is announced deprecated with a `Deprecation` response header; it is removed after a minimum 6-month notice period with a migration guide.
4. The OpenAPI spec is served at `/openapi.json` only in the development environment.
5. Response envelopes follow a consistent format:
```json
{
  "data": { ... },
  "meta": { "page": 1, "per_page": 50, "total": 1234 },
  "errors": null
}
```

---

## 11. Design Decisions & Trade-offs

### Decision 1: Modular Monolith vs. Microservices

| Factor | Modular Monolith (chosen) | Microservices (alternative) |
|--------|--------------------------|----------------------------|
| **Operational complexity** | Low — single Docker Compose file | High — service mesh, service discovery, distributed tracing required |
| **Developer experience** | Simple local dev, single debugger | Complex multi-repo, local orchestration overhead |
| **Data consistency** | ACID transactions across modules | Eventual consistency; sagas/outbox pattern required |
| **Performance** | In-process calls (zero network latency) | Network hops between services add latency |
| **Team size fit** | Optimal for 3–8 developer team | Justified at 10+ teams with independent deploy cadences |
| **Phase 2 migration** | Bounded modules can be extracted cleanly | N/A |

**Decision:** Modular monolith for Phase 1. Clear module boundaries ensure we can extract services in Phase 2 without a full rewrite.

### Decision 2: Async FastAPI vs. Flask/Django

| Factor | FastAPI (chosen) | Flask | Django REST |
|--------|-----------------|-------|------------|
| **Performance** | Async I/O, Starlette ASGI — high concurrency | Sync WSGI (unless Quart) | Sync WSGI (unless ASGI channels) |
| **Type safety** | Pydantic v2 built-in, full type hints | Manual schemas | DRF serializers (verbose) |
| **OpenAPI** | Auto-generated, always accurate | Manual or flask-smorest | drf-spectacular |
| **Learning curve** | Low-medium | Low | Medium-high |
| **ML integration** | No ORM lock-in, flexible async | Simple but sync | ORM-heavy, less flexible |

**Decision:** FastAPI. Auto-documentation, async support, and Pydantic validation are critical for a data-intensive retail platform.

### Decision 3: PostgreSQL vs. MySQL vs. MongoDB

| Factor | PostgreSQL (chosen) | MySQL | MongoDB |
|--------|-------------------|-------|---------|
| **ACID compliance** | Full | Full (InnoDB) | Multi-doc transactions only |
| **JSONB/advanced types** | Excellent (JSONB indexes, arrays) | Limited | Native (but schema-less) |
| **Full-text search** | Good (`pg_trgm`, `tsvector`) | Fair | Good |
| **Analytics / window functions** | Excellent | Good | Limited |
| **SQLAlchemy support** | Mature, feature-complete | Good | Different ODM (Motor) |

**Decision:** PostgreSQL. JSONB flexibility + strong ACID guarantees + excellent window function support for analytics queries.

### Decision 4: Celery vs. FastAPI BackgroundTasks vs. ARQ

| Factor | Celery (chosen) | FastAPI BackgroundTasks | ARQ |
|--------|----------------|------------------------|-----|
| **Scheduled tasks** | Yes (Celery Beat) | No | Yes |
| **Retry logic** | Built-in | Manual | Built-in |
| **Task monitoring** | Flower UI | None | None built-in |
| **Result storage** | Redis/DB backend | None | Redis |
| **Complexity** | Medium | Low (but limited) | Low-medium |

**Decision:** Celery for robust async processing, ML training, and scheduled jobs. FastAPI `BackgroundTasks` used only for lightweight fire-and-forget within a request (e.g., audit log write).

### Decision 5: In-Process ML vs. Dedicated Model Server (MLflow, Triton)

| Factor | In-Process Joblib (chosen) | Dedicated Model Server |
|--------|---------------------------|----------------------|
| **Operational overhead** | None | Significant (extra container, health checks) |
| **Latency** | Zero network | 1–5ms network hop |
| **Concurrency** | GIL-limited (use Celery workers) | Native multi-threading |
| **Model versioning** | Manual symlinks | Built-in (MLflow) |
| **Phase 2 fit** | Extract to dedicated service easily | Already a service |

**Decision:** In-process for Phase 1. ML workloads are batch-oriented (forecast on demand, not real-time scoring). Extract to a dedicated MLflow server in Phase 2 when model count and traffic justify it.

---

## 12. Future SaaS Expansion Design

### 12.1 Multi-Tenant Schema Strategy

Phase 1 uses the **shared database, shared schema** model with `tenant_id` isolation enforced at the application layer. The upgrade path to a production SaaS is incremental:

```mermaid
flowchart LR
    P1["Phase 1\nSingle DB\nShared Schema\ntenant_id column\n(app-level isolation)"]
    P2["Phase 2\nShared DB\nSeparate Schemas\nPostgreSQL RLS\n(search_path isolation)"]
    P3["Phase 3\nSeparate DB per tier\n(Enterprise: dedicated\nStandard: shared)"]

    P1 -->|schema-per-tenant migration| P2
    P2 -->|provisioning automation| P3
```

**Phase 1 preparation steps already in place:**
- Every table has `tenant_id UUID NOT NULL`
- All repository queries include `WHERE tenant_id = :tenant_id` (enforced by `BaseRepository`)
- `settings.TENANT_ID` is loaded at startup; in Phase 2 this becomes request-scoped from the JWT `claims.tenant_id`
- No cross-tenant joins exist anywhere in the codebase (lint rule enforced)

### 12.2 SaaS Infrastructure Additions (Phase 2 Roadmap)

| Component | Phase 1 | Phase 2 SaaS |
|-----------|---------|-------------|
| Tenant provisioning | Manual Docker Compose deployment | Automated via tenant onboarding API + Terraform |
| Auth | Local JWT | OAuth 2.0 / OpenID Connect (Auth0 or Keycloak) |
| File storage | Local volume | S3-compatible object storage (MinIO → AWS S3) |
| Database | Single PostgreSQL instance | PostgreSQL clusters with schema-per-tenant |
| ML serving | In-process | Dedicated MLflow + model registry |
| Monitoring | Optional Prometheus/Grafana | Centralised observability (Datadog / Grafana Cloud) |
| Billing | N/A | Stripe integration via billing service |
| CDN | Nginx static serving | CloudFront / Cloudflare for static assets |

### 12.3 Configuration-Driven Feature Flags

The platform includes a `feature_flags` table from day one, allowing operators to enable/disable features per tenant without redeployment:

```python
class FeatureFlag(str, Enum):
    ML_FORECASTING = "ml_forecasting"
    LOYALTY_POINTS = "loyalty_points"
    MULTI_STORE = "multi_store"
    EDI_INTEGRATION = "edi_integration"
    ADVANCED_ANALYTICS = "advanced_analytics"
```

This powers both the Phase 1 "lite vs. full edition" differentiation and Phase 2 subscription tier gating.

---

*End of SYSTEM_ARCHITECTURE.md*
