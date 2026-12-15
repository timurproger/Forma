from collections.abc import Mapping, Sequence
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.workout import Workout, WorkoutStatus
from sqlalchemy.orm import selectinload
from backend.app.models.workout_exercise import WorkoutExercise


class WorkoutRepository:
    @staticmethod
    async def get_by_id(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
        *,
        for_update: bool = False,
    ) -> Workout | None:
        statement = select(Workout).where(
            Workout.id == workout_id, Workout.user_id == user_id
        )
        if for_update:
            statement = statement.with_for_update()
        return await session.scalar(statement)

    @staticmethod
    async def get_list(
        session: AsyncSession,
        user_id: UUID,
        *,
        date_from: datetime | None,
        date_to: datetime | None,
        status: WorkoutStatus | None,
        limit: int,
        offset: int,
    ) -> Sequence[Workout]:
        statement = select(Workout).where(Workout.user_id == user_id)
        if date_from is not None:
            statement = statement.where(Workout.scheduled_at >= date_from)
        if date_to is not None:
            statement = statement.where(Workout.scheduled_at <= date_to)
        if status is not None:
            statement = statement.where(Workout.status == status)
        statement = (
            statement.order_by(Workout.scheduled_at, Workout.id)
            .limit(limit)
            .offset(offset)
        )
        return (await session.scalars(statement)).all()

    @staticmethod
    async def get_assignment_for_update(
        session: AsyncSession, creator_id: UUID, workout_id: UUID
    ) -> Workout | None:
        statement = (
            select(Workout)
            .where(Workout.id == workout_id, Workout.created_by_id == creator_id)
            .with_for_update()
        )
        return await session.scalar(statement)

    @staticmethod
    async def create(session: AsyncSession, workout: Workout) -> Workout:
        session.add(workout)
        await session.flush()
        return workout

    @staticmethod
    async def get_plans(
        session: AsyncSession,
        user_id: UUID,
        date_from: datetime | None,
        date_to: datetime | None,
    ) -> Sequence[Workout]:
        statement = (
            select(Workout)
            .where(Workout.user_id == user_id, Workout.status == WorkoutStatus.PLANNED)
            .options(
                selectinload(Workout.exercises).selectinload(WorkoutExercise.planned_sets)
            )
            .order_by(Workout.scheduled_at, Workout.id)
        )
        if date_from is not None:
            statement = statement.where(Workout.scheduled_at >= date_from)
        if date_to is not None:
            statement = statement.where(Workout.scheduled_at <= date_to)
        return (await session.scalars(statement)).all()

    @staticmethod
    async def update(
        session: AsyncSession, workout: Workout, changes: Mapping[str, object]
    ) -> Workout:
        for name, value in changes.items():
            setattr(workout, name, value)
        await session.flush()
        return workout

    @staticmethod
    async def delete(session: AsyncSession, workout: Workout) -> None:
        # Keep the model's cascades for exercises and sets.
        await session.delete(workout)


    @staticmethod
    async def get_detail(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
    ) -> Workout | None:
        statement = (
            select(Workout)
            .where(
                Workout.id == workout_id,
                Workout.user_id == user_id,
            )
            .options(
                selectinload(Workout.exercises)
                .selectinload(WorkoutExercise.planned_sets),

                selectinload(Workout.exercises)
                .selectinload(WorkoutExercise.sets),
            )
        )

        return await session.scalar(statement)

