from uuid import UUID

from pydantic import BaseModel, ConfigDict

from backend.app.schemas.workout import ScheduledDateTime


class WorkoutFromTemplateCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    template_id: UUID
    scheduled_at: ScheduledDateTime
    user_id: UUID | None = None
