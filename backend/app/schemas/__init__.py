from app.schemas.common import PaginationParams, PaginatedResponse, MessageResponse
from app.schemas.auth import (
    RoleBase, RoleCreate, RoleUpdate, RoleResponse,
    UserBase, UserCreate, UserUpdate, UserPasswordUpdate, UserResponse,
    LoginRequest, Token, TokenPayload
)
from app.schemas.inventory import (
    CategoryBase, CategoryCreate, CategoryUpdate, CategoryResponse,
    StorageLocationBase, StorageLocationCreate, StorageLocationResponse,
    ProductBase, ProductCreate, ProductUpdate, ProductResponse,
    InventoryResponse, StockAdjustmentRequest, InventoryTransactionResponse
)
from app.schemas.sales import (
    SalesOrderItemCreate, SalesOrderItemResponse,
    SalesOrderCreate, SalesOrderResponse,
    ReturnItemCreate, ReturnItemResponse,
    ReturnCreate, ReturnResponse
)

__all__ = [
    "PaginationParams",
    "PaginatedResponse",
    "MessageResponse",
    # Auth
    "RoleBase", "RoleCreate", "RoleUpdate", "RoleResponse",
    "UserBase", "UserCreate", "UserUpdate", "UserPasswordUpdate", "UserResponse",
    "LoginRequest", "Token", "TokenPayload",
    # Inventory
    "CategoryBase", "CategoryCreate", "CategoryUpdate", "CategoryResponse",
    "StorageLocationBase", "StorageLocationCreate", "StorageLocationResponse",
    "ProductBase", "ProductCreate", "ProductUpdate", "ProductResponse",
    "InventoryResponse", "StockAdjustmentRequest", "InventoryTransactionResponse",
    # Sales
    "SalesOrderItemCreate", "SalesOrderItemResponse",
    "SalesOrderCreate", "SalesOrderResponse",
    "ReturnItemCreate", "ReturnItemResponse",
    "ReturnCreate", "ReturnResponse"
]
