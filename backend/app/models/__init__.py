# Import all models to ensure they are registered on Base.metadata
from app.core.database import Base, GUID, JSONType
from app.models.base import UUIDMixin, TimestampMixin, SoftDeleteMixin
from app.models.auth import Role, User, AuditLog
from app.models.inventory import (
    Category,
    Product,
    ProductVariant,
    StorageLocation,
    Inventory,
    InventoryTransaction,
    InvTransactionType,
)
from app.models.purchasing import (
    Supplier,
    PurchaseOrder,
    PurchaseOrderItem,
    GoodsReceipt,
    GoodsReceiptItem,
    POStatus,
)
from app.models.crm import (
    Customer,
    CustomerInteraction,
    LoyaltyTransaction,
    CustomerTier,
    InteractionType,
    LoyaltyTxType,
)
from app.models.sales import (
    SalesOrder,
    SalesOrderItem,
    Return,
    ReturnItem,
    Promotion,
    OrderPromotion,
    Payment,
    OrderStatus,
    PaymentMethod,
    ReturnStatus,
    DiscountType,
)
from app.models.reporting import (
    Report,
    ScheduledReport,
    ReportType,
)
from app.warehouse.models import (
    DimDate,
    DimProduct,
    DimCustomer,
    DimLocation,
    FactSales,
    FactInventorySnapshot,
    FactReturns,
    MartDailySalesSummary,
    MartProductPerformance,
    MartCustomerLTV,
    ETLPipelineRun,
)

__all__ = [
    "Base",
    "GUID",
    "JSONType",
    "UUIDMixin",
    "TimestampMixin",
    "SoftDeleteMixin",
    # Auth
    "Role",
    "User",
    "AuditLog",
    # Inventory
    "Category",
    "Product",
    "ProductVariant",
    "StorageLocation",
    "Inventory",
    "InventoryTransaction",
    "InvTransactionType",
    # Purchasing
    "Supplier",
    "PurchaseOrder",
    "PurchaseOrderItem",
    "POStatus",
    # CRM
    "Customer",
    "CustomerInteraction",
    "CustomerTier",
    "InteractionType",
    # Sales
    "SalesOrder",
    "SalesOrderItem",
    "Return",
    "ReturnItem",
    "OrderStatus",
    "PaymentMethod",
    "ReturnStatus",
    # Reporting
    "Report",
    "ScheduledReport",
    "ReportType",
]
