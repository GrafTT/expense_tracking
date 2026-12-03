from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, status

from app.core.dependencies import CurrentUser, DbSession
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
def create_transaction(
    payload: TransactionCreate,
    user: CurrentUser,
    db: DbSession,
) -> TransactionRead:
    """Create an income or expense transaction."""
    transaction = TransactionService.create(db, user, payload)
    return TransactionRead.model_validate(transaction)


@router.get("", response_model=PaginatedResponse)
def list_transactions(
  user: CurrentUser,
  db: DbSession,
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

    transactions, total = TransactionService.list_transactions(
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
def get_transaction(
    transaction_id: int,
    user: CurrentUser,
    db: DbSession,
) -> TransactionRead:
    """Return one accessible transaction."""
    transaction = TransactionService.get_accessible_transaction(
        db,
        transaction_id,
        user,
    )
    return TransactionRead.model_validate(transaction)


@router.patch("/{transaction_id}", response_model=TransactionRead)
def update_transaction(
    transaction_id: int,
    payload: TransactionUpdate,
    user: CurrentUser,
    db: DbSession,
) -> TransactionRead:
    """Update a transaction owned by the user."""
    transaction = TransactionService.get_accessible_transaction(
        db,
        transaction_id,
        user,
    )
    transaction = TransactionService.update(db, transaction, user, payload)
    return TransactionRead.model_validate(transaction)


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(
    transaction_id: int,
    user: CurrentUser,
    db: DbSession,
) -> None:
    """Delete a transaction owned by the user."""
    transaction = TransactionService.get_accessible_transaction(
        db,
        transaction_id,
        user,
    )
    TransactionService.delete(db, transaction, user)
