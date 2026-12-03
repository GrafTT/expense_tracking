from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession
from app.models import TransactionType
from app.schemas.analytics import (
    CategoryStat,
    ChartData,
    GroupBy,
    PeriodStat,
    SummaryRead,
)
from app.schemas.group import (
    GroupCreate,
    GroupRead,
    GroupUpdate,
    MemberAdd,
)
from app.services.analytics_service import AnalyticsService
from app.services.group_service import GroupService

router = APIRouter(prefix="/groups", tags=["Groups"])

DateFrom = Annotated[date | None, Query()]
DateTo = Annotated[date | None, Query()]


@router.post("", response_model=GroupRead, status_code=status.HTTP_201_CREATED)
def create_group(
    payload: GroupCreate,
    user: CurrentUser,
    db: DbSession,
) -> GroupRead:
    """Create a group owned by the current user."""
    return GroupRead.model_validate(GroupService.create(db, user, payload))


@router.get("", response_model=list[GroupRead])
def list_groups(user: CurrentUser, db: DbSession) -> list[GroupRead]:
    """List groups where the user is a member."""
    return [
        GroupRead.model_validate(group)
        for group in GroupService.list_for_user(db, user)
    ]


@router.get("/{group_id}", response_model=GroupRead)
def get_group(group_id: int, user: CurrentUser, db: DbSession) -> GroupRead:
    """Return one group available to the user."""
    return GroupRead.model_validate(GroupService.get_for_member(db, group_id, user))


@router.patch("/{group_id}", response_model=GroupRead)
def rename_group(
    group_id: int,
    payload: GroupUpdate,
    user: CurrentUser,
    db: DbSession,
) -> GroupRead:
    """Rename a group (owner only)."""
    group = GroupService.get_for_owner(db, group_id, user)
    return GroupRead.model_validate(GroupService.rename(db, group, payload))


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_group(group_id: int, user: CurrentUser, db: DbSession) -> None:
    """Delete a group (owner only)."""
    group = GroupService.get_for_owner(db, group_id, user)
    GroupService.delete(db, group)


@router.post(
    "/{group_id}/members",
    response_model=GroupRead,
    status_code=status.HTTP_201_CREATED,
)
def add_member(
    group_id: int,
    payload: MemberAdd,
    user: CurrentUser,
    db: DbSession,
) -> GroupRead:
    """Add a member by username (owner only)."""
    group = GroupService.get_for_owner(db, group_id, user)
    return GroupRead.model_validate(GroupService.add_member(db, group, payload))


@router.delete(
    "/{group_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_member(
    group_id: int,
    user_id: int,
    user: CurrentUser,
    db: DbSession,
) -> None:
    """Remove a member, or leave the group yourself."""
    group = GroupService.get_for_member(db, group_id, user)
    GroupService.remove_member(db, group, user, user_id)


@router.get("/{group_id}/analytics/summary", response_model=SummaryRead)
def group_summary(
    group_id: int,
    user: CurrentUser,
    db: DbSession,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> SummaryRead:
    """Return income, expense and balance of a group."""
    GroupService.get_for_member(db, group_id, user)
    return AnalyticsService.summary(db, None, group_id, date_from, date_to)


@router.get("/{group_id}/analytics/by-category", response_model=list[CategoryStat])
def group_by_category(
    group_id: int,
    user: CurrentUser,
    db: DbSession,
    type: TransactionType = TransactionType.EXPENSE,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> list[CategoryStat]:
    """Return group totals grouped by category."""
    GroupService.get_for_member(db, group_id, user)
    return AnalyticsService.by_category(db, None, group_id, type, date_from, date_to)


@router.get("/{group_id}/analytics/by-period", response_model=list[PeriodStat])
def group_by_period(
    group_id: int,
    user: CurrentUser,
    db: DbSession,
    group_by: GroupBy = "month",
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> list[PeriodStat]:
    """Return group totals grouped by day, week or month."""
    GroupService.get_for_member(db, group_id, user)
    return AnalyticsService.by_period(db, None, group_id, group_by, date_from, date_to)


@router.get("/{group_id}/analytics/chart", response_model=ChartData)
def group_chart(
    group_id: int,
    user: CurrentUser,
    db: DbSession,
    type: TransactionType = TransactionType.EXPENSE,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> ChartData:
    """Return pie-chart data for a group."""
    GroupService.get_for_member(db, group_id, user)
    return AnalyticsService.chart(db, None, group_id, type, date_from, date_to)
