import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import engine, Base, SessionLocal
from app.api.v1.api import api_router
from app.db.seed import seed_database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("retail_platform")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure tables exist and seed default roles/admin in development
    logger.info("Initializing database tables...")
    Base.metadata.create_all(bind=engine)
    try:
        db = SessionLocal()
        seed_database(db)
        logger.info("Default seed data verified.")
    except Exception as e:
        logger.warning(f"Could not auto-seed database: {e}")
    finally:
        db.close()
    yield
    # Shutdown
    logger.info("Shutting down Retail Intelligence Platform API...")


app = FastAPI(
    title=settings.APP_NAME,
    description="Backend API for Retail Intelligence Platform (Modular Monolith)",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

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
