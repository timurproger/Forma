from datetime import UTC, datetime
from typing import Annotated, Self
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from backend.app.models.workout import WorkoutStatus

WorkoutName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)
]


def parse_datetime(value):
    if isinstance(value, str):
        return datetime.fromisoformat(value)
    if isinstance(value, datetime):
        return value
    raise ValueError("Expected an ISO 8601 datetime")


def utc_datetime(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    try:
        return value.astimezone(UTC)
    except OverflowError as error:
        raise ValueError(
            "Datetime is outside the supported UTC range"
        ) from error


ScheduledDateTime = Annotated[
    AwareDatetime,
    BeforeValidator(parse_datetime),
    AfterValidator(utc_datetime),
]
StoredDateTime = Annotated[datetime, AfterValidator(utc_datetime)]


class WorkoutCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: WorkoutName
    scheduled_at: ScheduledDateTime
    user_id: UUID | None = None


class WorkoutUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: WorkoutName | None = None
    scheduled_at: ScheduledDateTime | None = None
    status: WorkoutStatus | None = None

    @field_validator("name", "scheduled_at", "status")
    @classmethod
    def reject_null(cls, value):
        if value is None:
            raise ValueError("Field cannot be null")
        return value


class WorkoutRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    user_id: UUID
    name: str
    scheduled_at: StoredDateTime
    completed_at: StoredDateTime | None
    created_at: StoredDateTime
    status: WorkoutStatus


class WorkoutFilters(BaseModel):
    date_from: ScheduledDateTime | None = None
    date_to: ScheduledDateTime | None = None
    status: WorkoutStatus | None = None
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=2_147_483_647)

    @model_validator(mode="after")
    def validate_date_range(self) -> Self:
        if (
            self.date_from is not None
            and self.date_to is not None
            and self.date_from > self.date_to
        ):
            raise ValueError(
                "date_from must be earlier than or equal to date_to"
            )
        return self
