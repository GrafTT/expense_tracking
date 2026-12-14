import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app import models  # noqa: F401
from app.core import redis_client  # noqa: F401

# Delayed import to avoid premature engine creation
from app.db import session as db_session
from app.db.base import Base  # noqa: F401
from app.main import app  # noqa: F401


# Recreate SyncEngine with correct DATABASE_URL from conftest
def _get_sync_engine():
    """Get or create a sync engine with psycopg driver."""
    if not hasattr(db_session, "_e2e_sync_engine"):
        url = make_url(os.environ["DATABASE_URL"])
        # Replace async driver with sync psycopg
        url = url.set(drivername="postgresql+psycopg")
        db_session._e2e_sync_engine = create_engine(url)
    return db_session._e2e_sync_engine


@pytest.fixture(scope="session", autouse=True)
def database_schema():
    """Create a fresh schema in the test database once per session."""
    sync_engine = _get_sync_engine()
    Base.metadata.drop_all(sync_engine)
    Base.metadata.create_all(sync_engine)
    yield
    sync_engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def clean_tables():
    """Empty all tables before every test and clear Redis."""
    sync_engine = _get_sync_engine()
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    with sync_engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))

    # Clear Redis to remove any leftover notifications/timers
    redis = redis_client.get_redis()
    await redis.flushall()


@pytest_asyncio.fixture
async def client() -> AsyncClient:
    """Return an async API test client."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient):
    """Return a factory that registers a user and gives Bearer headers."""

    async def factory(username: str, password: str = "StrongPass123") -> dict[str, str]:
        await client.post(
            "/api/v1/auth/register",
            json={
                "first_name": "Test",
                "last_name": "User",
                "username": username,
                "password": password,
            },
        )
        login = await client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": password},
        )
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return factory
