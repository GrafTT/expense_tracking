from fastapi.testclient import TestClient


def test_health(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_register_validation_error(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "",
            "last_name": "Ivanov",
            "username": "a",
            "password": "123",
        },
    )

    assert response.status_code == 422


def test_login_without_user(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/login",
        json={
            "username": "missing_user",
            "password": "StrongPass123",
        },
    )

    assert response.status_code == 401


def test_protected_endpoint_without_token(client: TestClient) -> None:
    response = client.get("/api/v1/users/my_profile")

    assert response.status_code == 401
