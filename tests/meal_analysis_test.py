
import pytest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

from app.integrations import gemini
from app.schemas.schemas import MealAnalysisResponse


@pytest.mark.anyio
async def test_analyze_meal_image(monkeypatch):
    image_path = Path(__file__).parent / "assets" / "dal-rice.jpg"
    image_bytes = image_path.read_bytes()

    mock_response = SimpleNamespace(
        parsed=MealAnalysisResponse(
            meal_type="lunch",
            description="Dal, rice and salad",
            items=[
                {
                    "name": "Dal",
                    "unit": "1 bowl",
                    "calories": 180,
                    "protein": 10,
                    "carbohydrates": 25,
                    "fats": 5,
                },
                {
                    "name": "Rice",
                    "unit": "1 cup",
                    "calories": 200,
                    "protein": 4,
                    "carbohydrates": 45,
                    "fats": 1,
                },
            ],
            calories=380,
            protein=14,
            carbohydrates=70,
            fats=6,
            notes="Estimated nutritional values.",
        ),
        text=None,
    )

    mock_generate = AsyncMock(return_value=mock_response)

    monkeypatch.setattr(
        gemini.client.aio.models,
        "generate_content",
        mock_generate,
    )

    result = await gemini.analyze_meal(
        prompt="Identify the food and estimate its nutritional values.",
        image_bytes=image_bytes,
        mime_type="image/jpeg",
    )

    assert isinstance(result, MealAnalysisResponse)
    assert result.meal_type == "lunch"
    assert result.description == "Dal, rice and salad"
    assert len(result.items) == 2
    assert result.calories == 380
    assert result.protein == 14
    assert result.carbohydrates == 70
    assert result.fats == 6

    mock_generate.assert_awaited_once()

    print("\nMeal Analysis Result:")
    print(result.model_dump_json(indent=4))
