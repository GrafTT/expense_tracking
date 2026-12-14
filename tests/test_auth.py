"""Tests for authentication and the profile endpoint."""

import pytest
from httpx import AsyncClient

from tests.helpers import BASE

VALID_USER = {
    "first_name": "Ivan",
    "last_name": "Ivanov",
    "username": "ivan",
    "password": "StrongPass123",
}

PASSWORD_URL = f"{BASE}/users/my_profile/password"


async def register(client: AsyncClient, **overrides) -> dict:
    response = await client.post(f"{BASE}/auth/register", json={**VALID_USER, **overrides})
    assert response.status_code == 201, response.text
    return response.json()


async def login(client: AsyncClient, password: str = "StrongPass123") -> dict:
    response = await client.post(
        f"{BASE}/auth/login", json={"username": "ivan", "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()


async def test_health(client: AsyncClient) -> None:
    response = await client.get(f"{BASE}/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_register_success(client: AsyncClient) -> None:
    body = await register(client)

    assert body["username"] == "ivan"
    assert "password" not in body
    assert "hashed_password" not in body


async def test_register_duplicate_username(client: AsyncClient) -> None:
    await register(client)

    response = await client.post(f"{BASE}/auth/register", json=VALID_USER)

    assert response.status_code == 409


@pytest.mark.parametrize(
    "overrides",
    [
        {"first_name": ""},
        {"last_name": ""},
        {"username": "a"},
        {"password": "123"},
        {"password": "onlyletters"},
    ],
)
async def test_register_validation_error(client: AsyncClient, overrides: dict) -> None:
    response = await client.post(f"{BASE}/auth/register", json={**VALID_USER, **overrides})

    assert response.status_code == 422


async def test_register_missing_fields(client: AsyncClient) -> None:
    response = await client.post(f"{BASE}/auth/register", json={"username": "ivan"})

    assert response.status_code == 422


async def test_login_success_returns_token_pair(client: AsyncClient) -> None:
    await register(client)

    tokens = await login(client)

    assert tokens["access_token"]
    assert tokens["refresh_token"]
    assert tokens["access_token"] != tokens["refresh_token"]


async def test_login_without_user(client: AsyncClient) -> None:
    response = await client.post(
        f"{BASE}/auth/login",
        json={"username": "missing_user", "password": "StrongPass123"},
    )

    assert response.status_code == 401


async def test_login_wrong_password(client: AsyncClient) -> None:
    await register(client)

    response = await client.post(
        f"{BASE}/auth/login", json={"username": "ivan", "password": "WrongPass123"}
    )

    assert response.status_code == 401


async def test_protected_endpoint_without_token(client: AsyncClient) -> None:
    response = await client.get(f"{BASE}/users/my_profile")

    assert response.status_code == 401


async def test_protected_endpoint_with_garbage_token(client: AsyncClient) -> None:
    response = await client.get(
        f"{BASE}/users/my_profile", headers={"Authorization": "Bearer not-a-jwt"}
    )

    assert response.status_code == 401


async def test_profile_with_valid_token(client: AsyncClient) -> None:
    await register(client)
    tokens = await login(client)

    response = await client.get(
        f"{BASE}/users/my_profile",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )

    assert response.status_code == 200
    assert response.json()["username"] == "ivan"


async def test_refresh_token_returns_new_access_token(client: AsyncClient) -> None:
    await register(client)
    tokens = await login(client)

    response = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )

    assert response.status_code == 200
    new_access = response.json()["access_token"]
    profile = await client.get(
        f"{BASE}/users/my_profile", headers={"Authorization": f"Bearer {new_access}"}
    )
    assert profile.status_code == 200


async def test_refresh_rejects_garbage_token(client: AsyncClient) -> None:
    response = await client.post(f"{BASE}/auth/refresh", json={"refresh_token": "garbage"})

    assert response.status_code == 401


async def test_refresh_rejects_access_token(client: AsyncClient) -> None:
    await register(client)
    tokens = await login(client)

    response = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": tokens["access_token"]}
    )

    assert response.status_code == 401


async def test_access_token_cannot_be_replaced_by_refresh_token(
    client: AsyncClient,
) -> None:
    await register(client)
    tokens = await login(client)

    response = await client.get(
        f"{BASE}/users/my_profile",
        headers={"Authorization": f"Bearer {tokens['refresh_token']}"},
    )

    assert response.status_code == 401


async def _bearer(client: AsyncClient) -> tuple[dict[str, str], dict]:
    await register(client)
    tokens = await login(client)
    return {"Authorization": f"Bearer {tokens['access_token']}"}, tokens


async def test_change_password_success(client: AsyncClient) -> None:
    headers, _ = await _bearer(client)

    response = await client.patch(
        PASSWORD_URL,
        headers=headers,
        json={"current_password": "StrongPass123", "new_password": "NewStrongPass456"},
    )

    assert response.status_code == 204
    old_login = await client.post(
        f"{BASE}/auth/login", json={"username": "ivan", "password": "StrongPass123"}
    )
    assert old_login.status_code == 401
    assert (await login(client, "NewStrongPass456"))["access_token"]


async def test_change_password_weak_new_password(client: AsyncClient) -> None:
    headers, _ = await _bearer(client)

    response = await client.patch(
        PASSWORD_URL,
        headers=headers,
        json={"current_password": "StrongPass123", "new_password": "123"},
    )

    assert response.status_code == 422


async def test_change_password_requires_authentication(client: AsyncClient) -> None:
    response = await client.patch(
        PASSWORD_URL,
        json={"current_password": "StrongPass123", "new_password": "NewStrongPass456"},
    )

    assert response.status_code == 401


async def test_change_password_revokes_refresh_tokens(client: AsyncClient) -> None:
    headers, tokens = await _bearer(client)

    await client.patch(
        PASSWORD_URL,
        headers=headers,
        json={"current_password": "StrongPass123", "new_password": "NewStrongPass456"},
    )

    response = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert response.status_code == 401


async def test_change_password_wrong_current_password(client: AsyncClient) -> None:
    headers, _ = await _bearer(client)

    response = await client.patch(
        PASSWORD_URL,
        headers=headers,
        json={"current_password": "WrongPass123", "new_password": "NewStrongPass456"},
    )

    assert response.status_code == 400


async def test_change_password_same_as_current(client: AsyncClient) -> None:
    headers, _ = await _bearer(client)

    response = await client.patch(
        PASSWORD_URL,
        headers=headers,
        json={"current_password": "StrongPass123", "new_password": "StrongPass123"},
    )

    assert response.status_code == 400


async def test_logout_revokes_refresh_token(client: AsyncClient) -> None:
    _, tokens = await _bearer(client)
    body = {"refresh_token": tokens["refresh_token"]}

    assert (await client.post(f"{BASE}/auth/logout", json=body)).status_code == 204
    assert (await client.post(f"{BASE}/auth/refresh", json=body)).status_code == 401
    assert (await client.post(f"{BASE}/auth/logout", json=body)).status_code == 204


async def test_logout_with_unknown_token(client: AsyncClient) -> None:
    response = await client.post(f"{BASE}/auth/logout", json={"refresh_token": "unknown"})

    assert response.status_code == 204
