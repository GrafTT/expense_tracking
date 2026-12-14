from fastapi import HTTPException, status
from sqlalchemy import exists, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category, Transaction, TransactionType, User
from app.schemas.category import CategoryCreate, CategoryUpdate


class CategoryService:
    """Business logic for transaction categories."""

    @staticmethod
    async def get_owned_category(
        db: AsyncSession,
        category_id: int,
        user: User,
    ) -> Category:
        """Return a category owned by the user or raise 404."""
        result = await db.execute(
            select(Category).where(
                Category.id == category_id,
                Category.user_id == user.id,
            )
        )
        category = result.scalar_one_or_none()

        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found",
            )

        return category

    @staticmethod
    async def _has_transactions(db: AsyncSession, category_id: int) -> bool:
        """Return True if the category is used by at least one transaction."""
        result = await db.scalar(select(exists().where(Transaction.category_id == category_id)))
        return bool(result)

    @staticmethod
    async def create(db: AsyncSession, user: User, payload: CategoryCreate) -> Category:
        """Create a category for the current user."""
        stmt = select(Category).where(
            Category.user_id == user.id,
            Category.name == payload.name.strip(),
            Category.type == payload.type,
        )
        result = await db.execute(stmt)
        exists = result.scalar_one_or_none()

        if exists is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Category with this name and type already exists",
            )

        category = Category(
            name=payload.name.strip(),
            type=payload.type,
            user_id=user.id,
        )

        db.add(category)
        await db.commit()
        await db.refresh(category)
        return category

    @staticmethod
    async def list_categories(
        db: AsyncSession,
        user: User,
        category_type: TransactionType | None,
        page: int,
        size: int,
    ) -> tuple[list[Category], int]:
        """Return paginated categories with an optional type filter."""
        statement = select(Category).where(Category.user_id == user.id)

        if category_type is not None:
            statement = statement.where(Category.type == category_type)

        total_result = await db.execute(select(func.count()).select_from(statement.subquery()))
        total = total_result.scalar_one() or 0

        categories_result = await db.scalars(
            statement.order_by(Category.name).limit(size).offset((page - 1) * size)
        )
        categories = list(categories_result.all())

        return categories, total

    @staticmethod
    async def update(
        db: AsyncSession,
        category: Category,
        payload: CategoryUpdate,
    ) -> Category:
        """Update category name and/or type, keeping data consistent."""
        new_name = payload.name.strip() if payload.name is not None else category.name
        new_type = payload.type if payload.type is not None else category.type

        stmt_dup = select(Category.id).where(
            Category.user_id == category.user_id,
            Category.name == new_name,
            Category.type == new_type,
            Category.id != category.id,
        )
        result_dup = await db.execute(stmt_dup)
        duplicate = result_dup.scalar_one_or_none()
        if duplicate is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Category with this name and type already exists",
            )

        has_transactions = await CategoryService._has_transactions(db, category.id)
        if new_type != category.type and has_transactions:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot change the type of a category that has transactions",
            )

        category.name = new_name
        category.type = new_type
        await db.commit()
        await db.refresh(category)
        return category

    @staticmethod
    async def delete(db: AsyncSession, category: Category) -> None:
        """Delete a category if it has no transactions."""
        if await CategoryService._has_transactions(db, category.id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Category has transactions and cannot be deleted",
            )

        await db.delete(category)
        await db.commit()
