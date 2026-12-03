def _seed(client, headers, group_id=None) -> None:
    expense = client.post(
        "/api/v1/categories", headers=headers, json={"name": "Food", "type": "expense"}
    ).json()["id"]
    income = client.post(
        "/api/v1/categories", headers=headers, json={"name": "Salary", "type": "income"}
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
        assert client.post(
            "/api/v1/transactions", headers=headers, json=payload
        ).status_code == 201


def test_summary(client, auth_headers) -> None:
    headers = auth_headers("an_user1")
    _seed(client, headers)

    data = client.get("/api/v1/analytics/summary", headers=headers).json()

    assert float(data["total_income"]) == 5000.0
    assert float(data["total_expense"]) == 1000.0
    assert float(data["balance"]) == 4000.0


def test_by_category_and_chart(client, auth_headers) -> None:
    headers = auth_headers("an_user2")
    _seed(client, headers)

    stats = client.get("/api/v1/analytics/by-category", headers=headers).json()
    assert stats[0]["category_name"] == "Food"
    assert float(stats[0]["percent"]) == 100.0

    chart = client.get("/api/v1/analytics/chart", headers=headers).json()
    assert chart["labels"] == ["Food"]


def test_by_period_and_date_filter(client, auth_headers) -> None:
    headers = auth_headers("an_user3")
    _seed(client, headers)

    periods = client.get(
        "/api/v1/analytics/by-period?group_by=month", headers=headers
    ).json()
    assert len(periods) == 1

    empty = client.get(
        "/api/v1/analytics/summary?date_from=2026-12-01", headers=headers
    ).json()
    assert float(empty["balance"]) == 0.0


def test_invalid_group_by(client, auth_headers) -> None:
    headers = auth_headers("an_user4")
    response = client.get("/api/v1/analytics/by-period?group_by=year", headers=headers)
    assert response.status_code == 422


def test_group_analytics_shared_by_members(client, auth_headers) -> None:
    owner = auth_headers("an_owner")
    member = auth_headers("an_member")

    group_id = client.post(
        "/api/v1/groups", headers=owner, json={"name": "Family"}
    ).json()["id"]
    client.post(
        f"/api/v1/groups/{group_id}/members",
        headers=owner,
        json={"username": "an_member"},
    )
    _seed(client, owner, group_id=group_id)

    data = client.get(
        f"/api/v1/groups/{group_id}/analytics/summary", headers=member
    ).json()
    assert float(data["total_expense"]) == 1000.0


def test_group_analytics_forbidden_for_outsider(client, auth_headers) -> None:
    owner = auth_headers("an_owner2")
    outsider = auth_headers("an_out2")
    group_id = client.post(
        "/api/v1/groups", headers=owner, json={"name": "Closed"}
    ).json()["id"]

    response = client.get(
        f"/api/v1/groups/{group_id}/analytics/summary", headers=outsider
    )
    assert response.status_code == 404
