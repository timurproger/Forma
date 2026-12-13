from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from backend.app.schemas.workout_planning import WorkoutFromTemplateCreate
from backend.app.core.dependencies import Session, require_authenticated
from backend.app.models.user import User
from backend.app.schemas.workout import (
    WorkoutCreate,
    WorkoutFilters,
    WorkoutRead,
    WorkoutUpdate,
)
from backend.app.schemas.workout_detail import WorkoutDetailRead
from backend.app.services.workout import WorkoutService

router = APIRouter(prefix="/workouts", tags=["workouts"])
AuthenticatedUser = Annotated[User, Depends(require_authenticated)]


@router.post("/", response_model=WorkoutRead, status_code=201)
async def create_workout(
    data: WorkoutCreate, session: Session, user: AuthenticatedUser
):
    return await WorkoutService.create(session, user, data)

@router.post(
    "/from-template",
    response_model=WorkoutRead,
    status_code=201,
)
async def create_workout_from_template(
    data: WorkoutFromTemplateCreate,
    session: Session,
    user: AuthenticatedUser,
):
    return await WorkoutService.create_from_template(
        session=session,
        actor=user,
        data=data,
    )


@router.get("/", response_model=list[WorkoutRead])
async def list_workouts(
    filters: Annotated[WorkoutFilters, Query()],
    session: Session,
    user: AuthenticatedUser,
):
    return await WorkoutService.get_list(session, user.id, filters)


@router.get("/{workout_id}", response_model=WorkoutRead)
async def get_workout(
    workout_id: UUID,
    session: Session,
    user: AuthenticatedUser,
):
    return await WorkoutService.get_by_id(
        session,
        user.id,
        workout_id,
    )


@router.get("/{workout_id}/detail", response_model=WorkoutDetailRead)
async def get_workout_detail(
    workout_id: UUID,
    session: Session,
    user: AuthenticatedUser,
):
    return await WorkoutService.get_detail(session, user.id, workout_id)


@router.patch("/{workout_id}", response_model=WorkoutRead)
async def update_workout(
    workout_id: UUID,
    data: WorkoutUpdate,
    session: Session,
    user: AuthenticatedUser,
):
    return await WorkoutService.update(session, user.id, workout_id, data)


@router.delete("/{workout_id}", status_code=204)
async def delete_workout(
    workout_id: UUID, session: Session, user: AuthenticatedUser
):
    await WorkoutService.delete(session, user.id, workout_id)


@router.post("/{workout_id}/complete", response_model=WorkoutRead)
async def complete_workout(
    workout_id: UUID, session: Session, user: AuthenticatedUser
):
    return await WorkoutService.complete(session, user.id, workout_id)
