
import uuid

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from backend.app.models.planned_exercise_set import PlannedExerciseSet

class WorkoutExercise(Base):
    __tablename__ = "workout_exercises"

    __table_args__ = (
        UniqueConstraint("workout_id", "position"),
        CheckConstraint("position >= 0"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    workout_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workouts.id"),
        nullable=False,
        index=True,
    )

    exercise_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("exercises.id"),
        nullable=False,
        index=True,
    )

    position: Mapped[int] = mapped_column(Integer)

    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    workout: Mapped["Workout"] = relationship(
        back_populates="exercises",
    )

    exercise: Mapped["Exercise"] = relationship(
        back_populates="workout_exercises",
    )

    sets: Mapped[list["ExerciseSet"]] = relationship(
        back_populates="workout_exercise",
        cascade="all, delete-orphan",
    )

    planned_sets: Mapped[list["PlannedExerciseSet"]] = relationship(
        back_populates="workout_exercise",
        cascade="all, delete-orphan",
        order_by="PlannedExerciseSet.set_number",
    )