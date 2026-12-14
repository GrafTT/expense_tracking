import pytest

from tests.helpers import BASE

pytestmark = pytest.mark.asyncio


async def test_register_duplicate_username(client, auth_headers) -> None:
    await auth_headers("dup_user")
    response = await client.post(
        f"{BASE}/auth/register",
        json={
            "first_name": "Test",
            "last_name": "User",
            "username": "dup_user",
            "password": "StrongPass123",
        },
    )
    assert response.status_code == 409


async def test_login_wrong_password(client, auth_headers) -> None:
    await auth_headers("wrong_pw")
    response = await client.post(
        f"{BASE}/auth/login",
        json={"username": "wrong_pw", "password": "BadPassword1"},
    )
    assert response.status_code == 401


async def test_refresh_with_garbage_token(client) -> None:
    response = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": "not-a-jwt"}
    )
    assert response.status_code == 401
