from fastapi import APIRouter

from backend.app.core.dependencies import Session
from backend.app.schemas.user import (
    RefreshRequest,
    TokenResponse,
    UserCreate,
    UserLogin,
    UserRead,
)
from backend.app.services.user import UserService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=201)
async def register(data: UserCreate, session: Session):
    return await UserService.register(session, data)


@router.post("/login", response_model=TokenResponse)
async def login(data: UserLogin, session: Session):
    return await UserService.login(session, data)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(data: RefreshRequest, session: Session):
    return await UserService.refresh(session, data.refresh_token)
