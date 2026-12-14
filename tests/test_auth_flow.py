import pytest
from httpx import AsyncClient

BASE = "/api/v1"
PROFILE_URL = f"{BASE}/users/my_profile"
PASSWORD_URL = f"{BASE}/users/my_profile/password"

USER = {
    "first_name": "Ivan",
    "last_name": "Petrov",
    "username": "ivan",
    "password": "StrongPass123",
}


async def _register(client: AsyncClient, **overrides):
    return await client.post(f"{BASE}/auth/register", json={**USER, **overrides})


async def _login(client: AsyncClient, username="ivan", password="StrongPass123"):
    return await client.post(
        f"{BASE}/auth/login", json={"username": username, "password": password}
    )


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_register_returns_profile_without_secrets(client: AsyncClient) -> None:
    response = await _register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["username"] == "ivan"
    assert "password" not in body
    assert "hashed_password" not in body


@pytest.mark.asyncio
async def test_register_duplicate_username_is_case_insensitive(client: AsyncClient) -> None:
    assert (await _register(client)).status_code == 201
    assert (await _register(client, username="IVAN")).status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "override",
    [
        {"password": "short"},
        {"username": "a"},
        {"username": "bad name!"},
        {"first_name": ""},
        {"last_name": ""},
    ],
)
async def test_register_validation(client: AsyncClient, override) -> None:
    assert (await _register(client, **override)).status_code == 422


@pytest.mark.asyncio
async def test_login_errors(client: AsyncClient) -> None:
    await _register(client)

    assert (await _login(client, password="WrongPass123")).status_code == 401
    assert (await _login(client, username="nobody")).status_code == 401
    assert (await client.post(f"{BASE}/auth/login", json={"username": "ivan"})).status_code == 422


@pytest.mark.asyncio
async def test_profile_requires_valid_token(client: AsyncClient) -> None:
    assert (await client.get(PROFILE_URL)).status_code == 401
    assert (await client.get(PROFILE_URL, headers=_bearer("garbage"))).status_code == 401


@pytest.mark.asyncio
async def test_refresh_flow(client: AsyncClient) -> None:
    await _register(client)
    tokens = (await _login(client)).json()

    refreshed = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    profile = await client.get(PROFILE_URL, headers=_bearer(refreshed.json()["access_token"]))

    assert refreshed.status_code == 200
    assert profile.status_code == 200
    assert profile.json()["username"] == "ivan"


@pytest.mark.asyncio
async def test_token_types_are_not_interchangeable(client: AsyncClient) -> None:
    await _register(client)
    tokens = (await _login(client)).json()

    as_refresh = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": tokens["access_token"]}
    )
    as_access = await client.get(PROFILE_URL, headers=_bearer(tokens["refresh_token"]))
    unknown = await client.post(f"{BASE}/auth/refresh", json={"refresh_token": "garbage"})

    assert as_refresh.status_code == 401
    assert as_access.status_code == 401
    assert unknown.status_code == 401


@pytest.mark.asyncio
async def test_logout_revokes_refresh_token(client: AsyncClient) -> None:
    await _register(client)
    refresh_token = (await _login(client)).json()["refresh_token"]

    body = {"refresh_token": refresh_token}

    first_logout = await client.post(f"{BASE}/auth/logout", json=body)
    refresh_after = await client.post(f"{BASE}/auth/refresh", json=body)
    second_logout = await client.post(f"{BASE}/auth/logout", json=body)
    unknown_logout = await client.post(f"{BASE}/auth/logout", json={"refresh_token": "unknown"})

    assert first_logout.status_code == 204
    assert refresh_after.status_code == 401
    assert second_logout.status_code == 204
    assert unknown_logout.status_code == 204


@pytest.mark.asyncio
async def test_change_password(client: AsyncClient) -> None:
    await _register(client)
    tokens = (await _login(client)).json()
    headers = _bearer(tokens["access_token"])

    wrong = await client.patch(
        PASSWORD_URL,
        headers=headers,
        json={"current_password": "WrongPass123", "new_password": "NewStrong456"},
    )
    same = await client.patch(
        PASSWORD_URL,
        headers=headers,
        json={"current_password": "StrongPass123", "new_password": "StrongPass123"},
    )
    short = await client.patch(
        PASSWORD_URL,
        headers=headers,
        json={"current_password": "StrongPass123", "new_password": "short"},
    )
    anonymous = await client.patch(
        PASSWORD_URL,
        json={"current_password": "StrongPass123", "new_password": "NewStrong456"},
    )
    changed = await client.patch(
        PASSWORD_URL,
        headers=headers,
        json={"current_password": "StrongPass123", "new_password": "NewStrong456"},
    )

    assert (wrong.status_code, same.status_code, short.status_code) == (400, 400, 422)
    assert anonymous.status_code == 401
    assert changed.status_code == 204
    assert (await _login(client)).status_code == 401
    assert (await _login(client, password="NewStrong456")).status_code == 200
    old_refresh = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert old_refresh.status_code == 401
