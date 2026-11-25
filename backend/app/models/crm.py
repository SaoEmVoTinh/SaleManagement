import enum
from datetime import datetime, date, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Date, DateTime,
    ForeignKey, Enum as SQLEnum, Index, CheckConstraint, text
)
from sqlalchemy.orm import relationship
from app.core.database import Base, GUID
from app.models.base import UUIDMixin, TimestampMixin, SoftDeleteMixin, utc_now


class CustomerTier(str, enum.Enum):
    BRONZE = "BRONZE"
    SILVER = "SILVER"
    GOLD = "GOLD"
    PLATINUM = "PLATINUM"


class InteractionType(str, enum.Enum):
    CALL = "CALL"
    EMAIL = "EMAIL"
    IN_STORE = "IN_STORE"
    COMPLAINT = "COMPLAINT"
    NOTE = "NOTE"


class LoyaltyTxType(str, enum.Enum):
    EARN = "EARN"
    REDEEM = "REDEEM"
    ADJUST = "ADJUST"
    EXPIRE = "EXPIRE"


class Customer(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "customers"

    code = Column(String(32), nullable=False)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    phone_normalized = Column(String(20), nullable=True)
    address = Column(String(255), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    loyalty_points = Column(Integer, default=0, server_default=text("0"), nullable=False)
    tier = Column(
        SQLEnum(CustomerTier, name="customer_tier"),
        default=CustomerTier.BRONZE,
        server_default=text("'BRONZE'::customer_tier"),
        nullable=False,
        index=True
    )
    marketing_consent = Column(Boolean, default=False, server_default=text("false"), nullable=False)
    data_processing_consent = Column(Boolean, default=False, server_default=text("false"), nullable=False)
    consent_updated_at = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, server_default=text("true"), nullable=False)

    # Relationships
    interactions = relationship("CustomerInteraction", back_populates="customer", cascade="all, delete-orphan")
    sales_orders = relationship("SalesOrder", back_populates="customer")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    __table_args__ = (
        Index("ix_customers_active_not_deleted", "is_active", "is_deleted"),
        Index("uq_customers_code_active", "code", unique=True, postgresql_where=text("is_deleted = false"), sqlite_where=text("is_deleted = 0")),
        Index("uq_customers_email_active", "email", unique=True, postgresql_where=text("is_deleted = false"), sqlite_where=text("is_deleted = 0")),
        Index("uq_customers_phone_active", "phone", unique=True, postgresql_where=text("is_deleted = false"), sqlite_where=text("is_deleted = 0")),
        Index("uq_customers_phone_norm_active", "phone_normalized", unique=True, postgresql_where=text("is_deleted = false AND phone_normalized IS NOT NULL"), sqlite_where=text("is_deleted = 0 AND phone_normalized IS NOT NULL")),
        CheckConstraint("is_deleted = (deleted_at IS NOT NULL)", name="ck_customers_soft_delete_consistency"),
    )


class CustomerInteraction(Base, UUIDMixin):
    __tablename__ = "customer_interactions"

    customer_id = Column(GUID, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    interaction_type = Column(
        SQLEnum(InteractionType, name="interaction_type"),
        default=InteractionType.NOTE,
        server_default=text("'NOTE'::interaction_type"),
        nullable=False
    )
    notes = Column(Text, nullable=False)
    created_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False, index=True)

    customer = relationship("Customer", back_populates="interactions")


class LoyaltyTransaction(Base, UUIDMixin):
    __tablename__ = "loyalty_transactions"

    customer_id = Column(GUID, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True)
    order_id = Column(GUID, ForeignKey("sales_orders.id", ondelete="SET NULL"), nullable=True, index=True)
    points_delta = Column(Integer, nullable=False)
    balance_after = Column(Integer, nullable=False)
    tx_type = Column(
        SQLEnum(LoyaltyTxType, name="loyalty_tx_type"),
        nullable=False,
        index=True,
    )
    notes = Column(String(255), nullable=True)
    created_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False, index=True)

    customer = relationship("Customer")

    __table_args__ = (
        Index("ix_loyalty_transactions_customer_created_at", "customer_id", "created_at"),
        CheckConstraint("points_delta <> 0", name="ck_loyalty_transactions_points_delta_nonzero"),
        CheckConstraint("balance_after >= 0", name="ck_loyalty_transactions_balance_non_negative"),
    )
