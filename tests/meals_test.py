
import pytest


USER_DATA = {
    "name": "Test User",
    "telegram_id": "meal_test_user",
    "timezone": "Asia/Kolkata",
}

MEAL_DATA = {
    "meal_type": "breakfast",
    "description": "Oats and milk",
    "calories": 350,
    "protein": 15,
    "carbohydrates": 45,
    "fats": 10,
    "consumed_at": "2026-12-10T08:30:00",
}


async def create_test_user(client):
    response = await client.post("/users/", json=USER_DATA)
    assert response.status_code == 201
    return response.json()["id"]


async def create_test_meal(client, user_id, **overrides):
    data = {
        **MEAL_DATA,
        "user_id": user_id,
        **overrides,
    }

    return await client.post("/meals/", json=data)


@pytest.mark.anyio
async def test_create_meal(client):
    user_id = await create_test_user(client)

    response = await create_test_meal(client, user_id)

    assert response.status_code == 201

    data = response.json()

    assert data["user_id"] == user_id
    assert data["meal_type"] == "breakfast"
    assert float(data["calories"]) == 350


@pytest.mark.anyio
async def test_create_meal_for_nonexistent_user(client):
    response = await create_test_meal(client, 99999)

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found."


@pytest.mark.anyio
async def test_create_meal_invalid_calories(client):
    user_id = await create_test_user(client)

    response = await create_test_meal(
        client,
        user_id,
        calories=-100,
    )

    assert response.status_code == 422


@pytest.mark.anyio
async def test_get_existing_meal(client):
    user_id = await create_test_user(client)

    created = await create_test_meal(client, user_id)
    meal_id = created.json()["id"]

    response = await client.get(f"/meals/{meal_id}")

    assert response.status_code == 200
    assert response.json()["id"] == meal_id


@pytest.mark.anyio
async def test_get_nonexistent_meal(client):
    response = await client.get("/meals/99999")

    assert response.status_code == 404


@pytest.mark.anyio
async def test_get_user_meals(client):
    user_id = await create_test_user(client)

    await create_test_meal(client, user_id)
    await create_test_meal(
        client,
        user_id,
        meal_type="lunch",
        calories=600,
    )

    response = await client.get(
        "/meals/",
        params={"user_id": user_id},
    )

    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.anyio
async def test_get_meals_invalid_user(client):
    response = await client.get(
        "/meals/",
        params={"user_id": 99999},
    )

    assert response.status_code == 404


@pytest.mark.anyio
async def test_daily_nutrition_summary(client):
    user_id = await create_test_user(client)

    await create_test_meal(client, user_id)

    await create_test_meal(
        client,
        user_id,
        meal_type="lunch",
        calories=600,
        protein=30,
        carbohydrates=70,
        fats=20,
        consumed_at="2026-12-10T13:30:00",
    )

    response = await client.get(
        f"/meals/daily-summary/{user_id}",
        params={"day": "2026-12-10"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["meal_count"] == 2
    assert data["calories"] == 950
    assert data["protein"] == 45
    assert data["carbohydrates"] == 115
    assert data["fats"] == 30


@pytest.mark.anyio
async def test_daily_summary_empty_day(client):
    user_id = await create_test_user(client)

    response = await client.get(
        f"/meals/daily-summary/{user_id}",
        params={"day": "2026-12-10"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["meal_count"] == 0
    assert data["calories"] == 0
    assert data["protein"] == 0
