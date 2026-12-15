import uuid
from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from backend.app.models.trainer_invitation import InvitationStatus
from backend.app.models.user import TrainingLevel, UserRole
from backend.app.models.workout import WorkoutStatus
from backend.app.schemas.workout import ScheduledDateTime, StoredDateTime
from backend.app.schemas.workout_detail import WorkoutSetRead


class PublicUserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    username: str
    role: UserRole
    level: TrainingLevel


class InvitationCreate(BaseModel):
    student_id: uuid.UUID


class InvitationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    trainer_id: uuid.UUID
    student_id: uuid.UUID
    status: InvitationStatus
    created_at: datetime
    responded_at: datetime | None


class InvitationDetailsResponse(InvitationResponse):
    trainer: PublicUserResponse
    student: PublicUserResponse


class TrainerStudentResponse(BaseModel):
    id: uuid.UUID
    created_at: datetime
    user: PublicUserResponse


class InvitationListResponse(BaseModel):
    items: list[InvitationDetailsResponse] = Field(default_factory=list)


class TrainerWorkoutPlanFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date_from: ScheduledDateTime | None = None
    date_to: ScheduledDateTime | None = None

    @model_validator(mode="after")
    def validate_date_range(self) -> Self:
        if (
            self.date_from is not None
            and self.date_to is not None
            and self.date_from > self.date_to
        ):
            raise ValueError("date_from must be earlier than or equal to date_to")
        return self


class TrainerWorkoutExercisePlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    exercise_id: uuid.UUID
    position: int
    notes: str | None
    planned_sets: list[WorkoutSetRead]


class TrainerWorkoutPlanRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    created_by_id: uuid.UUID | None
    template_id: uuid.UUID | None
    name: str
    scheduled_at: StoredDateTime
    status: WorkoutStatus
    exercises: list[TrainerWorkoutExercisePlanRead]
