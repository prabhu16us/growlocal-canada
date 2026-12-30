"""Phase 2 Local Visibility, Reputation, and Integrations tables with RLS.

Revision ID: 0002_phase2_visibility_reputation
Revises: 0001_phase1_foundation
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_phase2_visibility_reputation"
down_revision: Union[str, Sequence[str], None] = "0001_phase1_foundation"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PHASE2_TABLES = ("integrations", "local_keywords", "visibility_snapshots", "reviews")


def upgrade() -> None:
    op.create_table(
        "integrations",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "location_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("locations.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column("provider", sa.String(length=60), nullable=False),
        sa.Column("mode", sa.String(length=20), nullable=False, server_default="mock"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="connected"),
        sa.Column("sync_status", sa.String(length=30), nullable=False, server_default="idle"),
        sa.Column("last_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_error_code", sa.String(length=80), nullable=True),
        sa.Column("config_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "location_id", "provider", name="uq_integrations_loc_provider"),
    )
    op.create_index("ix_integrations_tenant_id", "integrations", ["tenant_id"])
    op.create_index("ix_integrations_provider", "integrations", ["provider"])

    op.create_table(
        "local_keywords",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "location_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("locations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("keyword", sa.String(length=200), nullable=False),
        sa.Column("service_category", sa.String(length=80), nullable=False, server_default="plumbing"),
        sa.Column("target_city", sa.String(length=120), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_local_keywords_tenant_id", "local_keywords", ["tenant_id"])
    op.create_index("ix_local_keywords_location_id", "local_keywords", ["location_id"])

    op.create_table(
        "visibility_snapshots",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "location_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("locations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "keyword_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("local_keywords.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("snapshot_date", sa.Date(), nullable=False),
        sa.Column("source_system", sa.String(length=60), nullable=False),
        sa.Column("data_origin", sa.String(length=20), nullable=False, server_default="estimated"),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("maps_rank", sa.Integer(), nullable=True),
        sa.Column("organic_rank", sa.Integer(), nullable=True),
        sa.Column("gbp_views", sa.Integer(), nullable=True),
        sa.Column("gbp_actions", sa.Integer(), nullable=True),
        sa.Column("seo_health_score", sa.Float(), nullable=True),
        sa.Column("geo_grid_json", sa.JSON(), nullable=False),
        sa.Column("competitor_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_visibility_snapshots_tenant_id", "visibility_snapshots", ["tenant_id"])
    op.create_index("ix_visibility_snapshots_location_id", "visibility_snapshots", ["location_id"])
    op.create_index("ix_visibility_snapshots_snapshot_date", "visibility_snapshots", ["snapshot_date"])

    op.create_table(
        "reviews",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "location_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("locations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("external_review_id", sa.String(length=160), nullable=False),
        sa.Column("source_system", sa.String(length=50), nullable=False, server_default="gbp"),
        sa.Column("data_origin", sa.String(length=20), nullable=False, server_default="measured"),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("reviewer_name", sa.String(length=150), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("sentiment", sa.String(length=20), nullable=False, server_default="neutral"),
        sa.Column("is_negative_alert", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("reviewed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reply_status", sa.String(length=20), nullable=False, server_default="none"),
        sa.Column("draft_reply", sa.Text(), nullable=True),
        sa.Column("published_reply", sa.Text(), nullable=True),
        sa.Column(
            "approved_by_user_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "location_id", "external_review_id", name="uq_reviews_tenant_loc_ext"),
    )
    op.create_index("ix_reviews_tenant_id", "reviews", ["tenant_id"])
    op.create_index("ix_reviews_location_id", "reviews", ["location_id"])
    op.create_index("ix_reviews_rating", "reviews", ["rating"])

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in PHASE2_TABLES:
            op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY;")
            op.execute(
                f"""
                CREATE POLICY tenant_isolation_{table} ON {table}
                USING (tenant_id::text = current_setting('app.current_tenant_id', true));
                """
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in PHASE2_TABLES:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table};")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

    op.drop_table("reviews")
    op.drop_table("visibility_snapshots")
    op.drop_table("local_keywords")
    op.drop_table("integrations")
