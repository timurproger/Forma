from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.dependencies import get_current_user
from backend.app.db.dependencies import get_session
from backend.app.models.user import User
from backend.app.schemas.workout_template import (
    WorkoutTemplateCreate,
    WorkoutTemplateUpdate,
    WorkoutTemplateResponse,
)
from backend.app.services.workout_template_service import (
    WorkoutTemplateService,
    TemplateNotFoundError,
    TemplateValidationError,
)


router = APIRouter(
    prefix="/workout-templates",
    tags=["Workout Templates"],
)


SessionDep = Annotated[
    AsyncSession,
    Depends(get_session),
]

CurrentUser = Annotated[
    User,
    Depends(get_current_user),
]


def get_template_service(
    session: SessionDep,
) -> WorkoutTemplateService:
    return WorkoutTemplateService(session)


ServiceDep = Annotated[
    WorkoutTemplateService,
    Depends(get_template_service),
]


@router.get(
    "/",
    response_model=list[WorkoutTemplateResponse],
)
async def list_templates(
    current_user: CurrentUser,
    service: ServiceDep,
):
    return await service.get_all(current_user.id)


@router.post(
    "/",
    response_model=WorkoutTemplateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_template(
    data: WorkoutTemplateCreate,
    current_user: CurrentUser,
    service: ServiceDep,
):
    try:
        return await service.create(current_user.id, data)
    except TemplateValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@router.get(
    "/{template_id}",
    response_model=WorkoutTemplateResponse,
)
async def get_template(
    template_id: UUID,
    current_user: CurrentUser,
    service: ServiceDep,
):
    try:
        return await service.get_by_id(
            template_id,
            current_user.id,
        )
    except TemplateNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{template_id}",
    response_model=WorkoutTemplateResponse,
)
async def update_template(
    template_id: UUID,
    data: WorkoutTemplateUpdate,
    current_user: CurrentUser,
    service: ServiceDep,
):
    try:
        return await service.update(
            template_id,
            current_user.id,
            data,
        )
    except TemplateNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
    except TemplateValidationError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc


@router.delete(
    "/{template_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_template(
    template_id: UUID,
    current_user: CurrentUser,
    service: ServiceDep,
) -> None:
    try:
        await service.delete(
            template_id,
            current_user.id,
        )
    except TemplateNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc
