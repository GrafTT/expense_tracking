import asyncio
import contextlib
import json
from collections.abc import AsyncIterator
from typing import Any

import fakeredis
import pytest
from starlette.websockets import WebSocketDisconnect

from app.core.security import decode_token
from app.main import app
from app.services import event_service
from tests.helpers import create_category, create_transaction

WS_PATH = "/api/v1/ws/notifications"
RECEIVE_TIMEOUT = 3.0
SUBSCRIBE_TIMEOUT = 2.0
OPEN_TIMEOUT = 2.0


def _ws_scope(path: str, query: str) -> dict[str, Any]:
    """Build a minimal ASGI WebSocket scope for direct app invocation."""
    return {
        "type": "websocket",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "scheme": "ws",
        "path": path,
        "raw_path": path.encode(),
        "query_string": query.encode(),
        "root_path": "",
        "headers": [(b"host", b"testserver")],
        "client": ("127.0.0.1", 12345),
        "server": ("testserver", 80),
        "subprotocols": [],
    }


class _WsSession:
    """Handle a manually driven ASGI WebSocket connection."""

    def __init__(
        self,
        incoming: asyncio.Queue[dict[str, Any]],
        outgoing: asyncio.Queue[dict[str, Any]],
        task: asyncio.Task[None],
    ) -> None:
        self._incoming = incoming
        self._outgoing = outgoing
        self._task = task
        self._closed = False

    async def receive_json(self) -> dict[str, Any]:
        """Wait for one text message from the server and decode it."""
        async with asyncio.timeout(RECEIVE_TIMEOUT):
            message = await self._outgoing.get()
        if message["type"] == "websocket.close":
            self._closed = True
            raise WebSocketDisconnect(code=message.get("code", 1000))
        assert message["type"] == "websocket.send", message
        return json.loads(message["text"])

    async def close(self) -> None:
        """Tell the app about disconnection and stop its task."""
        if self._closed:
            return
        self._closed = True
        await self._incoming.put({"type": "websocket.disconnect", "code": 1000})
        if not self._task.done():
            self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task


@contextlib.asynccontextmanager
async def open_ws(path: str, query: str = "") -> AsyncIterator[_WsSession]:
    """Open an ASGI WebSocket and yield a session to interact with it."""
    incoming: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    outgoing: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    async def receive() -> dict[str, Any]:
        return await incoming.get()

    async def send(message: dict[str, Any]) -> None:
        await outgoing.put(message)

    task = asyncio.create_task(app(_ws_scope(path, query), receive, send))
    await incoming.put({"type": "websocket.connect"})
    async with asyncio.timeout(OPEN_TIMEOUT):
        first = await outgoing.get()

    if first["type"] == "websocket.close":
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
        raise WebSocketDisconnect(code=first.get("code", 1000))

    assert first["type"] == "websocket.accept", first
    session = _WsSession(incoming, outgoing, task)
    try:
        yield session
    finally:
        await session.close()


async def _wait_for_subscriptions(
    fake_redis: fakeredis.FakeRedis, *channels: str
) -> None:
    """Wait until the WebSocket handler has subscribed to its Redis channels."""
    try:
        async with asyncio.timeout(SUBSCRIBE_TIMEOUT):
            while True:
                active = set(fake_redis.pubsub_channels())
                if all(channel in active for channel in channels):
                    return
                await asyncio.sleep(0.01)
    except TimeoutError as exc:
        raise AssertionError(f"WebSocket did not subscribe to {channels}") from exc


def _token_and_user_id(headers: dict[str, str]) -> tuple[str, int]:
    """Extract the access token and user id from auth headers."""
    token = headers["Authorization"].split(" ", 1)[1]
    user_id = int(decode_token(token, "access")["sub"])
    return token, user_id


@pytest.mark.asyncio
async def test_websocket_rejects_invalid_token() -> None:
    with pytest.raises(WebSocketDisconnect):
        async with open_ws(WS_PATH, "token=garbage"):
            pass


@pytest.mark.asyncio
async def test_websocket_streams_transaction_created(
    client, auth_headers, fake_redis
) -> None:
    headers = await auth_headers("ws_events")
    token, user_id = _token_and_user_id(headers)
    category_id = await create_category(client, headers, "Food", "expense")

    async with open_ws(WS_PATH, f"token={token}") as ws:
        await _wait_for_subscriptions(
            fake_redis,
            f"user:{user_id}:events",
            f"user:{user_id}:reminders",
        )

        created = await create_transaction(
            client, headers, category_id, title="Lunch", amount="300.00"
        )

        event = await ws.receive_json()
        assert event["event"] == "transaction.created"
        assert event["data"]["id"] == created["id"]


@pytest.mark.asyncio
async def test_websocket_streams_reminders(client, auth_headers, fake_redis) -> None:
    headers = await auth_headers("ws_reminders")
    token, user_id = _token_and_user_id(headers)

    async with open_ws(WS_PATH, f"token={token}") as ws:
        await _wait_for_subscriptions(
            fake_redis,
            f"user:{user_id}:events",
            f"user:{user_id}:reminders",
        )

        await event_service.push_notification(
            user_id,
            {"event": "payment.reminder", "title": "Internet", "amount": "700.00"},
        )

        reminder = await ws.receive_json()
        assert reminder["event"] == "payment.reminder"
        assert reminder["title"] == "Internet"
