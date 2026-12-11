import pytest

async def create_test_user(client):
    response = await client.post(
        "/users/",
        json={
            "name": "Health Test User",
            "telegram_id": "health-test-user",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]

@pytest.mark.anyio
async def test_create_health_log(client):
    user_id = await create_test_user(client)
    response = await client.post(
        "/health/",
        json={
            "user_id": user_id,
            "log_type": "water",
            "value": 500,
            "unit": "ml",
            "details": {"source": "manual"},
            "logged_at": "2026-12-11T09:00:00",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["user_id"] == user_id
    assert data["log_type"] == "water"
    assert float(data["value"]) == 500
    assert data["unit"] == "ml"

@pytest.mark.anyio
async def test_create_health_log_for_nonexistent_user(client):
    response = await client.post(
        "/health/",
        json={
            "user_id": 99999,
            "log_type": "water",
            "value": 500,
            "unit": "ml",
            "logged_at": "2026-12-11T09:00:00",
        },
    )
    assert response.status_code == 404

@pytest.mark.anyio
async def test_create_health_log_invalid_type(client):
    user_id = await create_test_user(client)
    response = await client.post(
        "/health/",
        json={
            "user_id": user_id,
            "log_type": "invalid",
            "value": 500,
            "unit": "ml",
            "logged_at": "2026-12-11T09:00:00",
        },
    )
    assert response.status_code == 422

@pytest.mark.anyio
async def test_create_health_log_negative_value(client):
    user_id = await create_test_user(client)
    response = await client.post(
        "/health/",
        json={
            "user_id": user_id,
            "log_type": "water",
            "value": -100,
            "unit": "ml",
            "logged_at": "2026-12-11T09:00:00",
        },
    )
    assert response.status_code == 422

@pytest.mark.anyio
async def test_get_existing_health_log(client):
    user_id = await create_test_user(client)
    created = await client.post(
        "/health/",
        json={
            "user_id": user_id,
            "log_type": "sleep",
            "value": 7,
            "unit": "hours",
            "logged_at": "2026-12-11T07:00:00",
        },
    )
    log_id = created.json()["id"]
    response = await client.get(
        f"/health/{log_id}?user_id={user_id}"
    )
    assert response.status_code == 200
    assert response.json()["id"] == log_id

@pytest.mark.anyio
async def test_get_health_log_for_wrong_user(client):
    user_id = await create_test_user(client)
    another_user_id = await client.post(
        "/users/",
        json={
            "name": "Another User",
            "telegram_id": "another-health-user",
        },
    )
    another_user_id = another_user_id.json()["id"]
    created = await client.post(
        "/health/",
        json={
            "user_id": user_id,
            "log_type": "weight",
            "value": 55,
            "unit": "kg",
            "logged_at": "2026-12-11T08:00:00",
        },
    )
    log_id = created.json()["id"]
    response = await client.get(
        f"/health/{log_id}?user_id={another_user_id}"
    )
    assert response.status_code == 404

@pytest.mark.anyio
async def test_get_user_health_logs(client):
    user_id = await create_test_user(client)
    for log_type, value, unit in [
        ("water", 500, "ml"),
        ("sleep", 7, "hours"),
        ("exercise", 30, "minutes"),
    ]:
        await client.post(
            "/health/",
            json={
                "user_id": user_id,
                "log_type": log_type,
                "value": value,
                "unit": unit,
                "logged_at": "2026-12-11T09:00:00",
            },
        )
    response = await client.get(
        f"/health/?user_id={user_id}"
    )
    assert response.status_code == 200
    assert len(response.json()) == 3

@pytest.mark.anyio
async def test_filter_health_logs_by_type(client):
    user_id = await create_test_user(client)
    for log_type in ["water", "sleep", "water"]:
        await client.post(
            "/health/",
            json={
                "user_id": user_id,
                "log_type": log_type,
                "value": 5,
                "unit": "test",
                "logged_at": "2026-12-11T09:00:00",
            },
        )
    response = await client.get(
        f"/health/?user_id={user_id}&log_type=water"
    )
    assert response.status_code == 200
    assert len(response.json()) == 2
    assert all(
        log["log_type"] == "water"
        for log in response.json()
    )

@pytest.mark.anyio
async def test_health_logs_pagination(client):
    user_id = await create_test_user(client)
    for i in range(5):
        await client.post(
            "/health/",
            json={
                "user_id": user_id,
                "log_type": "water",
                "value": 100 + i,
                "unit": "ml",
                "logged_at": f"2026-12-11T09:0{i}:00",
            },
        )
    response = await client.get(
        f"/health/?user_id={user_id}&limit=2&offset=1"
    )
    assert response.status_code == 200
    assert len(response.json()) == 2

@pytest.mark.anyio
async def test_health_logs_invalid_date_range(client):
    user_id = await create_test_user(client)
    response = await client.get(
        f"/health/?user_id={user_id}"
        "&start_date=2026-12-12T00:00:00"
        "&end_date=2026-12-11T00:00:00"
    )
    assert response.status_code == 422

@pytest.mark.anyio
async def test_health_logs_empty_history(client):
    user_id = await create_test_user(client)
    response = await client.get(f"/health/?user_id={user_id}")
    assert response.status_code == 200
    assert response.json() == []
