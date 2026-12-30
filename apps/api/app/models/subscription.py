from datetime import datetime
import uuid

from sqlalchemy import Boolean, DateTime, Float, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TenantScopedMixin, TimestampMixin


PLAN_CATALOG_CAD: dict[str, dict] = {
    "local_presence": {
        "name": "Local Presence",
        "monthly_price_cad": 79.0,
        "features": ["GBP Monitoring", "Local Rank Tracking", "Review Monitoring"],
    },
    "growth_intelligence": {
        "name": "Growth Intelligence",
        "monthly_price_cad": 149.0,
        "features": ["Local Visibility", "Reputation + Approval", "Lead & Call Intelligence"],
    },
    "business_growth": {
        "name": "Business Growth",
        "monthly_price_cad": 249.0,
        "features": ["All Growth Features", "Jobber/FSM Revenue Attribution", "AI Business Advisor", "Retention LTV"],
    },
    "managed_growth": {
        "name": "Managed Growth",
        "monthly_price_cad": 499.0,
        "features": ["All Business Growth Features", "Multi-Location", "Dedicated Onboarding"],
    },
}


class Subscription(Base, TenantScopedMixin, TimestampMixin):
    """Tenant subscription record (live payment processing disabled until approval)."""

    __tablename__ = "subscriptions"
    __table_args__ = (
        UniqueConstraint("tenant_id", name="uq_subscriptions_tenant"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    plan_code: Mapped[str] = mapped_column(
        String(60), default="local_presence", nullable=False
    )
    monthly_price_cad: Mapped[float] = mapped_column(Float, default=79.0, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), default="CAD", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="trialing", nullable=False)
    live_billing_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    trial_ends_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
