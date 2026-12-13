from datetime import date, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RecurringPayment, Transaction, User
from app.schemas.recurring import RecurringCreate, RecurringUpdate
from app.services import reminder_service
from app.services.event_service import publish_event
from app.services.transaction_service import TransactionService
from app.utils.dates import next_due_date


class RecurringService:
    """Business logic for recurring payments."""

    @staticmethod
    def get_owned(db: Session, payment_id: int, user: User) -> RecurringPayment:
        """Return a payment owned by the user or raise 404."""
        payment = db.scalar(
            select(RecurringPayment).where(
                RecurringPayment.id == payment_id,
                RecurringPayment.user_id == user.id,
            )
        )
        if payment is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Recurring payment not found",
            )
        return payment

    @staticmethod
    def create(db: Session, user: User, payload: RecurringCreate) -> RecurringPayment:
        """Create a recurring payment and schedule its reminder."""
        TransactionService._get_category(db, payload.category_id, user, payload.type)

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
        db.commit()
        db.refresh(payment)

        reminder_service.schedule(payment)
        return payment

    @staticmethod
    def list_payments(
        db: Session, user: User, is_active: bool | None
    ) -> list[RecurringPayment]:
        """Return the user's payments ordered by due date."""
        statement = select(RecurringPayment).where(RecurringPayment.user_id == user.id)
        if is_active is not None:
            statement = statement.where(RecurringPayment.is_active == is_active)
        return list(db.scalars(statement.order_by(RecurringPayment.next_due_date)))

    @staticmethod
    def upcoming(db: Session, user: User, days: int) -> list[RecurringPayment]:
        """Return active payments due within the next N days."""
        limit = date.today() + timedelta(days=days)
        return list(
            db.scalars(
                select(RecurringPayment)
                .where(
                    RecurringPayment.user_id == user.id,
                    RecurringPayment.is_active.is_(True),
                    RecurringPayment.next_due_date <= limit,
                )
                .order_by(RecurringPayment.next_due_date)
            )
        )

    @staticmethod
    def update(
        db: Session,
        payment: RecurringPayment,
        user: User,
        payload: RecurringUpdate,
    ) -> RecurringPayment:
        """Update a payment and reschedule its reminder."""
        data = payload.model_dump(exclude_unset=True)

        if "category_id" in data or "type" in data:
            TransactionService._get_category(
                db,
                data.get("category_id", payment.category_id),
                user,
                data.get("type", payment.type),
            )

        for field, value in data.items():
            setattr(payment, field, value)

        db.commit()
        db.refresh(payment)
        reminder_service.schedule(payment)
        return payment

    @staticmethod
    def delete(db: Session, payment: RecurringPayment) -> None:
        """Delete a payment and its timer."""
        payment_id = payment.id
        db.delete(payment)
        db.commit()
        reminder_service.unschedule(payment_id)

    @staticmethod
    def pay(
        db: Session, payment: RecurringPayment, user: User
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
        db.commit()
        db.refresh(transaction)
        db.refresh(payment)

        reminder_service.schedule(payment)
        publish_event(
            user.id,
            "transaction.created",
            {"id": transaction.id, "source": "recurring", "amount": str(transaction.amount)},
        )
        return transaction, payment
