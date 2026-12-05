from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from backend.app.core.dependencies import (
    Session,
    require_authenticated,
    require_trainer,
)
from backend.app.models.exercise import MeasurementType
from backend.app.schemas.exercise import (
    ExerciseCreate,
    ExerciseRead,
    ExerciseUpdate,
)
from backend.app.services.exercise import ExerciseService

router = APIRouter(prefix="/exercises", tags=["exercises"])


@router.get(
    "/",
    response_model=list[ExerciseRead],
    dependencies=[Depends(require_authenticated)],
)
async def list_exercises(
    session: Session,
    search: Annotated[str | None, Query(max_length=150)] = None,
    muscle_group: Annotated[str | None, Query(max_length=50)] = None,
    measurement_type: MeasurementType | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0, le=2_147_483_647)] = 0,
):
    return await ExerciseService.get_list(
        session,
        search=search,
        muscle_group=muscle_group,
        measurement_type=measurement_type,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{exercise_id}",
    response_model=ExerciseRead,
    dependencies=[Depends(require_authenticated)],
)
async def get_exercise(exercise_id: UUID, session: Session):
    return await ExerciseService.get_by_id(session, exercise_id)


@router.post(
    "/",
    response_model=ExerciseRead,
    status_code=201,
    dependencies=[Depends(require_authenticated)],
)
async def create_exercise(data: ExerciseCreate, session: Session):
    return await ExerciseService.create(session, data)


@router.patch(
    "/{exercise_id}",
    response_model=ExerciseRead,
    dependencies=[Depends(require_trainer)],
)
async def update_exercise(
    exercise_id: UUID, data: ExerciseUpdate, session: Session
):
    return await ExerciseService.update(session, exercise_id, data)


@router.delete(
    "/{exercise_id}",
    status_code=204,
    dependencies=[Depends(require_trainer)],
)
async def delete_exercise(exercise_id: UUID, session: Session):
    await ExerciseService.delete(session, exercise_id)
