import pytest
from app.integrations.gemini import generate_response

@pytest.mark.anyio
async def test_gemini_response():
    response = await generate_response("Reply with exactly: VitaMind Gemini connected!")
    assert isinstance(response, str)
    assert len(response) > 0
    print(response)
