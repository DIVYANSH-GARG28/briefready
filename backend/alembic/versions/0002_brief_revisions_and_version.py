"""add brief_revisions and optimistic concurrency version

Revision ID: 0002_brief_revisions_and_version
Revises: 0001_initial_schema
Create Date: 2026-12-28
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0002_brief_revisions_and_version"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("briefs", sa.Column("version", sa.Integer(), nullable=False, server_default="1"))
    op.create_table(
        "brief_revisions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("brief_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("briefs.id", ondelete="CASCADE"), nullable=False),
        sa.Column("revision_number", sa.Integer(), nullable=False),
        sa.Column("snapshot", postgresql.JSONB(), nullable=False),
        sa.Column("changed_fields", postgresql.JSONB(), nullable=False),
        sa.Column("provenance", sa.String(32), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("brief_id", "revision_number", name="uq_brief_revision_number"),
    )
    op.create_index("ix_brief_revisions_brief_rev", "brief_revisions", ["brief_id", "revision_number"])


def downgrade() -> None:
    op.drop_table("brief_revisions")
    op.drop_column("briefs", "version")
