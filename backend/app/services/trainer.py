
import uuid
from collections.abc import Sequence
from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.user import User, UserRole
from backend.app.models.trainer_invitation import (
    InvitationStatus,
    TrainerInvitation,
)
from backend.app.models.trainer_student import TrainerStudent
from backend.app.models.workout import Workout
from backend.app.repositories.trainer import TrainerRepository
from backend.app.repositories.workout import WorkoutRepository
from backend.app.schemas.trainer import TrainerWorkoutPlanFilters


class TrainerService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = TrainerRepository(session)

    @staticmethod
    def require_role(user: User, role: UserRole) -> None:
        if user.role != role:
            raise HTTPException(403, "Недостаточно прав")

    async def commit(self) -> None:
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            raise HTTPException(
                409, "Конфликт данных"
            ) from exc

    async def find_user(self, username: str) -> User:
        user = await self.repository.get_user_by_username(username)

        if user is None:
            raise HTTPException(404, "Пользователь не найден")

        return user

    async def create_invitation(
        self,
        trainer: User,
        student_id: uuid.UUID,
    ) -> TrainerInvitation:
        self.require_role(trainer, UserRole.TRAINER)

        student = await self.repository.get_user(student_id)

        if student is None:
            raise HTTPException(404, "Ученик не найден")

        if student.role != UserRole.STUDENT:
            raise HTTPException(409, "Пользователь не является учеником")

        connection = await self.repository.get_connection(
            trainer.id, student.id
        )

        if connection is not None:
            raise HTTPException(409, "Ученик уже подключён")

        pending = await self.repository.get_pending_invitation(
            trainer.id, student.id
        )

        if pending is not None:
            raise HTTPException(409, "Приглашение уже существует")

        invitation = TrainerInvitation(
            trainer_id=trainer.id,
            student_id=student.id,
            status=InvitationStatus.PENDING,
        )

        self.repository.add_invitation(invitation)
        await self.commit()
        await self.session.refresh(invitation)

        return invitation

    async def get_sent_invitations(
        self,
        trainer: User,
    ) -> list[TrainerInvitation]:
        self.require_role(trainer, UserRole.TRAINER)

        return await self.repository.list_sent_invitations(trainer.id)

    async def get_received_invitations(
        self,
        student: User,
    ) -> list[TrainerInvitation]:
        self.require_role(student, UserRole.STUDENT)

        return await self.repository.list_received_invitations(student.id)

    async def get_owned_invitation(
        self,
        invitation_id: uuid.UUID,
        user: User,
        owner_field: str,
    ) -> TrainerInvitation:
        invitation = await self.repository.get_invitation(
            invitation_id,
            for_update=True,
        )

        if invitation is None or getattr(invitation, owner_field) != user.id:
            raise HTTPException(404, "Приглашение не найдено")

        if invitation.status != InvitationStatus.PENDING:
            raise HTTPException(409, "Приглашение уже обработано")

        return invitation

    async def cancel_invitation(
        self,
        trainer: User,
        invitation_id: uuid.UUID,
    ) -> TrainerInvitation:
        self.require_role(trainer, UserRole.TRAINER)

        invitation = await self.get_owned_invitation(
            invitation_id, trainer, "trainer_id"
        )

        invitation.status = InvitationStatus.CANCELLED
        invitation.responded_at = datetime.now(timezone.utc)

        await self.commit()
        await self.session.refresh(invitation)
        return invitation

    async def accept_invitation(
        self,
        student: User,
        invitation_id: uuid.UUID,
    ) -> TrainerInvitation:
        self.require_role(student, UserRole.STUDENT)

        invitation = await self.get_owned_invitation(
            invitation_id, student, "student_id"
        )

        trainer = await self.repository.get_user(invitation.trainer_id)

        if trainer is None or trainer.role != UserRole.TRAINER:
            raise HTTPException(409, "Тренер недоступен")

        connection = await self.repository.get_connection(
            invitation.trainer_id, student.id
        )

        if connection is not None:
            raise HTTPException(409, "Подключение уже существует")

        self.repository.add_connection(
            TrainerStudent(
                trainer_id=invitation.trainer_id,
                student_id=student.id,
            )
        )

        invitation.status = InvitationStatus.ACCEPTED
        invitation.responded_at = datetime.now(timezone.utc)

        await self.commit()
        await self.session.refresh(invitation)

        return invitation

    async def decline_invitation(
        self,
        student: User,
        invitation_id: uuid.UUID,
    ) -> TrainerInvitation:
        self.require_role(student, UserRole.STUDENT)

        invitation = await self.get_owned_invitation(
            invitation_id, student, "student_id"
        )

        invitation.status = InvitationStatus.DECLINED
        invitation.responded_at = datetime.now(timezone.utc)

        await self.commit()
        await self.session.refresh(invitation)
        return invitation

    async def get_my_trainers(
        self,
        student: User,
    ) -> list[tuple[TrainerStudent, User]]:
        self.require_role(student, UserRole.STUDENT)

        return await self.repository.list_trainers(student.id)

    async def get_my_students(
        self,
        trainer: User,
    ) -> list[tuple[TrainerStudent, User]]:
        self.require_role(trainer, UserRole.TRAINER)

        return await self.repository.list_students(trainer.id)

    async def get_student_workout_plans(
        self, trainer: User, student_id: uuid.UUID, filters: TrainerWorkoutPlanFilters
    ) -> Sequence[Workout]:
        self.require_role(trainer, UserRole.TRAINER)
        connection = await self.repository.get_connection(trainer.id, student_id)
        student = await self.repository.get_user(student_id) if connection is not None else None
        if student is None or student.role != UserRole.STUDENT:
            raise HTTPException(404, "Связь с учеником не найдена")

        workouts = await WorkoutRepository.get_plans(
            self.session, student_id, filters.date_from, filters.date_to
        )
        for workout in workouts:
            workout.exercises.sort(key=lambda exercise: exercise.position)
        return workouts

    async def remove_student(
            self,
            trainer: User,
            student_id: uuid.UUID,
    ) -> None:
        self.require_role(trainer, UserRole.TRAINER)

        deleted = await self.repository.delete_connection(
            trainer_id=trainer.id,
            student_id=student_id,
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Связь с учеником не найдена",
            )

        await self.commit()

    async def leave_trainer(
            self,
            student: User,
            trainer_id: uuid.UUID,
    ) -> None:
        self.require_role(student, UserRole.STUDENT)

        deleted = await self.repository.delete_connection(
            trainer_id=trainer_id,
            student_id=student.id,
        )

        if not deleted:
            raise HTTPException(
                status_code=404,
                detail="Связь с тренером не найдена",
            )

        await self.commit()
