
import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    Numeric,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base

if TYPE_CHECKING:
    from backend.app.models.workout_exercise import WorkoutExercise


class PlannedExerciseSet(Base):
    __tablename__ = "planned_exercise_sets"

    __table_args__ = (
        UniqueConstraint(
            "workout_exercise_id",
            "set_number",
            name="uq_planned_set_number",
        ),
        CheckConstraint(
            "set_number > 0",
            name="ck_planned_set_number",
        ),
        CheckConstraint(
            "repetitions IS NULL OR repetitions > 0",
            name="ck_planned_set_repetitions",
        ),
        CheckConstraint(
            "duration_seconds IS NULL OR duration_seconds > 0",
            name="ck_planned_set_duration",
        ),
        CheckConstraint(
            "weight_kg IS NULL OR weight_kg >= 0",
            name="ck_planned_set_weight",
        ),
        CheckConstraint(
            "repetitions IS NOT NULL OR duration_seconds IS NOT NULL",
            name="ck_planned_set_measurement",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    workout_exercise_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "workout_exercises.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    set_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    repetitions: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(7, 2),
        nullable=True,
    )

    duration_seconds: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    workout_exercise: Mapped["WorkoutExercise"] = relationship(
        back_populates="planned_sets",
    )
