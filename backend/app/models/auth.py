import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, Integer, ForeignKey, DateTime, Index, CheckConstraint, text
from sqlalchemy.orm import relationship
from app.core.database import Base, GUID, JSONType
from app.models.base import UUIDMixin, TimestampMixin, SoftDeleteMixin, utc_now


class Role(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "roles"

    name = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(String(255), nullable=True)
    permissions = Column(JSONType, nullable=False, default=dict, server_default=text("'{}'::jsonb"))

    # Relationships
    users = relationship("User", back_populates="role")


class User(Base, UUIDMixin, TimestampMixin, SoftDeleteMixin):
    __tablename__ = "users"

    username = Column(String(50), nullable=False)
    email = Column(String(255), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role_id = Column(GUID, ForeignKey("roles.id", ondelete="RESTRICT"), nullable=False, index=True)
    is_active = Column(Boolean, default=True, server_default=text("true"), nullable=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
    failed_login_attempts = Column(Integer, default=0, server_default=text("0"), nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    supabase_auth_id = Column(GUID, nullable=True, unique=True)

    # Relationships
    role = relationship("Role", back_populates="users")
    audit_logs = relationship("AuditLog", back_populates="user")

    __table_args__ = (
        Index("ix_users_active_not_deleted", "is_active", "is_deleted"),
        Index("uq_users_username_active", "username", unique=True, postgresql_where=text("is_deleted = false"), sqlite_where=text("is_deleted = 0")),
        Index("uq_users_email_active", "email", unique=True, postgresql_where=text("is_deleted = false"), sqlite_where=text("is_deleted = 0")),
        CheckConstraint("is_deleted = (deleted_at IS NOT NULL)", name="ck_users_soft_delete_consistency"),
        CheckConstraint("failed_login_attempts >= 0", name="ck_users_failed_login_attempts_non_negative"),
    )


class AuditLog(Base, UUIDMixin):
    __tablename__ = "audit_logs"

    user_id = Column(GUID, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(50), nullable=False, index=True)  # CREATE, UPDATE, DELETE, LOGIN, EXPORT
    table_name = Column(String(100), nullable=False, index=True)
    record_id = Column(String(64), nullable=True, index=True)
    old_values = Column(JSONType, nullable=True)
    new_values = Column(JSONType, nullable=True)
    ip_address = Column(String(45), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, server_default=text("now()"), nullable=False, index=True)

    # Relationship
    user = relationship("User", back_populates="audit_logs")
