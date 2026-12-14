import csv
import io

import openpyxl
import pytest

from tests.helpers import BASE, create_category, create_transaction

pytestmark = pytest.mark.asyncio

URL = f"{BASE}/export/transactions"
HEADER = ["ID", "Date", "Type", "Category", "Title", "Description", "Amount", "Group ID"]


async def _seed(client, headers, group_id=None) -> None:
    food = await create_category(client, headers, "Food", "expense")
    salary = await create_category(client, headers, "Salary", "income")
    items = [
        ("Lunch", "expense", "300.00", "2026-11-10", food),
        ("=SUM(A1)", "expense", "50.00", "2026-11-11", food),
        ("Pay", "income", "5000.00", "2026-11-12", salary),
    ]
    extra = {"group_id": group_id} if group_id is not None else {}
    for title, kind, amount, day, category_id in items:
        await create_transaction(
            client,
            headers,
            category_id,
            title=title,
            type=kind,
            amount=amount,
            transaction_date=day,
            **extra,
        )


def _csv_rows(response) -> list[list[str]]:
    text = response.content.decode("utf-8-sig")
    return list(csv.reader(io.StringIO(text)))


@pytest.mark.asyncio
async def test_export_csv_default(client, auth_headers) -> None:
    headers = await auth_headers("exp_csv")
    await _seed(client, headers)

    response = await client.get(URL, headers=headers)
    rows = _csv_rows(response)

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers["content-disposition"]
    assert rows[0] == HEADER
    assert len(rows) == 4
    assert rows[1][4] == "Pay"
    assert rows[1][6] == "5000.00"


@pytest.mark.asyncio
async def test_csv_formula_is_neutralized(client, auth_headers) -> None:
    headers = await auth_headers("exp_formula")
    await _seed(client, headers)

    titles = [row[4] for row in _csv_rows(await client.get(URL, headers=headers))[1:]]

    assert "'=SUM(A1)" in titles
    assert "=SUM(A1)" not in titles


@pytest.mark.asyncio
async def test_export_filters(client, auth_headers) -> None:
    headers = await auth_headers("exp_filters")
    await _seed(client, headers)

    income = _csv_rows(await client.get(f"{URL}?type=income", headers=headers))
    one_day = _csv_rows(
        await client.get(f"{URL}?date_from=2026-11-11&date_to=2026-11-11", headers=headers)
    )

    assert len(income) == 2
    assert len(one_day) == 2


@pytest.mark.asyncio
async def test_export_validation(client, auth_headers) -> None:
    headers = await auth_headers("exp_validation")

    bad_format = await client.get(f"{URL}?format=pdf", headers=headers)
    bad_range = await client.get(f"{URL}?date_from=2026-12-02&date_to=2026-12-01", headers=headers)
    bad_type = await client.get(f"{URL}?type=other", headers=headers)

    assert bad_format.status_code == 422
    assert bad_range.status_code == 400
    assert bad_type.status_code == 422


@pytest.mark.asyncio
async def test_export_requires_auth(client) -> None:
    assert (await client.get(URL)).status_code == 401


@pytest.mark.asyncio
async def test_export_isolated_between_users(client, auth_headers) -> None:
    owner = await auth_headers("exp_owner")
    stranger = await auth_headers("exp_stranger")
    await _seed(client, owner)

    rows = _csv_rows(await client.get(URL, headers=stranger))

    assert rows == [HEADER]


@pytest.mark.asyncio
async def test_group_export_for_member_and_outsider(client, auth_headers) -> None:
    owner = await auth_headers("exp_grp_owner")
    member = await auth_headers("exp_grp_member")
    outsider = await auth_headers("exp_grp_outsider")

    group_id = (await client.post(f"{BASE}/groups", headers=owner, json={"name": "Family"})).json()[
        "id"
    ]
    await client.post(
        f"{BASE}/groups/{group_id}/members",
        headers=owner,
        json={"username": "exp_grp_member"},
    )
    await _seed(client, owner, group_id=group_id)

    member_rows = _csv_rows(await client.get(f"{URL}?group_id={group_id}", headers=member))
    outsider_response = await client.get(f"{URL}?group_id={group_id}", headers=outsider)

    assert len(member_rows) == 4
    assert outsider_response.status_code == 404


async def test_export_xlsx(client, auth_headers) -> None:
    headers = await auth_headers("xlsx_user")
    category_id = await create_category(client, headers, "Food", "expense")
    await create_transaction(client, headers, category_id, title="Lunch", amount="300.00")

    response = await client.get(f"{BASE}/export/transactions?format=xlsx", headers=headers)
    assert response.status_code == 200
    assert response.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    sheet = openpyxl.load_workbook(io.BytesIO(response.content)).active
    assert sheet.max_row == 2
    assert sheet.cell(row=1, column=1).value == "ID"
    assert sheet.cell(row=2, column=5).value == "Lunch"


async def test_export_rejects_unknown_format(client, auth_headers) -> None:
    headers = await auth_headers("fmt_user")
    response = await client.get(f"{BASE}/export/transactions?format=pdf", headers=headers)
    assert response.status_code == 422


async def test_export_rejects_inverted_dates(client, auth_headers) -> None:
    headers = await auth_headers("dates_user")
    response = await client.get(
        f"{BASE}/export/transactions?date_from=2026-12-31&date_to=2026-01-01",
        headers=headers,
    )
    assert response.status_code == 400
