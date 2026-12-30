from datetime import date, datetime
import uuid

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, JSON, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import TenantScopedMixin, TimestampMixin, utc_now


class LocalKeyword(Base, TenantScopedMixin, TimestampMixin):
    """Tracked local search keyword for a specific contractor location."""

    __tablename__ = "local_keywords"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    location_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("locations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    keyword: Mapped[str] = mapped_column(String(200), nullable=False)
    service_category: Mapped[str] = mapped_column(String(80), default="plumbing", nullable=False)
    target_city: Mapped[str] = mapped_column(String(120), nullable=False)


class VisibilitySnapshot(Base, TenantScopedMixin):
    """Historical local visibility, Maps rank, geo-grid, and SEO health snapshot."""

    __tablename__ = "visibility_snapshots"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    location_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("locations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    keyword_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("local_keywords.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    snapshot_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    source_system: Mapped[str] = mapped_column(String(60), nullable=False)
    data_origin: Mapped[str] = mapped_column(
        String(20), default="estimated", nullable=False
    )  # measured | estimated | unavailable
    is_mock: Mapped[bool] = mapped_column(default=True, nullable=False)

    maps_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    organic_rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gbp_views: Mapped[int | None] = mapped_column(Integer, nullable=True)
    gbp_actions: Mapped[int | None] = mapped_column(Integer, nullable=True)
    seo_health_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    geo_grid_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    competitor_json: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
