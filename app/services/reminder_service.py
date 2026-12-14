import logging
from datetime import UTC, datetime, timedelta

from redis.exceptions import RedisError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import redis_client
from app.models import RecurringPayment
from app.services.event_service import push_notification

logger = logging.getLogger(__name__)

SCHEDULE_KEY = "reminders:schedule"


def _remind_timestamp(payment: RecurringPayment) -> float:
    """Return the UTC timestamp of the reminder for the payment."""
    day = payment.next_due_date - timedelta(days=payment.remind_days_before)
    return datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp()


async def schedule(payment: RecurringPayment) -> None:
    """Add or remove a timer for the payment in Redis."""
    try:
        client = redis_client.get_redis()
        if payment.is_active:
            await client.zadd(SCHEDULE_KEY, {str(payment.id): _remind_timestamp(payment)})
        else:
            await client.zrem(SCHEDULE_KEY, str(payment.id))
    except RedisError:
        logger.warning("Redis unavailable, payment %s was not scheduled", payment.id)


async def unschedule(payment_id: int) -> None:
    """Remove the payment timer from Redis."""
    try:
        await redis_client.get_redis().zrem(SCHEDULE_KEY, str(payment_id))
    except RedisError:
        logger.warning("Redis unavailable, payment %s was not unscheduled", payment_id)


async def sync_all(db: AsyncSession) -> int:
    """Re-create timers for all active payments and return their count."""
    result = await db.execute(select(RecurringPayment).where(RecurringPayment.is_active.is_(True)))
    payments = result.scalars().all()
    count = 0
    for payment in payments:
        await schedule(payment)
        count += 1
    return count


async def process_due(db: AsyncSession, now: datetime) -> int:
    """Fire reminders for due payments and return how many were fired."""
    client = redis_client.get_redis()
    fired = 0
    due_ids = await client.zrangebyscore(SCHEDULE_KEY, "-inf", now.timestamp())
    for raw_id in due_ids:
        if not await client.zrem(SCHEDULE_KEY, raw_id):
            continue

        payment = await db.get(RecurringPayment, int(raw_id))
        if payment is None or not payment.is_active:
            continue

        await push_notification(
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
