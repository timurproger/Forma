from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from backend.app.core.dependencies import Session, require_authenticated
from backend.app.models.user import User
from backend.app.schemas.exercise_set import (
    ExerciseSetCreate,
    ExerciseSetRead,
    ExerciseSetUpdate,
)
from backend.app.services.exercise_set import ExerciseSetService

router = APIRouter(
    prefix="/workouts/{workout_id}/exercises/{item_id}/sets", tags=["sets"]
)
AuthenticatedUser = Annotated[User, Depends(require_authenticated)]


@router.post("/", response_model=ExerciseSetRead, status_code=201)
async def create_set(
    workout_id: UUID,
    item_id: UUID,
    data: ExerciseSetCreate,
    session: Session,
    user: AuthenticatedUser,
):
    return await ExerciseSetService.create(session, user.id, workout_id, item_id, data)


@router.get("/", response_model=list[ExerciseSetRead])
async def list_sets(
    workout_id: UUID, item_id: UUID, session: Session, user: AuthenticatedUser
):
    return await ExerciseSetService.get_list(session, user.id, workout_id, item_id)


@router.patch("/{set_id}", response_model=ExerciseSetRead)
async def update_set(
    workout_id: UUID,
    item_id: UUID,
    set_id: UUID,
    data: ExerciseSetUpdate,
    session: Session,
    user: AuthenticatedUser,
):
    return await ExerciseSetService.update(
        session, user.id, workout_id, item_id, set_id, data
    )


@router.delete("/{set_id}", status_code=204)
async def delete_set(
    workout_id: UUID,
    item_id: UUID,
    set_id: UUID,
    session: Session,
    user: AuthenticatedUser,
):
    await ExerciseSetService.delete(session, user.id, workout_id, item_id, set_id)
