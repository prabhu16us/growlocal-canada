from datetime import datetime
import uuid

from sqlalchemy import DateTime, ForeignKey, JSON, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TenantScopedMixin, TimestampMixin


class Integration(Base, TenantScopedMixin, TimestampMixin):
    """External integration connection & sync state (real or clearly labelled mock)."""

    __tablename__ = "integrations"
    __table_args__ = (
        UniqueConstraint("tenant_id", "location_id", "provider", name="uq_integrations_loc_provider"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    location_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("locations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    provider: Mapped[str] = mapped_column(String(60), nullable=False, index=True)
    mode: Mapped[str] = mapped_column(String(20), default="mock", nullable=False)  # mock | live
    status: Mapped[str] = mapped_column(String(30), default="connected", nullable=False)
    sync_status: Mapped[str] = mapped_column(String(30), default="idle", nullable=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_error_code: Mapped[str | None] = mapped_column(String(80), nullable=True)
    config_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
