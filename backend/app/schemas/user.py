from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)

from backend.app.models.user import TrainingLevel, UserRole

Username = Annotated[str, Field(min_length=3, max_length=50)]
Email = Annotated[EmailStr, Field(max_length=255)]


class UserCreate(BaseModel):
    username: Username
    email: Email
    password: str = Field(min_length=8, max_length=128)
    role: UserRole
    level: TrainingLevel


class UserLogin(BaseModel):
    email: Email
    password: str = Field(max_length=128)


class UserUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: Username | None = None
    level: TrainingLevel | None = None

    @field_validator("username", "level")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Field cannot be null")
        return value


class PublicUserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    username: str
    role: UserRole
    level: TrainingLevel


class UserRead(PublicUserRead):
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Literal["bearer"] = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str
