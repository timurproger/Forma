from collections.abc import Mapping, Sequence
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.exercise_set import ExerciseSet
from backend.app.models.workout_exercise import WorkoutExercise


def sets_for_item(workout_id: UUID, item_id: UUID):
    return (
        select(ExerciseSet)
        .join(ExerciseSet.workout_exercise)
        .where(
            WorkoutExercise.workout_id == workout_id,
            ExerciseSet.workout_exercise_id == item_id,
        )
    )


class ExerciseSetRepository:
    @staticmethod
    async def has_results(
        session: AsyncSession, workout_id: UUID, item_id: UUID | None = None
    ) -> bool:
        statement = (
            select(ExerciseSet.id)
            .join(ExerciseSet.workout_exercise)
            .where(WorkoutExercise.workout_id == workout_id)
        )
        if item_id is not None:
            statement = statement.where(ExerciseSet.workout_exercise_id == item_id)
        return bool(await session.scalar(select(statement.exists())))

    @staticmethod
    async def get_by_id(
        session: AsyncSession, workout_id: UUID, item_id: UUID, set_id: UUID
    ) -> ExerciseSet | None:
        return await session.scalar(
            sets_for_item(workout_id, item_id).where(ExerciseSet.id == set_id)
        )

    @staticmethod
    async def get_list(
        session: AsyncSession, workout_id: UUID, item_id: UUID
    ) -> Sequence[ExerciseSet]:
        statement = sets_for_item(workout_id, item_id).order_by(ExerciseSet.set_number)
        return (await session.scalars(statement)).all()

    @staticmethod
    async def create(session: AsyncSession, exercise_set: ExerciseSet) -> None:
        session.add(exercise_set)
        await session.flush()

    @staticmethod
    async def update(
        session: AsyncSession, exercise_set: ExerciseSet, changes: Mapping[str, object]
    ) -> None:
        for field, value in changes.items():
            setattr(exercise_set, field, value)
        await session.flush()

    @staticmethod
    async def delete(session: AsyncSession, exercise_set: ExerciseSet) -> None:
        await session.delete(exercise_set)
