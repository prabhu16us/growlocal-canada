from datetime import datetime
import uuid

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TenantScopedMixin, TimestampMixin, utc_now


class Customer(Base, TenantScopedMixin, TimestampMixin):
    """Home-service customer synced from FSM (Jobber/HCP/ServiceTitan) or matched from leads."""

    __tablename__ = "customers"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "external_source",
            "external_id",
            name="uq_customers_tenant_ext",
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
    external_source: Mapped[str | None] = mapped_column(String(60), nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone_normalized: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    email_normalized: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    city: Mapped[str | None] = mapped_column(String(120), nullable=True)
    total_jobs_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    lifetime_revenue_cad: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class Estimate(Base, TenantScopedMixin, TimestampMixin):
    """Contractor quote/estimate synced from FSM."""

    __tablename__ = "estimates"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "external_source",
            "external_id",
            name="uq_estimates_tenant_ext",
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
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    lead_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leads.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    external_source: Mapped[str | None] = mapped_column(String(60), nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    service_category: Mapped[str] = mapped_column(String(80), default="plumbing", nullable=False)
    amount_cad: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), default="sent", nullable=False, index=True
    )  # sent | accepted | declined | expired
    source_channel: Mapped[str] = mapped_column(String(60), default="unattributed", nullable=False)
    data_origin: Mapped[str] = mapped_column(String(20), default="measured", nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )


class Job(Base, TenantScopedMixin, TimestampMixin):
    """Booked or completed contractor job synced from FSM."""

    __tablename__ = "jobs"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "external_source",
            "external_id",
            name="uq_jobs_tenant_ext",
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
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    estimate_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("estimates.id", ondelete="SET NULL"),
        nullable=True,
    )
    lead_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("leads.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    external_source: Mapped[str | None] = mapped_column(String(60), nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    service_category: Mapped[str] = mapped_column(String(80), default="plumbing", nullable=False)
    status: Mapped[str] = mapped_column(
        String(30), default="booked", nullable=False, index=True
    )  # booked | in_progress | completed | cancelled
    source_channel: Mapped[str] = mapped_column(String(60), default="unattributed", nullable=False)
    data_origin: Mapped[str] = mapped_column(String(20), default="measured", nullable=False)
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    scheduled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class RevenueRecord(Base, TenantScopedMixin):
    """Invoice / paid revenue record attributed to a job and marketing channel."""

    __tablename__ = "revenue_records"
    __table_args__ = (
        UniqueConstraint(
            "tenant_id",
            "external_source",
            "external_id",
            name="uq_revenue_tenant_ext",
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
    customer_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("customers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    external_source: Mapped[str | None] = mapped_column(String(60), nullable=True)
    external_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    amount_cad: Mapped[float] = mapped_column(Float, nullable=False)
    source_channel: Mapped[str] = mapped_column(
        String(60), default="unattributed", nullable=False, index=True
    )
    attribution_origin: Mapped[str] = mapped_column(
        String(20), default="measured", nullable=False
    )  # measured | estimated | unavailable
    is_mock: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False, index=True
    )
