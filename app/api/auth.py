from fastapi import APIRouter, status

from app.core.dependencies import AsyncDbSession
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
async def register(payload: UserCreate, db: AsyncDbSession) -> UserRead:
    """Register a new user."""
    user = await AuthService.register(db, payload)
    return UserRead.model_validate(user)


@router.post("/login", response_model=TokenPair)
async def login(payload: LoginRequest, db: AsyncDbSession) -> TokenPair:
    """Authenticate a user and issue JWT tokens."""
    user = await AuthService.authenticate(db, payload)
    access, refresh, access_exp, refresh_exp = await AuthService.issue_tokens(db, user)

    return TokenPair(
        access_token=access,
        refresh_token=refresh,
        access_expires_at=access_exp,
        refresh_expires_at=refresh_exp,
    )


@router.post("/refresh", response_model=AccessToken)
async def refresh(payload: RefreshRequest, db: AsyncDbSession) -> AccessToken:
    """Issue a new access token using a valid refresh token."""
    access, expires_at = await AuthService.refresh_access_token(db, payload)

    return AccessToken(
        access_token=access,
        access_expires_at=expires_at,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(payload: RefreshRequest, db: AsyncDbSession) -> None:
    """Revoke the given refresh token."""
    await AuthService.revoke_refresh_token(db, payload.refresh_token)
