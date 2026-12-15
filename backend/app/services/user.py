from uuid import UUID

from fastapi import HTTPException
from pwdlib import PasswordHash
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from backend.app.core.auth import (
    authentication_error,
    issue_tokens,
    token_subject,
)
from backend.app.models.user import User
from backend.app.repositories.user import UserRepository
from backend.app.schemas.user import (
    TokenResponse,
    UserCreate,
    UserLogin,
    UserUpdate,
)

password_hash = PasswordHash.recommended()


def _is_duplicate_username(error: IntegrityError) -> bool:
    original = error.orig
    if getattr(original, "sqlstate", None) == "23505":
        return (
            getattr(original.__cause__, "constraint_name", None)
            == "ix_users_username"
        )
    return (
        getattr(original, "sqlite_errorname", None) == "SQLITE_CONSTRAINT_UNIQUE"
        and str(original) == "UNIQUE constraint failed: users.username"
    )


class UserService:
    @staticmethod
    async def register(session: AsyncSession, data: UserCreate) -> User:
        email = data.email.strip().lower()
        if await UserRepository.get_by_email(session, email) is not None:
            raise HTTPException(409, "Email already registered")

        hashed = await run_in_threadpool(password_hash.hash, data.password)
        user = User(
            username=data.username,
            email=email,
            password_hash=hashed,
            role=data.role,
            level=data.level,
        )
        try:
            await UserRepository.create(session, user)
            await session.commit()
        except IntegrityError as error:
            await session.rollback()
            if await UserRepository.get_by_email(session, email) is not None:
                raise HTTPException(409, "Email already registered") from None
            if _is_duplicate_username(error):
                raise HTTPException(409, "Username already registered") from error
            raise
        except SQLAlchemyError:
            await session.rollback()
            raise
        return user

    @staticmethod
    async def login(session: AsyncSession, data: UserLogin) -> TokenResponse:
        user = await UserRepository.get_by_email(
            session, data.email.strip().lower()
        )
        if user is None:
            # Spend a comparable amount of time checking unknown accounts.
            await run_in_threadpool(password_hash.hash, data.password)
            raise authentication_error("Invalid email or password")
        if not await run_in_threadpool(
            password_hash.verify, data.password, user.password_hash
        ):
            raise authentication_error("Invalid email or password")
        return issue_tokens(user)

    @staticmethod
    async def get_by_id(session: AsyncSession, user_id: UUID) -> User | None:
        return await UserRepository.get_by_id(session, user_id)

    @staticmethod
    async def update(
        session: AsyncSession, user: User, data: UserUpdate
    ) -> User:
        try:
            changes = data.model_dump(exclude_unset=True)
            await UserRepository.update(session, user, changes)
            await session.commit()
        except SQLAlchemyError as error:
            await session.rollback()
            if isinstance(error, IntegrityError) and _is_duplicate_username(error):
                raise HTTPException(409, "Username already registered") from error
            raise
        return user

    @staticmethod
    async def refresh(session: AsyncSession, token: str) -> TokenResponse:
        user = await UserService.get_by_id(
            session, token_subject(token, "refresh")
        )
        if user is None:
            raise authentication_error()
        return issue_tokens(user)
