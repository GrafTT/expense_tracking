import pytest
from httpx import AsyncClient


async def create_user(client: AsyncClient) -> dict:
    """Register a user and return token headers."""
    await client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Test",
            "last_name": "User",
            "username": "category_user",
            "password": "StrongPass123",
        },
    )

    login = await client.post(
        "/api/v1/auth/login",
        json={
            "username": "category_user",
            "password": "StrongPass123",
        },
    )

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


@pytest.mark.asyncio
async def test_create_category(client: AsyncClient) -> None:
    headers = await create_user(client)

    response = await client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": "Food", "type": "expense"},
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Food"
    assert response.json()["type"] == "expense"


@pytest.mark.asyncio
async def test_create_duplicate_category(client: AsyncClient) -> None:
    headers = await create_user(client)

    await client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": "Food", "type": "expense"},
    )

    response = await client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": "Food", "type": "expense"},
    )

    assert response.status_code == 409


@pytest.mark.asyncio
async def test_category_requires_auth(client: AsyncClient) -> None:
    response = await client.get("/api/v1/categories")

    assert response.status_code == 401
