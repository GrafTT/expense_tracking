import redis.asyncio as aioredis
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect
from jwt import InvalidTokenError

from app.core.config import get_settings
from app.core.security import decode_token

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/notifications")
async def notifications_ws(websocket: WebSocket, token: str = Query(...)) -> None:
    """Stream user events and reminders from Redis pub/sub."""
    try:
        user_id = int(decode_token(token, "access")["sub"])
    except (InvalidTokenError, ValueError):
        await websocket.close(code=1008)
        return

    await websocket.accept()
    client = aioredis.from_url(get_settings().redis_url, decode_responses=True)

    try:
        async with client.pubsub() as pubsub:
            await pubsub.subscribe(
                f"user:{user_id}:events", f"user:{user_id}:reminders"
            )
            async for message in pubsub.listen():
                if message["type"] == "message":
                    await websocket.send_text(message["data"])
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        await client.aclose()
