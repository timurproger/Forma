
import enum
import uuid

from sqlalchemy import Enum, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base

class MeasurementType(str, enum.Enum):
    REPS = "reps"
    TIME = "time"

class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    name: Mapped[str] = mapped_column(
        String(150),
        unique=True,
        nullable=False,
    )

    measurement_type: Mapped[MeasurementType] = mapped_column(
        Enum(MeasurementType, native_enum=False),
        nullable=False,
    )

    muscle_group: Mapped[str] = mapped_column(String(50))

    workout_exercises: Mapped[list["WorkoutExercise"]] = relationship(
        back_populates="exercise",
    )