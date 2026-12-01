from collections.abc import Sequence
from contextlib import asynccontextmanager
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.exercise import Exercise, MeasurementType
from backend.app.repositories.exercise import ExerciseRepository
from backend.app.schemas.exercise import ExerciseCreate, ExerciseUpdate


@asynccontextmanager
async def write_transaction(session: AsyncSession):
    try:
        yield
        await session.commit()
    except Exception:
        await session.rollback()
        raise


async def check_name(
    session: AsyncSession, name: str, exercise_id: UUID | None = None
) -> None:
    existing = await ExerciseRepository.get_by_name(session, name)
    if existing is not None and existing.id != exercise_id:
        raise HTTPException(409, "Exercise name already exists")


class ExerciseService:
    @staticmethod
    async def get_by_id(session: AsyncSession, exercise_id: UUID) -> Exercise:
        exercise = await ExerciseRepository.get_by_id(session, exercise_id)
        if exercise is None:
            raise HTTPException(404, "Exercise not found")
        return exercise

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
        return await ExerciseRepository.get_list(
            session,
            search=search,
            muscle_group=muscle_group,
            measurement_type=measurement_type,
            limit=limit,
            offset=offset,
        )

    @staticmethod
    async def create(session: AsyncSession, data: ExerciseCreate) -> Exercise:
        try:
            async with write_transaction(session):
                await check_name(session, data.name)
                exercise = await ExerciseRepository.create(
                    session, Exercise(**data.model_dump())
                )
        except IntegrityError:
            await check_name(session, data.name)
            raise
        return exercise

    @staticmethod
    async def update(
        session: AsyncSession, exercise_id: UUID, data: ExerciseUpdate
    ) -> Exercise:
        current = await ExerciseService.get_by_id(session, exercise_id)
        changes = data.model_dump(exclude_unset=True)
        if not changes:
            return current
        try:
            async with write_transaction(session):
                if data.name is not None:
                    await check_name(session, data.name, exercise_id)
                exercise = await ExerciseRepository.update(
                    session, exercise_id, changes
                )
                if exercise is None:
                    raise HTTPException(404, "Exercise not found")
        except IntegrityError:
            if data.name is not None:
                await check_name(session, data.name, exercise_id)
            raise
        return exercise

    @staticmethod
    async def delete(session: AsyncSession, exercise_id: UUID) -> None:
        try:
            async with write_transaction(session):
                if (
                    await ExerciseRepository.delete(session, exercise_id)
                    is None
                ):
                    raise HTTPException(404, "Exercise not found")
        except IntegrityError as error:
            raise HTTPException(409, "Exercise is used in workouts") from error
