from app.crud.base import CRUDBase
from app.crud.crud_user import crud_role, crud_user, CRUDRole, CRUDUser
from app.crud.crud_inventory import (
    crud_category, crud_storage_location, crud_product, crud_inventory,
    CRUDCategory, CRUDStorageLocation, CRUDProduct, CRUDInventory
)
from app.crud.crud_sales import crud_sales_order, crud_return, CRUDSalesOrder, CRUDReturn

__all__ = [
    "CRUDBase",
    # Auth
    "crud_role", "crud_user", "CRUDRole", "CRUDUser",
    # Inventory
    "crud_category", "crud_storage_location", "crud_product", "crud_inventory",
    "CRUDCategory", "CRUDStorageLocation", "CRUDProduct", "CRUDInventory",
    # Sales
    "crud_sales_order", "crud_return", "CRUDSalesOrder", "CRUDReturn"
]
