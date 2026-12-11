
import pytest
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession

from app.database.models import User


@pytest.mark.anyio
async def test_analyze_and_create_meal(client, test_engine):

    # Create a test user
    user_response = await client.post(
        "/users/",
        json={
            "name": "Test User",
            "telegram_id": "meal_analysis_test_001"
        }
    )

    assert user_response.status_code == 201

    # Retrieve the created user's ID
    TestSessionFactory = async_sessionmaker(
        test_engine,
        class_=AsyncSession,
        expire_on_commit=False
    )

    async with TestSessionFactory() as db:
        result = await db.execute(
            select(User).where(
                User.telegram_id == "meal_analysis_test_001"
            )
        )
        user = result.scalar_one()
        user_id = user.id

    # Load food image and analyze meal
    image_path = Path(__file__).parent / "assets" / "dal-rice.jpg"

    with image_path.open("rb") as image:
        response = await client.post(
            "/meals/analyze",
            data={
                "user_id": str(user_id),
                "prompt": "Identify the food and estimate its nutritional values."
            },
            files={
                "image": (
                    "dal-rice.jpg",
                    image,
                    "image/jpeg"
                )
            }
        )

    print("\nMeal Analysis API Response:")
    print(response.json())

    assert response.status_code == 201

    meal = response.json()

    assert meal["id"] is not None
    assert meal["user_id"] == user_id
    assert meal["description"]
    assert len(meal["items"]) > 0
    assert meal["calories"] is not None

    # Verify meal was saved
    saved_meal = await client.get(f"/meals/{meal['id']}")

    assert saved_meal.status_code == 200
    assert saved_meal.json()["id"] == meal["id"]
