from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query

from app.core.dependencies import CurrentUser, DbSession
from app.models import TransactionType
from app.schemas.analytics import (
    CategoryStat,
    ChartData,
    GroupBy,
    PeriodStat,
    SummaryRead,
)
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/analytics", tags=["Analytics"])

DateFrom = Annotated[date | None, Query()]
DateTo = Annotated[date | None, Query()]


@router.get("/summary", response_model=SummaryRead)
def summary(
    user: CurrentUser,
    db: DbSession,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> SummaryRead:
    """Return the user's income, expense and balance."""
    return AnalyticsService.summary(db, user.id, None, date_from, date_to)


@router.get("/by-category", response_model=list[CategoryStat])
def by_category(
    user: CurrentUser,
    db: DbSession,
    type: TransactionType = TransactionType.EXPENSE,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> list[CategoryStat]:
    """Return the user's totals grouped by category."""
    return AnalyticsService.by_category(db, user.id, None, type, date_from, date_to)


@router.get("/by-period", response_model=list[PeriodStat])
def by_period(
    user: CurrentUser,
    db: DbSession,
    group_by: GroupBy = "month",
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> list[PeriodStat]:
    """Return the user's totals grouped by day, week or month."""
    return AnalyticsService.by_period(db, user.id, None, group_by, date_from, date_to)


@router.get("/chart", response_model=ChartData)
def chart(
    user: CurrentUser,
    db: DbSession,
    type: TransactionType = TransactionType.EXPENSE,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> ChartData:
    """Return pie-chart data for the user."""
    return AnalyticsService.chart(db, user.id, None, type, date_from, date_to)
