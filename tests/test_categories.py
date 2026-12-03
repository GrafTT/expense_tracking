from fastapi.testclient import TestClient


def create_user(client: TestClient) -> dict:
    """Register a user and return token headers."""
    client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Test",
            "last_name": "User",
            "username": "category_user",
            "password": "StrongPass123",
        },
    )

    login = client.post(
        "/api/v1/auth/login",
        json={
            "username": "category_user",
            "password": "StrongPass123",
        },
    )

    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_create_category(client: TestClient) -> None:
    headers = create_user(client)

    response = client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": "Food", "type": "expense"},
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Food"
    assert response.json()["type"] == "expense"


def test_create_duplicate_category(client: TestClient) -> None:
    headers = create_user(client)

    client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": "Food", "type": "expense"},
    )

    response = client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": "Food", "type": "expense"},
    )

    assert response.status_code == 409


def test_category_requires_auth(client: TestClient) -> None:
    response = client.get("/api/v1/categories")

    assert response.status_code == 401
