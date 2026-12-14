from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

from app.db.session import SessionLocal
from app.services import reminder_service

TOMORROW = (date.today() + timedelta(days=1)).isoformat()


def _setup(client, auth_headers):
    headers = auth_headers(f"rec_{uuid4().hex[:10]}")
    category_id = client.post(
        "/api/v1/categories", headers=headers, json={"name": "Rent", "type": "expense"}
    ).json()["id"]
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


def _create(client, headers, category_id, **overrides) -> dict:
    response = client.post(
        "/api/v1/recurring-payments", headers=headers, json=_payload(category_id, **overrides)
    )
    assert response.status_code == 201
    return response.json()


def test_create_schedules_timer(client, auth_headers, fake_redis) -> None:
    headers, category_id = _setup(client, auth_headers)

    payment = _create(client, headers, category_id)

    assert fake_redis.zscore(reminder_service.SCHEDULE_KEY, str(payment["id"])) is not None


def test_validation_errors(client, auth_headers) -> None:
    headers, category_id = _setup(client, auth_headers)
    url = "/api/v1/recurring-payments"

    past = client.post(url, headers=headers, json=_payload(category_id, next_due_date="2020-01-01"))
    zero = client.post(url, headers=headers, json=_payload(category_id, amount="0"))
    far = client.post(url, headers=headers, json=_payload(category_id, remind_days_before=31))

    assert (past.status_code, zero.status_code, far.status_code) == (422, 422, 422)


def test_type_mismatch_and_foreign_category(client, auth_headers) -> None:
    headers, category_id = _setup(client, auth_headers)
    _, other_category = _setup(client, auth_headers)
    url = "/api/v1/recurring-payments"

    mismatch = client.post(url, headers=headers, json=_payload(category_id, type="income"))
    foreign = client.post(url, headers=headers, json=_payload(other_category))

    assert mismatch.status_code == 400
    assert foreign.status_code == 404


def test_requires_auth_and_isolation(client, auth_headers) -> None:
    owner, category_id = _setup(client, auth_headers)
    stranger = auth_headers(f"rec_{uuid4().hex[:10]}")
    payment_id = _create(client, owner, category_id)["id"]
    url = f"/api/v1/recurring-payments/{payment_id}"

    assert client.get("/api/v1/recurring-payments").status_code == 401
    assert client.get(url, headers=stranger).status_code == 404
    assert client.delete(url, headers=stranger).status_code == 404


def test_update_deactivate_and_delete(client, auth_headers, fake_redis) -> None:
    headers, category_id = _setup(client, auth_headers)
    payment_id = _create(client, headers, category_id)["id"]
    url = f"/api/v1/recurring-payments/{payment_id}"

    patched = client.patch(url, headers=headers, json={"is_active": False})

    assert patched.status_code == 200
    assert fake_redis.zscore(reminder_service.SCHEDULE_KEY, str(payment_id)) is None
    assert client.post(f"{url}/pay", headers=headers).status_code == 400
    assert client.delete(url, headers=headers).status_code == 204
    assert client.get(url, headers=headers).status_code == 404


def test_pay_creates_transaction_and_moves_date(client, auth_headers) -> None:
    headers, category_id = _setup(client, auth_headers)
    payment = _create(client, headers, category_id, frequency="weekly")

    result = client.post(f"/api/v1/recurring-payments/{payment['id']}/pay", headers=headers)

    expected = (date.fromisoformat(payment["next_due_date"]) + timedelta(days=7)).isoformat()
    assert result.status_code == 200
    assert result.json()["next_due_date"] == expected
    assert client.get("/api/v1/transactions", headers=headers).json()["total"] == 1


def test_upcoming_filter(client, auth_headers) -> None:
    headers, category_id = _setup(client, auth_headers)
    _create(client, headers, category_id)
    _create(
        client,
        headers,
        category_id,
        title="Far",
        next_due_date=(date.today() + timedelta(days=90)).isoformat(),
    )

    near = client.get("/api/v1/recurring-payments/upcoming?days=7", headers=headers).json()

    assert [item["title"] for item in near] == ["Internet"]
    assert (
        client.get("/api/v1/recurring-payments/upcoming?days=0", headers=headers).status_code == 422
    )


def test_worker_fires_reminder_once(client, auth_headers) -> None:
    headers, category_id = _setup(client, auth_headers)
    payment_id = _create(client, headers, category_id)["id"]

    future = datetime.now(UTC) + timedelta(days=30)
    with SessionLocal() as db:
        first = reminder_service.process_due(db, future)
        second = reminder_service.process_due(db, future)

    notifications = client.get("/api/v1/notifications", headers=headers).json()

    assert (first, second) == (1, 0)
    assert notifications[0]["payment_id"] == payment_id
    assert notifications[0]["event"] == "payment.reminder"
    assert client.delete("/api/v1/notifications", headers=headers).status_code == 204
    assert client.get("/api/v1/notifications", headers=headers).json() == []
