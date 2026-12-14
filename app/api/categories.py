from typing import Annotated

from fastapi import APIRouter, Query, status

from app.core.dependencies import AsyncDbSession, CurrentUser
from app.models import TransactionType
from app.schemas.category import CategoryCreate, CategoryRead, CategoryUpdate
from app.schemas.common import PaginatedResponse
from app.services.category_service import CategoryService

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.post("", response_model=CategoryRead, status_code=status.HTTP_201_CREATED)
async def create_category(
    payload: CategoryCreate,
    user: CurrentUser,
    db: AsyncDbSession,
) -> CategoryRead:
    """Create a category for the authenticated user."""
    category = await CategoryService.create(db, user, payload)
    return CategoryRead.model_validate(category)


@router.get("", response_model=PaginatedResponse)
async def list_categories(
    user: CurrentUser,
    db: AsyncDbSession,
    type: Annotated[TransactionType | None, Query()] = None,
    page: Annotated[int, Query(ge=1)] = 1,
    size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> PaginatedResponse:
    """List the user's categories."""
    categories, total = await CategoryService.list_categories(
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
async def get_category(
    category_id: int,
    user: CurrentUser,
    db: AsyncDbSession,
) -> CategoryRead:
    """Return one category owned by the user."""
    category = await CategoryService.get_owned_category(db, category_id, user)
    return CategoryRead.model_validate(category)


@router.patch("/{category_id}", response_model=CategoryRead)
async def update_category(
    category_id: int,
    payload: CategoryUpdate,
    user: CurrentUser,
    db: AsyncDbSession,
) -> CategoryRead:
    """Update a category owned by the user."""
    category = await CategoryService.get_owned_category(db, category_id, user)
    category = await CategoryService.update(db, category, payload)
    return CategoryRead.model_validate(category)


@router.delete("/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: int,
    user: CurrentUser,
    db: AsyncDbSession,
) -> None:
    """Delete a category owned by the user."""
    category = await CategoryService.get_owned_category(db, category_id, user)
    await CategoryService.delete(db, category)
