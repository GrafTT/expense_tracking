"""Tests for transaction endpoints."""

import pytest
from httpx import AsyncClient

from tests.helpers import BASE, create_category, create_transaction


async def test_create_transaction(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("ivan")
    category_id = await create_category(client, headers, "Transport")

    response = await client.post(
        f"{BASE}/transactions",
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
    body = response.json()
    assert body["amount"] == "250.50"
    assert body["type"] == "expense"
    assert body["category_id"] == category_id


@pytest.mark.parametrize("amount", ["0", "-5", "abc", ""])
async def test_invalid_amount(client: AsyncClient, auth_headers, amount: str) -> None:
    headers = await auth_headers("ivan")
    category_id = await create_category(client, headers)

    response = await client.post(
        f"{BASE}/transactions",
        headers=headers,
        json={
            "title": "Taxi",
            "type": "expense",
            "amount": amount,
            "transaction_date": "2026-12-01",
            "category_id": category_id,
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "field, value",
    [("title", ""), ("type", "gift"), ("transaction_date", "not-a-date")],
)
async def test_invalid_fields(client: AsyncClient, auth_headers, field: str, value: str) -> None:
    headers = await auth_headers("ivan")
    category_id = await create_category(client, headers)
    payload = {
        "title": "Taxi",
        "type": "expense",
        "amount": "10.00",
        "transaction_date": "2026-12-01",
        "category_id": category_id,
        field: value,
    }

    response = await client.post(f"{BASE}/transactions", headers=headers, json=payload)

    assert response.status_code == 422


async def test_category_type_mismatch(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("ivan")
    category_id = await create_category(client, headers, "Transport", "expense")

    response = await client.post(
        f"{BASE}/transactions",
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


async def test_unknown_category(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("ivan")

    response = await client.post(
        f"{BASE}/transactions",
        headers=headers,
        json={
            "title": "Taxi",
            "type": "expense",
            "amount": "10.00",
            "transaction_date": "2026-12-01",
            "category_id": 9999,
        },
    )

    assert response.status_code == 404


async def test_requires_authentication(client: AsyncClient) -> None:
    response = await client.get(f"{BASE}/transactions")

    assert response.status_code == 401


async def test_get_update_delete_transaction(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("ivan")
    category_id = await create_category(client, headers)
    tx = await create_transaction(client, headers, category_id)
    url = f"{BASE}/transactions/{tx['id']}"

    got = await client.get(url, headers=headers)
    assert got.status_code == 200
    assert got.json()["title"] == "Lunch"

    updated = await client.patch(url, headers=headers, json={"title": "Dinner", "amount": "150.00"})
    assert updated.status_code == 200
    assert updated.json()["title"] == "Dinner"
    assert updated.json()["amount"] == "150.00"

    deleted = await client.delete(url, headers=headers)
    assert deleted.status_code == 204
    assert (await client.get(url, headers=headers)).status_code == 404


async def test_unknown_transaction_returns_404(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("ivan")

    assert (await client.get(f"{BASE}/transactions/9999", headers=headers)).status_code == 404
    assert (await client.delete(f"{BASE}/transactions/9999", headers=headers)).status_code == 404


async def test_user_cannot_access_foreign_transaction(client: AsyncClient, auth_headers) -> None:
    owner = await auth_headers("owner")
    stranger = await auth_headers("stranger")
    category_id = await create_category(client, owner)
    tx = await create_transaction(client, owner, category_id)
    url = f"{BASE}/transactions/{tx['id']}"

    assert (await client.get(url, headers=stranger)).status_code in (403, 404)
    assert (await client.patch(url, headers=stranger, json={"title": "x"})).status_code in (
        403,
        404,
    )
    assert (await client.delete(url, headers=stranger)).status_code in (403, 404)

    listing = await client.get(f"{BASE}/transactions", headers=stranger)
    assert listing.json()["total"] == 0


async def test_cannot_use_foreign_category(client: AsyncClient, auth_headers) -> None:
    owner = await auth_headers("owner")
    stranger = await auth_headers("stranger")
    foreign_category = await create_category(client, owner)

    response = await client.post(
        f"{BASE}/transactions",
        headers=stranger,
        json={
            "title": "Taxi",
            "type": "expense",
            "amount": "10.00",
            "transaction_date": "2026-12-01",
            "category_id": foreign_category,
        },
    )

    assert response.status_code in (403, 404)


async def test_list_filters_exclude_other_records(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("ivan")
    expense_cat = await create_category(client, headers, "Transport", "expense")
    other_cat = await create_category(client, headers, "Food", "expense")
    income_cat = await create_category(client, headers, "Salary", "income")

    await create_transaction(
        client, headers, expense_cat, title="Match", transaction_date="2026-12-05"
    )
    await create_transaction(
        client, headers, expense_cat, title="Too early", transaction_date="2026-11-30"
    )
    await create_transaction(
        client, headers, other_cat, title="Other category", transaction_date="2026-12-06"
    )
    await create_transaction(
        client, headers, income_cat, title="Income", type="income", transaction_date="2026-12-07"
    )

    response = await client.get(
        f"{BASE}/transactions",
        headers=headers,
        params={
            "type": "expense",
            "category_id": expense_cat,
            "date_from": "2026-12-01",
            "date_to": "2026-12-31",
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert [item["title"] for item in body["items"]] == ["Match"]


async def test_list_pagination(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("ivan")
    category_id = await create_category(client, headers)
    for number in range(5):
        await create_transaction(client, headers, category_id, title=f"Item {number}")

    first = await client.get(f"{BASE}/transactions", headers=headers, params={"page": 1, "size": 2})
    last = await client.get(f"{BASE}/transactions", headers=headers, params={"page": 3, "size": 2})

    assert first.json()["total"] == 5
    assert len(first.json()["items"]) == 2
    assert len(last.json()["items"]) == 1


async def test_invalid_date_range(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("ivan")

    response = await client.get(
        f"{BASE}/transactions",
        headers=headers,
        params={"date_from": "2026-12-31", "date_to": "2026-12-01"},
    )

    assert response.status_code in (400, 422)
