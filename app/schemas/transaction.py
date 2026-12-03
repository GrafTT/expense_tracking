from datetime import datetime, date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.category import TransactionType


class TransactionBase(BaseModel):
    """Base transaction fields."""

    title: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    type: TransactionType
    amount: Decimal = Field(gt=0, decimal_places=2, max_digits=12)
    transaction_date: date
    category_id: int


class TransactionCreate(TransactionBase):
    """Payload for creating a transaction."""

    group_id: int | None = None


class TransactionUpdate(BaseModel):
    """Payload for partially updating a transaction."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    type: TransactionType | None = None
    amount: Decimal | None = Field(default=None, gt=0, decimal_places=2, max_digits=12)
    transaction_date: date | None = None
    category_id: int | None = None
    group_id: int | None = None


class TransactionRead(TransactionBase):
    """Transaction representation returned by the API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    group_id: int | None
    created_at: datetime
    updated_at: datetime


class TransactionFilters(BaseModel):
    """Query filters for transactions."""

    type: TransactionType | None = None
    category_id: int | None = None
    date_from: date | None = None
    date_to: date | None = None
    search: str | None = Field(default=None, max_length=200)
    sort_by: Literal["date", "amount", "category"] = "date"
    sort_order: Literal["asc", "desc"] = "desc"
