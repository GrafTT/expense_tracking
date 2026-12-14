"""End-to-end scenario: one user's complete journey through the public API.

The test goes through registration, finances, analytics, groups, recurring
payments with Redis reminders, export and password change, exactly like a
real client would.
"""

import csv
import io
from datetime import UTC, date, datetime, timedelta

import pytest
from httpx import AsyncClient

from app.db.session import AsyncSessionLocal
from app.services import reminder_service
from examples.e2e.helpers import create_category, create_transaction
from tests.helpers import BASE

# URLs for API endpoints
BASE_URL = f"{BASE}"
PASSWORD_CHANGE_URL = f"{BASE_URL}/users/my_profile/password"
PROFILE_URL = f"{BASE_URL}/users/my_profile"

PASSWORD = "StrongPass123"
NEW_PASSWORD = "NewStrong456"
TOMORROW = (date.today() + timedelta(days=1)).isoformat()


def _bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def _run_worker_cycle(now: datetime) -> int:
    """Run one reminder-worker cycle against the real database and Redis API."""
    async with AsyncSessionLocal() as db:
        return await reminder_service.process_due(db, now)


@pytest.mark.asyncio(loop_scope="session")
async def test_full_user_journey(client: AsyncClient, auth_headers) -> None:
    # --- 1. Registration, login and profile ---------------------------------
    registered = await client.post(
        f"{BASE}/auth/register",
        json={
            "first_name": "Ivan",
            "last_name": "Petrov",
            "username": "ivan",
            "password": PASSWORD,
        },
    )
    assert registered.status_code == 201

    login = await client.post(f"{BASE}/auth/login", json={"username": "ivan", "password": PASSWORD})
    assert login.status_code == 200
    tokens = login.json()
    headers = _bearer(tokens["access_token"])

    profile = await client.get(PROFILE_URL, headers=headers)
    assert profile.status_code == 200
    assert profile.json()["username"] == "ivan"

    # --- 2. Categories and transactions (income and expenses) ---------------
    food = await create_category(client, headers, "Food", "expense")
    salary = await create_category(client, headers, "Salary", "income")

    seed = [
        (food, "Lunch", "expense", "300.00", "2026-11-10"),
        (food, "Dinner", "expense", "700.00", "2026-11-11"),
        (salary, "Pay", "income", "5000.00", "2026-11-12"),
    ]
    for category_id, title, kind, amount, day in seed:
        await create_transaction(
            client,
            headers,
            category_id,
            title=title,
            type=kind,
            amount=amount,
            transaction_date=day,
        )

    # --- 3. Listing: sorting, filters, pagination ---------------------------
    listing = (await client.get(f"{BASE}/transactions", headers=headers)).json()
    assert listing["total"] == 3
    assert listing["items"][0]["title"] == "Pay"  # newest first

    incomes = (await client.get(f"{BASE}/transactions?type=income", headers=headers)).json()
    assert incomes["total"] == 1

    # --- 4. Analytics ------------------------------------------------------
    summary = (await client.get(f"{BASE}/analytics/summary", headers=headers)).json()
    assert float(summary["total_income"]) == 5000.0
    assert float(summary["total_expense"]) == 1000.0
    assert float(summary["balance"]) == 4000.0

    chart = (await client.get(f"{BASE}/analytics/chart?type=expense", headers=headers)).json()
    assert chart["labels"] == ["Food"]
    assert float(chart["values"][0]) == 1000.0

    # --- 5. Group: shared transaction, member and outsider access ------------
    friend_headers = await auth_headers("friend")
    stranger_headers = await auth_headers("stranger")

    group_id = (
        await client.post(f"{BASE}/groups", headers=headers, json={"name": "Family"})
    ).json()["id"]
    added = await client.post(
        f"{BASE}/groups/{group_id}/members", headers=headers, json={"username": "friend"}
    )
    assert added.status_code == 201

    await create_transaction(
        client,
        headers,
        food,
        title="Pizza",
        amount="50.00",
        transaction_date="2026-11-13",
        group_id=group_id,
    )

    group_url = f"{BASE}/groups/{group_id}/analytics/summary"
    friend_view = await client.get(group_url, headers=friend_headers)
    assert friend_view.status_code == 200
    assert float(friend_view.json()["total_expense"]) == 50.0
    assert (await client.get(group_url, headers=stranger_headers)).status_code == 404

    # --- 6. Recurring payment, Redis timer, worker reminder, confirmation ------
    payment = await client.post(
        f"{BASE}/recurring-payments",
        headers=headers,
        json={
            "title": "Internet",
            "amount": "700.00",
            "type": "expense",
            "frequency": "monthly",
            "next_due_date": TOMORROW,
            "category_id": food,
            "remind_days_before": 1,
        },
    )
    assert payment.status_code == 201
    payment_id = payment.json()["id"]

    upcoming = await client.get(f"{BASE}/recurring-payments/upcoming?days=7", headers=headers)
    assert [item["id"] for item in upcoming.json()] == [payment_id]

    # The reminder timer has already expired, so one worker cycle fires it
    assert await _run_worker_cycle(datetime.now(UTC)) == 1
    notifications = (await client.get(f"{BASE}/notifications", headers=headers)).json()
    assert [item["event"] for item in notifications] == ["payment.reminder"]

    paid = await client.post(f"{BASE}/recurring-payments/{payment_id}/pay", headers=headers)
    assert paid.status_code == 200
    assert paid.json()["next_due_date"] != TOMORROW  # moved to the next period

    # 3 personal + 1 group + 1 paid recurring payment
    assert (await client.get(f"{BASE}/transactions", headers=headers)).json()["total"] == 5

    # --- 7. Export ----------------------------------------------------------
    exported = await client.get(f"{BASE}/export/transactions?format=csv", headers=headers)
    rows = list(csv.reader(io.StringIO(exported.content.decode("utf-8-sig"))))
    assert exported.status_code == 200
    assert len(rows) == 6  # header + 5 transactions

    # --- 8. Password change revokes old sessions ----------------------------
    changed = await client.patch(
        PASSWORD_CHANGE_URL,
        headers=headers,
        json={"current_password": PASSWORD, "new_password": NEW_PASSWORD},
    )
    assert changed.status_code == 204

    old_login = await client.post(
        f"{BASE}/auth/login", json={"username": "ivan", "password": PASSWORD}
    )
    assert old_login.status_code == 401

    old_refresh = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert old_refresh.status_code == 401

    # --- 9. New session and logout -----------------------------------------
    new_tokens = (
        await client.post(f"{BASE}/auth/login", json={"username": "ivan", "password": NEW_PASSWORD})
    ).json()
    logout = await client.post(
        f"{BASE}/auth/logout", json={"refresh_token": new_tokens["refresh_token"]}
    )
    assert logout.status_code == 204
    after_logout = await client.post(
        f"{BASE}/auth/refresh", json={"refresh_token": new_tokens["refresh_token"]}
    )
    assert after_logout.status_code == 401
