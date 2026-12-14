from datetime import date
from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import AsyncDbSession, CurrentUser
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
async def create_group(
    payload: GroupCreate,
    user: CurrentUser,
    db: AsyncDbSession,
) -> GroupRead:
    """Create a group owned by the current user."""
    return GroupRead.model_validate(await GroupService.create(db, user, payload))


@router.get("", response_model=list[GroupRead])
async def list_groups(user: CurrentUser, db: AsyncDbSession) -> list[GroupRead]:
    """List groups where the user is a member."""
    return [GroupRead.model_validate(group) for group in await GroupService.list_for_user(db, user)]


@router.get("/{group_id}", response_model=GroupRead)
async def get_group(group_id: int, user: CurrentUser, db: AsyncDbSession) -> GroupRead:
    """Return one group available to the user."""
    return GroupRead.model_validate(await GroupService.get_for_member(db, group_id, user))


@router.patch("/{group_id}", response_model=GroupRead)
async def rename_group(
    group_id: int,
    payload: GroupUpdate,
    user: CurrentUser,
    db: AsyncDbSession,
) -> GroupRead:
    """Rename a group (owner only)."""
    group = await GroupService.get_for_owner(db, group_id, user)
    return GroupRead.model_validate(await GroupService.rename(db, group, payload))


@router.delete("/{group_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_group(group_id: int, user: CurrentUser, db: AsyncDbSession) -> None:
    """Delete a group (owner only)."""
    group = await GroupService.get_for_owner(db, group_id, user)
    await GroupService.delete(db, group)


@router.post(
    "/{group_id}/members",
    response_model=GroupRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_member(
    group_id: int,
    payload: MemberAdd,
    user: CurrentUser,
    db: AsyncDbSession,
) -> GroupRead:
    """Add a member by username (owner only)."""
    group = await GroupService.get_for_owner(db, group_id, user)
    return GroupRead.model_validate(await GroupService.add_member(db, group, payload))


@router.delete(
    "/{group_id}/members/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_member(
    group_id: int,
    user_id: int,
    user: CurrentUser,
    db: AsyncDbSession,
) -> None:
    """Remove a member, or leave the group yourself."""
    group = await GroupService.get_for_member(db, group_id, user)
    await GroupService.remove_member(db, group, user, user_id)


@router.get("/{group_id}/analytics/summary", response_model=SummaryRead)
async def group_summary(
    group_id: int,
    user: CurrentUser,
    db: AsyncDbSession,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> SummaryRead:
    """Return income, expense and balance of a group."""
    await GroupService.get_for_member(db, group_id, user)
    return await AnalyticsService.summary(db, None, group_id, date_from, date_to)


@router.get("/{group_id}/analytics/by-category", response_model=list[CategoryStat])
async def group_by_category(
    group_id: int,
    user: CurrentUser,
    db: AsyncDbSession,
    type: TransactionType = TransactionType.EXPENSE,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> list[CategoryStat]:
    """Return group totals grouped by category."""
    await GroupService.get_for_member(db, group_id, user)
    return await AnalyticsService.by_category(db, None, group_id, type, date_from, date_to)


@router.get("/{group_id}/analytics/by-period", response_model=list[PeriodStat])
async def group_by_period(
    group_id: int,
    user: CurrentUser,
    db: AsyncDbSession,
    group_by: GroupBy = "month",
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> list[PeriodStat]:
    """Return group totals grouped by day, week or month."""
    await GroupService.get_for_member(db, group_id, user)
    return await AnalyticsService.by_period(db, None, group_id, group_by, date_from, date_to)


@router.get("/{group_id}/analytics/chart", response_model=ChartData)
async def group_chart(
    group_id: int,
    user: CurrentUser,
    db: AsyncDbSession,
    type: TransactionType = TransactionType.EXPENSE,
    date_from: DateFrom = None,
    date_to: DateTo = None,
) -> ChartData:
    """Return pie-chart data for a group."""
    await GroupService.get_for_member(db, group_id, user)
    return await AnalyticsService.chart(db, None, group_id, type, date_from, date_to)
