# Technology Stack — RETAILCORE (Enterprise Retail Intelligence)
**Document Version:** 1.0  
**Phase:** Phase 1 (MVP)  
**Last Updated:** 2026-11-24  
**Status:** Approved for Development

---

## Table of Contents

1. [Stack Summary](#1-stack-summary)
2. [Full Technology Stack Table](#2-full-technology-stack-table)
3. [Frontend Technologies](#3-frontend-technologies)
4. [Backend Technologies](#4-backend-technologies)
5. [Database & Caching](#5-database--caching)
6. [Data Processing & Machine Learning](#6-data-processing--machine-learning)
7. [Infrastructure & Deployment](#7-infrastructure--deployment)
8. [Testing Tools](#8-testing-tools)
9. [Developer Tooling](#9-developer-tooling)
10. [Alternatives Considered & Rejected](#10-alternatives-considered--rejected)
11. [Version Compatibility Matrix](#11-version-compatibility-matrix)
12. [Licensing Summary](#12-licensing-summary)

---

## 1. Stack Summary

```mermaid
flowchart LR
    subgraph FE["Frontend"]
        R["React 18"]
        TS["TypeScript 5"]
        V["Vite 5"]
        TW["Tailwind CSS 3"]
        RQ["React Query 5"]
        RR["React Router 6"]
        RC["Recharts 2"]
        AX["Axios 1.x"]
    end

    subgraph BE["Backend"]
        PY["Python 3.11+"]
        FA["FastAPI 0.110+"]
        SA["SQLAlchemy 2.0"]
        AL["Alembic 1.13+"]
        PD["Pydantic v2"]
        CE["Celery 5"]
    end

    subgraph DB["Data Layer"]
        PG["PostgreSQL 15+"]
        RD["Redis 7"]
    end

    subgraph ML["ML / Data"]
        PA["Pandas 2.0"]
        NP["NumPy 1.26"]
        SK["scikit-learn 1.4"]
        LG["LightGBM 4"]
        XG["XGBoost 2"]
        JB["Joblib 1.3"]
    end

    subgraph INF["Infrastructure"]
        DC["Docker Compose"]
        DK["Docker"]
        NG["Nginx"]
    end

    FE -->|HTTP/JSON| BE
    BE --> DB
    BE --> ML
    INF -->|hosts| FE & BE & DB
```

---

## 2. Full Technology Stack Table

| Layer | Technology | Version | License | Rationale |
|-------|-----------|---------|---------|-----------|
| **Frontend Framework** | React | 18.3+ | MIT | Industry-standard, massive ecosystem, concurrent rendering, fine-grained re-renders |
| **Language (Frontend)** | TypeScript | 5.4+ | Apache-2.0 | Static typing eliminates entire classes of runtime bugs; first-class IDE support |
| **Build Tool** | Vite | 5.2+ | MIT | Native ES modules, sub-100ms HMR, faster than CRA/Webpack for development |
| **CSS Framework** | Tailwind CSS | 3.4+ | MIT | Utility-first, eliminates CSS naming bikeshedding, PurgeCSS for minimal bundle |
| **Data Fetching** | React Query (TanStack Query) | 5.x | MIT | Server state management, caching, background refresh, optimistic mutations |
| **Routing** | React Router | 6.23+ | MIT | Declarative routing, nested layouts, lazy chunk loading |
| **Charts** | Recharts | 2.12+ | MIT | React-native SVG charts, composable, responsive |
| **HTTP Client** | Axios | 1.7+ | MIT | Interceptors for auth token injection, error normalisation, timeout handling |
| **Form Handling** | React Hook Form | 7.x | MIT | Uncontrolled forms with minimal re-renders; Zod integration |
| **Form Validation** | Zod | 3.x | MIT | TypeScript-first schema validation, shares types with backend Pydantic schemas |
| **UI Components** | Headless UI | 2.x | MIT | Accessible unstyled components (Modal, Combobox, Switch) |
| **Icons** | Lucide React | 0.370+ | ISC | Consistent, tree-shakable SVG icon set |
| **Language (Backend)** | Python | 3.11+ | PSF | Performance improvements (3.11 is 25% faster than 3.10), match statement, `tomllib` |
| **Web Framework** | FastAPI | 0.110+ | MIT | Async ASGI, automatic OpenAPI, Pydantic integration, type-safe dependency injection |
| **ASGI Server** | Uvicorn | 0.29+ | BSD-3 | Production ASGI server; run with `--workers` flag or Gunicorn UvicornWorker |
| **Data Validation** | Pydantic | v2.7+ | MIT | 5–50× faster than v1 (Rust core), strict mode, JSON schema generation |
| **ORM** | SQLAlchemy | 2.0+ | MIT | Mature async ORM, type-annotated Mapped[] syntax, excellent PostgreSQL support |
| **Migrations** | Alembic | 1.13+ | MIT | First-party SQLAlchemy migration tool, autogenerate + manual revision workflow |
| **JWT** | python-jose[cryptography] | 3.3+ | MIT | JOSE/JWT standard implementation; supports HS256 and RS256 |
| **Password Hashing** | passlib[bcrypt] | 1.7+ | BSD-2 | Industry-standard bcrypt with adjustable cost factor |
| **Settings** | pydantic-settings | 2.x | MIT | Environment variable loading with Pydantic validation |
| **Async HTTP (internal)** | httpx | 0.27+ | BSD-3 | Async HTTP client for internal service calls (future webhook/EDI) |
| **Task Queue** | Celery | 5.3+ | BSD-3 | Distributed task execution, retry logic, Celery Beat scheduler |
| **Logging** | structlog | 24.x | Apache-2.0 / MIT | Structured JSON logging, context variables, processor pipeline |
| **API Rate Limiting** | slowapi | 0.1+ | MIT | FastAPI-native rate limiting based on Limits library |
| **Primary Database** | PostgreSQL | 15+ | PostgreSQL | Advanced SQL, JSONB, full-text search, window functions, ACID compliance |
| **DB Admin (optional)** | pgAdmin 4 | 8.x | PostgreSQL | Web-based PostgreSQL administration panel (dev/staging only) |
| **Cache & Broker** | Redis | 7.2+ | RSALv2 / SSPL | In-memory data store; Celery broker + result backend + API response cache |
| **Data Processing** | Pandas | 2.2+ | BSD-3 | De-facto standard for tabular data manipulation; DataFrame-based feature engineering |
| **Numerical Computing** | NumPy | 1.26+ | BSD-3 | Foundation for all numerical operations; Pandas/scikit-learn dependency |
| **ML Framework** | scikit-learn | 1.4+ | BSD-3 | Clustering (KMeans), anomaly detection (IsolationForest), preprocessing pipelines |
| **Gradient Boosting** | LightGBM | 4.3+ | MIT | State-of-the-art tabular ML; faster and more memory-efficient than XGBoost on large datasets |
| **Gradient Boosting (alt)** | XGBoost | 2.0+ | Apache-2.0 | Used for price elasticity and cases where DART boosting is preferred |
| **Model Persistence** | Joblib | 1.3+ | BSD-3 | Efficient serialisation of NumPy arrays embedded in scikit-learn/LGB pipelines |
| **Containerisation** | Docker | 26+ | Apache-2.0 | Standard container runtime; reproducible environments |
| **Orchestration** | Docker Compose | v2.26+ | Apache-2.0 | Multi-container local and production deployment; single-file topology |
| **Reverse Proxy** | Nginx | 1.25+ | BSD-2 | Static file serving, TLS termination, proxy buffering, gzip compression |
| **Testing (Backend)** | Pytest | 8.x | MIT | Python's de-facto test runner; fixture-based, plugin ecosystem |
| **Async Testing** | pytest-asyncio | 0.23+ | Apache-2.0 | Async test coroutine support for FastAPI endpoint testing |
| **API Testing** | httpx | 0.27+ | BSD-3 | Async test client for FastAPI (`TestClient` compatible) |
| **DB Testing** | pytest-postgresql | 6.x | LGPL | Ephemeral PostgreSQL instance per test run |
| **Coverage** | pytest-cov | 5.x | MIT | Coverage reporting integrated with pytest |
| **Testing (Frontend)** | Vitest | 1.x | MIT | Vite-native unit test runner; faster than Jest for Vite projects |
| **Component Testing** | React Testing Library | 14.x | MIT | Tests user behavior, not implementation details |
| **Linting (Frontend)** | ESLint | 9.x | MIT | Static analysis; `eslint-plugin-react`, `@typescript-eslint` |
| **Formatting (Frontend)** | Prettier | 3.x | MIT | Opinionated, zero-config code formatter; eliminates style debates |
| **Linting (Backend)** | Ruff | 0.4+ | MIT | Rust-based Python linter; replaces Flake8 + isort + pyupgrade in one tool |
| **Formatting (Backend)** | Black | 24.x | MIT | PEP8-compliant, uncompromising formatter |
| **Import Sorting** | isort | 5.x | MIT | Deterministic import ordering; Black-compatible profile |
| **Type Checking** | mypy | 1.10+ | MIT | Static type checking; strict mode on domain modules |
| **Pre-commit Hooks** | pre-commit | 3.x | MIT | Runs linters/formatters before every commit |

---

## 3. Frontend Technologies

### 3.1 React 18

React 18 introduces the **Concurrent Renderer**, enabling features like `Suspense` for data fetching and `useTransition` for non-blocking UI updates — critical for a POS screen that must remain responsive during network calls.

**Key React 18 features used:**
- `Suspense` boundaries for lazy-loaded route chunks
- `useTransition` for non-blocking search/filter updates in product lists
- `startTransition` for deferred state updates in large inventory grids
- Concurrent `createRoot` renderer (not legacy `render()`)

### 3.2 TypeScript 5

TypeScript 5.4+ enables:
- **`satisfies` operator** — validates literal types without widening (used in route config objects)
- **Const type parameters** — more precise inference for generic hooks
- **Shared types with backend** — TypeScript interfaces generated from FastAPI's OpenAPI spec via `openapi-typescript`

```bash
# Type generation from OpenAPI spec
npx openapi-typescript http://localhost:8000/api/v1/openapi.json -o src/types/api.d.ts
```

### 3.3 Vite 5

| Configuration | Setting |
|--------------|---------|
| Development HMR | `<100ms` module hot-replacement |
| Build output | ESM + legacy IIFE for older browsers (via `@vitejs/plugin-legacy`) |
| Code splitting | Automatic per-route chunks; manual chunks for large libraries |
| Environment variables | Vite `VITE_` prefix convention, type-safe with `src/env.d.ts` |
| Proxy | `/api` proxied to backend in development |

### 3.4 Tailwind CSS 3

Tailwind is configured with:
- Custom design tokens (brand colours, typography scale) in `tailwind.config.ts`
- `@apply` directives in component CSS files for complex reusable patterns
- `tailwind-merge` + `clsx` for conditional class composition
- Dark mode support via `class` strategy (toggled by `useTheme` hook)
- PurgeCSS content scanning configured for all `src/**/*.{tsx,ts}` files

### 3.5 React Query v5

TanStack Query v5 (React Query) manages all server state:

```typescript
// Example: optimistic update on stock adjustment
const mutation = useMutation({
  mutationFn: adjustStock,
  onMutate: async (variables) => {
    await queryClient.cancelQueries({ queryKey: ['stock', variables.sku] });
    const previous = queryClient.getQueryData(['stock', variables.sku]);
    queryClient.setQueryData(['stock', variables.sku], (old) => ({
      ...old,
      quantity: old.quantity + variables.delta,
    }));
    return { previous };
  },
  onError: (err, variables, context) => {
    queryClient.setQueryData(['stock', variables.sku], context.previous);
  },
  onSettled: () => queryClient.invalidateQueries({ queryKey: ['stock'] }),
});
```

---

## 4. Backend Technologies

### 4.1 Python 3.11+

Python 3.11 delivers **10–60% speed improvement** over 3.10 through a specialising adaptive interpreter. For a data-processing-heavy application this directly impacts API latency for analytics endpoints.

**Version minimum: 3.11** (required for `tomllib` stdlib, `ExceptionGroup`, `Self` type)

### 4.2 FastAPI 0.110+

FastAPI is chosen over Flask, Django, and Litestar for:

1. **Native async** — All database I/O, HTTP calls, and file operations are non-blocking
2. **Pydantic v2 built-in** — Request/response validation is first-class, not a plugin
3. **OpenAPI auto-generation** — Documentation is always accurate because it comes from the same type hints that run in production
4. **Dependency injection** — Clean, testable architecture; database sessions, auth context, pagination are all injected via `Depends()`

### 4.3 SQLAlchemy 2.0

SQLAlchemy 2.0's **new-style `Mapped[]` annotation syntax** provides fully type-annotated ORM models:

```python
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Numeric

class Product(Base):
    __tablename__ = "products"
    
    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    is_active: Mapped[bool] = mapped_column(default=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"))
    category: Mapped["Category"] = relationship(back_populates="products")
```

**Async session configuration:**
```python
engine = create_async_engine(settings.DATABASE_URL, pool_size=20, max_overflow=10)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
```

### 4.4 Pydantic v2

Pydantic v2's Rust core (`pydantic-core`) provides **5–17× validation throughput** improvement over v1. Key usage patterns:

```python
class TransactionCreateRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    
    customer_id: int | None = None
    items: list[TransactionItemRequest] = Field(min_length=1, max_length=200)
    payment_method: PaymentMethod
    discount_code: str | None = Field(default=None, max_length=50)
    notes: str | None = Field(default=None, max_length=500)
```

### 4.5 Celery 5 + Redis

Celery configuration:

```python
# app/tasks/celery_app.py
from celery import Celery

celery = Celery(
    "retailcore",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.tasks.export_tasks", "app.tasks.ml_tasks", "app.tasks.maintenance_tasks"],
)

celery.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,          # Prevents task loss on worker crash
    worker_prefetch_multiplier=1, # Fair task distribution
    result_expires=86400,         # 24 hours
)
```

---

## 5. Database & Caching

### 5.1 PostgreSQL 15+

**Why PostgreSQL over alternatives:**

| Requirement | PostgreSQL | MySQL 8 | MongoDB 7 |
|------------|-----------|---------|-----------|
| Complex analytics queries | ✅ Excellent window functions | ✅ Good | ⚠️ Limited |
| JSONB with indexing | ✅ GIN/GiST indexes on JSONB | ⚠️ JSON (partial) | ✅ Native |
| Full ACID transactions | ✅ | ✅ | ⚠️ Multi-doc only |
| Full-text search (pg_trgm) | ✅ | ⚠️ FULLTEXT basic | ✅ Atlas Search |
| Table partitioning | ✅ Declarative | ✅ | ✅ Sharding |
| SQLAlchemy async support | ✅ asyncpg driver | ✅ aiomysql | ❌ Different ODM |
| Free / open-source | ✅ | ✅ (some GPL) | ✅ SSPL (restrictions) |

**PostgreSQL extensions enabled:**

```sql
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";   -- UUID generation
CREATE EXTENSION IF NOT EXISTS "pg_trgm";     -- Trigram full-text search
CREATE EXTENSION IF NOT EXISTS "btree_gin";   -- GIN indexes for composite types
CREATE EXTENSION IF NOT EXISTS "pgcrypto";    -- Cryptographic functions
```

### 5.2 Redis 7.2+

Redis serves multiple roles in the platform:

| Role | Redis Data Structure | TTL / Eviction |
|------|---------------------|----------------|
| Celery task broker | Lists (FIFO queue) | Consumed on dequeue |
| Celery result backend | Hash | 24 hours |
| API response cache | String (JSON) | 60s–5min depending on endpoint |
| Auth user session cache | Hash | Matches JWT access token TTL (15min) |
| Rate limit counters | String + INCR | Rolling 1-minute window |
| Dashboard KPI cache | String (JSON) | 5 minutes |
| POS product search cache | Sorted Set | 10 minutes, invalidated on product update |

**Redis eviction policy:** `allkeys-lru` — allows Redis to evict least-recently-used keys when memory is full, ensuring the broker queue is not impacted by cache overflow.

---

## 6. Data Processing & Machine Learning

### 6.1 Pandas 2.0 + NumPy

Pandas 2.0 introduces **Copy-on-Write** (CoW) semantics, eliminating a major class of silent data mutation bugs common in retail analytics pipelines. The platform targets Pandas 2.2+ which has CoW enabled by default.

**Primary use cases:**
- Loading and transforming sales history from PostgreSQL (`pd.read_sql_query` via SQLAlchemy connection)
- Feature engineering for ML models (rolling averages, lag features, one-hot encoding)
- Generating CSV/Excel exports (`DataFrame.to_csv()`, `DataFrame.to_excel()`)
- Report aggregation before persisting to `report_cache` table

### 6.2 scikit-learn 1.4+

Used for:
- **K-Means clustering** — Customer segmentation (RFM-based)
- **Isolation Forest** — Sales anomaly detection
- **Pipeline API** — Chained preprocessing + model in a single serialisable object
- **StandardScaler / MinMaxScaler** — Feature normalisation
- **train_test_split, cross_val_score** — Model evaluation

### 6.3 LightGBM 4.3+

Primary gradient boosting library for:
- **Demand forecasting** — Time-series tabular features (day of week, month, lag sales, promotions)
- **Preferred over XGBoost** for most tasks due to: faster training, lower memory, native categorical feature support

**Key hyperparameters tuned:**
```python
params = {
    "objective": "regression",
    "metric": "rmse",
    "num_leaves": 63,
    "learning_rate": 0.05,
    "feature_fraction": 0.8,
    "bagging_fraction": 0.8,
    "bagging_freq": 5,
    "min_child_samples": 20,
    "n_estimators": 500,
}
```

### 6.4 XGBoost 2.0+

Used for:
- **Price elasticity modelling** — Where DART boosting (Dropout Additive Regression Trees) gives better calibration
- **Fallback model** — When LightGBM cannot converge on a particular SKU's data

### 6.5 Joblib 1.3+

All trained models are persisted with Joblib:

```python
import joblib

# Save
pipeline = Pipeline([('scaler', StandardScaler()), ('model', lgb_model)])
joblib.dump(pipeline, f"/data/models/demand_{sku_id}_v{timestamp}.pkl", compress=3)

# Load (with memory-mapped arrays for large models)
pipeline = joblib.load("/data/models/demand_forecast_latest.pkl", mmap_mode='r')
```

**Why Joblib over Pickle:**
- Efficient serialisation of large NumPy arrays (memory-mapped loading)
- Compression support (zlib/lz4)
- Parallel model saving
- More secure than raw pickle for managed model files

---

## 7. Infrastructure & Deployment

### 7.1 Docker + Docker Compose

The complete platform is defined in a single `docker-compose.yml`:

```
Services:
├── nginx         — Reverse proxy + static file server (port 80/443)
├── backend       — FastAPI application (Uvicorn, 4 workers)
├── celery-worker — Celery task worker (2 replicas)
├── celery-beat   — Celery periodic task scheduler (1 instance)
├── postgres      — PostgreSQL 15 database
├── redis         — Redis 7 broker + cache
└── pgadmin       — pgAdmin 4 (profile: dev only, disabled in production)

Volumes:
├── postgres_data — PostgreSQL data directory (named volume)
├── redis_data    — Redis persistence (AOF + RDB)
└── app_data      — Application data (/data/exports, /data/models, /data/backups)
```

**Production deployment checklist:**
- `POSTGRES_PASSWORD` and `SECRET_KEY` loaded from Docker secrets or `.env.production` (never committed)
- Nginx configured with `ssl_certificate` paths for HTTPS
- `restart: always` on all services
- `healthcheck` on postgres and redis (backend waits for them before starting)
- Read-only container filesystem except for explicitly writable volumes

### 7.2 Nginx 1.25+

Nginx configuration responsibilities:

```nginx
# /etc/nginx/conf.d/app.conf
server {
    listen 80;
    server_name _;

    # Static SPA — serve directly from built files
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;  # SPA fallback
        expires 1y;
        add_header Cache-Control "public, immutable";
    }

    # API proxy
    location /api/ {
        proxy_pass http://backend:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 300s;    # Allow long-running report requests
        client_max_body_size 50M;   # For file uploads
    }

    # WebSocket (future: real-time notifications)
    location /ws/ {
        proxy_pass http://backend:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

---

## 8. Testing Tools

### 8.1 Backend Testing

| Tool | Version | Purpose |
|------|---------|---------|
| `pytest` | 8.x | Test runner; parametrize, fixtures, markers |
| `pytest-asyncio` | 0.23+ | `async def test_` coroutine support |
| `httpx` | 0.27+ | FastAPI `AsyncClient` for integration tests |
| `pytest-postgresql` | 6.x | Ephemeral PostgreSQL per test session |
| `factory-boy` | 3.x | Test data factories (ProductFactory, UserFactory) |
| `Faker` | 24.x | Realistic fake data generation |
| `pytest-cov` | 5.x | Coverage; target ≥80% on domain modules |
| `respx` | 0.21+ | Mock `httpx` calls in tests |

**Test structure:**
```
backend/tests/
├── unit/            # Pure business logic tests (no DB)
│   └── modules/
│       ├── test_sales_service.py
│       └── test_inventory_service.py
├── integration/     # Tests with real PostgreSQL (pytest-postgresql)
│   └── api/
│       ├── test_sales_api.py
│       └── test_inventory_api.py
└── conftest.py      # Shared fixtures: db session, auth token, test client
```

### 8.2 Frontend Testing

| Tool | Version | Purpose |
|------|---------|---------|
| `Vitest` | 1.x | Unit/integration test runner (Vite-native, Jest-compatible API) |
| `@testing-library/react` | 14.x | Component tests: render, user-event, queries |
| `@testing-library/user-event` | 14.x | Realistic user interaction simulation |
| `msw` (Mock Service Worker) | 2.x | API mocking at network layer for integration tests |
| `@vitest/coverage-v8` | 1.x | V8 coverage instrumentation |
| `Playwright` | 1.44+ | End-to-end browser tests for critical POS flows |

**Coverage targets:**

| Layer | Minimum Coverage |
|-------|----------------|
| Backend domain services | 85% |
| Backend API routers | 75% |
| Frontend utility functions | 80% |
| Frontend React components | 60% |
| ML model training pipelines | 70% |

---

## 9. Developer Tooling

### 9.1 Code Quality

| Tool | Config File | Responsibility |
|------|------------|---------------|
| **Black** | `pyproject.toml` | Python formatting (line length 88) |
| **Ruff** | `pyproject.toml` | Python linting (replaces Flake8, isort, pyupgrade) |
| **mypy** | `mypy.ini` | Static type checking (strict on `app/modules/`) |
| **ESLint** | `eslint.config.js` | TypeScript/React linting (Airbnb + React rules) |
| **Prettier** | `.prettierrc` | Frontend formatting (TypeScript, CSS, JSON) |
| **pre-commit** | `.pre-commit-config.yaml` | Runs all checks before every commit |

**`pyproject.toml` configuration:**
```toml
[tool.black]
line-length = 88
target-version = ["py311"]

[tool.ruff]
line-length = 88
target-version = "py311"
select = ["E", "F", "I", "UP", "B", "SIM", "TCH"]
ignore = ["E501"]  # Black handles line length

[tool.mypy]
python_version = "3.11"
strict = true
plugins = ["pydantic.mypy", "sqlalchemy.ext.mypy.plugin"]
```

### 9.2 Pre-commit Hook Configuration

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    hooks: [trailing-whitespace, end-of-file-fixer, check-yaml, check-merge-conflict]
  - repo: https://github.com/psf/black
    hooks: [black]
  - repo: https://github.com/astral-sh/ruff-pre-commit
    hooks: [ruff, ruff-format]
  - repo: https://github.com/pre-commit/mirrors-mypy
    hooks: [mypy]
  - repo: https://github.com/pre-commit/mirrors-eslint
    hooks: [eslint]
  - repo: https://github.com/pre-commit/mirrors-prettier
    hooks: [prettier]
```

### 9.3 Environment Management

| Tool | Purpose |
|------|---------|
| `python-dotenv` / `pydantic-settings` | Backend env vars from `.env` file |
| Vite `.env.*` | Frontend env vars (`VITE_API_URL`, etc.) |
| `pyenv` | Python version management on developer machines |
| `nvm` / `fnm` | Node version management (Node 20 LTS minimum) |
| Docker Compose override files | `docker-compose.override.yml` for dev; `docker-compose.prod.yml` for production |

---

## 10. Alternatives Considered & Rejected

### 10.1 Frontend Framework Alternatives

| Alternative | Reason Rejected |
|------------|----------------|
| **Vue 3** | Smaller ecosystem for data-intensive dashboards; fewer enterprise component libraries; team familiarity lower |
| **Angular 17** | Heavier boilerplate; overkill for a single-domain SPA; slower iteration speed |
| **SvelteKit** | Excellent DX but smaller community; fewer charting/UI library options for retail BI use case |
| **Next.js** | SSR adds complexity without benefit (app is behind auth, no SEO requirement); client-side SPA is simpler |
| **Create React App (CRA)** | Deprecated; slow builds; replaced by Vite in the React ecosystem |

### 10.2 Backend Framework Alternatives

| Alternative | Reason Rejected |
|------------|----------------|
| **Django REST Framework** | Synchronous by default; heavier ORM coupling; template-oriented heritage conflicts with API-first design; Pydantic integration is bolted on |
| **Flask + marshmallow** | No native async; manual OpenAPI maintenance; lacks DI system |
| **Litestar** | Promising async framework but significantly smaller community; fewer production case studies at time of evaluation |
| **Node.js (Express/NestJS)** | Python required for ML stack; two-language codebase adds operational complexity |
| **Go (gin/echo)** | Go is excellent for high-throughput services but lacks mature ML/data science libraries; Python is essential for the analytics modules |

### 10.3 Database Alternatives

| Alternative | Reason Rejected |
|------------|----------------|
| **MySQL 8** | Lacks advanced JSONB indexing; weaker window functions; `utf8mb4` charset history of issues |
| **MongoDB** | Eventual consistency makes financial transaction logic complex; no JOINs forces denormalisation that hurts reporting queries |
| **SQLite** | No concurrency for multi-user POS; not suitable for production multi-user workloads |
| **CockroachDB** | Distributed SQL adds operational overhead; PostgreSQL compatibility gaps |
| **TimescaleDB** | Excellent for time-series only; general retail data doesn't benefit enough to justify specialised DB |

### 10.4 ML / Data Alternatives

| Alternative | Reason Rejected |
|------------|----------------|
| **TensorFlow / PyTorch** | Deep learning frameworks are overkill for tabular retail data; slower to train and serve; LightGBM/XGBoost outperform on structured data |
| **Prophet (Meta)** | Good for univariate forecasting but underperforms on feature-rich tabular data; LightGBM with lag features is more flexible |
| **Statsmodels (ARIMA/SARIMA)** | Adequate for single-series forecasting but doesn't scale to hundreds of SKUs without individual model per SKU |
| **H2O AutoML** | Java dependency; heavy JVM overhead; AutoML black-box nature makes it hard to explain predictions to store owners |
| **MLflow** | Excellent tool but adds operational overhead in Phase 1; planned for Phase 2 when model count justifies a model registry |

### 10.5 Task Queue Alternatives

| Alternative | Reason Rejected |
|------------|----------------|
| **FastAPI BackgroundTasks** | No persistence — tasks lost on restart; no retry; no scheduling; no monitoring |
| **RQ (Redis Queue)** | Simpler than Celery but lacks Beat scheduler, priority queues, and canvas workflow primitives |
| **ARQ** | Async-native and simpler, but no Beat scheduler, no Flower monitoring, smaller community |
| **Dramatiq** | Good alternative but smaller ecosystem; Celery has stronger integration with Django/FastAPI patterns |

---

## 11. Version Compatibility Matrix

| Component | Minimum Version | Tested Version | Python/Node Requirement |
|-----------|----------------|---------------|------------------------|
| Python | 3.11 | 3.11.9 | — |
| FastAPI | 0.110.0 | 0.111.0 | Python 3.11+ |
| SQLAlchemy | 2.0.0 | 2.0.30 | Python 3.11+ |
| Pydantic | 2.7.0 | 2.7.4 | Python 3.11+ |
| Alembic | 1.13.0 | 1.13.1 | Python 3.11+ |
| Celery | 5.3.0 | 5.4.0 | Python 3.11+ |
| Pandas | 2.1.0 | 2.2.2 | Python 3.9+ |
| NumPy | 1.25.0 | 1.26.4 | Python 3.9+ |
| scikit-learn | 1.4.0 | 1.4.2 | Python 3.9+ |
| LightGBM | 4.3.0 | 4.3.0 | Python 3.8+ |
| XGBoost | 2.0.0 | 2.1.0 | Python 3.8+ |
| PostgreSQL | 15.0 | 15.6 | — |
| Redis | 7.0.0 | 7.2.5 | — |
| Node.js | 20.0.0 (LTS) | 20.14.0 | — |
| React | 18.0.0 | 18.3.1 | Node 20+ |
| TypeScript | 5.4.0 | 5.4.5 | Node 20+ |
| Vite | 5.2.0 | 5.2.13 | Node 18+ |
| Tailwind CSS | 3.4.0 | 3.4.4 | Node 16+ |
| Docker | 25.0.0 | 26.1.4 | — |
| Docker Compose | 2.24.0 | 2.27.1 | — |
| Nginx | 1.24.0 | 1.25.5 | — |

---

## 12. Licensing Summary

All chosen technologies use open-source licences that are compatible with commercial use and do **not** impose copyleft obligations on the application code itself.

| Component | License | Commercial Use | Copyleft Risk |
|-----------|---------|---------------|---------------|
| React | MIT | ✅ Free | ❌ None |
| TypeScript | Apache-2.0 | ✅ Free | ❌ None |
| Vite | MIT | ✅ Free | ❌ None |
| Tailwind CSS | MIT | ✅ Free | ❌ None |
| FastAPI | MIT | ✅ Free | ❌ None |
| SQLAlchemy | MIT | ✅ Free | ❌ None |
| Pydantic | MIT | ✅ Free | ❌ None |
| Alembic | MIT | ✅ Free | ❌ None |
| Celery | BSD-3 | ✅ Free | ❌ None |
| scikit-learn | BSD-3 | ✅ Free | ❌ None |
| LightGBM | MIT | ✅ Free | ❌ None |
| XGBoost | Apache-2.0 | ✅ Free | ❌ None |
| Pandas | BSD-3 | ✅ Free | ❌ None |
| NumPy | BSD-3 | ✅ Free | ❌ None |
| Joblib | BSD-3 | ✅ Free | ❌ None |
| PostgreSQL | PostgreSQL License | ✅ Free | ❌ None |
| Redis | RSALv2 / SSPL | ⚠️ See note | ⚠️ See note |
| Nginx | BSD-2 | ✅ Free | ❌ None |
| Docker | Apache-2.0 | ✅ Free | ❌ None |
| Pytest | MIT | ✅ Free | ❌ None |

> [!WARNING]
> **Redis Licensing:** Redis 7.4+ changed from BSD-3 to RSALv2/SSPL. For self-hosted installations where Redis is used **internally** (not offered as a service to third parties), this does **not** impose obligations. However, if the platform is ever delivered as a managed SaaS where Redis is offered as a hosted service, legal review is required. Consider **Valkey** (Linux Foundation fork, BSD-3) as a drop-in replacement for SaaS deployments.

> [!NOTE]
> **pgAdmin 4** is licensed under the PostgreSQL Licence and is used as a development/administration tool only — it is not bundled in the production deployment.

> [!TIP]
> Run `pip-licenses --format=markdown --order=license` (via `pip-licenses` package) and `npx license-checker --summary` as part of CI to automatically detect licence changes in transitive dependencies.

---

*End of TECH_STACK.md*
