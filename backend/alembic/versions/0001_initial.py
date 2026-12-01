"""Create programs, sessions and settings."""

import secrets

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    id_type = sa.BigInteger().with_variant(sa.Integer, "sqlite")
    op.create_table(
        "programs",
        sa.Column("id", id_type, sa.Identity(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("description", sa.Text(), server_default="", nullable=False),
        sa.Column("location", sa.Text(), server_default="gym", nullable=False),
        sa.Column("color", sa.Text(), server_default="#A4F66E", nullable=False),
        sa.Column("exercises", sa.JSON(), server_default="[]", nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
    )
    op.create_table(
        "sessions",
        sa.Column("id", id_type, sa.Identity(), primary_key=True),
        sa.Column("program_id", id_type, sa.ForeignKey("programs.id", ondelete="SET NULL")),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("start_utc", sa.Text(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), server_default="60", nullable=False),
        sa.Column("status", sa.Text(), server_default="planned", nullable=False),
        sa.Column("notes", sa.Text(), server_default="", nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("logs", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.Text(), nullable=False),
    )
    op.create_index("idx_sessions_start", "sessions", ["start_utc"])
    settings = op.create_table(
        "settings",
        sa.Column("key", sa.Text(), primary_key=True),
        sa.Column("value", sa.Text(), nullable=False),
    )
    op.bulk_insert(settings, [{"key": "calendar_token", "value": secrets.token_urlsafe(36)}])


def downgrade():
    op.drop_table("settings")
    op.drop_index("idx_sessions_start", table_name="sessions")
    op.drop_table("sessions")
    op.drop_table("programs")
