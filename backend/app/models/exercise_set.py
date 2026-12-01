
import uuid
from decimal import Decimal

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

class ExerciseSet(Base):
    __tablename__ = "exercise_sets"

    __table_args__ = (
        UniqueConstraint(
            "workout_exercise_id",
            "set_number",
        ),
        CheckConstraint("set_number > 0"),
        CheckConstraint(
            "repetitions IS NULL OR repetitions > 0"
        ),
        CheckConstraint(
            "duration_seconds IS NULL OR duration_seconds > 0"
        ),
        CheckConstraint(
            "weight_kg IS NULL OR weight_kg >= 0"
        ),
        CheckConstraint(
            "repetitions IS NOT NULL OR duration_seconds IS NOT NULL"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    workout_exercise_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("workout_exercises.id"),
        nullable=False,
        index=True,
    )

    set_number: Mapped[int] = mapped_column(Integer)

    repetitions: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    duration_seconds: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    weight_kg: Mapped[Decimal | None] = mapped_column(
        Numeric(7, 2),
        nullable=True,
    )

    workout_exercise: Mapped["WorkoutExercise"] = relationship(
        back_populates="sets",
    )