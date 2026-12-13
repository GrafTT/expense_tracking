from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.category import TransactionType
from app.models.recurring_payment import PaymentFrequency


class RecurringCreate(BaseModel):
    """Payload for creating a recurring payment."""

    title: str = Field(min_length=1, max_length=200)
    amount: Decimal = Field(gt=0, decimal_places=2, max_digits=12)
    type: TransactionType = TransactionType.EXPENSE
    frequency: PaymentFrequency
    next_due_date: date
    category_id: int
    remind_days_before: int = Field(default=1, ge=0, le=30)

    @field_validator("next_due_date")
    @classmethod
    def not_in_past(cls, value: date) -> date:
        """Reject due dates earlier than today."""
        if value < date.today():
            raise ValueError("next_due_date cannot be in the past")
        return value


class RecurringUpdate(BaseModel):
    """Payload for partially updating a recurring payment."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    amount: Decimal | None = Field(default=None, gt=0, decimal_places=2, max_digits=12)
    type: TransactionType | None = None
    frequency: PaymentFrequency | None = None
    next_due_date: date | None = None
    category_id: int | None = None
    remind_days_before: int | None = Field(default=None, ge=0, le=30)
    is_active: bool | None = None


class RecurringRead(BaseModel):
    """Recurring payment returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    amount: Decimal
    type: TransactionType
    frequency: PaymentFrequency
    next_due_date: date
    remind_days_before: int
    is_active: bool
    category_id: int
    user_id: int
    created_at: datetime
    updated_at: datetime


class PayResult(BaseModel):
    """Result of confirming a recurring payment."""

    transaction_id: int
    next_due_date: date


class NotificationRead(BaseModel):
    """Stored reminder notification."""

    event: str
    payment_id: int
    title: str
    amount: str
    due_date: date
    created_at: datetime
