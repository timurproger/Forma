from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from backend.app.schemas.exercise_set import PositiveInteger, Weight

MAX_POSITION = 2_147_483_647
Position = Annotated[int, Field(ge=0, le=MAX_POSITION, strict=True)]


class PlannedSetWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    set_number: PositiveInteger
    repetitions: Position | None = None
    weight_kg: Weight | None = None
    duration_seconds: PositiveInteger | None = None


class WorkoutExercisePlanWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")

    planned_sets: list[PlannedSetWrite] = Field(default_factory=list)

    @field_validator("planned_sets")
    @classmethod
    def unique_set_numbers(cls, sets: list[PlannedSetWrite]) -> list[PlannedSetWrite]:
        if len({item.set_number for item in sets}) != len(sets):
            raise ValueError("Planned set numbers must be unique")
        return sets


class WorkoutExerciseCreate(WorkoutExercisePlanWrite):
    exercise_id: UUID
    position: Position | None = None
    notes: str | None = None


class WorkoutExerciseUpdate(WorkoutExercisePlanWrite):
    position: Position | None = None
    notes: str | None = None

    @field_validator("position")
    @classmethod
    def reject_null_position(cls, position):
        if position is None:
            raise ValueError("Position cannot be null")
        return position


class WorkoutExerciseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workout_id: UUID
    exercise_id: UUID
    position: int
    notes: str | None
