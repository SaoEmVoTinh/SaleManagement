import enum
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Text, Boolean, DateTime,
    ForeignKey, Enum as SQLEnum, Index, text
)
from sqlalchemy.orm import relationship
from app.core.database import Base, GUID, JSONType
from app.models.base import UUIDMixin, TimestampMixin


class ReportType(str, enum.Enum):
    SALES = "SALES"
    INVENTORY = "INVENTORY"
    CUSTOMER = "CUSTOMER"
    FINANCIAL = "FINANCIAL"
    ML_ANALYTICS = "ML_ANALYTICS"


class Report(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "reports"

    name = Column(String(100), nullable=False, index=True)
    description = Column(String(255), nullable=True)
    report_type = Column(
        SQLEnum(ReportType, name="report_type"),
        default=ReportType.SALES,
        server_default=text("'SALES'::report_type"),
        nullable=False,
        index=True
    )
    config = Column(JSONType, nullable=False, default=dict, server_default=text("'{}'::jsonb"))  # filters, date ranges, group by
    created_by = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    is_public = Column(Boolean, default=False, server_default=text("false"), nullable=False)

    creator = relationship("User")
    schedules = relationship("ScheduledReport", back_populates="report", cascade="all, delete-orphan")


class ScheduledReport(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "scheduled_reports"

    report_id = Column(GUID, ForeignKey("reports.id", ondelete="CASCADE"), nullable=False, index=True)
    cron_expression = Column(String(50), nullable=False)  # e.g. "0 8 * * 1" for Monday 8AM
    recipients = Column(JSONType, nullable=False, default=list, server_default=text("'[]'::jsonb"))  # list of email addresses
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    next_run_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, server_default=text("true"), nullable=False)

    report = relationship("Report", back_populates="schedules")

    __table_args__ = (
        Index("ix_scheduled_reports_active_next_run", "is_active", "next_run_at"),
    )
