from decimal import Decimal
from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PositiveInteger = Annotated[int, Field(ge=1, le=2_147_483_647, strict=True)]
Weight = Annotated[Decimal, Field(ge=0, max_digits=7, decimal_places=2)]


class ExerciseSetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    set_number: PositiveInteger
    repetitions: PositiveInteger | None = None
    duration_seconds: PositiveInteger | None = None
    weight_kg: Weight | None = None

    @model_validator(mode="after")
    def require_measurement(self) -> Self:
        if self.repetitions is None and self.duration_seconds is None:
            raise ValueError("Provide repetitions or duration_seconds")
        return self


class ExerciseSetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    set_number: PositiveInteger | None = None
    repetitions: PositiveInteger | None = None
    duration_seconds: PositiveInteger | None = None
    weight_kg: Weight | None = None

    @field_validator("set_number")
    @classmethod
    def reject_null_number(cls, number):
        if number is None:
            raise ValueError("Set number cannot be null")
        return number


class ExerciseSetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workout_exercise_id: UUID
    set_number: int
    repetitions: int | None
    duration_seconds: int | None
    weight_kg: Decimal | None
