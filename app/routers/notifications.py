from fastapi import APIRouter, status

from app.core.dependencies import CurrentUser
from app.schemas.recurring import NotificationRead
from app.services.event_service import clear_notifications, read_notifications

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=list[NotificationRead])
def list_notifications(user: CurrentUser) -> list[NotificationRead]:
    """Return stored reminders, newest first."""
    return [NotificationRead(**item) for item in read_notifications(user.id)]


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def delete_notifications(user: CurrentUser) -> None:
    """Delete all stored reminders."""
    clear_notifications(user.id)
