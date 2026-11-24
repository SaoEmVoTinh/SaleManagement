from fastapi import APIRouter
from app.api.v1.endpoints import auth, products, sales, inventory

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(products.router, prefix="/products", tags=["Products"])
api_router.include_router(sales.router, prefix="/sales", tags=["Sales & POS"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["Inventory"])
