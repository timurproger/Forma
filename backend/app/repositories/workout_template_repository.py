
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.app.models.workout_template import (
    WorkoutTemplate,
    WorkoutTemplateExercise,
)


class WorkoutTemplateRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _load_exercises():
        return (
            selectinload(WorkoutTemplate.exercises)
            .selectinload(WorkoutTemplateExercise.sets)
        )

    async def get_all(
        self,
        user_id: UUID,
    ) -> list[WorkoutTemplate]:
        stmt = (
            select(WorkoutTemplate)
            .where(WorkoutTemplate.user_id == user_id)
            .options(self._load_exercises())
            .order_by(
                WorkoutTemplate.created_at.desc(),
                WorkoutTemplate.id,
            )
        )

        result = await self.session.scalars(stmt)
        return list(result.all())

    async def get_by_id(
        self,
        template_id: UUID,
        user_id: UUID,
    ) -> WorkoutTemplate | None:
        stmt = (
            select(WorkoutTemplate)
            .where(
                WorkoutTemplate.id == template_id,
                WorkoutTemplate.user_id == user_id,
            )
            .options(self._load_exercises())
        )

        return await self.session.scalar(stmt)

    async def create(
        self,
        template: WorkoutTemplate,
    ) -> WorkoutTemplate:
        self.session.add(template)
        await self.session.flush()
        return template

    async def delete(
        self,
        template: WorkoutTemplate,
    ) -> None:
        await self.session.delete(template)
        await self.session.flush()
