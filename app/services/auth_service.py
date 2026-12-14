from datetime import UTC, datetime

from fastapi import HTTPException, status
from jwt import InvalidTokenError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_token,
    verify_password,
)
from app.models import RefreshToken, User
from app.schemas.auth import LoginRequest, RefreshRequest
from app.schemas.user import PasswordChange, UserCreate


class AuthService:
    """Handles registration, authentication and token lifecycle."""

    @staticmethod
    async def get_by_username(db: AsyncSession, username: str) -> User | None:
        """Return an active user by username."""
        result = await db.execute(select(User).where(User.username == username.lower()))
        return result.scalar_one_or_none()

    @staticmethod
    async def register(db: AsyncSession, payload: UserCreate) -> User:
        """Create a new user with a hashed password."""
        existing = await AuthService.get_by_username(db, payload.username)
        if existing is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already taken",
            )

        user = User(
            first_name=payload.first_name.strip(),
            last_name=payload.last_name.strip(),
            username=payload.username.lower(),
            hashed_password=hash_password(payload.password.get_secret_value()),
        )

        db.add(user)
        try:
            await db.commit()
        except IntegrityError as exc:
            await db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Username is already taken",
            ) from exc
        await db.refresh(user)
        return user

    @staticmethod
    async def authenticate(db: AsyncSession, payload: LoginRequest) -> User:
        """Validate credentials and return the user."""
        user = await AuthService.get_by_username(db, payload.username)

        if (
            user is None
            or not user.is_active
            or not verify_password(
                payload.password.get_secret_value(),
                user.hashed_password,
            )
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password",
            )

        return user

    @staticmethod
    async def issue_tokens(db: AsyncSession, user: User) -> tuple[str, str, datetime, datetime]:
        """Create and persist a refresh token, then return both tokens."""
        access_token, access_expires_at = create_access_token(user.id)
        refresh_token, refresh_expires_at = create_refresh_token(user.id)

        db.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(refresh_token),
                expires_at=refresh_expires_at,
            )
        )
        await db.commit()

        return access_token, refresh_token, access_expires_at, refresh_expires_at

    @staticmethod
    async def refresh_access_token(
        db: AsyncSession, payload: RefreshRequest
    ) -> tuple[str, datetime]:
        """Validate a refresh token and issue a new access token."""
        token_hash = hash_token(payload.refresh_token)

        result = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        stored_token = result.scalar_one_or_none()

        now = datetime.now(UTC)

        if (
            stored_token is None
            or stored_token.revoked_at is not None
            or stored_token.expires_at <= now
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            )

        try:
            token_payload = decode_token(payload.refresh_token, "refresh")
            if int(token_payload["sub"]) != stored_token.user_id:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid or expired refresh token",
                )
        except InvalidTokenError as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            ) from exc

        user = await db.get(User, int(token_payload["sub"]))

        if user is None or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
            )

        access_token, access_expires_at = create_access_token(user.id)
        return access_token, access_expires_at

    @staticmethod
    async def revoke_refresh_token(db: AsyncSession, refresh_token: str) -> None:
        """Revoke one refresh token if it exists and is active."""
        token_hash = hash_token(refresh_token)
        result = await db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_hash))
        stored_token = result.scalar_one_or_none()

        if stored_token is not None and stored_token.revoked_at is None:
            stored_token.revoked_at = datetime.now(UTC)
            await db.commit()

    @staticmethod
    async def change_password(
        db: AsyncSession,
        user: User,
        payload: PasswordChange,
    ) -> None:
        """Change a user's password and revoke all refresh tokens."""
        if not verify_password(
            payload.current_password.get_secret_value(),
            user.hashed_password,
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Current password is incorrect",
            )

        if payload.current_password.get_secret_value() == payload.new_password.get_secret_value():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="New password must be different",
            )

        user.hashed_password = hash_password(payload.new_password.get_secret_value())

        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(UTC))
        )
        await db.commit()
