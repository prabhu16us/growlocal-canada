"""Phase 3 Lead Intelligence (campaigns and leads) with RLS.

Revision ID: 0003_phase3_lead_intelligence
Revises: 0002_phase2_visibility_reputation
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_phase3_lead_intelligence"
down_revision: Union[str, Sequence[str], None] = "0002_phase2_visibility_reputation"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PHASE3_TABLES = ("campaigns", "leads")


def upgrade() -> None:
    op.create_table(
        "campaigns",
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
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("channel", sa.String(length=60), nullable=False),
        sa.Column("monthly_spend_cad", sa.Float(), nullable=False, server_default="0"),
        sa.Column(
            "spend_data_origin", sa.String(length=20), nullable=False, server_default="measured"
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_campaigns_tenant_id", "campaigns", ["tenant_id"])
    op.create_index("ix_campaigns_location_id", "campaigns", ["location_id"])
    op.create_index("ix_campaigns_channel", "campaigns", ["channel"])

    op.create_table(
        "leads",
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
            "campaign_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("campaigns.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("external_source", sa.String(length=60), nullable=True),
        sa.Column("external_id", sa.String(length=160), nullable=True),
        sa.Column("contact_name", sa.String(length=150), nullable=False),
        sa.Column("phone_normalized", sa.String(length=30), nullable=True),
        sa.Column("email_normalized", sa.String(length=255), nullable=True),
        sa.Column("service_requested", sa.String(length=120), nullable=False, server_default="general"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("lead_type", sa.String(length=30), nullable=False, server_default="web_form"),
        sa.Column(
            "source_channel", sa.String(length=60), nullable=False, server_default="organic_seo"
        ),
        sa.Column("data_origin", sa.String(length=20), nullable=False, server_default="measured"),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_missed_call", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("quality", sa.String(length=20), nullable=False, server_default="pending"),
        sa.Column("stage", sa.String(length=30), nullable=False, server_default="new"),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("first_responded_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("response_time_minutes", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint(
            "tenant_id",
            "location_id",
            "external_source",
            "external_id",
            name="uq_leads_tenant_loc_ext",
        ),
    )
    op.create_index("ix_leads_tenant_id", "leads", ["tenant_id"])
    op.create_index("ix_leads_location_id", "leads", ["location_id"])
    op.create_index("ix_leads_campaign_id", "leads", ["campaign_id"])
    op.create_index("ix_leads_phone_normalized", "leads", ["phone_normalized"])
    op.create_index("ix_leads_email_normalized", "leads", ["email_normalized"])
    op.create_index("ix_leads_source_channel", "leads", ["source_channel"])
    op.create_index("ix_leads_received_at", "leads", ["received_at"])

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in PHASE3_TABLES:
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
        for table in PHASE3_TABLES:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table};")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

    op.drop_table("leads")
    op.drop_table("campaigns")
