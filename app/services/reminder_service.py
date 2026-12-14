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
    day = payment.next_due_date - timedelta(days=payment.remind_days_before)
    return datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp()


def schedule(payment: RecurringPayment) -> None:
    try:
        client = redis_client.get_redis()
        if payment.is_active:
            client.zadd(SCHEDULE_KEY, {str(payment.id): _remind_timestamp(payment)})
        else:
            client.zrem(SCHEDULE_KEY, str(payment.id))
    except RedisError:
        logger.warning("Redis unavailable, payment %s was not scheduled", payment.id)


def unschedule(payment_id: int) -> None:
    try:
        redis_client.get_redis().zrem(SCHEDULE_KEY, str(payment_id))
    except RedisError:
        logger.warning("Redis unavailable, payment %s was not unscheduled", payment_id)


async def sync_all(db: AsyncSession) -> int:
    result = await db.execute(
        select(RecurringPayment).where(RecurringPayment.is_active.is_(True))
    )
    payments = result.scalars().all()
    count = 0
    for payment in payments:
        schedule(payment)          # sync redis — без await
        count += 1
    return count


async def process_due(db: AsyncSession, now: datetime) -> int:
    client = redis_client.get_redis()
    fired = 0

    for raw_id in client.zrangebyscore(SCHEDULE_KEY, "-inf", now.timestamp()):
        if not client.zrem(SCHEDULE_KEY, raw_id):
            continue

        payment = await db.get(RecurringPayment, int(raw_id))
        if payment is None or not payment.is_active:
            continue

        push_notification(         # sync — без await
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
