from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category, GroupMember, Transaction, User
from app.schemas.transaction import (
    TransactionCreate,
    TransactionFilters,
    TransactionUpdate,
)
from app.services.event_service import publish_event


class TransactionService:
    """Business logic for financial transactions."""

    @staticmethod
    async def _get_category(
        db: AsyncSession,
        category_id: int,
        user: User,
        transaction_type: object,
    ) -> Category:
        """Return a user's category matching the transaction type."""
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

        if category.type != transaction_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Category type does not match transaction type",
            )

        return category

    @staticmethod
    async def _validate_group_access(
        db: AsyncSession,
        group_id: int | None,
        user: User,
    ) -> None:
        """Ensure the user can add a transaction to the group."""
        if group_id is None:
            return

        result = await db.execute(
            select(GroupMember).where(
                GroupMember.group_id == group_id,
                GroupMember.user_id == user.id,
            )
        )
        membership = result.scalar_one_or_none()

        if membership is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not a member of this group",
            )

    @staticmethod
    async def get_accessible_transaction(
        db: AsyncSession,
        transaction_id: int,
        user: User,
    ) -> Transaction:
        """Return a transaction available to the user."""
        membership_group_ids = select(GroupMember.group_id).where(GroupMember.user_id == user.id)

        result = await db.execute(
            select(Transaction).where(
                Transaction.id == transaction_id,
                (Transaction.user_id == user.id) | (Transaction.group_id.in_(membership_group_ids)),
            )
        )
        transaction = result.scalar_one_or_none()

        if transaction is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Transaction not found",
            )

        return transaction

    @staticmethod
    async def create(
        db: AsyncSession,
        user: User,
        payload: TransactionCreate,
    ) -> Transaction:
        """Create an income or expense transaction."""
        category = await TransactionService._get_category(
            db,
            payload.category_id,
            user,
            payload.type,
        )
        await TransactionService._validate_group_access(db, payload.group_id, user)

        transaction = Transaction(
            title=payload.title.strip(),
            description=payload.description,
            type=payload.type,
            amount=payload.amount,
            transaction_date=payload.transaction_date,
            category_id=category.id,
            user_id=user.id,
            group_id=payload.group_id,
        )

        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)
        await publish_event(
            user.id,
            "transaction.created",
            {"id": transaction.id, "amount": str(transaction.amount)},
        )
        return transaction

    @staticmethod
    async def list_transactions(
        db: AsyncSession,
        user: User,
        filters: TransactionFilters,
        page: int,
        size: int,
    ) -> tuple[list[Transaction], int]:
        """Return accessible transactions with filters, sorting and pagination."""
        if filters.date_from and filters.date_to and filters.date_from > filters.date_to:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="date_from must be earlier than or equal to date_to",
            )
        membership_group_ids = select(GroupMember.group_id).where(GroupMember.user_id == user.id)

        statement = select(Transaction).where(
            (Transaction.user_id == user.id) | (Transaction.group_id.in_(membership_group_ids))
        )

        if filters.type is not None:
            statement = statement.where(Transaction.type == filters.type)

        if filters.category_id is not None:
            statement = statement.where(Transaction.category_id == filters.category_id)

        if filters.date_from is not None:
            statement = statement.where(Transaction.transaction_date >= filters.date_from)

        if filters.date_to is not None:
            statement = statement.where(Transaction.transaction_date <= filters.date_to)

        if filters.search:
            statement = statement.where(Transaction.title.ilike(f"%{filters.search}%"))

        total_result = await db.execute(select(func.count()).select_from(statement.subquery()))
        total = total_result.scalar_one() or 0

        sort_column = {
            "date": Transaction.transaction_date,
            "amount": Transaction.amount,
            "category": Category.name,
        }[filters.sort_by]

        statement = statement.join(
            Category,
            Transaction.category_id == Category.id,
        ).order_by(sort_column.asc() if filters.sort_order == "asc" else sort_column.desc())

        transactions_result = await db.scalars(statement.limit(size).offset((page - 1) * size))
        transactions = list(transactions_result.all())

        return transactions, total

    @staticmethod
    async def update(
        db: AsyncSession,
        transaction: Transaction,
        user: User,
        payload: TransactionUpdate,
    ) -> Transaction:
        """Update a transaction if the current user owns it."""
        if transaction.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can update only your own transactions",
            )

        update_data = payload.model_dump(exclude_unset=True)

        if "category_id" in update_data or "type" in update_data:
            transaction_type = update_data.get("type", transaction.type)
            category_id = update_data.get("category_id", transaction.category_id)

            await TransactionService._get_category(
                db,
                category_id,
                user,
                transaction_type,
            )

        if "group_id" in update_data:
            await TransactionService._validate_group_access(
                db,
                update_data["group_id"],
                user,
            )

        for field, value in update_data.items():
            setattr(transaction, field, value)

        await db.commit()
        await db.refresh(transaction)
        await publish_event(user.id, "transaction.updated", {"id": transaction.id})
        return transaction

    @staticmethod
    async def delete(
        db: AsyncSession,
        transaction: Transaction,
        user: User,
    ) -> None:
        """Delete a transaction if the current user owns it."""
        transaction_id = transaction.id
        if transaction.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can delete only your own transactions",
            )

        await db.delete(transaction)
        await db.commit()
        await publish_event(user.id, "transaction.deleted", {"id": transaction_id})
