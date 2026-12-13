import logging
from datetime import datetime, timedelta, timezone

from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import redis_client
from app.models import RecurringPayment
from app.services.event_service import push_notification

logger = logging.getLogger(__name__)

SCHEDULE_KEY = "reminders:schedule"


def _remind_timestamp(payment: RecurringPayment) -> float:
    """Return the UTC timestamp at which a reminder should fire."""
    day = payment.next_due_date - timedelta(days=payment.remind_days_before)
    return datetime(day.year, day.month, day.day, tzinfo=timezone.utc).timestamp()


def schedule(payment: RecurringPayment) -> None:
    """Put an active payment into the timer set, or remove an inactive one."""
    try:
        client = redis_client.get_redis()
        if payment.is_active:
            client.zadd(SCHEDULE_KEY, {str(payment.id): _remind_timestamp(payment)})
        else:
            client.zrem(SCHEDULE_KEY, str(payment.id))
    except RedisError:
        logger.warning("Redis unavailable, payment %s was not scheduled", payment.id)


def unschedule(payment_id: int) -> None:
    """Remove a payment from the timer set."""
    try:
        redis_client.get_redis().zrem(SCHEDULE_KEY, str(payment_id))
    except RedisError:
        logger.warning("Redis unavailable, payment %s was not unscheduled", payment_id)


def sync_all(db: Session) -> int:
    """Rebuild timers for all active payments (safe to run repeatedly)."""
    payments = db.scalars(
        select(RecurringPayment).where(RecurringPayment.is_active.is_(True))
    )
    count = 0
    for payment in payments:
        schedule(payment)
        count += 1
    return count


def process_due(db: Session, now: datetime) -> int:
    """Fire reminders whose timers have expired and return their count."""
    client = redis_client.get_redis()
    fired = 0

    for raw_id in client.zrangebyscore(SCHEDULE_KEY, "-inf", now.timestamp()):
        # ZREM returns 1 only for the worker that claimed the timer.
        if not client.zrem(SCHEDULE_KEY, raw_id):
            continue

        payment = db.get(RecurringPayment, int(raw_id))
        if payment is None or not payment.is_active:
            continue

        push_notification(
            payment.user_id,
            {
                "event": "payment.reminder",
                "payment_id": payment.id,
                "title": payment.title,
                "amount": str(payment.amount),
                "due_date": payment.next_due_date.isoformat(),
            },
        )
        fired += 1

    return fired
