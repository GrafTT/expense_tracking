def test_group_lifecycle(client, auth_headers) -> None:
    owner = auth_headers("grp_owner")
    auth_headers("grp_member")

    created = client.post("/api/v1/groups", headers=owner, json={"name": "Family"})
    assert created.status_code == 201
    group_id = created.json()["id"]

    added = client.post(
        f"/api/v1/groups/{group_id}/members",
        headers=owner,
        json={"username": "grp_member"},
    )
    assert added.status_code == 201
    assert len(added.json()["members"]) == 2

    duplicate = client.post(
        f"/api/v1/groups/{group_id}/members",
        headers=owner,
        json={"username": "grp_member"},
    )
    assert duplicate.status_code == 409

    renamed = client.patch(
        f"/api/v1/groups/{group_id}", headers=owner, json={"name": "Home"}
    )
    assert renamed.json()["name"] == "Home"

    assert client.delete(f"/api/v1/groups/{group_id}", headers=owner).status_code == 204
    assert client.get(f"/api/v1/groups/{group_id}", headers=owner).status_code == 404


def test_member_cannot_manage_group(client, auth_headers) -> None:
    owner = auth_headers("own2")
    member = auth_headers("mem2")

    group_id = client.post(
        "/api/v1/groups", headers=owner, json={"name": "Team"}
    ).json()["id"]
    client.post(
        f"/api/v1/groups/{group_id}/members",
        headers=owner,
        json={"username": "mem2"},
    )

    response = client.delete(f"/api/v1/groups/{group_id}", headers=member)
    assert response.status_code == 403


def test_outsider_has_no_access(client, auth_headers) -> None:
    owner = auth_headers("own3")
    outsider = auth_headers("out3")

    group_id = client.post(
        "/api/v1/groups", headers=owner, json={"name": "Private"}
    ).json()["id"]

    response = client.get(f"/api/v1/groups/{group_id}", headers=outsider)
    assert response.status_code == 404


def test_owner_cannot_leave(client, auth_headers) -> None:
    owner = auth_headers("own4")
    me = client.get("/api/v1/users/my_profile", headers=owner).json()["id"]
    group_id = client.post(
        "/api/v1/groups", headers=owner, json={"name": "Solo"}
    ).json()["id"]

    response = client.delete(f"/api/v1/groups/{group_id}/members/{me}", headers=owner)
    assert response.status_code == 400
