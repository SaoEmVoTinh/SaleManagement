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
from app.schemas.crm import (
    CustomerBase, CustomerCreate, CustomerUpdate, CustomerResponse,
    CustomerInteractionCreate, CustomerInteractionResponse
)
from app.schemas.purchasing import (
    SupplierBase, SupplierCreate, SupplierUpdate, SupplierResponse,
    PurchaseOrderItemCreate, PurchaseOrderItemResponse,
    PurchaseOrderCreate, PurchaseOrderResponse, POReceiveRequest
)
from app.schemas.analytics import (
    DashboardKPIs, TopSellingProduct, DailySalesTrend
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
    "ReturnCreate", "ReturnResponse",
    # CRM
    "CustomerBase", "CustomerCreate", "CustomerUpdate", "CustomerResponse",
    "CustomerInteractionCreate", "CustomerInteractionResponse",
    # Purchasing
    "SupplierBase", "SupplierCreate", "SupplierUpdate", "SupplierResponse",
    "PurchaseOrderItemCreate", "PurchaseOrderItemResponse",
    "PurchaseOrderCreate", "PurchaseOrderResponse", "POReceiveRequest",
    # Analytics
    "DashboardKPIs", "TopSellingProduct", "DailySalesTrend"
]
