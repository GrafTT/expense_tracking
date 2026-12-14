import pytest

from tests.helpers import BASE, create_category, create_transaction

pytestmark = pytest.mark.asyncio


async def test_category_listing_pagination_and_rename(client, auth_headers) -> None:
    headers = await auth_headers("cat_owner")
    food = await create_category(client, headers, "Food", "expense")
    salary = await create_category(client, headers, "Salary", "income")

    income = (await client.get(f"{BASE}/categories?type=income", headers=headers)).json()
    page_two = (await client.get(f"{BASE}/categories?size=1&page=2", headers=headers)).json()
    renamed = await client.patch(
        f"{BASE}/categories/{food}", headers=headers, json={"name": "Groceries"}
    )

    assert income["total"] == 1
    assert income["items"][0]["id"] == salary
    assert page_two["pages"] == 2
    assert len(page_two["items"]) == 1
    assert renamed.status_code == 200
    assert (await client.get(f"{BASE}/categories/{food}", headers=headers)).json()[
        "name"
    ] == "Groceries"


@pytest.mark.asyncio
async def test_category_update_and_delete_conflicts(client, auth_headers) -> None:
    headers = await auth_headers("cat_conflicts")
    first = await create_category(client, headers, "Food")
    second = await create_category(client, headers, "Taxi")
    await create_transaction(client, headers, first)

    duplicate_name = await client.patch(
        f"{BASE}/categories/{second}", headers=headers, json={"name": "Food"}
    )
    change_type = await client.patch(
        f"{BASE}/categories/{first}", headers=headers, json={"type": "income"}
    )
    delete_used = await client.delete(f"{BASE}/categories/{first}", headers=headers)
    delete_free = await client.delete(f"{BASE}/categories/{second}", headers=headers)

    assert duplicate_name.status_code == 409
    assert change_type.status_code == 409
    assert delete_used.status_code == 409
    assert delete_free.status_code == 204
    assert (await client.get(f"{BASE}/categories/{second}", headers=headers)).status_code == 404


@pytest.mark.asyncio
async def test_category_isolation_between_users(client, auth_headers) -> None:
    owner = await auth_headers("cat_a")
    stranger = await auth_headers("cat_b")
    category = await create_category(client, owner)
    url = f"{BASE}/categories/{category}"

    assert (await client.get(url, headers=stranger)).status_code == 404
    assert (await client.patch(url, headers=stranger, json={"name": "X"})).status_code == 404
    assert (await client.delete(url, headers=stranger)).status_code == 404
    assert (await client.get(f"{BASE}/categories/999999", headers=owner)).status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "query",
    ["size=0", "size=101", "page=0", "type=other"],
)
async def test_category_list_validation(client, auth_headers, query) -> None:
    headers = await auth_headers("cat_validation")

    assert (await client.get(f"{BASE}/categories?{query}", headers=headers)).status_code == 422


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "payload",
    [{"name": "", "type": "expense"}, {"name": "X", "type": "other"}, {"type": "expense"}],
)
async def test_category_create_validation(client, auth_headers, payload) -> None:
    headers = await auth_headers("cat_create_validation")

    assert (
        await client.post(f"{BASE}/categories", headers=headers, json=payload)
    ).status_code == 422


@pytest.mark.asyncio
async def test_transaction_lifecycle(client, auth_headers) -> None:
    headers = await auth_headers("tx_lifecycle")
    category = await create_category(client, headers)
    transaction = await create_transaction(client, headers, category)
    url = f"{BASE}/transactions/{transaction['id']}"

    fetched = await client.get(url, headers=headers)
    updated = await client.patch(url, headers=headers, json={"title": "Dinner", "amount": "250.50"})
    deleted = await client.delete(url, headers=headers)

    assert fetched.status_code == 200
    assert updated.json()["title"] == "Dinner"
    assert float(updated.json()["amount"]) == 250.5
    assert deleted.status_code == 204
    assert (await client.get(url, headers=headers)).status_code == 404


@pytest.mark.asyncio
async def test_transaction_update_validation(client, auth_headers) -> None:
    headers = await auth_headers("tx_update_validation")
    other = await auth_headers("tx_update_other")
    category = await create_category(client, headers)
    foreign_category = await create_category(client, other)
    transaction = await create_transaction(client, headers, category)
    url = f"{BASE}/transactions/{transaction['id']}"

    type_mismatch = await client.patch(url, headers=headers, json={"type": "income"})
    zero_amount = await client.patch(url, headers=headers, json={"amount": "0"})
    three_decimals = await client.patch(url, headers=headers, json={"amount": "1.234"})
    foreign = await client.patch(url, headers=headers, json={"category_id": foreign_category})

    assert type_mismatch.status_code == 400
    assert zero_amount.status_code == 422
    assert three_decimals.status_code == 422
    assert foreign.status_code == 404


@pytest.mark.asyncio
async def test_transaction_isolation_between_users(client, auth_headers) -> None:
    owner = await auth_headers("tx_iso_a")
    stranger = await auth_headers("tx_iso_b")
    transaction = await create_transaction(client, owner, await create_category(client, owner))
    url = f"{BASE}/transactions/{transaction['id']}"

    assert (await client.get(url, headers=stranger)).status_code == 404
    assert (await client.patch(url, headers=stranger, json={"title": "X"})).status_code == 404
    assert (await client.delete(url, headers=stranger)).status_code == 404
    assert (await client.get(f"{BASE}/transactions", headers=stranger)).json()["total"] == 0


@pytest.mark.asyncio
async def test_group_transaction_access_rules(client, auth_headers) -> None:
    owner = await auth_headers("grp_tx_owner")
    member = await auth_headers("grp_tx_member")
    outsider = await auth_headers("grp_tx_outsider")

    group_id = (await client.post(f"{BASE}/groups", headers=owner, json={"name": "Family"})).json()[
        "id"
    ]
    await client.post(
        f"{BASE}/groups/{group_id}/members", headers=owner, json={"username": "grp_tx_member"}
    )
    transaction = await create_transaction(
        client, owner, await create_category(client, owner), group_id=group_id
    )
    url = f"{BASE}/transactions/{transaction['id']}"
    outsider_category = await create_category(client, outsider)

    denied_create = await client.post(
        f"{BASE}/transactions",
        headers=outsider,
        json={
            "title": "Sneaky",
            "type": "expense",
            "amount": "5.00",
            "transaction_date": "2026-11-10",
            "category_id": outsider_category,
            "group_id": group_id,
        },
    )

    assert (await client.get(url, headers=member)).status_code == 200
    assert (await client.patch(url, headers=member, json={"title": "Hacked"})).status_code == 403
    assert (await client.delete(url, headers=member)).status_code == 403
    assert (await client.get(url, headers=outsider)).status_code == 404
    assert denied_create.status_code == 403


@pytest.mark.asyncio
async def test_transaction_filters_sorting_pagination(client, auth_headers) -> None:
    headers = await auth_headers("tx_lister")
    alpha = await create_category(client, headers, "Alpha")
    beta = await create_category(client, headers, "Beta")
    await create_transaction(
        client, headers, alpha, title="Lunch", amount="30.00", transaction_date="2026-11-01"
    )
    await create_transaction(
        client, headers, beta, title="Taxi", amount="10.00", transaction_date="2026-11-02"
    )
    await create_transaction(
        client, headers, beta, title="Dinner", amount="20.00", transaction_date="2026-11-03"
    )

    async def listing(query: str) -> dict:
        response = await client.get(f"{BASE}/transactions?{query}", headers=headers)
        assert response.status_code == 200, response.text
        return response.json()

    by_amount = await listing("sort_by=amount&sort_order=asc")
    default = await listing("")
    by_category = await listing("sort_by=category&sort_order=asc")
    page_two = await listing("size=2&page=2")

    assert [float(item["amount"]) for item in by_amount["items"]] == [10.0, 20.0, 30.0]
    assert [item["title"] for item in default["items"]] == ["Dinner", "Taxi", "Lunch"]
    assert by_category["items"][0]["category_id"] == alpha
    assert (await listing(f"category_id={beta}"))["total"] == 2
    assert (await listing("search=lun"))["total"] == 1
    assert (await listing("date_from=2026-11-02&date_to=2026-11-02"))["total"] == 1
    assert (page_two["total"], page_two["pages"], len(page_two["items"])) == (3, 2, 1)

    for bad in (
        "page=0",
        "size=0",
        "size=101",
        "sort_by=title",
        "sort_order=up",
        "type=other",
        "date_from=not-a-date",
    ):
        assert (await client.get(f"{BASE}/transactions?{bad}", headers=headers)).status_code == 422
