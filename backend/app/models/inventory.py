import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, Numeric, Integer, DateTime,
    ForeignKey, Enum as SQLEnum, Index, UniqueConstraint
)
from sqlalchemy.orm import relationship
from app.core.database import Base, GUID
from app.models.base import UUIDMixin, TimestampMixin, SoftDeleteMixin, utc_now


class InvTransactionType(str, enum.Enum):
    RECEIPT = "RECEIPT"          # Goods received from supplier
    SALE = "SALE"                # Deducted by a sale
    ADJUSTMENT = "ADJUSTMENT"    # Manual stock correction
    TRANSFER = "TRANSFER"        # Moved between storage locations
    WRITE_OFF = "WRITE_OFF"      # Damaged / expired goods
    RETURN = "RETURN"            # Returned from customer and restocked


class Category(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "categories"

    name = Column(String(100), unique=True, nullable=False, index=True)
    parent_id = Column(GUID, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Self-referencing relationship
    parent = relationship("Category", remote_side="Category.id", back_populates="subcategories")
    subcategories = relationship("Category", back_populates="parent")
    products = relationship("Product", back_populates="category")


class Product(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "products"

    sku = Column(String(64), unique=True, nullable=False, index=True)
    barcode = Column(String(64), unique=True, nullable=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    category_id = Column(GUID, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    unit_of_measure = Column(String(20), default="unit", nullable=False)  # pcs, kg, box, etc.
    cost_price = Column(Numeric(12, 2), default=0.00, nullable=False)
    selling_price = Column(Numeric(12, 2), default=0.00, nullable=False)
    tax_rate = Column(Numeric(5, 4), default=0.0000, nullable=False)  # e.g. 0.0800 for 8%
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    category = relationship("Category", back_populates="products")
    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")
    inventory_records = relationship("Inventory", back_populates="product", cascade="all, delete-orphan")
    transactions = relationship("InventoryTransaction", back_populates="product")

    __table_args__ = (
        Index("ix_products_active_not_deleted", "is_active", "is_deleted"),
    )


class ProductVariant(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "product_variants"

    product_id = Column(GUID, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    variant_name = Column(String(100), nullable=False)  # Size: L, Color: Red
    sku_suffix = Column(String(32), nullable=True)
    additional_cost = Column(Numeric(12, 2), default=0.00, nullable=False)
    additional_price = Column(Numeric(12, 2), default=0.00, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)

    product = relationship("Product", back_populates="variants")

    __table_args__ = (
        UniqueConstraint("product_id", "variant_name", name="uq_product_variant_name"),
    )


class StorageLocation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "storage_locations"

    code = Column(String(32), unique=True, nullable=False, index=True)  # MAIN-WH, STORE-01, SHELF-A
    name = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    inventory_records = relationship("Inventory", back_populates="location")


class Inventory(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "inventory"

    product_id = Column(GUID, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    location_id = Column(GUID, ForeignKey("storage_locations.id", ondelete="RESTRICT"), nullable=False, index=True)
    quantity_on_hand = Column(Integer, default=0, nullable=False)
    quantity_reserved = Column(Integer, default=0, nullable=False)  # reserved for pending orders
    reorder_point = Column(Integer, default=10, nullable=False)
    reorder_quantity = Column(Integer, default=50, nullable=False)
    last_counted_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    product = relationship("Product", back_populates="inventory_records")
    location = relationship("StorageLocation", back_populates="inventory_records")

    __table_args__ = (
        UniqueConstraint("product_id", "location_id", name="uq_inventory_product_location"),
    )

    @property
    def quantity_available(self) -> int:
        return max(0, self.quantity_on_hand - self.quantity_reserved)


class InventoryTransaction(Base, UUIDMixin):
    __tablename__ = "inventory_transactions"

    product_id = Column(GUID, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    location_id = Column(GUID, ForeignKey("storage_locations.id", ondelete="RESTRICT"), nullable=True, index=True)
    transaction_type = Column(
        SQLEnum(InvTransactionType, name="inv_transaction_type"),
        nullable=False,
        index=True
    )
    quantity = Column(Integer, nullable=False)  # positive for addition, negative for deduction
    reference_id = Column(String(64), nullable=True, index=True)  # PO id, Order id, Return id
    reference_type = Column(String(50), nullable=True)  # PURCHASE_ORDER, SALE_ORDER, RETURN, MANUAL
    notes = Column(String(255), nullable=True)
    created_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)

    product = relationship("Product", back_populates="transactions")
