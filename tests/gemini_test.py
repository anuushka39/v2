
import pytest
from types import SimpleNamespace
from unittest.mock import AsyncMock

from app.integrations import gemini


@pytest.mark.anyio
async def test_gemini_response(monkeypatch):
    expected_response = "VitaMind Gemini connected!"

    mock_generate = AsyncMock(
        return_value=SimpleNamespace(text=expected_response)
    )

    monkeypatch.setattr(
        gemini.client.aio.models,
        "generate_content",
        mock_generate,
    )

    response = await gemini.generate_response(
        "Reply with exactly: VitaMind Gemini connected!"
    )

    assert isinstance(response, str)
    assert response == expected_response

    mock_generate.assert_awaited_once()
