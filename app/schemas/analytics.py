from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from app.models.category import TransactionType


class SummaryRead(BaseModel):
    """Income, expense and balance for a period."""

    total_income: Decimal
    total_expense: Decimal
    balance: Decimal
    date_from: date | None
    date_to: date | None


class CategoryStat(BaseModel):
    """Aggregated amount for one category."""

    category_id: int
    category_name: str
    total: Decimal
    percent: Decimal


class PeriodStat(BaseModel):
    """Aggregated income and expense for one period bucket."""

    period: date
    income: Decimal
    expense: Decimal


class ChartData(BaseModel):
    """Labels and values suitable for a pie chart."""

    type: TransactionType
    labels: list[str]
    values: list[Decimal]


GroupBy = Literal["day", "week", "month"]
