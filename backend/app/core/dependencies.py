from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.auth import authentication_error, token_subject
from backend.app.db.dependencies import get_session
from backend.app.models.user import User, UserRole
from backend.app.services.user import UserService

Session = Annotated[AsyncSession, Depends(get_session)]
bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    session: Session,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(bearer)
    ],
) -> User:
    if credentials is None:
        raise authentication_error()
    user_id = token_subject(credentials.credentials, "access")
    user = await UserService.get_by_id(session, user_id)
    if user is None:
        raise authentication_error()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


async def require_authenticated(user: CurrentUser) -> User:
    if user.role not in (UserRole.STUDENT, UserRole.TRAINER):
        raise HTTPException(403, "User role is not permitted")
    return user


async def require_trainer(user: CurrentUser) -> User:
    if user.role != UserRole.TRAINER:
        raise HTTPException(403, "Trainers only")
    return user


async def require_student(user: CurrentUser) -> User:
    if user.role != UserRole.STUDENT:
        raise HTTPException(403, "Students only")
    return user
