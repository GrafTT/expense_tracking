import json
import logging
from datetime import UTC, datetime
from typing import Any

from redis.exceptions import RedisError

from app.core import redis_client

logger = logging.getLogger(__name__)

NOTIFICATIONS_LIMIT = 100


def _dumps(data: dict[str, Any]) -> str:
    """Serialize payload to JSON."""
    return json.dumps(data, default=str, ensure_ascii=False)


async def publish_event(user_id: int, event: str, data: dict[str, Any]) -> None:
    """Publish a user event to Redis pub/sub; failures never break the API."""
    message = {
        "event": event,
        "data": data,
        "created_at": datetime.now(UTC).isoformat(),
    }
    try:
        client = redis_client.get_redis()
        await client.publish(f"user:{user_id}:events", _dumps(message))
    except RedisError:
        logger.warning("Redis unavailable, event %s was not published", event)


async def push_notification(user_id: int, payload: dict[str, Any]) -> None:
    """Store a notification and publish it to the reminders channel."""
    payload = {**payload, "created_at": datetime.now(UTC).isoformat()}
    key = f"notifications:{user_id}"
    try:
        client = redis_client.get_redis()
        await client.lpush(key, _dumps(payload))
        await client.ltrim(key, 0, NOTIFICATIONS_LIMIT - 1)
        await client.publish(f"user:{user_id}:reminders", _dumps(payload))
    except RedisError:
        logger.warning("Redis unavailable, notification for user %s not stored", user_id)


async def read_notifications(user_id: int) -> list[dict[str, Any]]:
    """Return stored notifications, newest first."""
    try:
        raw = await redis_client.get_redis().lrange(f"notifications:{user_id}", 0, -1)
    except RedisError:
        logger.warning("Redis unavailable while reading notifications")
        return []
    return [json.loads(item) for item in raw]


async def clear_notifications(user_id: int) -> None:
    """Delete all stored notifications of a user."""
    try:
        await redis_client.get_redis().delete(f"notifications:{user_id}")
    except RedisError:
        logger.warning("Redis unavailable while clearing notifications")
