import pytest
from httpx import AsyncClient

from tests.helpers import BASE, create_category, create_transaction

pytestmark = pytest.mark.asyncio


@pytest.mark.asyncio
async def test_group_lifecycle(client: AsyncClient, auth_headers) -> None:
    owner = await auth_headers("grp_owner")
    await auth_headers("grp_member")

    created = await client.post("/api/v1/groups", headers=owner, json={"name": "Family"})
    assert created.status_code == 201
    group_id = created.json()["id"]

    added = await client.post(
        f"/api/v1/groups/{group_id}/members",
        headers=owner,
        json={"username": "grp_member"},
    )
    assert added.status_code == 201
    assert len(added.json()["members"]) == 2

    duplicate = await client.post(
        f"/api/v1/groups/{group_id}/members",
        headers=owner,
        json={"username": "grp_member"},
    )
    assert duplicate.status_code == 409

    renamed = await client.patch(f"/api/v1/groups/{group_id}", headers=owner, json={"name": "Home"})
    assert renamed.json()["name"] == "Home"

    assert (await client.delete(f"/api/v1/groups/{group_id}", headers=owner)).status_code == 204
    assert (await client.get(f"/api/v1/groups/{group_id}", headers=owner)).status_code == 404


@pytest.mark.asyncio
async def test_member_cannot_manage_group(client: AsyncClient, auth_headers) -> None:
    owner = await auth_headers("own2")
    member = await auth_headers("mem2")

    group_id = (await client.post("/api/v1/groups", headers=owner, json={"name": "Team"})).json()[
        "id"
    ]
    await client.post(
        f"/api/v1/groups/{group_id}/members",
        headers=owner,
        json={"username": "mem2"},
    )

    response = await client.delete(f"/api/v1/groups/{group_id}", headers=member)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_outsider_has_no_access(client: AsyncClient, auth_headers) -> None:
    owner = await auth_headers("own3")
    outsider = await auth_headers("out3")

    group_id = (
        await client.post("/api/v1/groups", headers=owner, json={"name": "Private"})
    ).json()["id"]

    response = await client.get(f"/api/v1/groups/{group_id}", headers=outsider)
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_owner_cannot_leave(client: AsyncClient, auth_headers) -> None:
    owner = await auth_headers("own4")
    me = (await client.get("/api/v1/users/my_profile", headers=owner)).json()["id"]
    group_id = (await client.post("/api/v1/groups", headers=owner, json={"name": "Solo"})).json()[
        "id"
    ]

    response = await client.delete(f"/api/v1/groups/{group_id}/members/{me}", headers=owner)
    assert response.status_code == 400

async def test_group_analytics_endpoints(client, auth_headers) -> None:
    headers = await auth_headers("ga_owner")
    friend = await auth_headers("ga_friend")
    category_id = await create_category(client, headers, "Food", "expense")

    group_id = (
        await client.post(f"{BASE}/groups", headers=headers, json={"name": "Flat"})
    ).json()["id"]
    await client.post(
        f"{BASE}/groups/{group_id}/members",
        headers=headers,
        json={"username": "ga_friend"},
    )
    await create_transaction(
        client, headers, category_id, amount="40.00", group_id=group_id
    )

    prefix = f"{BASE}/groups/{group_id}/analytics"

    by_category = await client.get(f"{prefix}/by-category?type=expense", headers=friend)
    assert by_category.status_code == 200
    assert float(by_category.json()[0]["total"]) == 40.0

    by_period = await client.get(f"{prefix}/by-period?group_by=day", headers=friend)
    assert by_period.status_code == 200
    assert float(by_period.json()[0]["expense"]) == 40.0

    chart = await client.get(f"{prefix}/chart?type=expense", headers=friend)
    assert chart.status_code == 200
    assert chart.json()["labels"] == ["Food"]
