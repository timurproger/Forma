from collections.abc import Sequence
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.workout import Workout, WorkoutStatus
from backend.app.repositories.workout import WorkoutRepository
from backend.app.schemas.workout import (
    WorkoutCreate,
    WorkoutFilters,
    WorkoutUpdate,
)


@asynccontextmanager
async def write_transaction(session: AsyncSession):
    try:
        yield
        await session.commit()
    except Exception:
        await session.rollback()
        raise


class WorkoutService:
    @staticmethod
    async def get_by_id(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
        *,
        for_update: bool = False,
    ) -> Workout:
        workout = await WorkoutRepository.get_by_id(
            session, user_id, workout_id, for_update=for_update
        )
        if workout is None:
            raise HTTPException(404, "Workout not found")
        return workout

    @staticmethod
    async def get_list(
        session: AsyncSession, user_id: UUID, filters: WorkoutFilters
    ) -> Sequence[Workout]:
        return await WorkoutRepository.get_list(
            session,
            user_id,
            date_from=filters.date_from,
            date_to=filters.date_to,
            status=filters.status,
            limit=filters.limit,
            offset=filters.offset,
        )

    @staticmethod
    async def create(
        session: AsyncSession, user_id: UUID, data: WorkoutCreate
    ) -> Workout:
        workout = Workout(
            user_id=user_id,
            name=data.name,
            scheduled_at=data.scheduled_at,
            status=WorkoutStatus.PLANNED,
        )
        async with write_transaction(session):
            await WorkoutRepository.create(session, workout)
        return workout

    @staticmethod
    async def update(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
        data: WorkoutUpdate,
    ) -> Workout:
        changes = data.model_dump(exclude_unset=True)
        workout = await WorkoutService.get_by_id(
            session, user_id, workout_id, for_update=bool(changes)
        )
        if not changes:
            return workout

        if data.status is WorkoutStatus.COMPLETED:
            raise HTTPException(409, "Use the complete endpoint")
        if (
            data.status is not None
            and data.status != workout.status
            and workout.status is not WorkoutStatus.PLANNED
        ):
            raise HTTPException(409, "Invalid workout status transition")

        async with write_transaction(session):
            await WorkoutRepository.update(session, workout, changes)
        return workout

    @staticmethod
    async def delete(
        session: AsyncSession, user_id: UUID, workout_id: UUID
    ) -> None:
        async with write_transaction(session):
            workout = await WorkoutService.get_by_id(
                session, user_id, workout_id, for_update=True
            )
            await WorkoutRepository.delete(session, workout)

    @staticmethod
    async def complete(
        session: AsyncSession, user_id: UUID, workout_id: UUID
    ) -> Workout:
        workout = await WorkoutService.get_by_id(
            session, user_id, workout_id, for_update=True
        )
        if workout.status is WorkoutStatus.COMPLETED:
            return workout
        if workout.status is WorkoutStatus.CANCELLED:
            raise HTTPException(409, "Cancelled workouts cannot be completed")

        async with write_transaction(session):
            await WorkoutRepository.update(
                session,
                workout,
                {
                    "status": WorkoutStatus.COMPLETED,
                    "completed_at": datetime.now(UTC),
                },
            )
        return workout
