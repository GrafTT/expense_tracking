from datetime import date, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import RecurringPayment, Transaction, User
from app.schemas.recurring import RecurringCreate, RecurringUpdate
from app.services import reminder_service
from app.services.event_service import publish_event
from app.services.transaction_service import TransactionService
from app.utils.dates import next_due_date


class RecurringService:
    """Business logic for recurring payments."""

    @staticmethod
    async def get_owned(db: AsyncSession, payment_id: int, user: User) -> RecurringPayment:
        """Return a payment owned by the user or raise 404."""
        result = await db.execute(
            select(RecurringPayment).where(
                RecurringPayment.id == payment_id,
                RecurringPayment.user_id == user.id,
            )
        )
        payment = result.scalar_one_or_none()
        if payment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recurring payment not found",
            )
        return payment

    @staticmethod
    async def create(db: AsyncSession, user: User, payload: RecurringCreate) -> RecurringPayment:
        """Create a recurring payment and schedule its reminder."""
        await TransactionService._get_category(db, payload.category_id, user, payload.type)

        payment = RecurringPayment(
            title=payload.title.strip(),
            amount=payload.amount,
            type=payload.type,
            frequency=payload.frequency,
            next_due_date=payload.next_due_date,
            remind_days_before=payload.remind_days_before,
            category_id=payload.category_id,
            user_id=user.id,
        )
        db.add(payment)
        await db.commit()
        await db.refresh(payment)

        await reminder_service.schedule(payment)
        return payment

    @staticmethod
    async def list_payments(
        db: AsyncSession, user: User, is_active: bool | None
    ) -> list[RecurringPayment]:
        """Return the user's payments ordered by due date."""
        statement = select(RecurringPayment).where(RecurringPayment.user_id == user.id)
        if is_active is not None:
            statement = statement.where(RecurringPayment.is_active == is_active)
        result = await db.scalars(statement.order_by(RecurringPayment.next_due_date))
        return list(result.all())

    @staticmethod
    async def upcoming(db: AsyncSession, user: User, days: int) -> list[RecurringPayment]:
        """Return active payments due within the next N days."""
        limit = date.today() + timedelta(days=days)
        result = await db.scalars(
            select(RecurringPayment)
            .where(
                RecurringPayment.user_id == user.id,
                RecurringPayment.is_active.is_(True),
                RecurringPayment.next_due_date <= limit,
            )
            .order_by(RecurringPayment.next_due_date)
        )
        return list(result.all())

    @staticmethod
    async def update(
        db: AsyncSession,
        payment: RecurringPayment,
        user: User,
        payload: RecurringUpdate,
    ) -> RecurringPayment:
        """Update a payment and reschedule its reminder."""
        data = payload.model_dump(exclude_unset=True)

        if "category_id" in data or "type" in data:
            await TransactionService._get_category(
                db,
                data.get("category_id", payment.category_id),
                user,
                data.get("type", payment.type),
            )

        for field, value in data.items():
            setattr(payment, field, value)

        await db.commit()
        await db.refresh(payment)
        await reminder_service.schedule(payment)
        return payment

    @staticmethod
    async def delete(db: AsyncSession, payment: RecurringPayment) -> None:
        """Delete a payment and its timer."""
        payment_id = payment.id
        await db.delete(payment)
        await db.commit()
        await reminder_service.unschedule(payment_id)

    @staticmethod
    async def pay(
        db: AsyncSession, payment: RecurringPayment, user: User
    ) -> tuple[Transaction, RecurringPayment]:
        """Record the payment as a transaction and move to the next period."""
        if not payment.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Recurring payment is inactive",
            )

        transaction = Transaction(
            title=payment.title,
            type=payment.type,
            amount=payment.amount,
            transaction_date=payment.next_due_date,
            category_id=payment.category_id,
            user_id=user.id,
        )
        payment.next_due_date = next_due_date(payment.next_due_date, payment.frequency)

        db.add(transaction)
        await db.commit()
        await db.refresh(transaction)
        await db.refresh(payment)

        await reminder_service.schedule(payment)
        await publish_event(
            user.id,
            "transaction.created",
            {"id": transaction.id, "source": "recurring", "amount": str(transaction.amount)},
        )
        return transaction, payment
