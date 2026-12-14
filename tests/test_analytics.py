import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def _seed(client: AsyncClient, headers: dict, group_id=None) -> None:
    expense = (
        await client.post(
            "/api/v1/categories", headers=headers, json={"name": "Food", "type": "expense"}
        )
    ).json()["id"]
    income = (
        await client.post(
            "/api/v1/categories", headers=headers, json={"name": "Salary", "type": "income"}
        )
    ).json()["id"]

    rows = [
        ("Lunch", "expense", "300.00", "2026-11-10", expense),
        ("Dinner", "expense", "700.00", "2026-11-11", expense),
        ("Pay", "income", "5000.00", "2026-11-12", income),
    ]
    for title, kind, amount, day, category_id in rows:
        payload = {
            "title": title,
            "type": kind,
            "amount": amount,
            "transaction_date": day,
            "category_id": category_id,
        }
        if group_id is not None:
            payload["group_id"] = group_id
        assert (
            await client.post("/api/v1/transactions", headers=headers, json=payload)
        ).status_code == 201


@pytest.mark.asyncio
async def test_summary(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("an_user1")
    await _seed(client, headers)

    data = (await client.get("/api/v1/analytics/summary", headers=headers)).json()

    assert float(data["total_income"]) == 5000.0
    assert float(data["total_expense"]) == 1000.0
    assert float(data["balance"]) == 4000.0


@pytest.mark.asyncio
async def test_by_category_and_chart(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("an_user2")
    await _seed(client, headers)

    stats = (await client.get("/api/v1/analytics/by-category", headers=headers)).json()
    assert stats[0]["category_name"] == "Food"
    assert float(stats[0]["percent"]) == 100.0

    chart = (await client.get("/api/v1/analytics/chart", headers=headers)).json()
    assert chart["labels"] == ["Food"]


@pytest.mark.asyncio
async def test_by_period_and_date_filter(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("an_user3")
    await _seed(client, headers)

    periods = (
        await client.get("/api/v1/analytics/by-period?group_by=month", headers=headers)
    ).json()
    assert len(periods) == 1

    empty = (
        await client.get("/api/v1/analytics/summary?date_from=2026-12-01", headers=headers)
    ).json()
    assert float(empty["balance"]) == 0.0


@pytest.mark.asyncio
async def test_invalid_group_by(client: AsyncClient, auth_headers) -> None:
    headers = await auth_headers("an_user4")
    response = await client.get("/api/v1/analytics/by-period?group_by=year", headers=headers)
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_group_analytics_shared_by_members(client: AsyncClient, auth_headers) -> None:
    owner = await auth_headers("an_owner")
    member = await auth_headers("an_member")

    group_id = (await client.post("/api/v1/groups", headers=owner, json={"name": "Family"})).json()[
        "id"
    ]
    await client.post(
        f"/api/v1/groups/{group_id}/members",
        headers=owner,
        json={"username": "an_member"},
    )
    await _seed(client, owner, group_id=group_id)

    data = (await client.get(f"/api/v1/groups/{group_id}/analytics/summary", headers=member)).json()
    assert float(data["total_expense"]) == 1000.0


@pytest.mark.asyncio
async def test_group_analytics_forbidden_for_outsider(client: AsyncClient, auth_headers) -> None:
    owner = await auth_headers("an_owner2")
    outsider = await auth_headers("an_out2")
    group_id = (await client.post("/api/v1/groups", headers=owner, json={"name": "Closed"})).json()[
        "id"
    ]

    response = await client.get(f"/api/v1/groups/{group_id}/analytics/summary", headers=outsider)
    assert response.status_code == 404
