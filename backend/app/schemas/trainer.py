import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from backend.app.models.trainer_invitation import InvitationStatus
from backend.app.models.user import TrainingLevel, UserRole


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
