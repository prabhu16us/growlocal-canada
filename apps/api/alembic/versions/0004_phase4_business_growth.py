"""Phase 4 Business Growth (customers, estimates, jobs, revenue_records) with RLS.

Revision ID: 0004_phase4_business_growth
Revises: 0003_phase3_lead_intelligence
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_phase4_business_growth"
down_revision: Union[str, Sequence[str], None] = "0003_phase3_lead_intelligence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

PHASE4_TABLES = ("customers", "estimates", "jobs", "revenue_records")


def upgrade() -> None:
    op.create_table(
        "customers",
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
        sa.Column("external_source", sa.String(length=60), nullable=True),
        sa.Column("external_id", sa.String(length=160), nullable=True),
        sa.Column("full_name", sa.String(length=150), nullable=False),
        sa.Column("phone_normalized", sa.String(length=30), nullable=True),
        sa.Column("email_normalized", sa.String(length=255), nullable=True),
        sa.Column("city", sa.String(length=120), nullable=True),
        sa.Column("total_jobs_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("lifetime_revenue_cad", sa.Float(), nullable=False, server_default="0"),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "external_source", "external_id", name="uq_customers_tenant_ext"),
    )
    op.create_index("ix_customers_tenant_id", "customers", ["tenant_id"])
    op.create_index("ix_customers_location_id", "customers", ["location_id"])
    op.create_index("ix_customers_phone_normalized", "customers", ["phone_normalized"])
    op.create_index("ix_customers_email_normalized", "customers", ["email_normalized"])

    op.create_table(
        "estimates",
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
            "customer_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("customers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "lead_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("leads.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("external_source", sa.String(length=60), nullable=True),
        sa.Column("external_id", sa.String(length=160), nullable=True),
        sa.Column("service_category", sa.String(length=80), nullable=False, server_default="plumbing"),
        sa.Column("amount_cad", sa.Float(), nullable=False, server_default="0"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="sent"),
        sa.Column("source_channel", sa.String(length=60), nullable=False, server_default="unattributed"),
        sa.Column("data_origin", sa.String(length=20), nullable=False, server_default="measured"),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "external_source", "external_id", name="uq_estimates_tenant_ext"),
    )
    op.create_index("ix_estimates_tenant_id", "estimates", ["tenant_id"])
    op.create_index("ix_estimates_location_id", "estimates", ["location_id"])
    op.create_index("ix_estimates_customer_id", "estimates", ["customer_id"])
    op.create_index("ix_estimates_status", "estimates", ["status"])

    op.create_table(
        "jobs",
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
            "customer_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("customers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "estimate_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("estimates.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "lead_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("leads.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("external_source", sa.String(length=60), nullable=True),
        sa.Column("external_id", sa.String(length=160), nullable=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("service_category", sa.String(length=80), nullable=False, server_default="plumbing"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="booked"),
        sa.Column("source_channel", sa.String(length=60), nullable=False, server_default="unattributed"),
        sa.Column("data_origin", sa.String(length=20), nullable=False, server_default="measured"),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "external_source", "external_id", name="uq_jobs_tenant_ext"),
    )
    op.create_index("ix_jobs_tenant_id", "jobs", ["tenant_id"])
    op.create_index("ix_jobs_location_id", "jobs", ["location_id"])
    op.create_index("ix_jobs_customer_id", "jobs", ["customer_id"])
    op.create_index("ix_jobs_status", "jobs", ["status"])

    op.create_table(
        "revenue_records",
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
            "customer_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("customers.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "job_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("external_source", sa.String(length=60), nullable=True),
        sa.Column("external_id", sa.String(length=160), nullable=True),
        sa.Column("amount_cad", sa.Float(), nullable=False),
        sa.Column("source_channel", sa.String(length=60), nullable=False, server_default="unattributed"),
        sa.Column("attribution_origin", sa.String(length=20), nullable=False, server_default="measured"),
        sa.Column("is_mock", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "external_source", "external_id", name="uq_revenue_tenant_ext"),
    )
    op.create_index("ix_revenue_records_tenant_id", "revenue_records", ["tenant_id"])
    op.create_index("ix_revenue_records_location_id", "revenue_records", ["location_id"])
    op.create_index("ix_revenue_records_job_id", "revenue_records", ["job_id"])
    op.create_index("ix_revenue_records_source_channel", "revenue_records", ["source_channel"])
    op.create_index("ix_revenue_records_recorded_at", "revenue_records", ["recorded_at"])

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        for table in PHASE4_TABLES:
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
        for table in PHASE4_TABLES:
            op.execute(f"DROP POLICY IF EXISTS tenant_isolation_{table} ON {table};")
            op.execute(f"ALTER TABLE {table} DISABLE ROW LEVEL SECURITY;")

    op.drop_table("revenue_records")
    op.drop_table("jobs")
    op.drop_table("estimates")
    op.drop_table("customers")
