from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Category, TransactionType, User
from app.schemas.category import CategoryCreate, CategoryUpdate


class CategoryService:
    """Business logic for transaction categories."""

    @staticmethod
    def get_owned_category(
        db: Session,
        category_id: int,
        user: User,
    ) -> Category:
        """Return a category owned by the user or raise 404."""
        category = db.scalar(
            select(Category).where(
                Category.id == category_id,
                Category.user_id == user.id,
            )
        )

        if category is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Category not found",
            )

        return category

    @staticmethod
    def create(db: Session, user: User, payload: CategoryCreate) -> Category:
        """Create a category for the current user."""
        exists = db.scalar(
            select(Category).where(
                Category.user_id == user.id,
                Category.name == payload.name.strip(),
                Category.type == payload.type,
            )
        )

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
        db.commit()
        db.refresh(category)
        return category

    @staticmethod
    def list_categories(
        db: Session,
        user: User,
        category_type: TransactionType | None,
        page: int,
        size: int,
    ) -> tuple[list[Category], int]:
        """Return paginated categories with an optional type filter."""
        statement = select(Category).where(Category.user_id == user.id)

        if category_type is not None:
            statement = statement.where(Category.type == category_type)

        total = db.scalar(
            select(func.count()).select_from(statement.subquery())
        ) or 0

        categories = list(
            db.scalars(
                statement.order_by(Category.name).limit(size).offset(
                    (page - 1) * size
                )
            )
        )

        return categories, total

    @staticmethod
    def update(
        db: Session,
        category: Category,
        payload: CategoryUpdate,
    ) -> Category:
        """Update category name and/or type."""
        if payload.name is not None:
            category.name = payload.name.strip()

        if payload.type is not None:
            category.type = payload.type

        db.commit()
        db.refresh(category)
        return category

    @staticmethod
    def delete(db: Session, category: Category) -> None:
        """Delete a category if it has no transactions."""
        if category.transactions:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Category has transactions and cannot be deleted",
            )

        db.delete(category)
        db.commit()
