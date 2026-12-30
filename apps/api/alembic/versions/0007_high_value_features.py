"""Add demo_requests and encrypted oauth_tokens tables with RLS.

Revision ID: 0007_high_value_features
Revises: 0006_phase7_subscriptions
Create Date: 2026-12-30
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0007_high_value_features"
down_revision: Union[str, Sequence[str], None] = "0006_phase7_subscriptions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "demo_requests",
        sa.Column("id", sa.Uuid(as_uuid=True), primary_key=True),
        sa.Column("company_name", sa.String(length=200), nullable=False),
        sa.Column("work_email", sa.String(length=255), nullable=False),
        sa.Column("industry", sa.String(length=80), nullable=False, server_default="plumbing"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_demo_requests_work_email", "demo_requests", ["work_email"])

    op.create_table(
        "oauth_tokens",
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
        sa.Column("encrypted_access_token", sa.Text(), nullable=False),
        sa.Column("encrypted_refresh_token", sa.Text(), nullable=True),
        sa.Column("scope", sa.String(length=500), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("tenant_id", "location_id", "provider", name="uq_oauth_tokens_loc_prov"),
    )
    op.create_index("ix_oauth_tokens_tenant_id", "oauth_tokens", ["tenant_id"])
    op.create_index("ix_oauth_tokens_provider", "oauth_tokens", ["provider"])

    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TABLE oauth_tokens ENABLE ROW LEVEL SECURITY;")
        op.execute(
            """
            CREATE POLICY tenant_isolation_oauth_tokens ON oauth_tokens
            USING (tenant_id::text = current_setting('app.current_tenant_id', true));
            """
        )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("DROP POLICY IF EXISTS tenant_isolation_oauth_tokens ON oauth_tokens;")
        op.execute("ALTER TABLE oauth_tokens DISABLE ROW LEVEL SECURITY;")

    op.drop_table("oauth_tokens")
    op.drop_table("demo_requests")
