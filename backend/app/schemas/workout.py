from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class LoginPayload(BaseModel):
    password: str


class SetSpec(BaseModel):
    reps: int = Field(default=10, ge=1, le=200)
    weight: float = Field(default=0, ge=0, le=2000)
    rest: int = Field(default=90, ge=0, le=3600)


class ExerciseSpec(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sets: list[SetSpec] = Field(min_length=1, max_length=20)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value):
        value = value.strip()
        if not value:
            raise ValueError("Укажите название упражнения")
        return value


class ProgramPayload(BaseModel):
    name: str = Field(min_length=1, max_length=90)
    description: str = Field(default="", max_length=1000)
    location: str = Field(default="gym", pattern="^(gym|home|any)$")
    color: str = Field(default="#A4F66E", pattern=r"^#[0-9a-fA-F]{6}$")
    exercises: list[ExerciseSpec] = Field(min_length=1, max_length=30)

    @field_validator("name")
    @classmethod
    def trim_title(cls, v):
        return v.strip() or (_ for _ in ()).throw(ValueError("Название обязательно"))


class SchedulePayload(BaseModel):
    program_id: int
    start_utc: datetime
    duration_minutes: int = Field(default=60, ge=15, le=360)
    notes: str = Field(default="", max_length=1500)
    repeat_weeks: int = Field(default=1, ge=1, le=52)
    timezone_name: str = Field(default="UTC", min_length=1, max_length=100)
    status: str = Field(default="planned", pattern="^(planned|completed)$")


class LoggedSet(BaseModel):
    reps: int = Field(ge=0, le=200)
    weight: float = Field(ge=0, le=2000)


class LoggedExercise(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sets: list[LoggedSet] = Field(max_length=20)


class SessionUpdate(BaseModel):
    status: str = Field(pattern="^(planned|completed)$")
    notes: str = Field(default="", max_length=1500)
    logs: list[LoggedExercise] = Field(max_length=30)
    start_utc: datetime | None = None
    duration_minutes: int | None = Field(default=None, ge=15, le=360)
