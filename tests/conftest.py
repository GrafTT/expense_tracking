import os
from collections.abc import Callable

import fakeredis
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url


def _prepare_test_database() -> str:
    """Create the *_test database if needed and return its URL."""
    url = make_url(os.environ["DATABASE_URL"])
    test_name = f"{url.database}_test"

    admin = create_engine(url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": test_name},
        )
        if not exists:
            conn.execute(text(f'CREATE DATABASE "{test_name}"'))
    admin.dispose()

    return url.set(database=test_name).render_as_string(hide_password=False)


# Must run before the application (and its settings/engine) is imported.
os.environ["DATABASE_URL"] = _prepare_test_database()

from fastapi.testclient import TestClient  # noqa: E402

from app import models  # noqa: E402,F401
from app.core import redis_client  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def database_schema():
    """Create a fresh schema in the test database once per session."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_tables(database_schema) -> None:
    """Empty all tables before every test."""
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    with engine.begin() as conn:
        conn.execute(text(f"TRUNCATE {tables} RESTART IDENTITY CASCADE"))


@pytest.fixture(autouse=True)
def fake_redis(monkeypatch: pytest.MonkeyPatch) -> fakeredis.FakeRedis:
    """Replace the Redis client with an in-memory fake."""
    server = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(redis_client, "get_redis", lambda: server)
    return server


@pytest.fixture
def client() -> TestClient:
    """Return a synchronous API test client."""
    return TestClient(app)


@pytest.fixture
def auth_headers(client: TestClient) -> Callable[[str], dict[str, str]]:
    """Return a factory that registers a user and gives Bearer headers."""

    def factory(username: str) -> dict[str, str]:
        client.post(
            "/api/v1/auth/register",
            json={
                "first_name": "Test",
                "last_name": "User",
                "username": username,
                "password": "StrongPass123",
            },
        )
        login = client.post(
            "/api/v1/auth/login",
            json={"username": username, "password": "StrongPass123"},
        )
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return factory
