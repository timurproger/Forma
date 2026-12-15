
import uuid
from sqlalchemy import delete
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models.user import User
from backend.app.models.trainer_invitation import (
    InvitationStatus,
    TrainerInvitation,
)
from backend.app.models.trainer_student import TrainerStudent



class TrainerRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_user(self, user_id: uuid.UUID) -> User | None:
        return await self.session.get(User, user_id)

    async def get_user_by_username(self, username: str) -> User | None:
        return await self.session.scalar(
            select(User).where(
                func.lower(User.username) == username.lower()
            )
        )

    async def get_invitation(
        self,
        invitation_id: uuid.UUID,
        *,
        for_update: bool = False,
    ) -> TrainerInvitation | None:
        query = select(TrainerInvitation).where(
            TrainerInvitation.id == invitation_id
        )

        if for_update:
            query = query.with_for_update()

        return await self.session.scalar(query)

    async def get_pending_invitation(
        self,
        trainer_id: uuid.UUID,
        student_id: uuid.UUID,
    ) -> TrainerInvitation | None:
        return await self.session.scalar(
            select(TrainerInvitation).where(
                TrainerInvitation.trainer_id == trainer_id,
                TrainerInvitation.student_id == student_id,
                TrainerInvitation.status == InvitationStatus.PENDING,
            )
        )

    async def list_sent_invitations(
        self,
        trainer_id: uuid.UUID,
    ) -> list[TrainerInvitation]:
        result = await self.session.scalars(
            select(TrainerInvitation)
            .where(TrainerInvitation.trainer_id == trainer_id)
            .order_by(TrainerInvitation.created_at.desc())
        )
        return list(result.all())

    async def list_received_invitations(
        self,
        student_id: uuid.UUID,
    ) -> list[TrainerInvitation]:
        result = await self.session.scalars(
            select(TrainerInvitation)
            .where(TrainerInvitation.student_id == student_id)
            .order_by(TrainerInvitation.created_at.desc())
        )
        return list(result.all())

    async def get_connection(
        self,
        trainer_id: uuid.UUID,
        student_id: uuid.UUID,
        *,
        for_update: bool = False,
    ) -> TrainerStudent | None:
        statement = select(TrainerStudent).where(
            TrainerStudent.trainer_id == trainer_id,
            TrainerStudent.student_id == student_id,
        )
        if for_update:
            statement = statement.with_for_update()
        return await self.session.scalar(statement)

    async def list_trainers(
        self,
        student_id: uuid.UUID,
    ) -> list[tuple[TrainerStudent, User]]:
        result = await self.session.execute(
            select(TrainerStudent, User)
            .join(User, User.id == TrainerStudent.trainer_id)
            .where(TrainerStudent.student_id == student_id)
            .order_by(TrainerStudent.created_at.desc())
        )
        return list(result.all())

    async def list_students(
        self,
        trainer_id: uuid.UUID,
    ) -> list[tuple[TrainerStudent, User]]:
        result = await self.session.execute(
            select(TrainerStudent, User)
            .join(User, User.id == TrainerStudent.student_id)
            .where(TrainerStudent.trainer_id == trainer_id)
            .order_by(TrainerStudent.created_at.desc())
        )
        return list(result.all())

    def add_invitation(self, invitation: TrainerInvitation) -> None:
        self.session.add(invitation)

    def add_connection(self, connection: TrainerStudent) -> None:
        self.session.add(connection)

    async def delete_connection(
            self,
            trainer_id: uuid.UUID,
            student_id: uuid.UUID,
    ) -> bool:
        stmt = (
            delete(TrainerStudent)
            .where(
                TrainerStudent.trainer_id == trainer_id,
                TrainerStudent.student_id == student_id,
            )
            .returning(TrainerStudent.id)
        )

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None
