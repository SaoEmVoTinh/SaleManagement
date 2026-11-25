import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.responses import HTMLResponse

from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.api.v1.api import api_router
from app.db.seed import seed_database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("retailcore")

SWAGGER_UI_PARAMETERS = {
    "displayRequestDuration": True,
    "filter": True,
    "docExpansion": "none",
    "defaultModelsExpandDepth": 1,
    "persistAuthorization": True,
}
DOCS_ENABLED = settings.ENVIRONMENT == "development"
OPENAPI_URL = "/openapi.json"
LOCAL_DATABASE_SETUP_ENABLED = (
    settings.ENVIRONMENT in ("development", "testing")
    and settings.sync_database_url.startswith("sqlite")
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if LOCAL_DATABASE_SETUP_ENABLED:
        logger.info("Initializing local database tables...")
        Base.metadata.create_all(bind=engine)
        with SessionLocal() as db:
            seed_database(db)
        logger.info("Local seed data verified.")
    else:
        logger.info("Skipping automatic database setup; use Alembic migrations and explicit seeding.")
    yield
    # Shutdown
    logger.info("Shutting down RETAILCORE API...")


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "API quản trị và vận hành RETAILCORE — Enterprise Retail Intelligence.\n\n"
        "### Bắt đầu nhanh\n"
        "1. Mở **Authorize** và đăng nhập bằng username/password để thử các API cần xác thực.\n"
        "2. Hoặc gọi `POST /api/v1/auth/login/json` với JSON khi tích hợp frontend.\n"
        "3. Endpoint quản lý nhân viên yêu cầu tài khoản ADMIN."
    ),
    version="1.0.0",
    docs_url=None,
    redoc_url="/redoc" if DOCS_ENABLED else None,
    openapi_url=OPENAPI_URL if DOCS_ENABLED else None,
    openapi_tags=[
        {"name": "Authentication", "description": "Đăng nhập, hồ sơ hiện tại và đổi mật khẩu."},
        {"name": "Users & Staff", "description": "Quản lý nhân viên và vai trò. Các thao tác quản trị yêu cầu ADMIN."},
        {"name": "Categories", "description": "Tạo và cập nhật danh mục sản phẩm."},
        {"name": "Products", "description": "Tra cứu, tạo, cập nhật và ngừng kinh doanh sản phẩm."},
        {"name": "Inventory & Warehousing", "description": "Kho hàng, vị trí lưu trữ và điều chỉnh tồn kho."},
        {"name": "Sales & POS", "description": "Đơn bán hàng, thanh toán và trả hàng."},
        {"name": "CRM & Customers", "description": "Hồ sơ khách hàng và lịch sử tương tác."},
        {"name": "Suppliers & Purchasing", "description": "Nhà cung cấp và đơn mua hàng."},
        {"name": "BI & Analytics", "description": "Chỉ số dashboard, sản phẩm bán chạy và xuất dữ liệu."},
        {"name": "Health", "description": "Kiểm tra trạng thái backend."},
    ],
    swagger_ui_parameters=SWAGGER_UI_PARAMETERS,
    lifespan=lifespan,
)


if DOCS_ENABLED:
    @app.get("/docs", include_in_schema=False, response_class=HTMLResponse)
    def custom_swagger_docs() -> HTMLResponse:
        docs = get_swagger_ui_html(
            openapi_url=OPENAPI_URL,
            title=f"{settings.APP_NAME} - Swagger UI",
            swagger_ui_parameters=SWAGGER_UI_PARAMETERS,
        )
        styled_html = docs.body.replace(
            b"</head>",
            b"<style>.swagger-ui .curl-command,.swagger-ui .request-snippets"
            b"{display:none!important}</style></head>",
        )
        return HTMLResponse(content=styled_html)


# CORS Middleware for React frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allows all in development, override in production via .env
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint to verify API server status."""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "version": "1.0.0"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
