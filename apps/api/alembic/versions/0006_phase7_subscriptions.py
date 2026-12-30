"""Phase 7 Commercial Readiness (subscriptions) with RLS.

Revision ID: 0006_phase7_subscriptions
Revises: 0005_phase5_ai_advisor
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_phase7_subscriptions"
down_revision: Union[str, Sequence[str], None] = "0005_phase5_ai_advisor"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "subscriptions",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            sa.Uuid(as_uuid=True),
            sa.ForeignKey("tenants.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("plan_code", sa.String(length=60), nullable=False, server_default="local_presence"),
        sa.Column("monthly_price_cad", sa.Float(), nullable=False, server_default="79"),
        sa.Column("currency", sa.String(length=3), nullable=False, server_default="CAD"),
        sa.Column("status", sa.String(length=30), nullable=False, server_default="trialing"),
        sa.Column("live_billing_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("trial_ends_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", name="uq_subscriptions_tenant"),
    )
    op.create_index("ix_subscriptions_tenant_id", "subscriptions", ["tenant_id"])

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE subscriptions ENABLE ROW LEVEL SECURITY;")
        op.execute(
            """
            CREATE POLICY tenant_isolation_subscriptions ON subscriptions
            USING (tenant_id::text = current_setting('app.current_tenant_id', true));
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            "DROP POLICY IF EXISTS tenant_isolation_subscriptions ON subscriptions;"
        )
        op.execute("ALTER TABLE subscriptions DISABLE ROW LEVEL SECURITY;")

    op.drop_table("subscriptions")
