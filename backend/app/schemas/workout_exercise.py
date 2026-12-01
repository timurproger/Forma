from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

MAX_POSITION = 2_147_483_647
Position = Annotated[int, Field(ge=0, le=MAX_POSITION, strict=True)]


class WorkoutExerciseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    exercise_id: UUID
    position: Position | None = None
    notes: str | None = None


class WorkoutExerciseUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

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
