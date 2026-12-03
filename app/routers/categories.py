from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import CurrentUser, DbSession
from app.models import TransactionType
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate
from app.schemas.common import PaginatedResponse
from app.services.category_service import CategoryService

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
def create_category(
    payload: CategoryCreate,
    user: CurrentUser,
    db: DbSession,
) -> CategoryRead:
    """Create a category for the authenticated user."""
    category = CategoryService.create(db, user, payload)
    return CategoryRead.model_validate(category)


@router.get("", response_model=PaginatedResponse)
def list_categories(
    user: CurrentUser,
    db: DbSession,
    type: Annotated[TransactionType | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedResponse:
    """List the user's categories."""
    categories, total = CategoryService.list_categories(
        db,
        user,
        type,
        page,
        size,
    )

    return PaginatedResponse(
        items=[CategoryRead.model_validate(item) for item in categories],
        total=total,
        page=page,
        size=size,
        pages=(total + size - 1) // size,
    )


@router.get("/{category_id}", response_model=CategoryRead)
def get_category(
    category_id: int,
    user: CurrentUser,
    db: DbSession,
) -> CategoryRead:
    """Return one category owned by the user."""
    category = CategoryService.get_owned_category(db, category_id, user)
    return CategoryRead.model_validate(category)


@router.patch("/{category_id}", response_model=CategoryRead)
def update_category(
    category_id: int,
    payload: CategoryUpdate,
    user: CurrentUser,
    db: DbSession,
) -> CategoryRead:
    """Update a category owned by the user."""
    category = CategoryService.get_owned_category(db, category_id, user)
    category = CategoryService.update(db, category, payload)
    return CategoryRead.model_validate(category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(
    category_id: int,
    user: CurrentUser,
    db: DbSession,
) -> None:
    """Delete a category owned by the user."""
    category = CategoryService.get_owned_category(db, category_id, user)
    CategoryService.delete(db, category)
