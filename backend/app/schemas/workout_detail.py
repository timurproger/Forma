
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_serializer

from backend.app.schemas.workout import WorkoutRead


class WorkoutSetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    set_number: int
    repetitions: int | None
    weight_kg: Decimal | None
    duration_seconds: int | None

    @field_serializer("weight_kg", when_used="json")
    def serialize_weight(self, value: Decimal | None) -> str | None:
        if value is None:
            return None
        return format(value, ".2f")


class WorkoutExerciseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    exercise_id: UUID
    position: int
    notes: str | None

    planned_sets: list[WorkoutSetRead]
    sets: list[WorkoutSetRead]


class WorkoutDetailRead(WorkoutRead):
    template_id: UUID | None
    assigned_by_trainer_id: UUID | None

    exercises: list[WorkoutExerciseRead]
