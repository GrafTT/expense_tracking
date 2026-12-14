from datetime import date
from decimal import Decimal

from sqlalchemy import Select, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Category, Transaction, TransactionType
from app.schemas.analytics import (
    CategoryStat,
    ChartData,
    PeriodStat,
    SummaryRead,
)

ZERO = Decimal("0.00")


class AnalyticsService:
    """Aggregation queries for personal and group analytics."""

    @staticmethod
    def _apply_scope(
        statement: Select,
        user_id: int | None,
        group_id: int | None,
        date_from: date | None,
        date_to: date | None,
    ) -> Select:
        """Restrict a statement by owner/group and date range."""
        if group_id is not None:
            statement = statement.where(Transaction.group_id == group_id)
        elif user_id is not None:
            statement = statement.where(Transaction.user_id == user_id)

        if date_from is not None:
            statement = statement.where(Transaction.transaction_date >= date_from)

        if date_to is not None:
            statement = statement.where(Transaction.transaction_date <= date_to)

        return statement

    @staticmethod
    async def summary(
        db: AsyncSession,
        user_id: int | None,
        group_id: int | None,
        date_from: date | None,
        date_to: date | None,
    ) -> SummaryRead:
        """Return total income, total expense and balance."""
        income = func.coalesce(
            func.sum(
                case(
                    (Transaction.type == TransactionType.INCOME, Transaction.amount),
                    else_=0,
                )
            ),
            0,
        )
        expense = func.coalesce(
            func.sum(
                case(
                    (Transaction.type == TransactionType.EXPENSE, Transaction.amount),
                    else_=0,
                )
            ),
            0,
        )

        statement = AnalyticsService._apply_scope(
            select(income, expense),
            user_id,
            group_id,
            date_from,
            date_to,
        )

        result = await db.execute(statement)
        total_income, total_expense = result.one()

        return SummaryRead(
            total_income=total_income,
            total_expense=total_expense,
            balance=total_income - total_expense,
            date_from=date_from,
            date_to=date_to,
        )

    @staticmethod
    async def by_category(
        db: AsyncSession,
        user_id: int | None,
        group_id: int | None,
        transaction_type: TransactionType,
        date_from: date | None,
        date_to: date | None,
    ) -> list[CategoryStat]:
        """Return totals and percentages grouped by category."""
        total_sum = func.sum(Transaction.amount)

        statement = (
            select(Category.id, Category.name, total_sum)
            .select_from(Transaction)
            .join(Category, Category.id == Transaction.category_id)
            .where(Transaction.type == transaction_type)
            .group_by(Category.id, Category.name)
            .order_by(total_sum.desc())
        )
        statement = AnalyticsService._apply_scope(
            statement,
            user_id,
            group_id,
            date_from,
            date_to,
        )

        result = await db.execute(statement)
        rows = result.all()
        grand_total = sum((row[2] for row in rows), ZERO)

        return [
            CategoryStat(
                category_id=row[0],
                category_name=row[1],
                total=row[2],
                percent=(
                    (row[2] / grand_total * 100).quantize(Decimal("0.01")) if grand_total else ZERO
                ),
            )
            for row in rows
        ]

    @staticmethod
    async def by_period(
        db: AsyncSession,
        user_id: int | None,
        group_id: int | None,
        group_by: str,
        date_from: date | None,
        date_to: date | None,
    ) -> list[PeriodStat]:
        """Return income and expense grouped by day, week or month."""
        bucket = func.date_trunc(group_by, Transaction.transaction_date)

        income = func.coalesce(
            func.sum(
                case(
                    (Transaction.type == TransactionType.INCOME, Transaction.amount),
                    else_=0,
                )
            ),
            0,
        )
        expense = func.coalesce(
            func.sum(
                case(
                    (Transaction.type == TransactionType.EXPENSE, Transaction.amount),
                    else_=0,
                )
            ),
            0,
        )

        statement = select(bucket, income, expense).group_by(bucket).order_by(bucket)
        statement = AnalyticsService._apply_scope(
            statement,
            user_id,
            group_id,
            date_from,
            date_to,
        )

        result = await db.execute(statement)
        return [
            PeriodStat(period=row[0].date(), income=row[1], expense=row[2]) for row in result.all()
        ]

    @staticmethod
    async def chart(
        db: AsyncSession,
        user_id: int | None,
        group_id: int | None,
        transaction_type: TransactionType,
        date_from: date | None,
        date_to: date | None,
    ) -> ChartData:
        """Return pie-chart labels and values."""
        stats = await AnalyticsService.by_category(
            db,
            user_id,
            group_id,
            transaction_type,
            date_from,
            date_to,
        )

        return ChartData(
            type=transaction_type,
            labels=[item.category_name for item in stats],
            values=[item.total for item in stats],
        )
