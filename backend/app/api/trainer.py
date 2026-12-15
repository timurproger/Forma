
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.db.dependencies import get_session
from backend.app.models.user import User
from backend.app.schemas.trainer import (
    InvitationCreate,
    InvitationResponse,
    PublicUserResponse,
    TrainerStudentResponse,
    TrainerWorkoutPlanFilters,
    TrainerWorkoutPlanRead,
)
from backend.app.services.trainer import TrainerService
from backend.app.core.dependencies import get_current_user


router = APIRouter(tags=["Trainer"])

SessionDep = Annotated[AsyncSession, Depends(get_session)]
CurrentUser = Annotated[User, Depends(get_current_user)]


async def get_service(
    session: Annotated[AsyncSession, Depends(get_session)],
) -> TrainerService:
    return TrainerService(session)


ServiceDep = Annotated[TrainerService, Depends(get_service)]


@router.get(
    "/users/by-username/{username}",
    response_model=PublicUserResponse,
)
async def find_user(
    username: str,
    service: ServiceDep,
    current_user: CurrentUser,
):
    return await service.find_user(username)


@router.post(
    "/trainer/invitations",
    response_model=InvitationResponse,
    status_code=201,
)
async def create_invitation(
    data: InvitationCreate,
    service: ServiceDep,
    current_user: CurrentUser,
):
    return await service.create_invitation(
        current_user,
        data.student_id,
    )


@router.get(
    "/trainer/invitations",
    response_model=list[InvitationResponse],
)
async def get_sent_invitations(
    service: ServiceDep,
    current_user: CurrentUser,
):
    return await service.get_sent_invitations(current_user)


@router.delete(
    "/trainer/invitations/{invitation_id}",
    response_model=InvitationResponse,
)
async def cancel_invitation(
    invitation_id: uuid.UUID,
    service: ServiceDep,
    current_user: CurrentUser,
):
    return await service.cancel_invitation(
        current_user,
        invitation_id,
    )


@router.get(
    "/users/me/invitations",
    response_model=list[InvitationResponse],
)
async def get_received_invitations(
    service: ServiceDep,
    current_user: CurrentUser,
):
    return await service.get_received_invitations(current_user)


@router.post(
    "/users/me/invitations/{invitation_id}/accept",
    response_model=InvitationResponse,
)
async def accept_invitation(
    invitation_id: uuid.UUID,
    service: ServiceDep,
    current_user: CurrentUser,
):
    return await service.accept_invitation(
        current_user,
        invitation_id,
    )


@router.post(
    "/users/me/invitations/{invitation_id}/decline",
    response_model=InvitationResponse,
)
async def decline_invitation(
    invitation_id: uuid.UUID,
    service: ServiceDep,
    current_user: CurrentUser,
):
    return await service.decline_invitation(
        current_user,
        invitation_id,
    )


@router.get(
    "/users/me/trainers",
    response_model=list[TrainerStudentResponse],
)
async def get_my_trainers(
    service: ServiceDep,
    current_user: CurrentUser,
):
    connections = await service.get_my_trainers(current_user)

    return [
        TrainerStudentResponse(
            id=connection.id,
            created_at=connection.created_at,
            user=PublicUserResponse.model_validate(trainer),
        )
        for connection, trainer in connections
    ]


@router.get(
    "/trainer/students",
    response_model=list[TrainerStudentResponse],
)
async def get_my_students(
    service: ServiceDep,
    current_user: CurrentUser,
):
    connections = await service.get_my_students(current_user)

    return [
        TrainerStudentResponse(
            id=connection.id,
            created_at=connection.created_at,
            user=PublicUserResponse.model_validate(student),
        )
        for connection, student in connections
    ]

@router.get(
    "/trainer/students/{student_id}/workouts",
    response_model=list[TrainerWorkoutPlanRead],
)
async def get_student_workout_plans(
    student_id: uuid.UUID,
    filters: Annotated[TrainerWorkoutPlanFilters, Query()],
    current_user: CurrentUser,
    service: ServiceDep,
):
    return await service.get_student_workout_plans(current_user, student_id, filters)


@router.delete(
    "/trainer/students/{student_id}",
    status_code=204,
)
async def remove_student(
    student_id: uuid.UUID,
    current_user: CurrentUser,
    service: ServiceDep,
) -> None:
    await service.remove_student(
        trainer=current_user,
        student_id=student_id,
    )


@router.delete(
    "/users/me/trainers/{trainer_id}",
    status_code=204,
)
async def leave_trainer(
    trainer_id: uuid.UUID,
    current_user: CurrentUser,
    service: ServiceDep,
) -> None:
    await service.leave_trainer(
        student=current_user,
        trainer_id=trainer_id,
    )
