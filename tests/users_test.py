import pytest

USER_DATA = {
    "name": "Anushka",
    "telegram_id": "test_telegram_123",
    "timezone": "Asia/Kolkata",
    "preferences": {
        "diet": "vegetarian"
    },
}


@pytest.mark.anyio
async def test_create_user(client):
    response = await client.post(
        "/users/",
        json=USER_DATA,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["id"] is not None
    assert data["name"] == USER_DATA["name"]
    assert data["telegram_id"] == USER_DATA["telegram_id"]
    assert data["timezone"] == "Asia/Kolkata"


@pytest.mark.anyio
async def test_duplicate_telegram_id(client):
    first = await client.post("/users/", json=USER_DATA)
    second = await client.post("/users/", json=USER_DATA)

    assert first.status_code == 201
    assert second.status_code == 409


@pytest.mark.anyio
async def test_get_existing_user(client):
    created = await client.post("/users/", json=USER_DATA)
    user_id = created.json()["id"]

    response = await client.get(f"/users/{user_id}")

    assert response.status_code == 200
    assert response.json()["id"] == user_id


@pytest.mark.anyio
async def test_get_nonexistent_user(client):
    response = await client.get("/users/99999")

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found."


@pytest.mark.anyio
async def test_get_users_empty(client):
    response = await client.get("/users/")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.anyio
async def test_get_all_users(client):
    first_user = USER_DATA.copy()
    second_user = USER_DATA.copy()

    first_user["telegram_id"] = "telegram_001"
    second_user["telegram_id"] = "telegram_002"

    await client.post("/users/", json=first_user)
    await client.post("/users/", json=second_user)

    response = await client.get("/users/")

    assert response.status_code == 200
    assert len(response.json()) == 2
