import enum
from datetime import datetime, date, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, Numeric, Integer, Date, DateTime,
    ForeignKey, Enum as SQLEnum, Index, CheckConstraint, text
)
from sqlalchemy.orm import relationship
from app.core.database import Base, GUID
from app.models.base import UUIDMixin, TimestampMixin, SoftDeleteMixin, utc_now


class POStatus(str, enum.Enum):
    DRAFT = "DRAFT"
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    PARTIALLY_RECEIVED = "PARTIALLY_RECEIVED"
    RECEIVED = "RECEIVED"
    CANCELLED = "CANCELLED"


class Supplier(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "suppliers"

    code = Column(String(32), nullable=False)
    name = Column(String(200), nullable=False, index=True)
    contact_person = Column(String(100), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    address = Column(String(255), nullable=True)
    payment_terms = Column(String(50), default="NET30", server_default=text("'NET30'"), nullable=False)  # NET15, NET30, NET60, COD
    is_active = Column(Boolean, default=True, server_default=text("true"), nullable=False)

    # Relationships
    purchase_orders = relationship("PurchaseOrder", back_populates="supplier")

    __table_args__ = (
        Index("ix_suppliers_active_not_deleted", "is_active", "is_deleted"),
        Index("uq_suppliers_code_active", "code", unique=True, postgresql_where=text("is_deleted = false"), sqlite_where=text("is_deleted = 0")),
        CheckConstraint("is_deleted = (deleted_at IS NOT NULL)", name="ck_suppliers_soft_delete_consistency"),
    )


class PurchaseOrder(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "purchase_orders"

    po_number = Column(String(64), unique=True, nullable=False, index=True)
    supplier_id = Column(GUID, ForeignKey("suppliers.id", ondelete="RESTRICT"), nullable=False, index=True)
    status = Column(
        SQLEnum(POStatus, name="po_status"),
        default=POStatus.DRAFT,
        server_default=text("'DRAFT'::po_status"),
        nullable=False,
        index=True
    )
    order_date = Column(
        Date,
        default=date.today,
        server_default=text("(now() AT TIME ZONE 'Asia/Ho_Chi_Minh')::date"),
        nullable=False
    )
    expected_date = Column(Date, nullable=True)
    received_date = Column(Date, nullable=True)
    total_amount = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    notes = Column(Text, nullable=True)
    location_id = Column(GUID, ForeignKey("storage_locations.id", ondelete="RESTRICT"), nullable=True, index=True)
    approved_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    created_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    # Relationships
    supplier = relationship("Supplier", back_populates="purchase_orders")
    items = relationship("PurchaseOrderItem", back_populates="purchase_order", cascade="all, delete-orphan")
    receipts = relationship("GoodsReceipt", back_populates="purchase_order", cascade="all, delete-orphan")


class PurchaseOrderItem(Base, UUIDMixin):
    __tablename__ = "purchase_order_items"

    po_id = Column(GUID, ForeignKey("purchase_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(GUID, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    variant_id = Column(GUID, ForeignKey("product_variants.id", ondelete="RESTRICT"), nullable=True, index=True)
    quantity_ordered = Column(Integer, nullable=False)
    quantity_received = Column(Integer, default=0, server_default=text("0"), nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=False)
    subtotal = Column(Numeric(12, 2), nullable=False)

    # Relationships
    purchase_order = relationship("PurchaseOrder", back_populates="items")
    product = relationship("Product")

    __table_args__ = (
        CheckConstraint("quantity_ordered > 0", name="ck_purchase_order_items_qty_ordered_positive"),
        CheckConstraint("quantity_received >= 0", name="ck_purchase_order_items_qty_received_non_negative"),
        CheckConstraint("quantity_received <= quantity_ordered", name="ck_purchase_order_items_qty_received_lte_ordered"),
    )


class GoodsReceipt(Base, UUIDMixin):
    __tablename__ = "goods_receipts"

    receipt_number = Column(String(64), unique=True, nullable=False, index=True)
    po_id = Column(GUID, ForeignKey("purchase_orders.id", ondelete="RESTRICT"), nullable=False, index=True)
    location_id = Column(GUID, ForeignKey("storage_locations.id", ondelete="RESTRICT"), nullable=False, index=True)
    received_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    received_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False, index=True)
    notes = Column(Text, nullable=True)

    purchase_order = relationship("PurchaseOrder", back_populates="receipts")
    items = relationship("GoodsReceiptItem", back_populates="receipt", cascade="all, delete-orphan")


class GoodsReceiptItem(Base, UUIDMixin):
    __tablename__ = "goods_receipt_items"

    receipt_id = Column(GUID, ForeignKey("goods_receipts.id", ondelete="CASCADE"), nullable=False, index=True)
    po_item_id = Column(GUID, ForeignKey("purchase_order_items.id", ondelete="RESTRICT"), nullable=False, index=True)
    product_id = Column(GUID, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    quantity_received = Column(Integer, nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=False)

    receipt = relationship("GoodsReceipt", back_populates="items")
    product = relationship("Product")

    __table_args__ = (
        CheckConstraint("quantity_received > 0", name="ck_goods_receipt_items_qty_positive"),
        CheckConstraint("unit_cost >= 0", name="ck_goods_receipt_items_unit_cost_non_negative"),
    )
