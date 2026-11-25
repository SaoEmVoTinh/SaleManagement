import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, Numeric, Integer, DateTime,
    ForeignKey, Enum as SQLEnum, Index, UniqueConstraint, CheckConstraint, text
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
    is_active = Column(Boolean, default=True, server_default=text("true"), nullable=False)

    # Self-referencing relationship
    parent = relationship("Category", remote_side="Category.id", back_populates="subcategories")
    subcategories = relationship("Category", back_populates="parent")
    products = relationship("Product", back_populates="category")


class Product(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "products"

    sku = Column(String(64), nullable=False)
    barcode = Column(String(64), nullable=True)
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=True)
    category_id = Column(GUID, ForeignKey("categories.id", ondelete="SET NULL"), nullable=True, index=True)
    unit_of_measure = Column(String(20), default="unit", server_default=text("'unit'"), nullable=False)  # pcs, kg, box, etc.
    cost_price = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    selling_price = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    tax_rate = Column(Numeric(5, 4), default=0.0000, server_default=text("0.0000"), nullable=False)  # e.g. 0.0800 for 8%
    is_active = Column(Boolean, default=True, server_default=text("true"), nullable=False)

    # Relationships
    category = relationship("Category", back_populates="products")
    variants = relationship("ProductVariant", back_populates="product", cascade="all, delete-orphan")
    inventory_records = relationship("Inventory", back_populates="product", cascade="all, delete-orphan")
    transactions = relationship("InventoryTransaction", back_populates="product")

    __table_args__ = (
        Index("ix_products_active_not_deleted", "is_active", "is_deleted"),
        Index("uq_products_sku_active", "sku", unique=True, postgresql_where=text("is_deleted = false"), sqlite_where=text("is_deleted = 0")),
        Index("uq_products_barcode_active", "barcode", unique=True, postgresql_where=text("is_deleted = false"), sqlite_where=text("is_deleted = 0")),
        CheckConstraint("cost_price >= 0", name="ck_products_cost_price_non_negative"),
        CheckConstraint("selling_price >= 0", name="ck_products_selling_price_non_negative"),
        CheckConstraint("tax_rate >= 0 AND tax_rate <= 1", name="ck_products_tax_rate_range"),
        CheckConstraint("is_deleted = (deleted_at IS NOT NULL)", name="ck_products_soft_delete_consistency"),
    )


class ProductVariant(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "product_variants"

    product_id = Column(GUID, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    variant_name = Column(String(100), nullable=False)  # Size: L, Color: Red
    sku_suffix = Column(String(32), nullable=True)
    additional_cost = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    additional_price = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    is_active = Column(Boolean, default=True, server_default=text("true"), nullable=False)

    product = relationship("Product", back_populates="variants")

    __table_args__ = (
        UniqueConstraint("product_id", "variant_name", name="uq_product_variant_name"),
    )


class StorageLocation(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "storage_locations"

    code = Column(String(32), unique=True, nullable=False, index=True)  # MAIN-WH, STORE-01, SHELF-A
    name = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, server_default=text("true"), nullable=False)

    inventory_records = relationship("Inventory", back_populates="location")


class Inventory(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "inventory"

    product_id = Column(GUID, ForeignKey("products.id", ondelete="CASCADE"), nullable=False)
    variant_id = Column(GUID, ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=True, index=True)
    location_id = Column(GUID, ForeignKey("storage_locations.id", ondelete="RESTRICT"), nullable=False, index=True)
    quantity_on_hand = Column(Integer, default=0, server_default=text("0"), nullable=False)
    quantity_reserved = Column(Integer, default=0, server_default=text("0"), nullable=False)  # reserved for pending orders
    reorder_point = Column(Integer, default=10, server_default=text("10"), nullable=False)
    reorder_quantity = Column(Integer, default=50, server_default=text("50"), nullable=False)
    last_counted_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships
    product = relationship("Product", back_populates="inventory_records")
    location = relationship("StorageLocation", back_populates="inventory_records")

    __table_args__ = (
        Index("uq_inventory_prod_loc_no_variant", "product_id", "location_id", unique=True, postgresql_where=text("variant_id IS NULL"), sqlite_where=text("variant_id IS NULL")),
        Index("uq_inventory_prod_loc_variant", "product_id", "location_id", "variant_id", unique=True, postgresql_where=text("variant_id IS NOT NULL"), sqlite_where=text("variant_id IS NOT NULL")),
        CheckConstraint("quantity_on_hand >= 0", name="ck_inventory_qty_on_hand_non_negative"),
        CheckConstraint("quantity_reserved >= 0", name="ck_inventory_qty_reserved_non_negative"),
        CheckConstraint("quantity_reserved <= quantity_on_hand", name="ck_inventory_qty_reserved_lte_on_hand"),
    )

    @property
    def quantity_available(self) -> int:
        return max(0, self.quantity_on_hand - self.quantity_reserved)


class InventoryTransaction(Base, UUIDMixin):
    __tablename__ = "inventory_transactions"

    product_id = Column(GUID, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    location_id = Column(GUID, ForeignKey("storage_locations.id", ondelete="RESTRICT"), nullable=True, index=True)
    destination_location_id = Column(GUID, ForeignKey("storage_locations.id", ondelete="RESTRICT"), nullable=True, index=True)
    transaction_type = Column(
        SQLEnum(InvTransactionType, name="inv_transaction_type"),
        nullable=False,
        index=True
    )
    quantity = Column(Integer, nullable=False)  # positive for addition, negative for deduction
    unit_cost = Column(Numeric(12, 2), nullable=True)
    reference_id = Column(String(64), nullable=True, index=True)  # PO id, Order id, Return id
    reference_type = Column(String(50), nullable=True)  # PURCHASE_ORDER, SALE_ORDER, RETURN, MANUAL
    notes = Column(String(255), nullable=True)
    created_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False, index=True)

    product = relationship("Product", back_populates="transactions")

    __table_args__ = (
        Index("ix_inventory_transactions_product_created_at", "product_id", "created_at"),
        CheckConstraint("unit_cost IS NULL OR unit_cost >= 0", name="ck_inventory_transactions_unit_cost_non_negative"),
        CheckConstraint(
            "transaction_type <> 'TRANSFER' OR (location_id IS NOT NULL AND destination_location_id IS NOT NULL AND destination_location_id <> location_id)",
            name="ck_inventory_transactions_transfer_locations",
        ),
    )
