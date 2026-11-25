from fastapi import APIRouter
from app.api.v1.endpoints import (
    auth, users, categories, products, inventory, sales, customers, purchasing, analytics, warehouse
)

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(users.router, prefix="/users", tags=["Users & Staff"])
api_router.include_router(categories.router, prefix="/categories", tags=["Categories"])
api_router.include_router(products.router, prefix="/products", tags=["Products"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["Inventory & Warehousing"])
api_router.include_router(sales.router, prefix="/sales", tags=["Sales & POS"])
api_router.include_router(customers.router, prefix="/customers", tags=["CRM & Customers"])
api_router.include_router(purchasing.router, prefix="/purchasing", tags=["Suppliers & Purchasing"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["BI & Analytics"])
api_router.include_router(warehouse.router, prefix="/warehouse", tags=["Data Warehouse & ETL"])
