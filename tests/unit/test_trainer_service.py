
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from backend.app.models.user import UserRole
from backend.app.models.trainer_invitation import InvitationStatus
from backend.app.services.trainer import TrainerService


pytestmark = pytest.mark.asyncio


@pytest.fixture
def trainer():
    return SimpleNamespace(
        id=uuid.uuid4(),
        role=UserRole.TRAINER,
    )


@pytest.fixture
def student():
    return SimpleNamespace(
        id=uuid.uuid4(),
        role=UserRole.STUDENT,
    )


@pytest.fixture
def other_student():
    return SimpleNamespace(
        id=uuid.uuid4(),
        role=UserRole.STUDENT,
    )


@pytest.fixture
def service():
    session = SimpleNamespace(
        commit=AsyncMock(),
        rollback=AsyncMock(),
        refresh=AsyncMock(),
    )

    instance = TrainerService(session)

    instance.repository = SimpleNamespace(
        get_user=AsyncMock(),
        get_user_by_username=AsyncMock(),
        get_connection=AsyncMock(return_value=None),
        get_pending_invitation=AsyncMock(return_value=None),
        get_invitation=AsyncMock(),
        list_sent_invitations=AsyncMock(return_value=[]),
        list_received_invitations=AsyncMock(return_value=[]),
        list_trainers=AsyncMock(return_value=[]),
        list_students=AsyncMock(return_value=[]),
        add_invitation=Mock(),
        add_connection=Mock(),
    )

    return instance


def make_invitation(trainer, student):
    return SimpleNamespace(
        id=uuid.uuid4(),
        trainer_id=trainer.id,
        student_id=student.id,
        status=InvitationStatus.PENDING,
        responded_at=None,
    )


async def test_find_user(service, student):
    service.repository.get_user_by_username.return_value = student

    result = await service.find_user("timur")

    assert result is student
    service.repository.get_user_by_username.assert_awaited_once_with(
        "timur"
    )


async def test_find_user_not_found(service):
    service.repository.get_user_by_username.return_value = None

    with pytest.raises(HTTPException) as exc:
        await service.find_user("unknown")

    assert exc.value.status_code == 404


async def test_trainer_creates_invitation(service, trainer, student):
    service.repository.get_user.return_value = student

    invitation = await service.create_invitation(
        trainer,
        student.id,
    )

    assert invitation.trainer_id == trainer.id
    assert invitation.student_id == student.id
    assert invitation.status == InvitationStatus.PENDING

    service.repository.add_invitation.assert_called_once()
    service.session.commit.assert_awaited_once()


async def test_student_cannot_invite(service, student, other_student):
    with pytest.raises(HTTPException) as exc:
        await service.create_invitation(
            student,
            other_student.id,
        )

    assert exc.value.status_code == 403
    service.repository.add_invitation.assert_not_called()


async def test_invitation_student_not_found(service, trainer):
    service.repository.get_user.return_value = None

    with pytest.raises(HTTPException) as exc:
        await service.create_invitation(
            trainer,
            uuid.uuid4(),
        )

    assert exc.value.status_code == 404


async def test_cannot_invite_trainer(service, trainer):
    service.repository.get_user.return_value = SimpleNamespace(
        id=uuid.uuid4(),
        role=UserRole.TRAINER,
    )

    with pytest.raises(HTTPException) as exc:
        await service.create_invitation(
            trainer,
            uuid.uuid4(),
        )

    assert exc.value.status_code == 409


async def test_duplicate_invitation(service, trainer, student):
    service.repository.get_user.return_value = student
    service.repository.get_pending_invitation.return_value = (
        make_invitation(trainer, student)
    )

    with pytest.raises(HTTPException) as exc:
        await service.create_invitation(
            trainer,
            student.id,
        )

    assert exc.value.status_code == 409
    service.repository.add_invitation.assert_not_called()


async def test_already_connected(service, trainer, student):
    service.repository.get_user.return_value = student
    service.repository.get_connection.return_value = object()

    with pytest.raises(HTTPException) as exc:
        await service.create_invitation(
            trainer,
            student.id,
        )

    assert exc.value.status_code == 409


async def test_trainer_lists_sent_invitations(
    service, trainer, student
):
    invitation = make_invitation(trainer, student)
    service.repository.list_sent_invitations.return_value = [
        invitation
    ]

    result = await service.get_sent_invitations(trainer)

    assert result == [invitation]


async def test_student_lists_received_invitations(
    service, trainer, student
):
    invitation = make_invitation(trainer, student)
    service.repository.list_received_invitations.return_value = [
        invitation
    ]

    result = await service.get_received_invitations(student)

    assert result == [invitation]


async def test_accept_invitation(service, trainer, student):
    invitation = make_invitation(trainer, student)

    service.repository.get_invitation.return_value = invitation
    service.repository.get_user.return_value = trainer

    result = await service.accept_invitation(
        student,
        invitation.id,
    )

    assert result.status == InvitationStatus.ACCEPTED
    assert result.responded_at is not None

    service.repository.add_connection.assert_called_once()

    connection = service.repository.add_connection.call_args.args[0]
    assert connection.trainer_id == trainer.id
    assert connection.student_id == student.id

    service.session.commit.assert_awaited_once()


async def test_decline_invitation(service, trainer, student):
    invitation = make_invitation(trainer, student)
    service.repository.get_invitation.return_value = invitation

    result = await service.decline_invitation(
        student,
        invitation.id,
    )

    assert result.status == InvitationStatus.DECLINED
    assert result.responded_at is not None

    service.repository.add_connection.assert_not_called()
    service.session.commit.assert_awaited_once()


async def test_cancel_invitation(service, trainer, student):
    invitation = make_invitation(trainer, student)
    service.repository.get_invitation.return_value = invitation

    result = await service.cancel_invitation(
        trainer,
        invitation.id,
    )

    assert result.status == InvitationStatus.CANCELLED
    service.session.commit.assert_awaited_once()


async def test_cannot_accept_foreign_invitation(
    service, trainer, student, other_student
):
    invitation = make_invitation(trainer, other_student)
    service.repository.get_invitation.return_value = invitation

    with pytest.raises(HTTPException) as exc:
        await service.accept_invitation(
            student,
            invitation.id,
        )

    assert exc.value.status_code == 404
    service.repository.add_connection.assert_not_called()


async def test_cannot_accept_twice(service, trainer, student):
    invitation = make_invitation(trainer, student)
    invitation.status = InvitationStatus.ACCEPTED

    service.repository.get_invitation.return_value = invitation

    with pytest.raises(HTTPException) as exc:
        await service.accept_invitation(
            student,
            invitation.id,
        )

    assert exc.value.status_code == 409


async def test_cannot_cancel_accepted_invitation(
    service, trainer, student
):
    invitation = make_invitation(trainer, student)
    invitation.status = InvitationStatus.ACCEPTED

    service.repository.get_invitation.return_value = invitation

    with pytest.raises(HTTPException) as exc:
        await service.cancel_invitation(
            trainer,
            invitation.id,
        )

    assert exc.value.status_code == 409


async def test_accept_requires_existing_trainer(
    service, trainer, student
):
    invitation = make_invitation(trainer, student)

    service.repository.get_invitation.return_value = invitation
    service.repository.get_user.return_value = None

    with pytest.raises(HTTPException) as exc:
        await service.accept_invitation(
            student,
            invitation.id,
        )

    assert exc.value.status_code == 409
    service.repository.add_connection.assert_not_called()


async def test_commit_rollback_on_integrity_error(service):
    service.session.commit.side_effect = IntegrityError(
        statement="INSERT",
        params={},
        orig=Exception("unique violation"),
    )

    with pytest.raises(HTTPException) as exc:
        await service.commit()

    assert exc.value.status_code == 409
    service.session.rollback.assert_awaited_once()


async def test_student_lists_trainers(service, student):
    result = await service.get_my_trainers(student)

    assert result == []
    service.repository.list_trainers.assert_awaited_once_with(
        student.id
    )


async def test_trainer_lists_students(service, trainer):
    result = await service.get_my_students(trainer)

    assert result == []
    service.repository.list_students.assert_awaited_once_with(
        trainer.id
    )


async def test_student_cannot_list_trainer_students(
    service, student
):
    with pytest.raises(HTTPException) as exc:
        await service.get_my_students(student)

    assert exc.value.status_code == 403


async def test_trainer_cannot_list_student_trainers(
    service, trainer
):
    with pytest.raises(HTTPException) as exc:
        await service.get_my_trainers(trainer)

    assert exc.value.status_code == 403
