import asyncio
import weakref

import redis.asyncio as aioredis

from app.core.config import get_settings

_clients: "weakref.WeakKeyDictionary[asyncio.AbstractEventLoop, aioredis.Redis]" = (
    weakref.WeakKeyDictionary()
)


def get_redis() -> aioredis.Redis:
    """Return an async Redis client bound to the current event loop.

    Each event loop gets its own client: async connections cannot be shared
    across loops, and in tests different tests may run on different loops.
    """
    loop = asyncio.get_running_loop()
    client = _clients.get(loop)
    if client is None:
        client = aioredis.from_url(get_settings().redis_url, decode_responses=True)
        _clients[loop] = client
    return client
