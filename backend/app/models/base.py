import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Boolean, ForeignKey
from app.core.database import Base, GUID


def utc_now():
    return datetime.now(timezone.utc)


class UUIDMixin:
    """Mixin for UUID primary key."""
    id = Column(GUID, primary_key=True, default=uuid.uuid4, nullable=False)


class TimestampMixin:
    """Mixin for created_at and updated_at timestamps."""
    created_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )
    updated_at = Column(
        DateTime(timezone=True),
        default=utc_now,
        onupdate=utc_now,
        nullable=False,
    )


class SoftDeleteMixin:
    """Mixin for soft-delete functionality."""
    is_deleted = Column(Boolean, default=False, nullable=False, index=True)
    deleted_at = Column(DateTime(timezone=True), nullable=True)

    def soft_delete(self):
        self.is_deleted = True
        self.deleted_at = utc_now()

    def restore(self):
        self.is_deleted = False
        self.deleted_at = None
