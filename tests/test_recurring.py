from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from httpx import AsyncClient

from app.services import reminder_service

TOMORROW = (date.today() + timedelta(days=1)).isoformat()


async def _setup(client: AsyncClient, auth_headers) -> tuple[dict, int]:
    headers = await auth_headers(f"rec_{uuid4().hex[:10]}")
    response = await client.post(
        "/api/v1/categories", headers=headers, json={"name": "Rent", "type": "expense"}
    )
    category_id = response.json()["id"]
    return headers, category_id


def _payload(category_id: int, **overrides) -> dict:
    data = {
        "title": "Internet",
        "amount": "700.00",
        "type": "expense",
        "frequency": "monthly",
        "next_due_date": TOMORROW,
        "category_id": category_id,
    }
    return {**data, **overrides}


async def _create(client: AsyncClient, headers: dict, category_id: int, **overrides) -> dict:
    response = await client.post(
        "/api/v1/recurring-payments", headers=headers, json=_payload(category_id, **overrides)
    )
    assert response.status_code == 201
    return response.json()


@pytest.mark.asyncio
async def test_create_schedules_timer(client: AsyncClient, auth_headers, fake_redis) -> None:
    headers, category_id = await _setup(client, auth_headers)

    payment = await _create(client, headers, category_id)

    assert fake_redis.zscore(reminder_service.SCHEDULE_KEY, str(payment["id"])) is not None


@pytest.mark.asyncio
async def test_validation_errors(client: AsyncClient, auth_headers) -> None:
    headers, category_id = await _setup(client, auth_headers)
    url = "/api/v1/recurring-payments"

    past = await client.post(
        url, headers=headers, json=_payload(category_id, next_due_date="2020-01-01")
    )
    zero = await client.post(url, headers=headers, json=_payload(category_id, amount="0"))
    far = await client.post(url, headers=headers, json=_payload(category_id, remind_days_before=31))

    assert (past.status_code, zero.status_code, far.status_code) == (422, 422, 422)


@pytest.mark.asyncio
async def test_type_mismatch_and_foreign_category(client: AsyncClient, auth_headers) -> None:
    headers, category_id = await _setup(client, auth_headers)
    _, other_category = await _setup(client, auth_headers)
    url = "/api/v1/recurring-payments"

    mismatch = await client.post(url, headers=headers, json=_payload(category_id, type="income"))
    foreign = await client.post(url, headers=headers, json=_payload(other_category))

    assert mismatch.status_code == 400
    assert foreign.status_code == 404


@pytest.mark.asyncio
async def test_requires_auth_and_isolation(client: AsyncClient, auth_headers) -> None:
    owner, category_id = await _setup(client, auth_headers)
    stranger = await auth_headers(f"rec_{uuid4().hex[:10]}")
    payment_id = (await _create(client, owner, category_id))["id"]
    url = f"/api/v1/recurring-payments/{payment_id}"

    assert (await client.get("/api/v1/recurring-payments")).status_code == 401
    assert (await client.get(url, headers=stranger)).status_code == 404
    assert (await client.delete(url, headers=stranger)).status_code == 404


@pytest.mark.asyncio
async def test_update_deactivate_and_delete(client: AsyncClient, auth_headers, fake_redis) -> None:
    headers, category_id = await _setup(client, auth_headers)
    payment_id = (await _create(client, headers, category_id))["id"]
    url = f"/api/v1/recurring-payments/{payment_id}"

    patched = await client.patch(url, headers=headers, json={"is_active": False})

    assert patched.status_code == 200
    assert fake_redis.zscore(reminder_service.SCHEDULE_KEY, str(payment_id)) is None
    assert (await client.post(f"{url}/pay", headers=headers)).status_code == 400
    assert (await client.delete(url, headers=headers)).status_code == 204
    assert (await client.get(url, headers=headers)).status_code == 404


@pytest.mark.asyncio
async def test_pay_creates_transaction_and_moves_date(client: AsyncClient, auth_headers) -> None:
    headers, category_id = await _setup(client, auth_headers)
    payment = await _create(client, headers, category_id, frequency="weekly")

    result = await client.post(f"/api/v1/recurring-payments/{payment['id']}/pay", headers=headers)

    expected = (date.fromisoformat(payment["next_due_date"]) + timedelta(days=7)).isoformat()
    assert result.status_code == 200
    assert result.json()["next_due_date"] == expected
    assert (await client.get("/api/v1/transactions", headers=headers)).json()["total"] == 1


@pytest.mark.asyncio
async def test_upcoming_filter(client: AsyncClient, auth_headers) -> None:
    headers, category_id = await _setup(client, auth_headers)
    await _create(client, headers, category_id)
    await _create(
        client,
        headers,
        category_id,
        title="Far",
        next_due_date=(date.today() + timedelta(days=90)).isoformat(),
    )

    near = (await client.get("/api/v1/recurring-payments/upcoming?days=7", headers=headers)).json()

    assert [item["title"] for item in near] == ["Internet"]
    bad = await client.get("/api/v1/recurring-payments/upcoming?days=0", headers=headers)
    assert bad.status_code == 422


@pytest.mark.asyncio
async def test_worker_fires_reminder_once(client: AsyncClient, auth_headers) -> None:
    headers, category_id = await _setup(client, auth_headers)
    payment_id = (await _create(client, headers, category_id))["id"]

    future = datetime.now(UTC) + timedelta(days=30)
    from app.db.session import AsyncSessionLocal

    async with AsyncSessionLocal() as db:
        first = await reminder_service.process_due(db, future)
        second = await reminder_service.process_due(db, future)

    notifications = (await client.get("/api/v1/notifications", headers=headers)).json()

    assert (first, second) == (1, 0)
    assert notifications[0]["payment_id"] == payment_id
    assert notifications[0]["event"] == "payment.reminder"
    assert (await client.delete("/api/v1/notifications", headers=headers)).status_code == 204
    assert (await client.get("/api/v1/notifications", headers=headers)).json() == []
