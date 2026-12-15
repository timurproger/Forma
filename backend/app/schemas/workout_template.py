
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from pydantic import field_serializer


class TemplateSetCreate(BaseModel):
    repetitions: int | None = Field(default=None, ge=0, le=2_147_483_647)
    weight_kg: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=7,
        decimal_places=2,
    )
    duration_seconds: int | None = Field(default=None, gt=0)


class TemplateExerciseCreate(BaseModel):
    exercise_id: UUID
    sets: list[TemplateSetCreate] = Field(default_factory=list)


class WorkoutTemplateCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=150)
    exercises: list[TemplateExerciseCreate] = Field(
        min_length=1,
    )


class WorkoutTemplateUpdate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str | None = Field(
        default=None,
        min_length=1,
        max_length=150,
    )
    exercises: list[TemplateExerciseCreate] | None = Field(
        default=None,
        min_length=1,
    )


class TemplateSetResponse(TemplateSetCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    set_number: int

    @field_serializer("weight_kg", when_used="json")
    def serialize_weight(self, value: Decimal | None) -> str | None:
        if value is None:
            return None

        return format(value, ".2f")


class TemplateExerciseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    exercise_id: UUID
    position: int
    sets: list[TemplateSetResponse]


class WorkoutTemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    name: str
    created_at: datetime
    updated_at: datetime
    exercises: list[TemplateExerciseResponse]


class TemplateSetResponse(TemplateSetCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    set_number: int

    @field_serializer("weight_kg", when_used="json")
    def serialize_weight(
        self,
        value: Decimal | None,
    ) -> str | None:
        if value is None:
            return None

        return str(value.quantize(Decimal("0.01")))