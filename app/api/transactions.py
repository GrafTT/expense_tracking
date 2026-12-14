from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Query, status

from app.core.dependencies import AsyncDbSession, CurrentUser
from app.models import TransactionType
from app.schemas.common import PaginatedResponse
from app.schemas.transaction import (
    TransactionCreate,
    TransactionFilters,
    TransactionRead,
    TransactionUpdate,
)
from app.services.transaction_service import TransactionService

router = APIRouter(prefix="/transactions", tags=["Transactions"])


@router.post("", response_model=TransactionRead, status_code=status.HTTP_201_CREATED)
async def create_transaction(
    payload: TransactionCreate,
    user: CurrentUser,
    db: AsyncDbSession,
) -> TransactionRead:
    """Create an income or expense transaction."""
    transaction = await TransactionService.create(db, user, payload)
    return TransactionRead.model_validate(transaction)


@router.get("", response_model=PaginatedResponse)
async def list_transactions(
    user: CurrentUser,
    db: AsyncDbSession,
    type: Annotated[TransactionType | None, Query()] = None,
    category_id: Annotated[int | None, Query()] = None,
    date_from: Annotated[date | None, Query()] = None,
    date_to: Annotated[date | None, Query()] = None,
    search: Annotated[str | None, Query(max_length=200)] = None,
    sort_by: Annotated[Literal["date", "amount", "category"], Query()] = "date",
    sort_order: Annotated[Literal["asc", "desc"], Query()] = "desc",
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedResponse:
    """List accessible transactions with filters and sorting."""
    filters = TransactionFilters(
        type=type,
        category_id=category_id,
        date_from=date_from,
        date_to=date_to,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )

    transactions, total = await TransactionService.list_transactions(
        db,
        user,
        filters,
        page,
        size,
    )

    return PaginatedResponse(
        items=[TransactionRead.model_validate(item) for item in transactions],
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size,
    )


@router.get("/{transaction_id}", response_model=TransactionRead)
async def get_transaction(
    transaction_id: int,
    user: CurrentUser,
    db: AsyncDbSession,
) -> TransactionRead:
    """Return one accessible transaction."""
    transaction = await TransactionService.get_accessible_transaction(
        db,
        transaction_id,
        user,
    )
    return TransactionRead.model_validate(transaction)


@router.patch("/{transaction_id}", response_model=TransactionRead)
async def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    user: CurrentUser,
    db: AsyncDbSession,
) -> TransactionRead:
    """Update a transaction owned by the user."""
    transaction = await TransactionService.get_accessible_transaction(
        db,
        transaction_id,
        user,
    )
    transaction = await TransactionService.update(db, transaction, user, payload)
    return TransactionRead.model_validate(transaction)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_transaction(
    transaction_id: int,
    user: CurrentUser,
    db: AsyncDbSession,
) -> None:
    """Delete a transaction owned by the user."""
    transaction = await TransactionService.get_accessible_transaction(
        db,
        transaction_id,
        user,
    )
    await TransactionService.delete(db, transaction, user)
