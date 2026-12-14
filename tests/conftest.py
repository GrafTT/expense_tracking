"""Shared pytest fixtures: isolated test database, fake Redis, async API client."""

import os
from collections.abc import AsyncIterator, Awaitable, Callable

import fakeredis
import httpx
import pytest
import pytest_asyncio
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

# Must be set before the application settings are imported (enables NullPool)
os.environ["APP_ENV"] = "test"

# Synchronous driver used only for admin tasks: create DB, build schema, truncate
SYNC_DRIVER = "postgresql+psycopg"


def _prepare_test_database() -> str:
    """Create the *_test database if needed and return its URL (app driver kept)."""
    url = make_url(os.environ["DATABASE_URL"])
    test_name = f"{url.database}_test"

    admin = create_engine(
        url.set(database="postgres", drivername=SYNC_DRIVER),
        isolation_level="AUTOCOMMIT",
    )
    with admin.connect() as conn:
        exists = conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": test_name},
        )
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{test_name}"'))
    admin.dispose()

    return url.set(database=test_name).render_as_string(hide_password=False)


# Must run before the application (and its engine) is imported
os.environ["DATABASE_URL"] = _prepare_test_database()

from app import models  # noqa: E402,F401
from app.core import redis_client  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.main import app  # noqa: E402

sync_engine = create_engine(make_url(os.environ["DATABASE_URL"]).set(drivername=SYNC_DRIVER))


@pytest.fixture(scope="session", autouse=True)
def database_schema():
    """Create a fresh schema in the test database once per session."""
    Base.metadata.drop_all(sync_engine)
    Base.metadata.create_all(sync_engine)
    yield
    sync_engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables(database_schema) -> None:
    """Empty all tables before every test."""
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    with sync_engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture(autouse=True)
def fake_redis(monkeypatch: pytest.MonkeyPatch) -> fakeredis.FakeRedis:
    """Replace Redis with an in-memory fake shared by the app and the tests."""
    server = fakeredis.FakeServer()
    monkeypatch.setattr(
        redis_client,
        "get_redis",
        lambda: fakeredis.FakeAsyncRedis(server=server, decode_responses=True),
    )
    # Sync handle to the same server, convenient for assertions in tests
    return fakeredis.FakeRedis(server=server, decode_responses=True)


@pytest_asyncio.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    """Return an async API client that talks to the ASGI app directly."""
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client


@pytest.fixture
def auth_headers(
    client: httpx.AsyncClient,
) -> Callable[[str], Awaitable[dict[str, str]]]:
    """Return an async factory: registers a user and returns Bearer headers."""

    async def factory(username: str) -> dict[str, str]:
        await client.post(
            "/api/v1/auth/register",
            json={
                "first_name": "Test",
                "last_name": "User",
                "username": username,
                "password": "StrongPass123",
            },
        )
        login = await client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": "StrongPass123"},
        )
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return factory
