# 🗺️ RETAILCORE — Enterprise Retail Intelligence

## BẢN ĐỒ TRA CỨU HỆ THỐNG DÀNH CHO AI AGENT & DEVELOPER

Tài liệu này là **Single Source of Truth (Điểm tra cứu trung tâm)** giúp AI Agent hoặc Lập trình viên biết chính xác:
👉 **Khi cần sửa hoặc thêm bất kỳ tính năng/bug nào, cần mở đúng file nào và làm theo quy trình chuẩn nào.**

---

## 🚀 HƯỚNG DẪN CHẠY MÔI TRƯỜNG DEV (WEB & BACKEND)

Hệ thống bao gồm 2 phần độc lập trong cùng repository: **Backend API (FastAPI)** và **Frontend Web (React 19 + TypeScript + Vite 8)**.

### Cách nhanh nhất: Chạy cả Backend + Frontend bằng 1 lệnh (từ thư mục gốc)
```powershell
cd d:\FPT\SaleManangment
npm run dev
```
Lệnh này gọi [scripts/dev.mjs](scripts/dev.mjs) (không cần cài thêm npm package ở thư mục gốc) để tự khởi động đồng thời:
- **`[BE]` Backend FastAPI:** `http://127.0.0.1:8000`
- **`[FE]` Frontend Vite (HTTPS):** `https://<LAN-IP>:5174` (tự proxy `/api` và `/health` sang cổng `8000`)

Nhấn `Ctrl+C` để dừng đồng thời cả hai tiến trình. Các script khác ở thư mục gốc ([package.json](package.json)):
- `npm run dev:be` — chỉ chạy Backend
- `npm run dev:fe` — chỉ chạy Frontend
- `npm run build` — build Frontend production
- `npm run lint` — kiểm tra lint Frontend (`oxlint`)

### Hoặc chạy tách riêng từng phần

#### 1. Khởi động Backend API Server (Port 8000)
```powershell
cd d:\FPT\SaleManangment\backend
python -m uvicorn app.main:app --reload --port 8000
```
- **API Documentation (Swagger UI):** [http://localhost:8000/docs](http://localhost:8000/docs) (chỉ bật khi `ENVIRONMENT=development`).
- **Kiểm tra trạng thái:** [http://localhost:8000/health](http://localhost:8000/health)
- **Tài khoản quản trị viên mặc định (SQLite local dev):**
  - Username: `admin`
  - Password: `1111`

#### 2. Khởi động Frontend Web App (Port 5174)
```powershell
cd d:\FPT\SaleManangment\frontend
npm run dev
```
- **Giao diện Web:** Dùng URL được in ra dưới `Network` trên laptop hoặc thiết bị cùng Wi-Fi.
- Vite tự nhận IP Wi-Fi hiện tại, tạo chứng chỉ HTTPS bằng `mkcert` (lưu trong `frontend/certs/`, không đưa vào Git) và dùng cố định cổng `5174`. Khi đổi Wi-Fi, khởi động lại Vite để nhận IP mới.
- Cài `mkcert` một lần bằng `winget install FiloSottile.mkcert` và chạy `mkcert -install`. Thiết bị khác cùng Wi-Fi cần cài và tin cậy `rootCA.pem` của mkcert (không chia sẻ `rootCA-key.pem`).

### Các phân hệ chính trên giao diện Web
1. 📊 **Tổng quan:** KPI doanh thu, đơn hàng, lợi nhuận và cảnh báo tồn kho.
2. 📦 **Sản phẩm:** Tìm kiếm, tạo, sửa, ngừng kinh doanh và xóa (ADMIN).
3. 🏷️ **Danh mục:** Tạo, cập nhật và xóa danh mục sản phẩm.
4. 🧾 **Bán hàng (POS):** Chọn kho, tra cứu/liên kết khách hàng theo SĐT, thêm sản phẩm vào giỏ hàng và thanh toán.
5. 📑 **Đơn hàng:** Tra cứu chi tiết đơn hàng (khách hàng, thu ngân, kho bán), xử lý trả hàng.
6. 📦 **Tra cứu tồn kho:** Cảnh báo hàng sắp hết, điều chỉnh tồn và theo dõi tồn theo từng kho.
7. 🚚 **Nhập hàng (Purchasing):** Quản lý nhà cung cấp, đơn đặt hàng (PO) và phiếu nhập kho.
8. 👥 **Khách hàng (CRM):** Tìm theo tên, mã khách hàng, SĐT hoặc email (dành cho `ADMIN` và `STORE_MANAGER`).
9. 🏛️ **Data Warehouse:** Chạy pipeline ELT, kiểm tra chất lượng dữ liệu và xem báo cáo mart.
10. 🧑‍💼 **Tài khoản nhân viên & Hồ sơ cá nhân:** `ADMIN` quản lý tài khoản/vai trò; người dùng xem hồ sơ và đổi mật khẩu.

### Thiết lập Database (PostgreSQL / Supabase & SQLite fallback)

- **Supabase / PostgreSQL:** Cấu hình `DATABASE_URL` trong `backend/.env` (không commit `.env` lên Git). Nên thêm `?sslmode=require` ở cuối chuỗi kết nối.
  - *Lưu ý gói Free của Supabase:* Project tự động pause sau 7 ngày không hoạt động (khi đó backend báo `FATAL: (ENOTFOUND) tenant/user ... not found`). Chỉ cần vào Supabase Dashboard bấm **Restore project** (chờ 1–2 phút) hoặc tạm comment `DATABASE_URL` trong `backend/.env` để chạy offline bằng `backend/retail_dev.db`.
- **Production setup:**
  1. Đặt `ENVIRONMENT=production` và `DATABASE_URL` trong secret manager của hosting.
  2. Đặt `INITIAL_ADMIN_PASSWORD` tối thiểu 12 ký tự (không dùng mật khẩu mặc định `1111`).
  3. Từ thư mục `backend`, chạy `python -m alembic upgrade head` để cập nhật schema.
  4. Chạy `python -m app.db.seed` một lần để tạo roles, tài khoản ADMIN khởi tạo và dữ liệu mặc định.

---

## ⚡ 1. BẢNG TRA CỨU NHANH: "SỬA GÌ THÌ SỬA Ở ĐÂU?"

| Bạn muốn làm gì? | File / Thư mục cần xem & sửa | Lưu ý kỹ thuật bắt buộc |
| :--- | :--- | :--- |
| **Chạy gộp BE + FE từ thư mục gốc** | `package.json`, `scripts/dev.mjs` | Script Node thuần (zero-dependency), tự quản lý process tree trên Windows/Unix. |
| **Thêm / Sửa bảng Database, cột, khóa ngoại** | `backend/app/models/`<br>• `auth.py` (Users, Roles, AuditLog)<br>• `inventory.py` (Products, Variants, Stock, Locations)<br>• `sales.py` (Orders, Items, Payments, Promotions, Returns)<br>• `purchasing.py` (Suppliers, POs, GoodsReceipts)<br>• `crm.py` (Customers, Interactions, Loyalty)<br>• `reporting.py` (Report metadata) | • Kế thừa `Base`, `UUIDMixin`, `TimestampMixin`.<br>• Không sửa DB trực tiếp, phải chạy:<br>`alembic revision --autogenerate -m "..."`<br>và `alembic upgrade head`. |
| **Sửa Validation dữ liệu đầu vào / đầu ra (DTO)** | `backend/app/schemas/`<br>• `auth.py`, `inventory.py`, `sales.py`, `crm.py`, `purchasing.py`, `analytics.py`, `common.py` | • Dùng **Pydantic v2** (`ConfigDict(from_attributes=True)`).<br>• Dùng kiểu dữ liệu chặt chẽ (`Decimal`, `UUID`, `EmailStr`). |
| **Sửa Logic nghiệp vụ (CRUD & Transaction)** | `backend/app/crud/`<br>• `base.py`, `crud_user.py`, `crud_inventory.py`, `crud_sales.py`, `crud_crm.py`, `crud_purchasing.py`, `crud_analytics.py` | • Đảm bảo giao dịch Database nhất quán (`commit` / `rollback`).<br>• Không để rò rỉ ngoại lệ unhandled. |
| **Sửa / Thêm API Endpoints & Phân quyền** | `backend/app/api/`<br>• `deps.py` (JWT & RBAC)<br>• `v1/api.py` & `v1/endpoints/` (`auth`, `users`, `categories`, `products`, `inventory`, `sales`, `customers`, `purchasing`, `analytics`, `warehouse`) | • Tuân thủ chuẩn RESTful `/api/v1/...`<br>• Luôn validate quyền qua role dependency (`require_roles`). |
| **Sửa Cấu hình hệ thống, biến môi trường** | • `backend/app/core/config.py`<br>• `backend/app/core/database.py`<br>• `backend/.env` / `.env.example` | • Thêm biến vào `Settings` class với giá trị mặc định an toàn. |
| **Sửa Thuật toán mã hóa, Token JWT** | `backend/app/core/security.py` | • Dùng Bcrypt thuần cho password (cắt 72 bytes).<br>• JWT HS256. |
| **Sửa Dữ liệu mẫu khởi tạo (Seed data)** | `backend/app/db/seed.py`, `backend/app/db/seed_demo.py` | • Định nghĩa Roles, Admin mặc định, kho bãi, danh mục, dữ liệu demo. |
| **Viết / Sửa Test tự động** | `backend/app/tests/`<br>• `conftest.py`, `test_database.py`, `test_crud.py`, `test_api.py`, `test_config.py`, `test_warehouse.py` | • Chạy test bằng lệnh:<br>`python -m pytest app/tests/ -v` |
| **Giao diện Web theo vai trò** | `frontend/src/`<br>• `App.tsx`, `lib/api.ts`<br>• `pages/OrdersPage.tsx`, `PurchasingPage.tsx`, `WarehousePage.tsx` | • React 19 + TypeScript + Vite 8.<br>• JWT login; API requests gửi Bearer token. |
| **Data Warehouse & Báo cáo BI** | `docs/data/WAREHOUSE_DESIGN.md` & `backend/app/warehouse/` (`models.py`, `pipeline.py`, `quality.py`) | • Star Schema (`dw_dim_*`, `dw_fact_*`, `dw_mart_*`). |
| **Machine Learning (Dự báo, phân khúc)** | `docs/ml/ML_ROADMAP.md` & `backend/app/ml/` | • Tuyệt đối không rò rỉ target (`TimeSeriesSplit`).<br>• Lưu model bằng Joblib. |
| **Cấu hình Docker, Nginx, Self-hosted** | `docs/deployment/SELF_HOSTED_DEPLOYMENT.md` | • Self-hosted offline-ready, bảo vệ an toàn dữ liệu khách hàng. |

---

## 📂 2. CẤU TRÚC THƯ MỤC CHI TIẾT

```text
SaleManangment/
├── README.md                      # [CHÍNH LÀ FILE NÀY] Bản đồ chỉ dẫn toàn diện
├── package.json                   # Script monorepo (npm run dev chạy cả BE + FE)
├── scripts/
│   └── dev.mjs                    # Trình khởi chạy đồng thời Backend & Frontend
├── .env.example                   # Mẫu cấu hình môi trường chuẩn
├── .gitignore                     # Cấu hình bỏ qua file rác, .env, *.db, certs
│
├── docs/                          # TÀI LIỆU THIẾT KẾ & ĐẶC TẢ CHI TIẾT
│   ├── requirements/
│   │   ├── BRD.md                 # Yêu cầu nghiệp vụ, mục tiêu SMART, rủi ro
│   │   ├── SRS.md                 # Đặc tả yêu cầu phần mềm FR-001 -> FR-084, NFR
│   │   └── USE_CASES.md           # 20 Use Cases chi tiết (Flow chính, ngoại lệ)
│   ├── architecture/
│   │   ├── SYSTEM_ARCHITECTURE.md # Kiến trúc hệ thống, sơ đồ ngữ cảnh, phân tầng
│   │   └── TECH_STACK.md          # Chi tiết công nghệ, lý do lựa chọn & so sánh
│   ├── database/
│   │   ├── ERD.md                 # Sơ đồ quan hệ thực thể Mermaid ERD
│   │   ├── DATABASE_SCHEMA.md     # Chi tiết DDL, index, khóa ngoại, phân vùng
│   │   └── DATABASE_FIELDS.md     # Mô tả chi tiết các trường dữ liệu
│   ├── data/
│   │   └── WAREHOUSE_DESIGN.md    # Thiết kế Data Warehouse (ELT, Star Schema, Marts)
│   ├── ml/
│   │   └── ML_ROADMAP.md          # Lộ trình & thuật toán ML (Forecasting, RFM, Safety Stock)
│   └── deployment/
│       └── SELF_HOSTED_DEPLOYMENT.md # Triển khai Docker Compose, Nginx, Backup/Restore
│
├── backend/                       # MÃ NGUỒN BACKEND (FastAPI + SQLAlchemy 2.0)
│   ├── alembic.ini                # Cấu hình công cụ di trú Alembic
│   ├── alembic/                   # Quản lý phiên bản Database Migrations
│   │   ├── env.py                 # Tự động nạp Base.metadata để autogenerate
│   │   ├── script.py.mako         # Template sinh migration file
│   │   └── versions/              # Các file migration versioned (schema, RLS, DW, ...)
│   └── app/
│       ├── main.py                # Entrypoint FastAPI, CORS, middleware, /health
│       ├── core/                  # Cấu hình lõi (config.py, database.py, security.py)
│       ├── api/                   # REST API layer
│       │   ├── deps.py            # Dependency injection JWT & RBAC
│       │   └── v1/
│       │       ├── api.py         # Tổng hợp router /api/v1
│       │       └── endpoints/     # auth, users, categories, products, inventory,
│       │                          # sales, customers, purchasing, analytics, warehouse
│       ├── models/                # ORM Models (base, auth, inventory, purchasing, crm, sales, reporting)
│       ├── schemas/               # Pydantic v2 DTOs (common, auth, inventory, sales, crm, purchasing, analytics)
│       ├── crud/                  # Repository & business logic layer
│       ├── warehouse/             # Data Warehouse ORM models, ELT pipeline & data quality checks
│       ├── db/                    # seed.py, seed_demo.py
│       └── tests/                 # Pytest suite (conftest, test_api, test_config, test_crud, test_database, test_warehouse)
│
└── frontend/                      # MÃ NGUỒN FRONTEND (React 19 + TypeScript + Vite 8)
    ├── package.json               # Dependencies & scripts (dev, build, lint, preview)
    ├── vite.config.ts             # HTTPS LAN (mkcert) + Proxy /api & /health -> :8000
    └── src/
        ├── main.tsx               # Entrypoint React
        ├── App.tsx                # Layout, điều hướng theo vai trò, POS, sản phẩm, kho, CRM, nhân viên
        ├── lib/
        │   └── api.ts             # Axios client + JWT Bearer interceptor
        └── pages/
            ├── OrdersPage.tsx     # Quản lý & tra cứu đơn hàng, trả hàng
            ├── PurchasingPage.tsx # Quản lý nhà cung cấp & nhập hàng
            └── WarehousePage.tsx  # Quản trị Data Warehouse & chất lượng dữ liệu
```

---

## 🛠️ 3. QUY TRÌNH CHUẨN KHI SỬA ĐỔI HOẶC THÊM TÍNH NĂNG MỚI

Khi bạn (hoặc AI Agent) nhận được yêu cầu thêm/sửa tính năng, hãy tuân thủ thứ tự 4 bước sau:

1. **Bước 1: Tra cứu yêu cầu nghiệp vụ**
   - Đọc kỹ phần liên quan trong `docs/requirements/BRD.md`, `SRS.md`, hoặc `USE_CASES.md` để hiểu đúng luồng dữ liệu và business rules.

2. **Bước 2: Sửa Schema & Model (nếu có thay đổi cấu trúc dữ liệu)**
   - Cập nhật model trong `backend/app/models/`.
   - Cập nhật schema trong `backend/app/schemas/`.
   - Sinh migration mới:
     ```powershell
     cd backend
     python -m alembic revision --autogenerate -m "mo_ta_thay_doi"
     python -m alembic upgrade head
     ```

3. **Bước 3: Viết/Sửa Logic trong CRUD, API & Frontend**
   - Cập nhật logic trong `backend/app/crud/` và router trong `backend/app/api/v1/endpoints/`.
   - Cập nhật giao diện tương ứng trong `frontend/src/`.

4. **Bước 4: Chạy Kiểm thử tự động (BẮT BUỘC)**
   - Chạy toàn bộ unit tests để đảm bảo không làm gãy các tính năng cũ:
     ```powershell
     cd backend
     python -m pytest app/tests/ -v
     ```
   - Kiểm tra build/lint Frontend:
     ```powershell
     npm run lint
     npm run build
     ```
   - Chỉ khi 100% kiểm tra **PASSED**, mới thực hiện `git commit` và `git push`.
