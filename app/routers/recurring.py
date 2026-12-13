from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession
from app.schemas.recurring import (
    PayResult,
    RecurringCreate,
    RecurringRead,
    RecurringUpdate,
)
from app.services.recurring_service import RecurringService

router = APIRouter(prefix="/recurring-payments", tags=["Recurring payments"])


@router.post("", response_model=RecurringRead, status_code=status.HTTP_201_CREATED)
def create_payment(
    payload: RecurringCreate, user: CurrentUser, db: DbSession
) -> RecurringRead:
    """Create a recurring payment with a reminder timer."""
    return RecurringRead.model_validate(RecurringService.create(db, user, payload))


@router.get("", response_model=list[RecurringRead])
def list_payments(
    user: CurrentUser,
    db: DbSession,
    is_active: Annotated[bool | None, Query()] = None,
) -> list[RecurringRead]:
    """List the user's recurring payments."""
    return [
        RecurringRead.model_validate(item)
        for item in RecurringService.list_payments(db, user, is_active)
    ]


@router.get("/upcoming", response_model=list[RecurringRead])
def upcoming_payments(
    user: CurrentUser,
    db: DbSession,
    days: Annotated[int, Query(ge=1, le=365)] = 7,
) -> list[RecurringRead]:
    """List active payments due within the next N days."""
    return [
        RecurringRead.model_validate(item)
        for item in RecurringService.upcoming(db, user, days)
    ]


@router.get("/{payment_id}", response_model=RecurringRead)
def get_payment(payment_id: int, user: CurrentUser, db: DbSession) -> RecurringRead:
    """Return one recurring payment."""
    return RecurringRead.model_validate(RecurringService.get_owned(db, payment_id, user))


@router.patch("/{payment_id}", response_model=RecurringRead)
def update_payment(
    payment_id: int, payload: RecurringUpdate, user: CurrentUser, db: DbSession
) -> RecurringRead:
    """Update a recurring payment."""
    payment = RecurringService.get_owned(db, payment_id, user)
    return RecurringRead.model_validate(
        RecurringService.update(db, payment, user, payload)
    )


@router.delete("/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_payment(payment_id: int, user: CurrentUser, db: DbSession) -> None:
    """Delete a recurring payment."""
    RecurringService.delete(db, RecurringService.get_owned(db, payment_id, user))


@router.post("/{payment_id}/pay", response_model=PayResult)
def pay_payment(payment_id: int, user: CurrentUser, db: DbSession) -> PayResult:
    """Confirm a payment: create a transaction and shift the due date."""
    payment = RecurringService.get_owned(db, payment_id, user)
    transaction, payment = RecurringService.pay(db, payment, user)
    return PayResult(transaction_id=transaction.id, next_due_date=payment.next_due_date)
