# Self-Hosted Deployment Architecture
## Retail Intelligence Platform — Docker-Based Deployment Guide

**Version:** 1.0.0  
**Last Updated:** 2026-11-24  
**Target Platforms:** Ubuntu 20.04+ / Debian 11+ / Windows Server 2019+ (Docker Desktop)  
**Deployment Model:** Self-hosted, single-tenant, customer-controlled

---

## Table of Contents

1. [Deployment Overview](#1-deployment-overview)
2. [Docker Compose Architecture](#2-docker-compose-architecture)
3. [Environment Configuration](#3-environment-configuration)
4. [Nginx Configuration](#4-nginx-configuration)
5. [Installation & Setup Guide](#5-installation--setup-guide)
6. [Database Backup & Restore](#6-database-backup--restore)
7. [SSL/TLS Setup](#7-ssltls-setup)
8. [Upgrade Procedure](#8-upgrade-procedure)
9. [Monitoring & Health](#9-monitoring--health)
10. [Security Hardening Checklist](#10-security-hardening-checklist)
11. [Hardware Sizing Guide](#11-hardware-sizing-guide)
12. [Future SaaS Expansion Notes](#12-future-saas-expansion-notes)

---

## 1. Deployment Overview

### 1.1 Self-Hosted Philosophy

The Retail Intelligence Platform is designed from the ground up for **full customer data ownership**. When you deploy self-hosted:

- **All data remains on your infrastructure.** No transaction data, customer PII, or business analytics are transmitted to external servers.
- **No telemetry by default.** The platform does not phone home. Diagnostic reports are opt-in only and customer-controlled.
- **Air-gap capable.** The system can operate entirely offline on a local network with no internet access, with the exception of optional features (Let's Encrypt SSL, SMTP email alerts).
- **You control updates.** New versions are deployed on your schedule. No forced migrations.
- **Compliance-friendly.** Because data never leaves your premises, compliance with local data protection regulations (GDPR-equivalent, PDPA, etc.) is significantly easier.

### 1.2 Deployment Components and Their Roles

```
                           ┌─────────────────────────────────────────────┐
                           │              Customer Network                │
                           │                                              │
                           │   Browser / POS Terminal                     │
                           │          │                                   │
                           │          ▼                                   │
                           │   ┌─────────────┐                           │
                           │   │    nginx     │  Reverse Proxy            │
                           │   │  :80 / :443  │  SSL Termination          │
                           │   │              │  Static File Serving      │
                           │   └──────┬───────┘                          │
                           │          │ /api/*                            │
                           │          ▼                                   │
                           │   ┌─────────────┐    ┌──────────────┐       │
                           │   │     api      │    │    worker    │       │
                           │   │  FastAPI     │    │   Celery     │       │
                           │   │  :8000       │    │   Worker     │       │
                           │   └──────┬───────┘    └──────┬───────┘       │
                           │          │                   │               │
                           │   ┌──────┴───────────────────┴───────┐      │
                           │   │         Backend Network           │      │
                           │   └──────┬──────────────┬────────────┘      │
                           │          │              │                    │
                           │   ┌──────▼──────┐  ┌───▼──────┐            │
                           │   │     db       │  │  redis   │            │
                           │   │ PostgreSQL   │  │ Redis 7  │            │
                           │   │    :5432     │  │  :6379   │            │
                           │   └─────────────┘  └──────────┘            │
                           └─────────────────────────────────────────────┘
```

| Component | Image | Role |
|-----------|-------|------|
| **nginx** | `nginx:1.25-alpine` | Reverse proxy, SSL termination, static file serving for React SPA |
| **api** | `retailplatform/api:latest` | FastAPI application served via Uvicorn (Gunicorn in production) |
| **worker** | `retailplatform/api:latest` | Celery worker for background tasks: data import, ML training, report generation |
| **beat** | `retailplatform/api:latest` | Celery Beat scheduler — triggers nightly backups, ML retraining, scheduled reports |
| **db** | `postgres:15-alpine` | Primary relational database — all business data, audit logs |
| **redis** | `redis:7-alpine` | Celery message broker + application cache (sessions, rate limiting) |
| **pgadmin** | `dpage/pgadmin4:latest` | Database management UI — development profile only, disabled in production |

---

## 2. Docker Compose Architecture

### 2.1 Main `docker-compose.yml`

```yaml
# docker-compose.yml
# Retail Intelligence Platform — Base Compose Configuration
# Apply overrides with: docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

version: "3.9"

x-api-common: &api-common
  image: retailplatform/api:${APP_VERSION:-latest}
  restart: unless-stopped
  env_file: .env
  depends_on:
    db:
      condition: service_healthy
    redis:
      condition: service_healthy
  networks:
    - backend
  volumes:
    - upload_data:${UPLOAD_DIR:-/app/uploads}
    - ml_models:${ML_MODEL_DIR:-/app/models}
    - backup_data:${BACKUP_DIR:-/app/backups}

services:

  # ─────────────────────────────────────────
  # Nginx — Reverse Proxy & Static Serving
  # ─────────────────────────────────────────
  nginx:
    image: nginx:1.25-alpine
    container_name: retailplatform_nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/conf.d:/etc/nginx/conf.d:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - static_files:/usr/share/nginx/html:ro
      - certbot_webroot:/var/www/certbot:ro
    networks:
      - frontend
      - backend
    depends_on:
      - api
    healthcheck:
      test: ["CMD", "nginx", "-t"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 10s
    deploy:
      resources:
        limits:
          memory: 256M
        reservations:
          memory: 64M

  # ─────────────────────────────────────────
  # API — FastAPI Application
  # ─────────────────────────────────────────
  api:
    <<: *api-common
    container_name: retailplatform_api
    command: >
      gunicorn app.main:app
      --worker-class uvicorn.workers.UvicornWorker
      --workers 4
      --bind 0.0.0.0:8000
      --timeout 120
      --keep-alive 5
      --access-logfile -
      --error-logfile -
    expose:
      - "8000"
    networks:
      - frontend
      - backend
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 5
      start_period: 40s
    deploy:
      resources:
        limits:
          memory: 1G
        reservations:
          memory: 256M

  # ─────────────────────────────────────────
  # Worker — Celery Background Worker
  # ─────────────────────────────────────────
  worker:
    <<: *api-common
    container_name: retailplatform_worker
    command: >
      celery -A app.worker.celery_app worker
      --loglevel=${LOG_LEVEL:-info}
      --concurrency=4
      --queues=default,ml_training,reports,backups
      --hostname=worker@%h
    healthcheck:
      test: ["CMD", "celery", "-A", "app.worker.celery_app", "inspect", "ping", "-d", "worker@%h"]
      interval: 60s
      timeout: 20s
      retries: 3
      start_period: 30s
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 512M

  # ─────────────────────────────────────────
  # Beat — Celery Scheduler
  # ─────────────────────────────────────────
  beat:
    <<: *api-common
    container_name: retailplatform_beat
    command: >
      celery -A app.worker.celery_app beat
      --loglevel=${LOG_LEVEL:-info}
      --scheduler django_celery_beat.schedulers:DatabaseScheduler
    deploy:
      resources:
        limits:
          memory: 256M
        reservations:
          memory: 64M

  # ─────────────────────────────────────────
  # Database — PostgreSQL 15
  # ─────────────────────────────────────────
  db:
    image: postgres:15-alpine
    container_name: retailplatform_db
    restart: unless-stopped
    env_file: .env
    environment:
      POSTGRES_DB: ${POSTGRES_DB:-retaildb}
      POSTGRES_USER: ${POSTGRES_USER:-retailuser}
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}
      PGDATA: /var/lib/postgresql/data/pgdata
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./db/init:/docker-entrypoint-initdb.d:ro
    networks:
      - backend
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ${POSTGRES_USER:-retailuser} -d ${POSTGRES_DB:-retaildb}"]
      interval: 10s
      timeout: 5s
      retries: 10
      start_period: 30s
    deploy:
      resources:
        limits:
          memory: 1G
        reservations:
          memory: 256M

  # ─────────────────────────────────────────
  # Redis — Message Broker & Cache
  # ─────────────────────────────────────────
  redis:
    image: redis:7-alpine
    container_name: retailplatform_redis
    restart: unless-stopped
    command: >
      redis-server
      --requirepass ${REDIS_PASSWORD:-}
      --maxmemory 512mb
      --maxmemory-policy allkeys-lru
      --save 60 1000
      --appendonly yes
    volumes:
      - redis_data:/data
    networks:
      - backend
    healthcheck:
      test: ["CMD", "redis-cli", "--no-auth-warning", "-a", "${REDIS_PASSWORD:-}", "ping"]
      interval: 10s
      timeout: 5s
      retries: 5
      start_period: 10s
    deploy:
      resources:
        limits:
          memory: 768M
        reservations:
          memory: 128M

  # ─────────────────────────────────────────
  # pgAdmin — Development Profile Only
  # ─────────────────────────────────────────
  pgadmin:
    image: dpage/pgadmin4:latest
    container_name: retailplatform_pgadmin
    restart: unless-stopped
    profiles:
      - dev
      - tools
    environment:
      PGADMIN_DEFAULT_EMAIL: ${PGADMIN_EMAIL:-admin@retail.local}
      PGADMIN_DEFAULT_PASSWORD: ${PGADMIN_PASSWORD:-pgadmin_change_me}
      PGADMIN_CONFIG_SERVER_MODE: "False"
      PGADMIN_CONFIG_MASTER_PASSWORD_REQUIRED: "False"
    volumes:
      - pgadmin_data:/var/lib/pgadmin
    ports:
      - "5050:80"
    networks:
      - backend
    depends_on:
      db:
        condition: service_healthy
    deploy:
      resources:
        limits:
          memory: 512M

# ─────────────────────────────────────────
# Named Volumes
# ─────────────────────────────────────────
volumes:
  postgres_data:
    name: retailplatform_postgres_data
  redis_data:
    name: retailplatform_redis_data
  upload_data:
    name: retailplatform_upload_data
  ml_models:
    name: retailplatform_ml_models
  backup_data:
    name: retailplatform_backup_data
  static_files:
    name: retailplatform_static_files
  pgadmin_data:
    name: retailplatform_pgadmin_data
  certbot_webroot:
    name: retailplatform_certbot_webroot

# ─────────────────────────────────────────
# Networks
# ─────────────────────────────────────────
networks:
  frontend:
    name: retailplatform_frontend
    driver: bridge
  backend:
    name: retailplatform_backend
    driver: bridge
    internal: true   # Backend network is NOT exposed to host
```

### 2.2 Development Override: `docker-compose.override.yml`

The override file is loaded automatically by Docker Compose when present. It configures hot-reload, debug mode, and developer tooling.

```yaml
# docker-compose.override.yml
# Automatically applied in development (docker compose up)
# DO NOT use in production — use docker-compose.prod.yml instead

version: "3.9"

services:

  api:
    # Override command for hot-reload in development
    command: >
      uvicorn app.main:app
      --host 0.0.0.0
      --port 8000
      --reload
      --reload-dir /app/app
      --log-level debug
    volumes:
      # Mount source code for hot-reload
      - ./backend:/app:cached
    environment:
      ENVIRONMENT: development
      DEBUG: "true"
      LOG_LEVEL: debug
    ports:
      # Expose API directly in development for testing
      - "8000:8000"
    deploy:
      resources:
        limits:
          memory: 2G

  worker:
    command: >
      celery -A app.worker.celery_app worker
      --loglevel=debug
      --concurrency=2
      --queues=default,ml_training,reports,backups
      --hostname=worker@%h
    volumes:
      - ./backend:/app:cached
    environment:
      ENVIRONMENT: development
      DEBUG: "true"
      LOG_LEVEL: debug

  beat:
    volumes:
      - ./backend:/app:cached
    environment:
      ENVIRONMENT: development
      DEBUG: "true"

  nginx:
    # In development, use self-signed cert config
    volumes:
      - ./nginx/nginx.dev.conf:/etc/nginx/nginx.conf:ro
      - ./nginx/ssl:/etc/nginx/ssl:ro
      - ./frontend/build:/usr/share/nginx/html:ro

  db:
    # Expose PostgreSQL port in development
    ports:
      - "5432:5432"

  redis:
    # Expose Redis port in development
    ports:
      - "6379:6379"

  # Enable pgAdmin in development automatically
  pgadmin:
    profiles: []  # Remove profile restriction
```

### 2.3 Production Overrides: `docker-compose.prod.yml`

Apply with: `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`

```yaml
# docker-compose.prod.yml
# Production-specific overrides for the Retail Intelligence Platform

version: "3.9"

services:

  api:
    # Production: Gunicorn with auto-scaled workers
    command: >
      gunicorn app.main:app
      --worker-class uvicorn.workers.UvicornWorker
      --workers ${GUNICORN_WORKERS:-4}
      --bind 0.0.0.0:8000
      --timeout 120
      --keep-alive 5
      --access-logfile -
      --error-logfile -
      --preload
    environment:
      ENVIRONMENT: production
      DEBUG: "false"
      LOG_LEVEL: ${LOG_LEVEL:-warning}
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 512M
      restart_policy:
        condition: any
        delay: 5s
        max_attempts: 5
        window: 60s

  worker:
    command: >
      celery -A app.worker.celery_app worker
      --loglevel=${LOG_LEVEL:-warning}
      --concurrency=${CELERY_CONCURRENCY:-4}
      --queues=default,ml_training,reports,backups
      --hostname=worker@%h
      --without-gossip
      --without-mingle
      --without-heartbeat
    deploy:
      resources:
        limits:
          memory: 3G
        reservations:
          memory: 1G

  db:
    # Production: PostgreSQL tuning via config file
    command: >
      postgres
      -c max_connections=200
      -c shared_buffers=256MB
      -c effective_cache_size=1GB
      -c maintenance_work_mem=64MB
      -c checkpoint_completion_target=0.9
      -c wal_buffers=16MB
      -c default_statistics_target=100
      -c random_page_cost=1.1
      -c log_min_duration_statement=1000
    deploy:
      resources:
        limits:
          memory: 2G
        reservations:
          memory: 512M

  redis:
    command: >
      redis-server
      --requirepass ${REDIS_PASSWORD}
      --maxmemory 1gb
      --maxmemory-policy allkeys-lru
      --save 900 1
      --save 300 10
      --appendonly yes
      --appendfsync everysec
    deploy:
      resources:
        limits:
          memory: 1.5G

  # pgAdmin is DISABLED in production (no profiles entry)
  pgadmin:
    profiles:
      - disabled
```

---

## 3. Environment Configuration

### 3.1 Full `.env.example`

Copy this file to `.env` and fill in all required values before starting the platform.

```bash
# =============================================================================
# Retail Intelligence Platform — Environment Configuration
# =============================================================================
# Copy this file: cp .env.example .env
# Edit .env with your actual values. Never commit .env to source control.
# =============================================================================

# -----------------------------------------------------------------------------
# Application
# -----------------------------------------------------------------------------
APP_VERSION=latest
ENVIRONMENT=production          # development | staging | production
DEBUG=false                     # Set to true only in development
LOG_LEVEL=warning               # debug | info | warning | error | critical
ALLOWED_HOSTS=localhost,127.0.0.1,your-server-ip-or-domain

# Secret key — MUST be changed before production. Generate with:
# python -c "import secrets; print(secrets.token_hex(64))"
SECRET_KEY=CHANGE_ME_generate_a_64_char_hex_string_here

# JWT Authentication
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480     # 8 hours; reduce for higher security
REFRESH_TOKEN_EXPIRE_DAYS=30

# -----------------------------------------------------------------------------
# Database — PostgreSQL 15
# -----------------------------------------------------------------------------
POSTGRES_HOST=db                # Docker service name; use IP/hostname externally
POSTGRES_PORT=5432
POSTGRES_DB=retaildb
POSTGRES_USER=retailuser
POSTGRES_PASSWORD=CHANGE_ME_strong_database_password

# Connection pool settings
DB_POOL_SIZE=20
DB_MAX_OVERFLOW=10
DB_POOL_TIMEOUT=30

# -----------------------------------------------------------------------------
# Redis — Message Broker & Cache
# -----------------------------------------------------------------------------
REDIS_HOST=redis
REDIS_PORT=6379
REDIS_PASSWORD=CHANGE_ME_strong_redis_password
REDIS_DB=0
REDIS_URL=redis://:${REDIS_PASSWORD}@${REDIS_HOST}:${REDIS_PORT}/${REDIS_DB}

# Cache TTL (seconds)
CACHE_TTL_SHORT=300             # 5 minutes — frequently changing data
CACHE_TTL_MEDIUM=3600           # 1 hour — reports, aggregates
CACHE_TTL_LONG=86400            # 24 hours — static config data

# -----------------------------------------------------------------------------
# File Storage
# -----------------------------------------------------------------------------
UPLOAD_DIR=/app/uploads
MAX_FILE_SIZE_MB=50             # Maximum file upload size in MB
ALLOWED_FILE_EXTENSIONS=.csv,.xlsx,.xls,.pdf,.jpg,.jpeg,.png

# -----------------------------------------------------------------------------
# Machine Learning
# -----------------------------------------------------------------------------
ML_MODEL_DIR=/app/models
ML_RETRAIN_SCHEDULE=0 2 * * 0  # Cron: Every Sunday at 2:00 AM
ML_MIN_TRAINING_RECORDS=100     # Minimum records before training is attempted
ML_FORECAST_HORIZON_DAYS=30    # How many days ahead to forecast demand

# -----------------------------------------------------------------------------
# Backup Configuration
# -----------------------------------------------------------------------------
BACKUP_DIR=/app/backups
BACKUP_RETENTION_DAYS=30        # Backups older than this are auto-deleted
BACKUP_SCHEDULE=0 1 * * *       # Cron: Every day at 1:00 AM
BACKUP_COMPRESS=true            # Compress backup files with gzip

# -----------------------------------------------------------------------------
# Celery Worker
# -----------------------------------------------------------------------------
CELERY_BROKER_URL=${REDIS_URL}
CELERY_RESULT_BACKEND=${REDIS_URL}
CELERY_TASK_ALWAYS_EAGER=false  # Set to true in testing to run tasks synchronously
CELERY_CONCURRENCY=4
GUNICORN_WORKERS=4

# -----------------------------------------------------------------------------
# Nginx / Web
# -----------------------------------------------------------------------------
NGINX_CLIENT_MAX_BODY_SIZE=100M
NGINX_PROXY_READ_TIMEOUT=300
DOMAIN_NAME=retail.yourdomain.com   # Used for SSL certificate generation

# -----------------------------------------------------------------------------
# pgAdmin (Development Only)
# -----------------------------------------------------------------------------
PGADMIN_EMAIL=admin@retail.local
PGADMIN_PASSWORD=CHANGE_ME_pgadmin_password

# -----------------------------------------------------------------------------
# SMTP — Email Reports (Optional)
# Leave blank to disable email notifications
# -----------------------------------------------------------------------------
SMTP_ENABLED=false
SMTP_HOST=smtp.yourmailprovider.com
SMTP_PORT=587
SMTP_USE_TLS=true
SMTP_USER=alerts@yourdomain.com
SMTP_PASSWORD=your_smtp_password
EMAIL_FROM_NAME=Retail Intelligence Platform
EMAIL_FROM_ADDRESS=alerts@yourdomain.com
EMAIL_REPORT_RECIPIENTS=manager@yourdomain.com,owner@yourdomain.com

# -----------------------------------------------------------------------------
# Security
# -----------------------------------------------------------------------------
CORS_ORIGINS=https://retail.yourdomain.com
RATE_LIMIT_PER_MINUTE=60        # API rate limit per IP per minute
SESSION_COOKIE_SECURE=true      # Set false only if not using HTTPS
BCRYPT_ROUNDS=12                # Password hashing cost (12 = ~300ms/hash)
```

---

## 4. Nginx Configuration

### 4.1 Main `nginx/nginx.conf`

```nginx
# nginx/nginx.conf
# Retail Intelligence Platform — Nginx Configuration
# Handles: SSL termination, reverse proxy to API, React SPA serving

user nginx;
worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
    multi_accept on;
    use epoll;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;

    # ─── Logging ───────────────────────────────────────────────────────────────
    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                    '$status $body_bytes_sent "$http_referer" '
                    '"$http_user_agent" "$http_x_forwarded_for" '
                    'rt=$request_time uct=$upstream_connect_time '
                    'uht=$upstream_header_time urt=$upstream_response_time';
    access_log /var/log/nginx/access.log main;

    # ─── Performance ───────────────────────────────────────────────────────────
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    client_max_body_size 100M;
    server_tokens off;  # Hide Nginx version

    # ─── Gzip Compression ──────────────────────────────────────────────────────
    gzip on;
    gzip_vary on;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_min_length 1000;
    gzip_types
        text/plain
        text/css
        text/xml
        text/javascript
        application/json
        application/javascript
        application/xml
        application/xml+rss
        image/svg+xml
        font/truetype
        font/opentype
        application/vnd.ms-fontobject;

    # ─── Rate Limiting ─────────────────────────────────────────────────────────
    # General API limit: 60 requests/minute per IP
    limit_req_zone $binary_remote_addr zone=api_limit:10m rate=60r/m;
    # Auth endpoint limit: 10 requests/minute per IP (brute-force protection)
    limit_req_zone $binary_remote_addr zone=auth_limit:10m rate=10r/m;

    # ─── SSL Session Cache ─────────────────────────────────────────────────────
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    ssl_session_tickets off;

    # ─── SSL Protocols & Ciphers ───────────────────────────────────────────────
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_prefer_server_ciphers on;
    ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES128-GCM-SHA256:DHE-RSA-AES256-GCM-SHA384;
    ssl_ecdh_curve secp384r1;
    ssl_stapling on;
    ssl_stapling_verify on;

    # ─── Upstream: FastAPI ─────────────────────────────────────────────────────
    upstream api_backend {
        server api:8000;
        keepalive 32;
    }

    # ─── HTTP → HTTPS Redirect ─────────────────────────────────────────────────
    server {
        listen 80;
        server_name _;

        # Allow Let's Encrypt ACME challenges
        location /.well-known/acme-challenge/ {
            root /var/www/certbot;
        }

        # Redirect all other HTTP traffic to HTTPS
        location / {
            return 301 https://$host$request_uri;
        }
    }

    # ─── HTTPS Main Server ─────────────────────────────────────────────────────
    server {
        listen 443 ssl http2;
        server_name _;

        # SSL Certificate (self-signed for local; Let's Encrypt for internet)
        ssl_certificate /etc/nginx/ssl/fullchain.pem;
        ssl_certificate_key /etc/nginx/ssl/privkey.pem;

        # ─── Security Headers ───────────────────────────────────────────────
        add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;
        add_header X-Frame-Options "SAMEORIGIN" always;
        add_header X-Content-Type-Options "nosniff" always;
        add_header X-XSS-Protection "1; mode=block" always;
        add_header Referrer-Policy "strict-origin-when-cross-origin" always;
        add_header Permissions-Policy "camera=(), microphone=(), geolocation=()" always;
        add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; font-src 'self' data:; connect-src 'self' wss: ws:; frame-ancestors 'self';" always;

        # ─── API Reverse Proxy ──────────────────────────────────────────────
        location /api/ {
            limit_req zone=api_limit burst=20 nodelay;
            limit_req_status 429;

            proxy_pass http://api_backend;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;

            proxy_connect_timeout 10s;
            proxy_read_timeout 300s;
            proxy_send_timeout 300s;

            proxy_buffering on;
            proxy_buffer_size 4k;
            proxy_buffers 8 4k;
        }

        # ─── Auth Endpoints — Stricter Rate Limiting ────────────────────────
        location /api/v1/auth/ {
            limit_req zone=auth_limit burst=5 nodelay;
            limit_req_status 429;

            proxy_pass http://api_backend;
            proxy_http_version 1.1;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
        }

        # ─── Health Check (no rate limit) ───────────────────────────────────
        location /health {
            proxy_pass http://api_backend;
            proxy_http_version 1.1;
            proxy_set_header Host $host;
            access_log off;
        }

        # ─── File Uploads ───────────────────────────────────────────────────
        location /api/v1/import/ {
            limit_req zone=api_limit burst=5 nodelay;
            client_max_body_size 100M;

            proxy_pass http://api_backend;
            proxy_http_version 1.1;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_read_timeout 600s;
        }

        # ─── React SPA — Static Files ───────────────────────────────────────
        root /usr/share/nginx/html;
        index index.html;

        location / {
            try_files $uri $uri/ /index.html;
            expires 1h;
            add_header Cache-Control "public, no-transform";
        }

        # Cache static assets aggressively
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
            access_log off;
        }

        # ─── Error Pages ────────────────────────────────────────────────────
        error_page 404 /index.html;
        error_page 500 502 503 504 /50x.html;
        location = /50x.html {
            root /usr/share/nginx/html;
            internal;
        }
    }
}
```

### 4.2 Self-Signed Certificate Configuration (`nginx/nginx.dev.conf`)

For development or LAN-only deployments, generate a self-signed certificate (see Section 7) and use the same `nginx.conf` structure above, referencing the self-signed certificate paths.

---

## 5. Installation & Setup Guide

### 5.1 System Requirements

| Tier | CPU | RAM | Disk | Use Case |
|------|-----|-----|------|----------|
| **Minimum** | 2 cores | 4 GB | 50 GB SSD | Small store, dev/test |
| **Recommended** | 4 cores | 8 GB | 100 GB SSD | Small–medium store, production |
| **Optimal** | 8 cores | 16 GB | 200 GB SSD | Large store, heavy ML workload |

**Software prerequisites:**
- Docker Engine 24.0+ (Linux) or Docker Desktop 4.20+ (Windows Server)
- Docker Compose v2.20+
- `git` (for cloning the application)
- `openssl` (for self-signed certificate generation)
- `curl` or `wget` (for health verification)

### 5.2 Step-by-Step Installation

#### Step 1 — Install Docker & Docker Compose

**Ubuntu 20.04 / 22.04 / Debian 11:**
```bash
# Remove old versions if present
sudo apt-get remove docker docker-engine docker.io containerd runc

# Install prerequisites
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg lsb-release

# Add Docker's official GPG key
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
  sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# Add Docker repository
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker Engine and Compose plugin
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# Allow current user to run Docker without sudo
sudo usermod -aG docker $USER
newgrp docker

# Verify installation
docker --version
docker compose version
```

**Windows Server 2019 / 2022 (PowerShell as Administrator):**
```powershell
# Download Docker Desktop installer
Invoke-WebRequest -Uri "https://desktop.docker.com/win/stable/Docker%20Desktop%20Installer.exe" -OutFile "DockerDesktopInstaller.exe"

# Install Docker Desktop (silent)
Start-Process "DockerDesktopInstaller.exe" -Wait -ArgumentList "install --quiet --accept-license"

# Verify (after restart)
docker --version
docker compose version
```

#### Step 2 — Clone / Download the Application

```bash
# Option A: Git clone (recommended for updates)
git clone https://github.com/your-org/retail-intelligence-platform.git /opt/retailplatform
cd /opt/retailplatform

# Option B: Download and extract release archive
wget https://releases.yourplatform.com/retailplatform-v1.0.0.tar.gz
tar -xzf retailplatform-v1.0.0.tar.gz -C /opt/retailplatform
cd /opt/retailplatform
```

#### Step 3 — Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Generate a secure SECRET_KEY
python3 -c "import secrets; print(secrets.token_hex(64))"
# → Copy the output into SECRET_KEY in .env

# Generate a strong database password (example)
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Edit .env with your values
nano .env
# (or use your preferred editor)
```

**Critical values to change before first start:**
- `SECRET_KEY` — must be a unique 64-character hex string
- `POSTGRES_PASSWORD` — strong, unique password
- `REDIS_PASSWORD` — strong, unique password
- `PGADMIN_PASSWORD` — if using pgAdmin
- `DOMAIN_NAME` — your server's hostname or IP

#### Step 4 — Initialize the Database

```bash
# Pull all required images
docker compose pull

# Start only the database service to initialize it
docker compose up -d db redis
sleep 10  # Wait for PostgreSQL to be ready

# Run Alembic database migrations
docker compose run --rm api alembic upgrade head

# Verify migrations applied
docker compose run --rm api alembic current
```

#### Step 5 — Create the Admin User

```bash
# Create the first administrator account
docker compose run --rm api python -m app.cli.create_admin \
  --username admin \
  --email admin@yourstore.com \
  --password "YourSecureAdminPassword123!"

# Note: You will be prompted if --password is omitted
```

#### Step 6 — Start All Services

```bash
# Production start (using production overrides)
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Or development start (auto-applies docker-compose.override.yml)
docker compose up -d

# View startup logs
docker compose logs -f --tail=50
```

#### Step 7 — Verify Health

```bash
# Check all containers are running
docker compose ps

# Check health endpoints
curl -k https://localhost/health
curl -k https://localhost/health/db
curl -k https://localhost/health/redis

# Check API docs (development only)
curl -k https://localhost/api/v1/docs

# Check Celery workers are connected
docker compose exec worker celery -A app.worker.celery_app inspect active
```

**Expected health response:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "production",
  "components": {
    "database": "healthy",
    "redis": "healthy",
    "celery": "healthy"
  },
  "timestamp": "2026-11-24T12:00:00Z"
}
```

### 5.3 First-Run Checklist

```
Pre-Launch:
  [ ] .env file created from .env.example
  [ ] SECRET_KEY changed from default
  [ ] POSTGRES_PASSWORD changed from default
  [ ] REDIS_PASSWORD changed from default
  [ ] DOMAIN_NAME set to actual hostname/IP
  [ ] SSL certificate generated or obtained (Section 7)
  [ ] Nginx config references correct cert paths

Launch:
  [ ] docker compose pull (all images downloaded)
  [ ] Database migrations applied successfully (alembic upgrade head)
  [ ] Admin user created
  [ ] All 6 services show "healthy" in docker compose ps

Post-Launch:
  [ ] Can access web UI at https://<server>
  [ ] Admin login works
  [ ] /health endpoint returns { "status": "healthy" }
  [ ] /health/db returns healthy
  [ ] /health/redis returns healthy
  [ ] Test backup runs: docker compose exec beat celery -A app.worker.celery_app call tasks.backup.run_backup_now
  [ ] Firewall configured (only ports 80, 443 exposed)
  [ ] pgAdmin disabled in production (profile=disabled)
  [ ] SMTP tested (if configured)
```

---

## 6. Database Backup & Restore

### 6.1 Automated Backup

Backups are executed as a Celery scheduled task via Celery Beat, running nightly (configurable via `BACKUP_SCHEDULE` in `.env`).

**Backup task flow (`app/tasks/backup.py`):**
```python
@celery_app.task(name="tasks.backup.run_nightly_backup")
def run_nightly_backup():
    """
    1. Run pg_dump to create a custom-format dump
    2. Optionally compress with gzip
    3. Name the file with timestamp: backup_YYYYMMDD_HHMMSS.dump
    4. Apply retention policy: delete backups older than BACKUP_RETENTION_DAYS
    5. Log result to application log
    """
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"backup_{timestamp}.dump"
    backup_path = Path(settings.BACKUP_DIR) / filename

    # Execute pg_dump inside the container
    result = subprocess.run([
        "pg_dump",
        f"--host={settings.POSTGRES_HOST}",
        f"--port={settings.POSTGRES_PORT}",
        f"--username={settings.POSTGRES_USER}",
        f"--dbname={settings.POSTGRES_DB}",
        "--format=custom",          # Custom format: compressed, supports selective restore
        "--verbose",
        f"--file={backup_path}",
    ], env={"PGPASSWORD": settings.POSTGRES_PASSWORD}, capture_output=True)

    # Apply retention policy
    apply_backup_retention(settings.BACKUP_DIR, settings.BACKUP_RETENTION_DAYS)
```

**Backup naming convention:**
```
/app/backups/
├── backup_20261120_010000.dump
├── backup_20261121_010000.dump
├── backup_20261122_010000.dump  ← kept
├── backup_20261123_010000.dump  ← kept
└── backup_20261124_010000.dump  ← latest
```

### 6.2 Manual Backup

```bash
# Trigger an immediate backup
docker compose exec beat celery -A app.worker.celery_app call tasks.backup.run_backup_now

# Or run pg_dump directly
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
docker compose exec -e PGPASSWORD="${POSTGRES_PASSWORD}" db \
  pg_dump \
  --username="${POSTGRES_USER}" \
  --dbname="${POSTGRES_DB}" \
  --format=custom \
  --file="/tmp/backup_${TIMESTAMP}.dump"

# Copy backup out of container
docker compose cp db:/tmp/backup_${TIMESTAMP}.dump ./backups/
```

### 6.3 Backup Retention

Configured via `BACKUP_RETENTION_DAYS` (default: 30). Files older than the retention period are deleted automatically by the backup task.

To manually list and prune backups:
```bash
# List current backups with sizes
docker compose exec worker ls -lh ${BACKUP_DIR:-/app/backups}

# Manually remove old backups (older than 30 days)
docker compose exec worker find ${BACKUP_DIR:-/app/backups} \
  -name "backup_*.dump" \
  -mtime +30 \
  -exec rm -f {} \;
```

### 6.4 Exporting Backups Off-Server

```bash
# Copy latest backup to local machine
LATEST=$(docker compose exec worker ls -t ${BACKUP_DIR} | head -1 | tr -d '\r')
docker compose cp worker:${BACKUP_DIR}/${LATEST} ./local_backup_${LATEST}

# Optional: rsync to remote backup server
rsync -avz ./backups/ backup-user@backup-server:/backups/retailplatform/
```

### 6.5 Restore Procedure

> **⚠️ WARNING:** Restoring overwrites all current data. Ensure you have a recent backup of the existing database before restoring.

```bash
# Step 1: Stop services that use the database (but keep db running)
docker compose stop api worker beat nginx

# Step 2: Drop and recreate the database
docker compose exec -e PGPASSWORD="${POSTGRES_PASSWORD}" db \
  psql --username="${POSTGRES_USER}" --dbname=postgres \
  --command="DROP DATABASE IF EXISTS ${POSTGRES_DB}; CREATE DATABASE ${POSTGRES_DB};"

# Step 3: Restore from backup file
BACKUP_FILE="backup_20261124_010000.dump"

# Copy backup file into container
docker compose cp ./backups/${BACKUP_FILE} db:/tmp/${BACKUP_FILE}

# Run pg_restore
docker compose exec -e PGPASSWORD="${POSTGRES_PASSWORD}" db \
  pg_restore \
  --username="${POSTGRES_USER}" \
  --dbname="${POSTGRES_DB}" \
  --verbose \
  --no-owner \
  --no-privileges \
  /tmp/${BACKUP_FILE}

# Step 4: Run any pending migrations
docker compose run --rm api alembic upgrade head

# Step 5: Restart all services
docker compose start api worker beat nginx

# Step 6: Verify restore
curl -k https://localhost/health/db
```

---

## 7. SSL/TLS Setup

### 7.1 Self-Signed Certificate (Local / LAN Deployments)

Use for internal store networks where a public domain is not needed. Browsers will show a security warning (acceptable on internal networks; browsers can be configured to trust the certificate).

```bash
# Create SSL directory
mkdir -p ./nginx/ssl

# Generate a self-signed certificate (valid for 10 years)
openssl req -x509 -nodes -days 3650 -newkey rsa:4096 \
  -keyout ./nginx/ssl/privkey.pem \
  -out ./nginx/ssl/fullchain.pem \
  -subj "/C=VN/ST=HoChiMinh/L=HoChiMinh/O=RetailPlatform/OU=IT/CN=retail.local" \
  -addext "subjectAltName=IP:192.168.1.100,DNS:retail.local,DNS:localhost"

# Verify certificate
openssl x509 -noout -text -in ./nginx/ssl/fullchain.pem | grep -E "(Subject|Not After)"
```

**To trust the self-signed certificate on client machines:**
```bash
# Linux — add to system trust store
sudo cp ./nginx/ssl/fullchain.pem /usr/local/share/ca-certificates/retailplatform.crt
sudo update-ca-certificates

# Windows — import via PowerShell (run as Administrator)
Import-Certificate -FilePath "fullchain.pem" -CertStoreLocation Cert:\LocalMachine\Root
```

### 7.2 Let's Encrypt (Internet-Exposed Deployments)

Use when the server has a public IP and registered domain name.

```bash
# Step 1: Install Certbot
sudo apt-get install -y certbot

# Step 2: Ensure port 80 is accessible from the internet
# (temporarily stop nginx if running on port 80)
docker compose stop nginx

# Step 3: Obtain certificate
sudo certbot certonly --standalone \
  --email admin@yourdomain.com \
  --agree-tos \
  --no-eff-email \
  -d retail.yourdomain.com

# Step 4: Link certificates to Nginx ssl directory
sudo ln -sf /etc/letsencrypt/live/retail.yourdomain.com/fullchain.pem ./nginx/ssl/fullchain.pem
sudo ln -sf /etc/letsencrypt/live/retail.yourdomain.com/privkey.pem ./nginx/ssl/privkey.pem

# Step 5: Restart Nginx
docker compose start nginx
```

### 7.3 Certificate Renewal Automation

```bash
# Add to system crontab (runs twice daily — Let's Encrypt recommended)
sudo crontab -e

# Add this line:
0 0,12 * * * certbot renew --quiet && \
  cp /etc/letsencrypt/live/retail.yourdomain.com/fullchain.pem /opt/retailplatform/nginx/ssl/ && \
  cp /etc/letsencrypt/live/retail.yourdomain.com/privkey.pem /opt/retailplatform/nginx/ssl/ && \
  docker compose -f /opt/retailplatform/docker-compose.yml exec nginx nginx -s reload

# Test renewal (dry-run)
sudo certbot renew --dry-run
```

**Using Certbot Docker container (alternative — no host installation required):**
```yaml
# Add to docker-compose.yml
certbot:
  image: certbot/certbot:latest
  volumes:
    - ./nginx/ssl:/etc/letsencrypt
    - certbot_webroot:/var/www/certbot
  entrypoint: "/bin/sh -c 'trap exit TERM; while :; do certbot renew; sleep 12h & wait $${!}; done;'"
  profiles:
    - ssl
```

---

## 8. Upgrade Procedure

### 8.1 Standard Upgrade (with brief downtime)

```bash
cd /opt/retailplatform

# Step 1: Pull the latest code
git pull origin main
# Or download and extract new release archive

# Step 2: Pull updated Docker images
docker compose pull

# Step 3: Back up the database before upgrading
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
docker compose exec -e PGPASSWORD="${POSTGRES_PASSWORD}" db \
  pg_dump --username="${POSTGRES_USER}" --dbname="${POSTGRES_DB}" \
  --format=custom --file="/tmp/pre_upgrade_${TIMESTAMP}.dump"
docker compose cp db:/tmp/pre_upgrade_${TIMESTAMP}.dump ./backups/

# Step 4: Stop services (keep db and redis running)
docker compose stop api worker beat nginx

# Step 5: Run database migrations
docker compose run --rm api alembic upgrade head

# Step 6: Restart all services with new images
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d

# Step 7: Verify health
sleep 15
curl -k https://localhost/health
docker compose ps
```

### 8.2 Zero-Downtime Upgrade (Advanced)

For higher availability, deploy a second API instance during the upgrade:

```bash
# Step 1: Scale API to 2 instances
docker compose up -d --scale api=2

# Step 2: Run migrations (safe with 2 instances — Alembic is idempotent)
docker compose run --rm api alembic upgrade head

# Step 3: Pull and recreate one instance at a time
docker compose up -d --no-deps --build api

# Step 4: Scale back to 1
docker compose up -d --scale api=1
```

### 8.3 Rollback

```bash
# Roll back to previous image version
docker compose stop api worker beat
docker compose run --rm -e APP_VERSION=v0.9.0 api alembic downgrade -1
APP_VERSION=v0.9.0 docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

---

## 9. Monitoring & Health

### 9.1 Health Check Endpoints

The FastAPI application exposes the following health check endpoints:

| Endpoint | Description | Auth Required |
|----------|-------------|---------------|
| `GET /health` | Overall system health | No |
| `GET /health/db` | PostgreSQL connectivity & latency | No |
| `GET /health/redis` | Redis connectivity & latency | No |
| `GET /health/celery` | Celery worker status | No |
| `GET /metrics` | Prometheus-compatible metrics | API Key |

**Example response — `/health`:**
```json
{
  "status": "healthy",
  "version": "1.0.0",
  "environment": "production",
  "uptime_seconds": 86400,
  "components": {
    "database": {
      "status": "healthy",
      "latency_ms": 2.1,
      "pool_size": 20,
      "pool_checked_out": 3
    },
    "redis": {
      "status": "healthy",
      "latency_ms": 0.8,
      "memory_used_mb": 42
    },
    "celery": {
      "status": "healthy",
      "active_workers": 1,
      "active_tasks": 0
    }
  },
  "timestamp": "2026-11-24T12:00:00Z"
}
```

### 9.2 Log Aggregation

**Docker native logs:**
```bash
# View all logs
docker compose logs -f

# View specific service
docker compose logs -f api --tail=100

# View logs since specific time
docker compose logs --since="2026-11-24T10:00:00" api

# Follow worker logs
docker compose logs -f worker beat
```

**Persistent log files (configure in production):**
```yaml
# In docker-compose.prod.yml, add logging configuration:
services:
  api:
    logging:
      driver: "json-file"
      options:
        max-size: "100m"
        max-file: "10"
        labels: "service"
```

**Optional: Loki + Grafana for log aggregation:**
```yaml
# docker-compose.monitoring.yml (optional profile)
services:
  loki:
    image: grafana/loki:2.9.0
    profiles: [monitoring]
    command: -config.file=/etc/loki/local-config.yaml
    networks: [backend]
    volumes:
      - loki_data:/loki

  promtail:
    image: grafana/promtail:2.9.0
    profiles: [monitoring]
    volumes:
      - /var/lib/docker/containers:/var/lib/docker/containers:ro
      - ./monitoring/promtail.yml:/etc/promtail/config.yml:ro
    networks: [backend]
    depends_on: [loki]

  grafana:
    image: grafana/grafana:10.0.0
    profiles: [monitoring]
    ports:
      - "3000:3000"
    volumes:
      - grafana_data:/var/lib/grafana
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards:ro
    networks: [backend, frontend]
    environment:
      GF_SECURITY_ADMIN_PASSWORD: ${GRAFANA_PASSWORD:-admin}
```

**Start monitoring stack:**
```bash
docker compose -f docker-compose.yml -f docker-compose.monitoring.yml --profile monitoring up -d
```

### 9.3 Optional Prometheus + Grafana Metrics

```yaml
# docker-compose.monitoring.yml (continued)
  prometheus:
    image: prom/prometheus:v2.47.0
    profiles: [monitoring]
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro
      - prometheus_data:/prometheus
    command:
      - '--config.file=/etc/prometheus/prometheus.yml'
      - '--storage.tsdb.retention.time=30d'
    networks: [backend]
```

```yaml
# monitoring/prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'retailplatform-api'
    static_configs:
      - targets: ['api:8000']
    metrics_path: '/metrics'

  - job_name: 'postgresql'
    static_configs:
      - targets: ['postgres-exporter:9187']

  - job_name: 'redis'
    static_configs:
      - targets: ['redis-exporter:9121']
```

---

## 10. Security Hardening Checklist

Work through this checklist before going live with any production deployment.

### Authentication & Secrets

```
[ ] SECRET_KEY is a unique, randomly generated 64-character hex string
    Command: python3 -c "import secrets; print(secrets.token_hex(64))"
[ ] POSTGRES_PASSWORD is at least 24 characters, randomly generated
[ ] REDIS_PASSWORD is at least 24 characters, randomly generated
[ ] PGADMIN_PASSWORD is changed from the default
[ ] No default credentials remain from .env.example
[ ] .env file has permissions 600: chmod 600 .env
[ ] .env is listed in .gitignore and was never committed to version control
```

### Network Security

```
[ ] Backend Docker network is set to internal: true (not reachable from host)
[ ] PostgreSQL port 5432 is NOT exposed to host (no ports mapping in db service)
[ ] Redis port 6379 is NOT exposed to host in production
[ ] Only ports 80 and 443 are exposed externally via nginx
[ ] Firewall configured:
      Linux (ufw):
        sudo ufw default deny incoming
        sudo ufw allow ssh        # Port 22
        sudo ufw allow 80/tcp     # HTTP (redirects to HTTPS)
        sudo ufw allow 443/tcp    # HTTPS
        sudo ufw enable
      Windows Server:
        netsh advfirewall set allprofiles firewallpolicy blockinbound,allowoutbound
        netsh advfirewall firewall add rule name="HTTP" protocol=TCP dir=in localport=80 action=allow
        netsh advfirewall firewall add rule name="HTTPS" protocol=TCP dir=in localport=443 action=allow
[ ] SSH access restricted to known IPs only (if applicable)
```

### Application Security

```
[ ] DEBUG=false in .env
[ ] ENVIRONMENT=production in .env
[ ] pgAdmin profile is set to "disabled" in docker-compose.prod.yml
[ ] CORS_ORIGINS set to your specific domain (not "*")
[ ] SSL certificate is valid and HSTS header is active
[ ] Rate limiting is enabled in nginx.conf
[ ] API documentation (/docs, /redoc) disabled in production
      (Set ENVIRONMENT=production — the app auto-disables Swagger UI)
[ ] Security headers verified with: curl -I https://yourdomain.com
      Expected headers: HSTS, X-Frame-Options, CSP, X-Content-Type-Options
```

### Data Protection

```
[ ] Automated backups are running (verify with: docker compose logs beat)
[ ] A test restore has been successfully completed
[ ] Backup files are stored outside the Docker volume (exported off-server)
[ ] PostgreSQL data volume is on an encrypted filesystem (Linux: LUKS; Windows: BitLocker)
[ ] Log retention policy defined (delete logs older than N days)
```

### Operational

```
[ ] Monitoring is active (/health endpoint checked every 5 minutes)
[ ] Alert configured for /health returning non-200 (email or webhook)
[ ] Docker images are from official sources (verify image digests)
[ ] Regular OS security updates scheduled:
      sudo apt-get update && sudo apt-get upgrade -y
[ ] Docker Engine update plan in place
[ ] Incident response procedure documented and team notified
```

---

## 11. Hardware Sizing Guide

### Small Store — 1–5 POS Terminals

| Component | Minimum Specification |
|-----------|----------------------|
| **CPU** | 2 cores (Intel Core i3 / AMD Ryzen 3 or better) |
| **RAM** | 4 GB DDR4 |
| **Disk** | 50 GB SSD (OS + Docker images + data) |
| **Network** | 100 Mbps LAN |
| **OS** | Ubuntu 22.04 LTS (recommended) |
| **Concurrent Users** | Up to 10 |
| **Expected Data Volume** | ~50 GB/year |
| **Docker Resource Budget** | db: 512 MB, api: 512 MB, worker: 1 GB, redis: 256 MB |

> This configuration supports basic POS operations, inventory tracking, and daily reporting. ML features will be slower; retraining may take 10–30 minutes.

### Medium Store — 5–20 POS Terminals

| Component | Recommended Specification |
|-----------|--------------------------|
| **CPU** | 4 cores (Intel Core i5 / AMD Ryzen 5 or better) |
| **RAM** | 8 GB DDR4 |
| **Disk** | 100 GB SSD |
| **Network** | 1 Gbps LAN |
| **OS** | Ubuntu 22.04 LTS |
| **Concurrent Users** | Up to 30 |
| **Expected Data Volume** | ~200 GB/year |
| **Docker Resource Budget** | db: 1 GB, api: 1 GB, worker: 2 GB, redis: 512 MB |

> This configuration supports full POS operations, real-time inventory, CRM, and ML features (demand forecasting, customer segmentation). ML retraining completes in 5–15 minutes.

### Large Store / Multi-Department — 20–50 POS Terminals

| Component | Recommended Specification |
|-----------|--------------------------|
| **CPU** | 8 cores (Intel Core i7/i9 / AMD Ryzen 7/9 or server-grade Xeon/EPYC) |
| **RAM** | 16–32 GB DDR4 ECC |
| **Disk** | 200 GB NVMe SSD (primary) + 2 TB HDD (backup archive) |
| **Network** | 10 Gbps LAN recommended |
| **OS** | Ubuntu 22.04 LTS Server |
| **Concurrent Users** | Up to 100 |
| **Expected Data Volume** | ~1 TB/year |
| **Docker Resource Budget** | db: 4 GB, api: 2 GB, worker: 4 GB, redis: 1 GB |

> At this scale, consider deploying a dedicated PostgreSQL server outside Docker, using read replicas for reporting queries, and separating the ML worker to its own host.

**Additional large-store recommendations:**
- Enable PostgreSQL streaming replication for high availability
- Deploy a dedicated backup server with off-site replication
- Consider a UPS (uninterruptible power supply) for the server
- Schedule ML retraining during off-peak hours (3:00–5:00 AM)

---

## 12. Future SaaS Expansion Notes

This section is **informational only** — Phase 1 is single-tenant self-hosted. The architecture is designed to make a future SaaS migration straightforward.

### 12.1 What Changes When Going Multi-Tenant

| Concern | Current (Self-Hosted) | Future (SaaS Multi-Tenant) |
|---------|----------------------|---------------------------|
| **Data isolation** | Physical: each customer has their own DB | Logical: schema-per-tenant or row-level tenant_id |
| **Authentication** | Single JWT secret | Per-tenant secrets or OAuth2/OIDC with provider |
| **Configuration** | `.env` file per deployment | Database-driven tenant config table |
| **Celery queues** | Single shared queue | Per-tenant priority queues or dedicated workers |
| **File storage** | Local Docker volume | S3-compatible object storage (MinIO, AWS S3) |
| **ML models** | Shared model directory | Per-tenant model namespacing |
| **Backups** | Per-instance cron | Central backup orchestration service |
| **Monitoring** | Per-instance health check | Centralized observability (Datadog, Grafana Cloud) |

**Code changes required for multi-tenancy:**
1. Add `tenant_id` foreign key to all major data tables (via Alembic migration)
2. Implement database middleware that injects `tenant_id` filter into all queries
3. Add tenant-aware file storage paths: `uploads/{tenant_id}/...`
4. Create a Tenant management API (create, suspend, delete tenant)
5. Implement per-tenant rate limiting in Nginx (by subdomain or header)

### 12.2 Kubernetes Migration Path

When SaaS scale requires horizontal scaling beyond a single host:

```
Phase 1 (Current):              Phase 2 (SaaS):
Docker Compose on 1 host   →   Kubernetes Cluster
                                │
├── nginx (1 container)     →  ├── Ingress Controller (nginx-ingress / Traefik)
├── api (1 container)       →  ├── api Deployment (3–10 replicas, HPA)
├── worker (1 container)    →  ├── worker Deployment (auto-scaled by queue depth)
├── beat (1 container)      →  ├── beat Deployment (1 replica, leader election)
├── db (1 container)        →  ├── Managed PostgreSQL (Cloud SQL / RDS / Azure DB)
└── redis (1 container)     →  └── Managed Redis (Memorystore / ElastiCache)
```

**Kubernetes migration steps (high-level):**

1. **Containerization review** — Ensure all configuration is environment-variable driven (✅ already done)
2. **Externalize state** — Move PostgreSQL and Redis to managed cloud services (removes stateful pods)
3. **Build Helm chart** — Convert `docker-compose.yml` to Kubernetes manifests via Helm or Kompose
4. **CI/CD pipeline** — Establish automated image builds and deployments (GitHub Actions + ArgoCD)
5. **Secrets management** — Replace `.env` with Kubernetes Secrets + cloud secret managers (Vault, AWS Secrets Manager)
6. **Observability** — Deploy Prometheus Operator + Grafana for cluster-wide monitoring
7. **Ingress & TLS** — Use cert-manager for automated TLS certificate management across all tenants

**Recommended Kubernetes distribution for SaaS:**
- Cloud: GKE (Google), EKS (AWS), AKS (Azure)
- On-premise: k3s (lightweight), RKE2 (Rancher), or kubeadm

> The current Docker Compose service structure maps 1:1 to Kubernetes Deployments, making migration straightforward. No application code changes are needed for the initial Kubernetes port — only infrastructure configuration changes.

---

## Appendix A: Directory Structure

```
retailplatform/
├── docker-compose.yml              # Base Compose file
├── docker-compose.override.yml     # Development overrides (auto-applied)
├── docker-compose.prod.yml         # Production overrides
├── docker-compose.monitoring.yml   # Optional monitoring stack
├── .env.example                    # Environment template
├── .env                            # Your configuration (DO NOT COMMIT)
├── .gitignore                      # Includes .env
│
├── nginx/
│   ├── nginx.conf                  # Main Nginx config (production)
│   ├── nginx.dev.conf              # Nginx config (development, self-signed)
│   └── ssl/
│       ├── fullchain.pem           # SSL certificate
│       └── privkey.pem             # SSL private key
│
├── backend/                        # FastAPI application source
│   ├── app/
│   │   ├── main.py
│   │   ├── worker/
│   │   │   └── celery_app.py
│   │   └── tasks/
│   │       └── backup.py
│   └── alembic/                    # Database migrations
│
├── frontend/                       # React + TypeScript source
│   └── build/                      # Production build output
│
├── db/
│   └── init/                       # PostgreSQL initialization scripts
│
├── monitoring/                     # Optional monitoring configs
│   ├── prometheus.yml
│   └── promtail.yml
│
└── docs/
    └── deployment/
        └── SELF_HOSTED_DEPLOYMENT.md   # This document
```

## Appendix B: Common Troubleshooting

| Symptom | Likely Cause | Resolution |
|---------|-------------|------------|
| Container `api` exits immediately | Missing .env or bad SECRET_KEY | Check `docker compose logs api`; verify .env |
| `db` unhealthy | Wrong POSTGRES_PASSWORD | Verify password in .env matches db container |
| `redis` unhealthy | Redis started with password but client not configured | Ensure REDIS_URL includes password |
| Nginx 502 Bad Gateway | API not ready yet | Wait 30s after start; check `docker compose ps` |
| SSL certificate error | Certificate not found at expected path | Regenerate cert, verify path in nginx.conf |
| Celery worker not receiving tasks | Broker URL misconfigured | Check CELERY_BROKER_URL in .env matches REDIS_URL |
| Alembic migration fails | Database not reachable | Ensure db service is healthy before running migration |
| `pg_dump` permission denied | POSTGRES_USER lacks backup role | Grant role: `GRANT pg_read_all_data TO retailuser;` |

---

*Document maintained by the Platform Team. For issues, see the internal issue tracker or contact your system administrator.*
