from collections.abc import Mapping, Sequence
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.exercise import Exercise, MeasurementType


class ExerciseRepository:
    @staticmethod
    async def get_by_id(
        session: AsyncSession, exercise_id: UUID
    ) -> Exercise | None:
        return await session.get(Exercise, exercise_id)

    @staticmethod
    async def get_list(
        session: AsyncSession,
        *,
        search: str | None,
        muscle_group: str | None,
        measurement_type: MeasurementType | None,
        limit: int,
        offset: int,
    ) -> Sequence[Exercise]:
        statement = select(Exercise)
        if search:
            statement = statement.where(
                Exercise.name.icontains(search, autoescape=True)
            )
        if muscle_group is not None:
            statement = statement.where(Exercise.muscle_group == muscle_group)
        if measurement_type is not None:
            statement = statement.where(
                Exercise.measurement_type == measurement_type
            )
        statement = (
            statement.order_by(Exercise.name, Exercise.id)
            .limit(limit)
            .offset(offset)
        )
        return (await session.scalars(statement)).all()

    @staticmethod
    async def get_by_name(session: AsyncSession, name: str) -> Exercise | None:
        return await session.scalar(
            select(Exercise).where(Exercise.name == name)
        )

    @staticmethod
    async def create(session: AsyncSession, exercise: Exercise) -> Exercise:
        session.add(exercise)
        await session.flush()
        return exercise

    @staticmethod
    async def update(
        session: AsyncSession, exercise_id: UUID, changes: Mapping[str, object]
    ) -> Exercise | None:
        statement = (
            update(Exercise)
            .where(Exercise.id == exercise_id)
            .values(**changes)
            .returning(Exercise)
        )
        return await session.scalar(statement)

    @staticmethod
    async def delete(session: AsyncSession, exercise_id: UUID) -> UUID | None:
        # A direct DELETE lets the foreign key protect references in workouts.
        statement = (
            delete(Exercise)
            .where(Exercise.id == exercise_id)
            .returning(Exercise.id)
        )
        return await session.scalar(statement)
