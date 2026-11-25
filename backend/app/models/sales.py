import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, Numeric, Integer, DateTime,
    ForeignKey, Enum as SQLEnum, Index, CheckConstraint, text
)
from sqlalchemy.orm import relationship
from app.core.database import Base, GUID
from app.models.base import UUIDMixin, TimestampMixin, utc_now


class OrderStatus(str, enum.Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    VOIDED = "VOIDED"
    REFUNDED = "REFUNDED"


class PaymentMethod(str, enum.Enum):
    CASH = "CASH"
    CREDIT_CARD = "CREDIT_CARD"
    DEBIT_CARD = "DEBIT_CARD"
    BANK_TRANSFER = "BANK_TRANSFER"
    LOYALTY_POINTS = "LOYALTY_POINTS"
    MIXED = "MIXED"


class ReturnStatus(str, enum.Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    COMPLETED = "COMPLETED"


class SalesOrder(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "sales_orders"

    order_number = Column(String(64), unique=True, nullable=False, index=True)
    customer_id = Column(GUID, ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True)
    cashier_id = Column(GUID, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    status = Column(
        SQLEnum(OrderStatus, name="order_status"),
        default=OrderStatus.COMPLETED,
        server_default=text("'COMPLETED'::order_status"),
        nullable=False,
        index=True
    )
    subtotal = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    discount_amount = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    tax_amount = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    total_amount = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    payment_method = Column(
        SQLEnum(PaymentMethod, name="payment_method"),
        default=PaymentMethod.CASH,
        server_default=text("'CASH'::payment_method"),
        nullable=False,
        index=True
    )
    payment_reference = Column(String(100), nullable=True)
    notes = Column(String(255), nullable=True)

    # Relationships
    customer = relationship("Customer", back_populates="sales_orders")
    cashier = relationship("User")
    items = relationship("SalesOrderItem", back_populates="order", cascade="all, delete-orphan")
    returns = relationship("Return", back_populates="original_order")

    __table_args__ = (
        Index("ix_sales_orders_created_at_status", "created_at", "status"),
        Index("ix_sales_orders_customer_created_at", "customer_id", "created_at"),
    )


class SalesOrderItem(Base, UUIDMixin):
    __tablename__ = "sales_order_items"

    order_id = Column(GUID, ForeignKey("sales_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(GUID, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    unit_cost = Column(Numeric(12, 2), nullable=False)  # capture cost at sale time for margin reporting
    discount_pct = Column(Numeric(5, 4), default=0.0000, server_default=text("0.0000"), nullable=False)
    tax_rate = Column(Numeric(5, 4), default=0.0000, server_default=text("0.0000"), nullable=False)
    subtotal = Column(Numeric(12, 2), nullable=False)

    # Relationships
    order = relationship("SalesOrder", back_populates="items")
    product = relationship("Product")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_sales_order_items_qty_positive"),
        CheckConstraint("discount_pct >= 0 AND discount_pct <= 1", name="ck_sales_order_items_discount_pct_range"),
        CheckConstraint("tax_rate >= 0 AND tax_rate <= 1", name="ck_sales_order_items_tax_rate_range"),
    )


class Return(Base, UUIDMixin):
    __tablename__ = "returns"

    return_number = Column(String(64), unique=True, nullable=False, index=True)
    original_order_id = Column(GUID, ForeignKey("sales_orders.id", ondelete="RESTRICT"), nullable=False, index=True)
    customer_id = Column(GUID, ForeignKey("customers.id", ondelete="SET NULL"), nullable=True, index=True)
    processed_by = Column(GUID, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True)
    reason = Column(String(255), nullable=False)
    total_refund = Column(Numeric(12, 2), default=0.00, server_default=text("0.00"), nullable=False)
    status = Column(
        SQLEnum(ReturnStatus, name="return_status"),
        default=ReturnStatus.COMPLETED,
        server_default=text("'COMPLETED'::return_status"),
        nullable=False,
        index=True
    )
    created_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False, index=True)

    # Relationships
    original_order = relationship("SalesOrder", back_populates="returns")
    customer = relationship("Customer")
    processor = relationship("User")
    items = relationship("ReturnItem", back_populates="return_record", cascade="all, delete-orphan")


class ReturnItem(Base, UUIDMixin):
    __tablename__ = "return_items"

    return_id = Column(GUID, ForeignKey("returns.id", ondelete="CASCADE"), nullable=False, index=True)
    product_id = Column(GUID, ForeignKey("products.id", ondelete="RESTRICT"), nullable=False, index=True)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(12, 2), nullable=False)
    restocked = Column(Boolean, default=True, server_default=text("true"), nullable=False)

    # Relationships
    return_record = relationship("Return", back_populates="items")
    product = relationship("Product")

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_return_items_qty_positive"),
    )
