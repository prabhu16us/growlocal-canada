import uuid

from sqlalchemy import JSON, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import TenantScopedMixin, TimestampMixin


DEFAULT_ROLE_PERMISSIONS: dict[str, list[str]] = {
    "owner": ["*"],
    "manager": [
        "users:read",
        "users:invite",
        "businesses:read",
        "businesses:write",
        "locations:read",
        "locations:write",
        "audit_logs:read",
    ],
    "viewer": [
        "businesses:read",
        "locations:read",
    ],
    "agency_advisor": [
        "businesses:read",
        "locations:read",
        "audit_logs:read",
    ],
}


class Role(Base, TenantScopedMixin, TimestampMixin):
    """Tenant-scoped RBAC role."""

    __tablename__ = "roles"
    __table_args__ = (
        UniqueConstraint("tenant_id", "name", name="uq_roles_tenant_name"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(50), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    permissions: Mapped[list[str]] = mapped_column(JSON, default=list, nullable=False)

    tenant = relationship("Tenant", back_populates="roles")
    users = relationship("User", back_populates="role")
