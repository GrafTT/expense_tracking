import asyncio
import contextlib

import pytest
from starlette.websockets import WebSocketDisconnect

from app.main import app


async def connect_ws(path: str, query: str = "") -> None:
    """Open an ASGI WebSocket; raise WebSocketDisconnect if rejected."""
    incoming: asyncio.Queue[dict] = asyncio.Queue()
    outgoing: asyncio.Queue[dict] = asyncio.Queue()

    scope = {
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

    async def receive() -> dict:
        return await incoming.get()

    async def send(message: dict) -> None:
        await outgoing.put(message)

    task = asyncio.create_task(app(scope, receive, send))
    await incoming.put({"type": "websocket.connect"})
    message = await asyncio.wait_for(outgoing.get(), timeout=2)

    if message["type"] == "websocket.close":
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task
        raise WebSocketDisconnect(code=message.get("code", 1000))


@pytest.mark.asyncio
async def test_websocket_rejects_invalid_token() -> None:
    with pytest.raises(WebSocketDisconnect):
        await connect_ws("/api/v1/ws/notifications", "token=garbage")
