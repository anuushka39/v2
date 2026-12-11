from google import genai
from google.genai import types
from app.core.config import settings
from app.schemas.schemas import MealAnalysisResponse

client = genai.Client(api_key=settings.GEMINI_API_KEY)

async def generate_response(prompt: str) -> str:
    """Generate a normal text response using Gemini."""
    response = await client.aio.models.generate_content(model="gemini-3.5-flash-lite", contents=prompt)
    return response.text or ""

async def analyze_meal(prompt: str, image_bytes: bytes | None = None, mime_type: str | None = None) -> MealAnalysisResponse:
    """Analyze a meal using text, an image, or both."""
    contents = [prompt]
    if image_bytes is not None:
        if not mime_type:
            raise ValueError("Image MIME type is required.")
        contents.append(
            types.Part.from_bytes(
                data=image_bytes,
                mime_type=mime_type
            )
        )
    analysis_prompt = """
    Analyze the food provided by the user.
    Identify the food items and estimate their quantities
    and nutritional values.
    Return realistic estimates for:
    - Calories
    - Protein
    - Carbohydrates
    - Fats
    Provide nutritional values for individual items
    and calculate the overall meal totals.
    Do not invent precise quantities when they cannot
    be determined. Mention uncertainty in the notes.
    If the food cannot be identified, explain that
    in the notes rather than inventing nutritional data.
    User's request:
    """ + prompt
    contents[0] = analysis_prompt
    response = await client.aio.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=contents,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=MealAnalysisResponse,
            temperature=0.2
        )
    )
    if response.parsed is not None:
        return MealAnalysisResponse.model_validate(response.parsed)
    if not response.text:
        raise ValueError("Gemini returned an empty response.")
    return MealAnalysisResponse.model_validate_json(response.text)
