"""Helpers shared by API tests."""

from httpx import AsyncClient

BASE = "/api/v1"


async def create_category(
    client: AsyncClient,
    headers: dict[str, str],
    name: str = "Food",
    kind: str = "expense",
) -> int:
    """Create a category and return its id."""
    response = await client.post(
        f"{BASE}/categories", headers=headers, json={"name": name, "type": kind}
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


async def create_transaction(
    client: AsyncClient,
    headers: dict[str, str],
    category_id: int,
    **overrides,
) -> dict:
    """Create a transaction with sensible defaults and return it."""
    payload = {
        "title": "Lunch",
        "type": "expense",
        "amount": "100.00",
        "transaction_date": "2026-11-10",
        "category_id": category_id,
    }
    payload.update(overrides)
    response = await client.post(f"{BASE}/transactions", headers=headers, json=payload)
    assert response.status_code == 201, response.text
    return response.json()
