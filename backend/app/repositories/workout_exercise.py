from collections.abc import Mapping, Sequence
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.exercise import Exercise
from backend.app.models.planned_exercise_set import PlannedExerciseSet
from backend.app.models.workout_exercise import WorkoutExercise


class WorkoutExerciseRepository:
    @staticmethod
    async def get_by_id(
        session: AsyncSession, workout_id: UUID, item_id: UUID
    ) -> WorkoutExercise | None:
        return await session.scalar(
            select(WorkoutExercise).where(
                WorkoutExercise.workout_id == workout_id,
                WorkoutExercise.id == item_id,
            )
        )

    @staticmethod
    async def get_list(
        session: AsyncSession, workout_id: UUID
    ) -> Sequence[WorkoutExercise]:
        statement = (
            select(WorkoutExercise)
            .where(WorkoutExercise.workout_id == workout_id)
            .order_by(WorkoutExercise.position)
        )
        return (await session.scalars(statement)).all()

    @staticmethod
    async def last_position(session: AsyncSession, workout_id: UUID) -> int | None:
        return await session.scalar(
            select(func.max(WorkoutExercise.position)).where(
                WorkoutExercise.workout_id == workout_id
            )
        )

    @staticmethod
    async def get_catalog_id(session: AsyncSession, exercise_id: UUID) -> UUID | None:
        statement = (
            select(Exercise.id)
            .where(Exercise.id == exercise_id)
            .with_for_update(read=True, key_share=True)
        )
        return await session.scalar(statement)

    @staticmethod
    async def create(session: AsyncSession, item: WorkoutExercise) -> None:
        session.add(item)
        await session.flush()

    @staticmethod
    async def update(
        session: AsyncSession, item: WorkoutExercise, changes: Mapping[str, object]
    ) -> None:
        for field, value in changes.items():
            setattr(item, field, value)
        await session.flush()

    @staticmethod
    async def delete(session: AsyncSession, item: WorkoutExercise) -> None:
        await session.delete(item)

    @staticmethod
    async def replace_planned_sets(
        session: AsyncSession, item_id: UUID, sets: Sequence[PlannedExerciseSet]
    ) -> None:
        await session.execute(
            delete(PlannedExerciseSet).where(PlannedExerciseSet.workout_exercise_id == item_id)
        )
        session.add_all(sets)
