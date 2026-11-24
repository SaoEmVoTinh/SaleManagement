# 🗺️ Retail Intelligence Platform — BẢN ĐỒ TRA CỨU HỆ THỐNG DÀNH CHO AI AGENT & DEVELOPER

Tài liệu này là **Single Source of Truth (Điểm tra cứu trung tâm)** giúp AI Agent hoặc Lập trình viên biết chính xác:
👉 **Khi cần sửa hoặc thêm bất kỳ tính năng/bug nào, cần mở đúng file nào và làm theo quy trình chuẩn nào.**

---

## 🚀 HƯỚNG DẪN CHẠY MÔI TRƯỜNG DEV (WEB & BACKEND)

Hệ thống bao gồm 2 phần độc lập: **Backend API (FastAPI)** và **Frontend Web (React + Vite)**.

### Cách 1: Khởi động Backend API Server (Port 8000)
Mở cửa sổ Terminal thứ nhất:
```powershell
cd d:\FPT\SaleManangment\backend
python -m uvicorn app.main:app --reload --port 8000
```
- **API Documentation (Swagger UI):** [http://localhost:8000/docs](http://localhost:8000/docs)
- **Kiểm tra trạng thái:** [http://localhost:8000/health](http://localhost:8000/health)
- **Tài khoản quản trị viên mặc định:**
  - Username: `admin`
  - Password: `Admin123456!`

### Cách 2: Khởi động Frontend Web App (Port 5173)
Mở cửa sổ Terminal thứ hai:
```powershell
cd d:\FPT\SaleManangment\frontend
npm run dev
```
- **Giao diện Web:** Mở trình duyệt truy cập [http://localhost:5173](http://localhost:5173)
- Gồm 3 phân hệ trực quan:
  1. 🛒 **Quầy Bán Hàng (POS Terminal):** Quét mã vạch/tìm hàng, thêm giỏ, tính tổng tiền, thanh toán nhanh.
  2. 📦 **Quản Lý Hàng Hóa (Inventory):** Danh mục sản phẩm, giá vốn, giá bán, tồn kho thực tế.
  3. 📊 **Báo Cáo Doanh Thu (BI Dashboard):** Doanh thu, số đơn, biên lợi nhuận gộp.

---

## ⚡ 1. BẢNG TRA CỨU NHANH: "SỬA GÌ THÌ SỬA Ở ĐÂU?"

| Bạn muốn làm gì? | File / Thư mục cần xem & sửa | Lưu ý kỹ thuật bắt buộc |
| :--- | :--- | :--- |
| **Thêm / Sửa bảng Database, cột, khóa ngoại** | `backend/app/models/`<br>• `auth.py` (Users, Roles, AuditLog)<br>• `inventory.py` (Products, Stock, Locations)<br>• `sales.py` (Orders, Items, Returns)<br>• `purchasing.py` (Suppliers, POs)<br>• `crm.py` (Customers, Interactions)<br>• `reporting.py` (Report metadata) | • Kế thừa `Base`, `UUIDMixin`, `TimestampMixin`.<br>• Không sửa DB trực tiếp, phải chạy:<br>`alembic revision --autogenerate -m "..."`<br>và `alembic upgrade head`. |
| **Sửa Validation dữ liệu đầu vào / đầu ra (Request / Response DTO)** | `backend/app/schemas/`<br>• `auth.py`<br>• `inventory.py`<br>• `sales.py`<br>• `common.py` (Phân trang, response chung) | • Dùng **Pydantic v2** (`ConfigDict(from_attributes=True)`).<br>• Dùng kiểu dữ liệu chặt chẽ (`Decimal`, `UUID`, `EmailStr`). |
| **Sửa Logic nghiệp vụ (Tính tiền, trừ kho, hoàn tiền, auth)** | `backend/app/crud/`<br>• `crud_user.py` (Bcrypt, login, soft delete)<br>• `crud_inventory.py` (Trừ kho, chống âm kho)<br>• `crud_sales.py` (Checkout đơn hàng nguyên tử, xử lý trả hàng) | • Đảm bảo giao dịch Database nhất quán (`commit` / `rollback`).<br>• Không để rò rỉ ngoại lệ unhandled. |
| **Sửa / Thêm API Endpoints & Phân quyền (FastAPI)** | `backend/app/api/`<br>• `v1/endpoints/auth.py`<br>• `v1/endpoints/inventory.py`<br>• `v1/endpoints/sales.py`<br>• `deps.py` (Dependency injection JWT & RBAC) | • Tuân thủ chuẩn RESTful `/api/v1/...`<br>• Luôn validate quyền qua role dependency. |
| **Sửa Cấu hình hệ thống, biến môi trường** | • `backend/app/core/config.py`<br>• `.env` / `.env.example` | • Thêm biến vào `Settings` class với giá trị mặc định an toàn. |
| **Sửa Thuật toán mã hóa, Token JWT** | `backend/app/core/security.py` | • Dùng Bcrypt thuần cho password (cắt 72 bytes).<br>• JWT HS256 hoặc RS256. |
| **Sửa Dữ liệu mẫu khởi tạo (Seed data)** | `backend/app/db/seed.py` | • Định nghĩa Roles, Admin mặc định, kho bãi, danh mục ban đầu. |
| **Viết / Sửa Test tự động** | `backend/app/tests/`<br>• `conftest.py` (Fixtures DB in-memory)<br>• `test_database.py` (Kiểm thử model ORM)<br>• `test_crud.py` (Kiểm thử nghiệp vụ CRUD) | • Chạy test bằng lệnh:<br>`pytest app/tests/ -v` |
| **Giao diện Web / Quầy thu ngân POS** | `frontend/src/`<br>• `pages/pos/` (Màn hình bán hàng)<br>• `pages/inventory/` (Quản lý hàng hóa, kho)<br>• `pages/analytics/` (Báo cáo & biểu đồ BI)<br>• `components/` (UI dùng chung) | • React + TypeScript + Tailwind CSS.<br>• Phím tắt bàn phím và quét Barcode cho POS. |
| **Data Warehouse & Báo cáo BI** | `docs/data/WAREHOUSE_DESIGN.md` & `backend/app/warehouse/` | • Schema `analytics` (Star Schema: dim & fact tables). |
| **Machine Learning (Dự báo nhu cầu, phân khúc)** | `docs/ml/ML_ROADMAP.md` & `backend/app/ml/` | • Tuyệt đối không rò rỉ target (`TimeSeriesSplit`).<br>• Lưu model bằng Joblib. |
| **Cấu hình Docker, Nginx, Triển khai Self-hosted** | • `docker-compose.yml`<br>• `nginx/nginx.conf`<br>• `docs/deployment/SELF_HOSTED_DEPLOYMENT.md` | • Self-hosted offline-ready, bảo vệ an toàn dữ liệu khách hàng. |

---

## 📂 2. CẤU TRÚC THƯ MỤC CHI TIẾT

```
SaleManangment/
├── README.md                      # [CHÍNH LÀ FILE NÀY] Bản đồ chỉ dẫn toàn diện
├── .env.example                   # Mẫu cấu hình môi trường chuẩn
├── .gitignore                     # Cấu hình bỏ qua file rác, file tạm
│
├── docs/                          # TÀI LIỆU THIẾT KẾ & ĐẶC TẢ CHI TIẾT (PHASE 1)
│   ├── requirements/
│   │   ├── BRD.md                 # Yêu cầu nghiệp vụ, mục tiêu SMART, rủi ro
│   │   ├── SRS.md                 # Đặc tả yêu cầu phần mềm FR-001 -> FR-084, NFR
│   │   └── USE_CASES.md           # 20 Use Cases chi tiết (Flow chính, ngoại lệ)
│   ├── architecture/
│   │   ├── SYSTEM_ARCHITECTURE.md # Kiến trúc hệ thống, sơ đồ ngữ cảnh, phân tầng
│   │   └── TECH_STACK.md          # Chi tiết công nghệ, lý do lựa chọn & so sánh
│   ├── database/
│   │   ├── ERD.md                 # Sơ đồ quan hệ thực thể Mermaid ERD 20 bảng
│   │   └── DATABASE_SCHEMA.md     # Chi tiết DDL, index, khóa ngoại, phân vùng
│   ├── data/
│   │   └── WAREHOUSE_DESIGN.md    # Thiết kế Data Warehouse (ELT, Star Schema, Marts)
│   ├── ml/
│   │   └── ML_ROADMAP.md          # Lộ trình & thuật toán ML (Forecasting, RFM, Safety Stock)
│   └── deployment/
│       └── SELF_HOSTED_DEPLOYMENT.md # Triển khai Docker Compose, Nginx, Backup/Restore
│
├── backend/                       # MÃ NGUỒN BACKEND (FastAPI + SQLAlchemy)
│   ├── alembic.ini                # Cấu hình công cụ di trú Alembic
│   ├── alembic/                   # Quản lý phiên bản Database Migrations
│   │   ├── env.py                 # Tự động nạp Base.metadata để autogenerate
│   │   ├── script.py.mako         # Template sinh migration file
│   │   └── versions/              # Các file migration versioned
│   │       └── 20261124_2019_*.py # Migration khởi tạo 20 bảng cơ sở dữ liệu
│   └── app/
│       ├── core/                  # Cấu hình lõi hệ thống
│       │   ├── config.py          # Pydantic Settings đọc biến môi trường .env
│       │   ├── database.py        # Engine, SessionLocal, TypeDecorator GUID & JSONB
│       │   └── security.py        # Mã hóa mật khẩu Bcrypt & phát hành JWT token
│       ├── models/                # ORM Models (SQLAlchemy 2.0)
│       │   ├── base.py            # Mixins: UUIDMixin, TimestampMixin, SoftDeleteMixin
│       │   ├── auth.py            # Role, User, AuditLog
│       │   ├── inventory.py       # Category, Product, StorageLocation, Inventory, InventoryTransaction
│       │   ├── purchasing.py      # Supplier, PurchaseOrder, PurchaseOrderItem
│       │   ├── crm.py             # Customer, CustomerInteraction
│       │   ├── sales.py           # SalesOrder, SalesOrderItem, Return, ReturnItem
│       │   └── reporting.py       # Report, ScheduledReport
│       ├── schemas/               # Data Transfer Objects & Validation (Pydantic v2)
│       │   ├── common.py          # PaginationParams, PaginatedResponse, MessageResponse
│       │   ├── auth.py            # UserCreate/Response, RoleCreate/Response, Token
│       │   ├── inventory.py       # ProductCreate/Response, StockAdjustmentRequest
│       │   └── sales.py           # SalesOrderCreate/Response, ReturnCreate/Response
│       ├── crud/                  # Repository Layer (Nghiệp vụ thao tác dữ liệu)
│       │   ├── base.py            # CRUDBase generic (get, multi, create, update, soft_delete)
│       │   ├── crud_user.py       # Thao tác User, Role, xác thực Bcrypt
│       │   ├── crud_inventory.py  # Thao tác Product, điều chỉnh tồn kho, kiểm tra âm kho
│       │   └── crud_sales.py      # Checkout đơn hàng atomic, trừ kho, hoàn tiền
│       ├── db/
│       │   └── seed.py            # Khởi tạo Admin, Roles, Kho, Danh mục mặc định
│       └── tests/                 # Kiểm thử tự động (Pytest)
│           ├── conftest.py        # In-memory SQLite session fixture
│           ├── test_database.py   # Test model ORM & relations
│           └── test_crud.py       # Test nghiệp vụ CRUD & validation logic
│
└── frontend/                      # MÃ NGUỒN FRONTEND (React 18 + TypeScript + Vite)
    └── (Sắp triển khai)
```

---

## 🛠️ 3. QUY TRÌNH CHUẨN KHI SỬA ĐỔI HOẶC THÊM TÍNH NĂNG MỚI

Khi bạn (hoặc AI Agent) nhận được yêu cầu thêm/sửa tính năng, hãy tuân thủ nghiêm ngặt thứ tự 4 bước sau:

1. **Bước 1: Tra cứu yêu cầu nghiệp vụ**
   - Đọc kỹ phần liên quan trong `docs/requirements/BRD.md`, `SRS.md`, hoặc `USE_CASES.md` để hiểu đúng luồng dữ liệu và business rules.

2. **Bước 2: Sửa Schema & Model (nếu có thay đổi cấu trúc dữ liệu)**
   - Cập nhật model trong `backend/app/models/`.
   - Cập nhật schema trong `backend/app/schemas/`.
   - Sinh migration mới:
     ```powershell
     cd backend
     alembic revision --autogenerate -m "mo_ta_thay_doi"
     alembic upgrade head
     ```

3. **Bước 3: Viết/Sửa Logic trong CRUD & API**
   - Cập nhật logic trong `backend/app/crud/`.
   - Cập nhật router trong `backend/app/api/`.

4. **Bước 4: Chạy Kiểm thử tự động (BẮT BUỘC)**
   - Luôn chạy toàn bộ unit tests để đảm bảo không làm gãy các tính năng cũ:
     ```powershell
     cd backend
     python -m pytest app/tests/ -v
     ```
   - Chỉ khi 100% tests **PASSED**, mới thực hiện `git commit`.
