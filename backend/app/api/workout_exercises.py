from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from backend.app.core.dependencies import Session, require_authenticated
from backend.app.models.user import User
from backend.app.schemas.workout_exercise import (
    WorkoutExerciseCreate,
    WorkoutExerciseRead,
    WorkoutExerciseUpdate,
)
from backend.app.services.workout_exercise import WorkoutExerciseService

router = APIRouter(
    prefix="/workouts/{workout_id}/exercises", tags=["workout exercises"]
)
AuthenticatedUser = Annotated[User, Depends(require_authenticated)]


@router.post("/", response_model=WorkoutExerciseRead, status_code=201)
async def create_workout_exercise(
    workout_id: UUID,
    data: WorkoutExerciseCreate,
    session: Session,
    user: AuthenticatedUser,
):
    return await WorkoutExerciseService.create(session, user.id, workout_id, data)


@router.get("/", response_model=list[WorkoutExerciseRead])
async def list_workout_exercises(
    workout_id: UUID, session: Session, user: AuthenticatedUser
):
    return await WorkoutExerciseService.get_list(session, user.id, workout_id)


@router.patch("/{item_id}", response_model=WorkoutExerciseRead)
async def update_workout_exercise(
    workout_id: UUID,
    item_id: UUID,
    data: WorkoutExerciseUpdate,
    session: Session,
    user: AuthenticatedUser,
):
    return await WorkoutExerciseService.update(
        session, user.id, workout_id, item_id, data
    )


@router.delete("/{item_id}", status_code=204)
async def delete_workout_exercise(
    workout_id: UUID, item_id: UUID, session: Session, user: AuthenticatedUser
):
    await WorkoutExerciseService.delete(session, user.id, workout_id, item_id)
