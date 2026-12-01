from datetime import timedelta
from typing import Literal
from uuid import UUID

from authx import AuthX, AuthXConfig, RequestToken
from authx.exceptions import AuthXException
from fastapi import HTTPException

from backend.app.core.config import settings
from backend.app.models.user import User, UserRole
from backend.app.schemas.user import TokenResponse

jwt_auth = AuthX(
    config=AuthXConfig(
        JWT_SECRET_KEY=settings.JWT_SECRET_KEY,
        JWT_ALGORITHM=settings.JWT_ALGORITHM,
        JWT_ACCESS_TOKEN_EXPIRES=timedelta(
            minutes=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        ),
        JWT_REFRESH_TOKEN_EXPIRES=timedelta(
            days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        ),
        JWT_TOKEN_LOCATION=["headers"],
    )
)


def authentication_error(
    detail: str = "Invalid or missing token",
) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


def issue_tokens(user: User) -> TokenResponse:
    uid = str(user.id)
    data = {"role": user.role.value}
    return TokenResponse(
        access_token=jwt_auth.create_access_token(uid=uid, data=data),
        refresh_token=jwt_auth.create_refresh_token(uid=uid, data=data),
    )


def token_subject(
    token: str, token_type: Literal["access", "refresh"]
) -> UUID:
    try:
        payload = jwt_auth.verify_token(
            RequestToken(token=token, type=token_type, location="headers")
        )
        if payload.exp is None or "type" not in payload.model_fields_set:
            raise ValueError("Missing required token claim")
        UserRole((payload.model_extra or {}).get("role"))
        return UUID(payload.sub)
    except (AuthXException, ValueError, TypeError, OverflowError):
        raise authentication_error() from None
