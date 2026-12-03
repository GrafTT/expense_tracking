import pytest
from fastapi.testclient import TestClient
from collections.abc import Callable

from app.main import app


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
