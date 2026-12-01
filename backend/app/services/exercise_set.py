from collections.abc import Sequence
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.exercise_set import ExerciseSet
from backend.app.repositories.exercise_set import ExerciseSetRepository
from backend.app.schemas.exercise_set import ExerciseSetCreate, ExerciseSetUpdate
from backend.app.services.workout import WorkoutService, write_transaction
from backend.app.services.workout_exercise import (
    WorkoutExerciseService,
    require_planned,
    unique_transaction,
)

NUMBER_CONFLICT = "Set number already exists for this workout exercise"


class ExerciseSetService:
    @staticmethod
    async def get_set(
        session: AsyncSession, workout_id: UUID, item_id: UUID, set_id: UUID
    ) -> ExerciseSet:
        exercise_set = await ExerciseSetRepository.get_by_id(
            session, workout_id, item_id, set_id
        )
        if exercise_set is None:
            raise HTTPException(404, "Set not found")
        return exercise_set

    @staticmethod
    async def get_list(
        session: AsyncSession, user_id: UUID, workout_id: UUID, item_id: UUID
    ) -> Sequence[ExerciseSet]:
        await WorkoutService.get_by_id(session, user_id, workout_id)
        await WorkoutExerciseService.get_item(session, workout_id, item_id)
        return await ExerciseSetRepository.get_list(session, workout_id, item_id)

    @staticmethod
    async def create(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
        item_id: UUID,
        data: ExerciseSetCreate,
    ) -> ExerciseSet:
        async with unique_transaction(session, NUMBER_CONFLICT):
            workout = await WorkoutService.get_by_id(
                session, user_id, workout_id, for_update=True
            )
            await WorkoutExerciseService.get_item(session, workout_id, item_id)
            require_planned(workout)
            exercise_set = ExerciseSet(workout_exercise_id=item_id, **data.model_dump())
            await ExerciseSetRepository.create(session, exercise_set)
        return exercise_set

    @staticmethod
    async def update(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
        item_id: UUID,
        set_id: UUID,
        data: ExerciseSetUpdate,
    ) -> ExerciseSet:
        async with unique_transaction(session, NUMBER_CONFLICT):
            workout = await WorkoutService.get_by_id(
                session, user_id, workout_id, for_update=True
            )
            exercise_set = await ExerciseSetService.get_set(
                session, workout_id, item_id, set_id
            )
            require_planned(workout)
            changes = data.model_dump(exclude_unset=True)
            if (
                changes.get("repetitions", exercise_set.repetitions) is None
                and changes.get("duration_seconds", exercise_set.duration_seconds)
                is None
            ):
                raise HTTPException(422, "Provide repetitions or duration_seconds")
            await ExerciseSetRepository.update(session, exercise_set, changes)
        return exercise_set

    @staticmethod
    async def delete(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
        item_id: UUID,
        set_id: UUID,
    ) -> None:
        async with write_transaction(session):
            workout = await WorkoutService.get_by_id(
                session, user_id, workout_id, for_update=True
            )
            exercise_set = await ExerciseSetService.get_set(
                session, workout_id, item_id, set_id
            )
            require_planned(workout)
            await ExerciseSetRepository.delete(session, exercise_set)
