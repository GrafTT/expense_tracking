from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import DbSession
from app.schemas.auth import (
    AccessToken,
    LoginRequest,
    RefreshRequest,
    TokenPair,
)
from app.schemas.user import UserCreate, UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/register",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED,
)
def register(payload: UserCreate, db: DbSession) -> UserRead:
    """Register a new user."""
    user = AuthService.register(db, payload)
    return UserRead.model_validate(user)


@router.post("/login", response_model=TokenPair)
def login(payload: LoginRequest, db: DbSession) -> TokenPair:
    """Authenticate a user and issue JWT tokens."""
    user = AuthService.authenticate(db, payload)
    access, refresh, access_exp, refresh_exp = AuthService.issue_tokens(db, user)

    return TokenPair(
        access_token=access,
        refresh_token=refresh,
        access_expires_at=access_exp,
        refresh_expires_at=refresh_exp,
    )


@router.post("/refresh", response_model=AccessToken)
def refresh(payload: RefreshRequest, db: DbSession) -> AccessToken:
    """Issue a new access token using a valid refresh token."""
    access, expires_at = AuthService.refresh_access_token(db, payload)

    return AccessToken(
        access_token=access,
        access_expires_at=expires_at,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: RefreshRequest, db: DbSession) -> None:
    AuthService.revoke_refresh_token(db, payload.refresh_token)
