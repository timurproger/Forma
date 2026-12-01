from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StringConstraints, field_validator

from backend.app.models.exercise import MeasurementType

ExerciseName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)
]
MuscleGroup = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)
]


class ExerciseCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ExerciseName
    muscle_group: MuscleGroup
    measurement_type: MeasurementType


class ExerciseUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: ExerciseName | None = None
    muscle_group: MuscleGroup | None = None
    measurement_type: MeasurementType | None = None

    @field_validator("name", "muscle_group", "measurement_type")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Field cannot be null")
        return value


class ExerciseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    muscle_group: str
    measurement_type: MeasurementType
