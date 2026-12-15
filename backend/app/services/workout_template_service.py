from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.exercise import Exercise
from backend.app.models.workout_template import (
    WorkoutTemplate,
    WorkoutTemplateExercise,
    WorkoutTemplateSet,
)
from backend.app.repositories.workout_template_repository import (
    WorkoutTemplateRepository,
)
from backend.app.schemas.workout_template import (
    TemplateExerciseCreate,
    WorkoutTemplateCreate,
    WorkoutTemplateUpdate,
)


class TemplateNotFoundError(Exception):
    pass


class TemplateValidationError(Exception):
    pass


class WorkoutTemplateService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = WorkoutTemplateRepository(session)

    async def get_all(
        self,
        user_id: UUID,
    ) -> list[WorkoutTemplate]:
        return await self.repository.get_all(user_id)

    async def get_by_id(
        self,
        template_id: UUID,
        user_id: UUID,
    ) -> WorkoutTemplate:
        template = await self.repository.get_by_id(
            template_id=template_id,
            user_id=user_id,
        )

        if template is None:
            raise TemplateNotFoundError(
                "Workout template not found"
            )

        return template

    async def _validate_exercises(
        self,
        exercises: list[TemplateExerciseCreate],
    ) -> None:
        exercise_ids = {
            exercise.exercise_id
            for exercise in exercises
        }

        if not exercise_ids:
            raise TemplateValidationError(
                "Template must contain exercises"
            )

        stmt = select(Exercise.id).where(
            Exercise.id.in_(exercise_ids)
        )

        result = await self.session.scalars(stmt)
        existing_ids = set(result.all())

        missing_ids = exercise_ids - existing_ids

        if missing_ids:
            raise TemplateValidationError(
                "One or more exercises do not exist"
            )

    @staticmethod
    def _build_exercises(
        exercises: list[TemplateExerciseCreate],
    ) -> list[WorkoutTemplateExercise]:
        result = []

        for position, item in enumerate(exercises):
            template_exercise = WorkoutTemplateExercise(
                exercise_id=item.exercise_id,
                position=position,
            )

            template_exercise.sets = [
                WorkoutTemplateSet(
                    set_number=index,
                    repetitions=planned_set.repetitions,
                    weight_kg=planned_set.weight_kg,
                    duration_seconds=planned_set.duration_seconds,
                )
                for index, planned_set in enumerate(
                    item.sets,
                    start=1,
                )
            ]

            result.append(template_exercise)

        return result

    async def create(
        self,
        user_id: UUID,
        data: WorkoutTemplateCreate,
    ) -> WorkoutTemplate:
        await self._validate_exercises(data.exercises)

        template = WorkoutTemplate(
            user_id=user_id,
            name=data.name,
            exercises=self._build_exercises(data.exercises),
        )

        try:
            await self.repository.create(template)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        return await self.get_by_id(template.id, user_id)

    async def update(
        self,
        template_id: UUID,
        user_id: UUID,
        data: WorkoutTemplateUpdate,
    ) -> WorkoutTemplate:
        template = await self.get_by_id(
            template_id=template_id,
            user_id=user_id,
        )

        if data.exercises is not None:
            await self._validate_exercises(data.exercises)

        if data.name is not None:
            template.name = data.name

        if data.exercises is not None:
            # Сначала удаляем старые вложенные записи.
            template.exercises.clear()
            await self.session.flush()

            # Затем добавляем новый набор упражнений.
            template.exercises = self._build_exercises(
                data.exercises
            )

        try:
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise

        return await self.get_by_id(template_id, user_id)

    async def delete(
        self,
        template_id: UUID,
        user_id: UUID,
    ) -> None:
        template = await self.get_by_id(
            template_id=template_id,
            user_id=user_id,
        )

        try:
            await self.repository.delete(template)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise
