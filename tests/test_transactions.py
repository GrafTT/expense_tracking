from uuid import uuid4

from fastapi.testclient import TestClient


def prepare_user_and_category(client: TestClient) -> tuple[dict, int]:
    """Create a user, authenticate and create an expense category."""
    username = f"tx_{uuid4().hex[:10]}"
    client.post(
        "/api/v1/auth/register",
        json={
            "first_name": "Transaction",
            "last_name": "User",
            "username": username,
            "password": "StrongPass123",
        },
    )

    login = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": "StrongPass123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    category = client.post(
        "/api/v1/categories",
        headers=headers,
        json={"name": "Transport", "type": "expense"},
    )

    return headers, category.json()["id"]


def test_create_transaction(client: TestClient) -> None:
    headers, category_id = prepare_user_and_category(client)

    response = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Taxi",
            "type": "expense",
            "amount": "250.50",
            "transaction_date": "2026-12-01",
            "category_id": category_id,
        },
    )

    assert response.status_code == 201
    assert response.json()["amount"] == "250.50"
    assert response.json()["type"] == "expense"


def test_invalid_amount(client: TestClient) -> None:
    headers, category_id = prepare_user_and_category(client)

    response = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Taxi",
            "type": "expense",
            "amount": "0",
            "transaction_date": "2026-12-01",
            "category_id": category_id,
        },
    )

    assert response.status_code == 422


def test_category_type_mismatch(client: TestClient) -> None:
    headers, category_id = prepare_user_and_category(client)

    response = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Salary",
            "type": "income",
            "amount": "1000.00",
            "transaction_date": "2026-12-01",
            "category_id": category_id,
        },
    )

    assert response.status_code == 400


def test_list_transactions_with_filters(client: TestClient) -> None:
    headers, category_id = prepare_user_and_category(client)

    client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "title": "Taxi",
            "type": "expense",
            "amount": "250.50",
            "transaction_date": "2026-12-01",
            "category_id": category_id,
        },
    )

    response = client.get(
        "/api/v1/transactions?type=expense&date_from=2026-12-01&date_to=2026-12-31",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
