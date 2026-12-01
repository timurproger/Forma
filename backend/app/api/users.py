from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from backend.app.core.dependencies import Session, require_authenticated
from backend.app.models.user import User
from backend.app.schemas.user import PublicUserRead, UserRead, UserUpdate
from backend.app.services.user import UserService

router = APIRouter(prefix="/users", tags=["users"])
AuthenticatedUser = Annotated[User, Depends(require_authenticated)]


@router.get("/me", response_model=UserRead)
async def read_me(user: AuthenticatedUser):
    return user


@router.patch("/me", response_model=UserRead)
async def update_me(
    data: UserUpdate, user: AuthenticatedUser, session: Session
):
    return await UserService.update(session, user, data)


@router.get("/{user_id}", response_model=PublicUserRead)
async def read_user(user_id: UUID, session: Session):
    user = await UserService.get_by_id(session, user_id)
    if user is None:
        raise HTTPException(404, "User not found")
    return user
