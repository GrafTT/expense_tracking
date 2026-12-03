from fastapi import APIRouter, status

from app.core.dependencies import CurrentUser, DbSession
from app.schemas.user import PasswordChange, UserRead
from app.services.auth_service import AuthService

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/my_profile", response_model=UserRead)
def get_current_user_profile(user: CurrentUser) -> UserRead:
    """Return the authenticated user profile."""
    return UserRead.model_validate(user)


@router.patch("/my_profile/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChange,
    user: CurrentUser,
    db: DbSession,
) -> None:
    """Change the authenticated user's password."""
    AuthService.change_password(db, user, payload)
