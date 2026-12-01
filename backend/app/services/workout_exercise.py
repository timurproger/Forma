from collections.abc import Sequence
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.workout import Workout, WorkoutStatus
from backend.app.models.workout_exercise import WorkoutExercise
from backend.app.repositories.workout_exercise import WorkoutExerciseRepository
from backend.app.schemas.workout_exercise import (
    MAX_POSITION,
    WorkoutExerciseCreate,
    WorkoutExerciseUpdate,
)
from backend.app.services.workout import WorkoutService, write_transaction

POSITION_CONFLICT = "Exercise position already exists in this workout"


@asynccontextmanager
async def unique_transaction(session: AsyncSession, conflict_detail: str):
    try:
        async with write_transaction(session):
            yield
    except IntegrityError as error:
        if (
            getattr(error.orig, "sqlstate", None) == "23505"
            or getattr(error.orig, "sqlite_errorname", None)
            == "SQLITE_CONSTRAINT_UNIQUE"
        ):
            raise HTTPException(409, conflict_detail) from error
        raise


def require_planned(workout: Workout) -> None:
    if workout.status is not WorkoutStatus.PLANNED:
        raise HTTPException(409, "Only planned workouts can be changed")


class WorkoutExerciseService:
    @staticmethod
    async def get_item(
        session: AsyncSession, workout_id: UUID, item_id: UUID
    ) -> WorkoutExercise:
        item = await WorkoutExerciseRepository.get_by_id(session, workout_id, item_id)
        if item is None:
            raise HTTPException(404, "Workout exercise not found")
        return item

    @staticmethod
    async def get_list(
        session: AsyncSession, user_id: UUID, workout_id: UUID
    ) -> Sequence[WorkoutExercise]:
        await WorkoutService.get_by_id(session, user_id, workout_id)
        return await WorkoutExerciseRepository.get_list(session, workout_id)

    @staticmethod
    async def create(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
        data: WorkoutExerciseCreate,
    ) -> WorkoutExercise:
        async with unique_transaction(session, POSITION_CONFLICT):
            # Workouts uses the same row lock when completing or cancelling.
            workout = await WorkoutService.get_by_id(
                session, user_id, workout_id, for_update=True
            )
            require_planned(workout)
            if (
                await WorkoutExerciseRepository.get_catalog_id(
                    session, data.exercise_id
                )
                is None
            ):
                raise HTTPException(404, "Exercise not found")

            position = data.position
            if position is None:
                last = await WorkoutExerciseRepository.last_position(
                    session, workout_id
                )
                position = 0 if last is None else last + 1
                if position > MAX_POSITION:
                    raise HTTPException(
                        409, "No position available after the last exercise"
                    )

            item = WorkoutExercise(
                workout_id=workout_id,
                exercise_id=data.exercise_id,
                position=position,
                notes=data.notes,
            )
            await WorkoutExerciseRepository.create(session, item)
        return item

    @staticmethod
    async def update(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
        item_id: UUID,
        data: WorkoutExerciseUpdate,
    ) -> WorkoutExercise:
        async with unique_transaction(session, POSITION_CONFLICT):
            workout = await WorkoutService.get_by_id(
                session, user_id, workout_id, for_update=True
            )
            item = await WorkoutExerciseService.get_item(session, workout_id, item_id)
            require_planned(workout)
            await WorkoutExerciseRepository.update(
                session, item, data.model_dump(exclude_unset=True)
            )
        return item

    @staticmethod
    async def delete(
        session: AsyncSession, user_id: UUID, workout_id: UUID, item_id: UUID
    ) -> None:
        async with write_transaction(session):
            workout = await WorkoutService.get_by_id(
                session, user_id, workout_id, for_update=True
            )
            item = await WorkoutExerciseService.get_item(session, workout_id, item_id)
            require_planned(workout)
            await WorkoutExerciseRepository.delete(session, item)
