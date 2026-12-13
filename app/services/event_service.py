import json
import logging
from datetime import datetime, timezone
from typing import Any

from redis.exceptions import RedisError

from app.core import redis_client

logger = logging.getLogger(__name__)

NOTIFICATIONS_LIMIT = 100


def _dumps(data: dict[str, Any]) -> str:
    return json.dumps(data, default=str, ensure_ascii=False)


def publish_event(user_id: int, event: str, data: dict[str, Any]) -> None:
    """Publish a user event to Redis pub/sub; failures never break the API."""
    message = {
        "event": event,
        "data": data,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        redis_client.get_redis().publish(f"user:{user_id}:events", _dumps(message))
    except RedisError:
        logger.warning("Redis unavailable, event %s was not published", event)


def push_notification(user_id: int, payload: dict[str, Any]) -> None:
    """Store a notification and publish it to the reminders channel."""
    payload = {**payload, "created_at": datetime.now(timezone.utc).isoformat()}
    key = f"notifications:{user_id}"
    client = redis_client.get_redis()
    client.lpush(key, _dumps(payload))
    client.ltrim(key, 0, NOTIFICATIONS_LIMIT - 1)
    client.publish(f"user:{user_id}:reminders", _dumps(payload))


def read_notifications(user_id: int) -> list[dict[str, Any]]:
    """Return stored notifications, newest first."""
    try:
        raw = redis_client.get_redis().lrange(f"notifications:{user_id}", 0, -1)
    except RedisError:
        logger.warning("Redis unavailable while reading notifications")
        return []
    return [json.loads(item) for item in raw]


def clear_notifications(user_id: int) -> None:
    """Delete all stored notifications of a user."""
    try:
        redis_client.get_redis().delete(f"notifications:{user_id}")
    except RedisError:
        logger.warning("Redis unavailable while clearing notifications")
