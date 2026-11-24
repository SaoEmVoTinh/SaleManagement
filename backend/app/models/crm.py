import enum
from datetime import datetime, date, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Date, DateTime,
    ForeignKey, Enum as SQLEnum, Index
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


class Customer(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "customers"

    code = Column(String(32), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    email = Column(String(255), unique=True, nullable=True, index=True)
    phone = Column(String(50), unique=True, nullable=True, index=True)
    address = Column(String(255), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    loyalty_points = Column(Integer, default=0, nullable=False)
    tier = Column(
        SQLEnum(CustomerTier, name="customer_tier"),
        default=CustomerTier.BRONZE,
        nullable=False,
        index=True
    )
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)

    # Relationships
    interactions = relationship("CustomerInteraction", back_populates="customer", cascade="all, delete-orphan")
    sales_orders = relationship("SalesOrder", back_populates="customer")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    __table_args__ = (
        Index("ix_customers_active_not_deleted", "is_active", "is_deleted"),
    )


class CustomerInteraction(Base, UUIDMixin):
    __tablename__ = "customer_interactions"

    customer_id = Column(GUID, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True)
    interaction_type = Column(
        SQLEnum(InteractionType, name="interaction_type"),
        default=InteractionType.NOTE,
        nullable=False
    )
    notes = Column(Text, nullable=False)
    created_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False, index=True)

    customer = relationship("Customer", back_populates="interactions")
