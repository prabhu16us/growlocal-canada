from datetime import datetime
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TenantScopedMixin, TimestampMixin, utc_now


class Campaign(Base, TenantScopedMixin, TimestampMixin):
    """Marketing channel/campaign with spend tracking for CPL calculations."""

    __tablename__ = "campaigns"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    location_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("locations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    channel: Mapped[str] = mapped_column(
        String(60), nullable=False, index=True
    )  # google_ads | organic_seo | gbp | referral | direct
    monthly_spend_cad: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    spend_data_origin: Mapped[str] = mapped_column(
        String(20), default="measured", nullable=False
    )  # measured | estimated | unavailable
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Lead(Base, TenantScopedMixin, TimestampMixin):
    """Captured enquiry from website forms, calls, or GBP with attribution & response time."""

    __tablename__ = "leads"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "location_id",
            "external_source",
            "external_id",
            name="uq_leads_tenant_loc_ext",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    location_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("locations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    campaign_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("campaigns.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    external_source: Mapped[str | None] = mapped_column(String(60), nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(160), nullable=True)

    contact_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone_normalized: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    email_normalized: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    service_requested: Mapped[str] = mapped_column(String(120), default="general", nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    lead_type: Mapped[str] = mapped_column(
        String(30), default="web_form", nullable=False
    )  # web_form | phone_call | missed_call | chat
    source_channel: Mapped[str] = mapped_column(
        String(60), default="organic_seo", nullable=False, index=True
    )
    data_origin: Mapped[str] = mapped_column(
        String(20), default="measured", nullable=False
    )  # measured | estimated | unavailable
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    is_missed_call: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    quality: Mapped[str] = mapped_column(
        String(20), default="pending", nullable=False
    )  # pending | qualified | unqualified | spam
    stage: Mapped[str] = mapped_column(
        String(30), default="new", nullable=False
    )  # new | contacted | qualified | estimate_sent | booked | lost

    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
    first_responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    response_time_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
