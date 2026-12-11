import pytest
from pathlib import Path
from app.integrations.gemini import analyze_meal
from app.schemas.schemas import MealAnalysisResponse

@pytest.mark.anyio
async def test_analyze_meal_image():
    image_path = Path(__file__).parent / "assets" / "dal-rice.jpg"
    image_bytes = image_path.read_bytes()
    result = await analyze_meal(
        prompt="Identify the food and estimate its nutritional values.",
        image_bytes=image_bytes,
        mime_type="image/jpeg"
    )
    assert isinstance(result, MealAnalysisResponse)
    assert len(result.items) > 0
    assert result.description

    print("\nMeal Analysis Result:")
    print(result.model_dump_json(indent=4))
