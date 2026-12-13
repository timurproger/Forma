"""Rename the workout creator column and database objects.

Revision ID: d8e6e5c4ba19
Revises: 81182cc3431e
"""

from alembic import op


revision = "d8e6e5c4ba19"
down_revision = "81182cc3431e"
branch_labels = None
depends_on = None


def upgrade():
    op.alter_column("workouts", "assigned_by_trainer_id", new_column_name="created_by_id")
    op.execute("ALTER INDEX ix_workouts_assigned_by_trainer_id RENAME TO ix_workouts_created_by_id")
    op.execute(
        "ALTER TABLE workouts RENAME CONSTRAINT fk_workouts_assigned_by_trainer_id "
        "TO fk_workouts_created_by_id"
    )


def downgrade():
    op.alter_column("workouts", "created_by_id", new_column_name="assigned_by_trainer_id")
    op.execute("ALTER INDEX ix_workouts_created_by_id RENAME TO ix_workouts_assigned_by_trainer_id")
    op.execute(
        "ALTER TABLE workouts RENAME CONSTRAINT fk_workouts_created_by_id "
        "TO fk_workouts_assigned_by_trainer_id"
    )
