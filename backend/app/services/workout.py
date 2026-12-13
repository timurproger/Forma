from collections.abc import Sequence
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.app.models import WorkoutExercise, PlannedExerciseSet, WorkoutTemplate, WorkoutTemplateExercise
from backend.app.models.user import User, UserRole
from backend.app.models.workout import Workout, WorkoutStatus
from backend.app.repositories.exercise_set import ExerciseSetRepository
from backend.app.repositories.trainer import TrainerRepository
from backend.app.repositories.workout import WorkoutRepository
from backend.app.schemas.workout import (
    WorkoutCreate,
    WorkoutFilters,
    WorkoutUpdate,
)
from backend.app.schemas.workout_planning import WorkoutFromTemplateCreate


@asynccontextmanager
async def write_transaction(session: AsyncSession):
    try:
        yield
        await session.commit()
    except Exception:
        await session.rollback()
        raise


async def _workout_target(
    session: AsyncSession, actor: User, target_user_id: UUID | None
) -> UUID:
    if target_user_id is None or target_user_id == actor.id:
        return actor.id
    if actor.role == UserRole.TRAINER:
        repository = TrainerRepository(session)
        connection = await repository.get_connection(actor.id, target_user_id, for_update=True)
        if connection is not None:
            target = await repository.get_user(target_user_id)
            if target is not None and target.role == UserRole.STUDENT:
                return target.id
    raise HTTPException(422, "Workout can only be assigned to a connected student")


async def _workout_for_management(
    session: AsyncSession, actor: User, workout_id: UUID
) -> Workout:
    workout = await WorkoutRepository.get_by_id(session, actor.id, workout_id, for_update=True)
    if workout is not None:
        return workout
    if actor.role == UserRole.TRAINER:
        workout = await WorkoutRepository.get_assignment_for_update(session, actor.id, workout_id)
        if workout is not None:
            repository = TrainerRepository(session)
            connection = await repository.get_connection(actor.id, workout.user_id, for_update=True)
            if connection is not None:
                student = await repository.get_user(workout.user_id)
                if student is not None and student.role == UserRole.STUDENT:
                    return workout
    raise HTTPException(404, "Workout not found")


def _require_planned_assignment(workout: Workout) -> None:
    if workout.status is not WorkoutStatus.PLANNED:
        raise HTTPException(409, "Only planned assignments can be changed")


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
        session: AsyncSession, actor: User, data: WorkoutCreate
    ) -> Workout:
        actor_id = actor.id
        async with write_transaction(session):
            target_user_id = await _workout_target(session, actor, data.user_id)
            workout = Workout(
                user_id=target_user_id,
                created_by_id=actor_id,
                name=data.name,
                scheduled_at=data.scheduled_at,
                status=WorkoutStatus.PLANNED,
            )
            await WorkoutRepository.create(session, workout)
        return workout

    @staticmethod
    async def update(
        session: AsyncSession,
        actor: User,
        workout_id: UUID,
        data: WorkoutUpdate,
    ) -> Workout:
        changes = data.model_dump(exclude_unset=True)
        async with write_transaction(session):
            workout = await _workout_for_management(session, actor, workout_id)
            if workout.user_id != actor.id:
                if changes.keys() - {"name", "scheduled_at"}:
                    raise HTTPException(422, "Trainers can only change the name and scheduled date")
                _require_planned_assignment(workout)
            elif data.status is WorkoutStatus.COMPLETED:
                raise HTTPException(409, "Use the complete endpoint")
            elif (
                data.status is not None
                and data.status != workout.status
                and workout.status is not WorkoutStatus.PLANNED
            ):
                raise HTTPException(409, "Invalid workout status transition")

            if changes:
                await WorkoutRepository.update(session, workout, changes)
        return workout

    @staticmethod
    async def delete(
        session: AsyncSession, actor: User, workout_id: UUID
    ) -> None:
        async with write_transaction(session):
            workout = await _workout_for_management(session, actor, workout_id)
            if workout.user_id != actor.id:
                _require_planned_assignment(workout)
                if await ExerciseSetRepository.has_results(session, workout.id):
                    raise HTTPException(409, "Assignment has recorded results")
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


    @staticmethod
    async def create_from_template(
        session: AsyncSession,
        actor: User,
        data: WorkoutFromTemplateCreate,
    ) -> Workout:
        actor_id = actor.id
        async with write_transaction(session):
            target_user_id = await _workout_target(session, actor, data.user_id)
            statement = (
                select(WorkoutTemplate)
                .where(
                    WorkoutTemplate.id == data.template_id,
                    WorkoutTemplate.user_id == actor_id,
                )
                .options(
                    selectinload(WorkoutTemplate.exercises)
                    .selectinload(WorkoutTemplateExercise.sets)
                )
            )

            template = await session.scalar(statement)

            if template is None:
                raise HTTPException(
                    status_code=404,
                    detail="Workout template not found",
                )

            workout = Workout(
                user_id=target_user_id,
                created_by_id=actor_id,
                template_id=template.id,
                name=template.name,
                scheduled_at=data.scheduled_at,
                status=WorkoutStatus.PLANNED,
            )

            for template_exercise in sorted(
                template.exercises,
                key=lambda item: item.position,
            ):
                workout_exercise = WorkoutExercise(
                    exercise_id=template_exercise.exercise_id,
                    position=template_exercise.position,
                )

                for template_set in sorted(
                    template_exercise.sets,
                    key=lambda item: item.set_number,
                ):
                    # These constraints currently differ between
                    # template sets and planned exercise sets.
                    if (
                        template_set.repetitions is not None
                        and template_set.repetitions <= 0
                    ):
                        raise HTTPException(
                            status_code=422,
                            detail="Template contains invalid planned repetitions",
                        )

                    if (
                        template_set.repetitions is None
                        and template_set.duration_seconds is None
                    ):
                        raise HTTPException(
                            status_code=422,
                            detail="Template contains an empty planned set",
                        )

                    workout_exercise.planned_sets.append(
                        PlannedExerciseSet(
                            set_number=template_set.set_number,
                            repetitions=template_set.repetitions,
                            weight_kg=template_set.weight_kg,
                            duration_seconds=template_set.duration_seconds,
                        )
                    )

                workout.exercises.append(workout_exercise)

            await WorkoutRepository.create(session, workout)

        return workout


    @staticmethod
    async def get_detail(
        session: AsyncSession,
        user_id: UUID,
        workout_id: UUID,
    ) -> Workout:
        workout = await WorkoutRepository.get_detail(
            session=session,
            user_id=user_id,
            workout_id=workout_id,
        )

        if workout is None:
            raise HTTPException(
                status_code=404,
                detail="Workout not found",
            )

        workout.exercises.sort(
            key=lambda exercise: exercise.position
        )

        for exercise in workout.exercises:
            exercise.planned_sets.sort(
                key=lambda item: item.set_number
            )
            exercise.sets.sort(
                key=lambda item: item.set_number
            )

        return workout
