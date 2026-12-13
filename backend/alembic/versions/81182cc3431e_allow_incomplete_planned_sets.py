"""allow incomplete planned sets

Revision ID: 81182cc3431e
Revises: 54349976d8ca
Create Date: 2026-12-13 12:46:43.451615
"""
from alembic import op
import sqlalchemy as sa


revision = '81182cc3431e'
down_revision = '54349976d8ca'
branch_labels = None
depends_on = None



def upgrade():
    op.drop_constraint(
        "ck_planned_set_measurement",
        "planned_exercise_sets",
        type_="check",
    )

    op.drop_constraint(
        "ck_planned_set_repetitions",
        "planned_exercise_sets",
        type_="check",
    )

    op.create_check_constraint(
        "ck_planned_set_repetitions",
        "planned_exercise_sets",
        "repetitions IS NULL OR repetitions >= 0",
    )


def downgrade():
    op.drop_constraint(
        "ck_planned_set_repetitions",
        "planned_exercise_sets",
        type_="check",
    )

    op.create_check_constraint(
        "ck_planned_set_repetitions",
        "planned_exercise_sets",
        "repetitions IS NULL OR repetitions > 0",
    )

    op.create_check_constraint(
        "ck_planned_set_measurement",
        "planned_exercise_sets",
        "repetitions IS NOT NULL OR duration_seconds IS NOT NULL",
    )
