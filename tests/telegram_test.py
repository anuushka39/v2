import pytest_asyncio
import pytest
from unittest.mock import AsyncMock, patch

from httpx import ASGITransport, AsyncClient

from app.main import app
from app.core.config import settings


WEBHOOK_URL = "/telegram/webhook"

VALID_HEADERS = {
    "X-Telegram-Bot-Api-Secret-Token": settings.TELEGRAM_WEBHOOK_SECRET
}


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(
        transport=ASGITransport(
            app=app,
            raise_app_exceptions=False,
        ),
        base_url="http://test",
    ) as ac:
        yield ac


@pytest.fixture
def telegram_payload():
    return {
        "update_id": 123456,
        "message": {
            "message_id": 1,
            "from": {
                "id": 987654,
                "is_bot": False,
                "first_name": "Anu",
            },
            "chat": {
                "id": 987654,
                "type": "private",
            },
            "text": "Hello VitaMind",
        },
    }


@pytest.fixture(autouse=True)
def mock_update_repository():
    with (
        patch(
            "app.routes.telegram.TelegramRepository.claim_update",
            new_callable=AsyncMock,
            return_value=True,
        ) as mock_claim,
        patch(
            "app.routes.telegram.TelegramRepository.release_update",
            new_callable=AsyncMock,
        ) as mock_release,
    ):
        yield mock_claim, mock_release


@pytest.mark.asyncio
async def test_invalid_webhook_secret(client, telegram_payload):
    response = await client.post(
        WEBHOOK_URL,
        json=telegram_payload,
        headers={
            "X-Telegram-Bot-Api-Secret-Token": "wrong-secret"
        },
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_missing_webhook_secret(client, telegram_payload):
    response = await client.post(
        WEBHOOK_URL,
        json=telegram_payload,
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_missing_update_id(client):
    response = await client.post(
        WEBHOOK_URL,
        json={"message": {"text": "Hello"}},
        headers=VALID_HEADERS,
    )

    assert response.status_code == 400


@pytest.mark.asyncio
async def test_duplicate_update_is_ignored(
    client, telegram_payload, mock_update_repository
):
    mock_claim, _ = mock_update_repository
    mock_claim.return_value = False

    with (
        patch(
            "app.routes.telegram.UserService.get_or_create_telegram_user",
            new_callable=AsyncMock,
        ) as mock_user,
        patch(
            "app.routes.telegram.MessageService.chat",
            new_callable=AsyncMock,
        ) as mock_chat,
        patch(
            "app.routes.telegram.send_telegram_message",
            new_callable=AsyncMock,
        ) as mock_send,
    ):
        response = await client.post(
            WEBHOOK_URL,
            json=telegram_payload,
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    assert response.json() == {"ok": True, "duplicate": True}

    mock_user.assert_not_awaited()
    mock_chat.assert_not_awaited()
    mock_send.assert_not_awaited()


@pytest.mark.asyncio
async def test_start_command_creates_user_and_sends_welcome(
    client, telegram_payload
):
    telegram_payload["message"]["text"] = "/start"

    with (
        patch(
            "app.routes.telegram.UserService.get_or_create_telegram_user",
            new_callable=AsyncMock,
        ) as mock_user,
        patch(
            "app.routes.telegram.send_telegram_message",
            new_callable=AsyncMock,
        ) as mock_send,
    ):
        mock_user.return_value = AsyncMock(id=1)

        response = await client.post(
            WEBHOOK_URL,
            json=telegram_payload,
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    assert response.json() == {"ok": True}

    mock_user.assert_awaited_once()
    assert mock_user.call_args.kwargs["telegram_id"] == "987654"
    assert mock_user.call_args.kwargs["name"] == "Anu"

    mock_send.assert_awaited_once()
    assert "Welcome to VitaMind" in mock_send.call_args.args[1]


@pytest.mark.asyncio
async def test_text_message_gets_gemini_reply(client, telegram_payload):
    with (
        patch(
            "app.routes.telegram.UserService.get_or_create_telegram_user",
            new_callable=AsyncMock,
        ) as mock_user,
        patch(
            "app.routes.telegram.MessageService.chat",
            new_callable=AsyncMock,
        ) as mock_chat,
        patch(
            "app.routes.telegram.send_telegram_message",
            new_callable=AsyncMock,
        ) as mock_send,
    ):
        mock_user.return_value = AsyncMock(id=5)
        mock_chat.return_value = "Here is your health update."

        response = await client.post(
            WEBHOOK_URL,
            json=telegram_payload,
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    assert response.json() == {"ok": True}

    mock_user.assert_awaited_once()
    mock_chat.assert_awaited_once_with(
        db=mock_chat.call_args.kwargs["db"],
        user_id=5,
        content="Hello VitaMind",
    )
    mock_send.assert_awaited_once_with(
        "987654",
        "Here is your health update.",
    )


@pytest.mark.asyncio
async def test_non_text_update_is_ignored(client, telegram_payload):
    del telegram_payload["message"]["text"]
    telegram_payload["message"]["photo"] = [{"file_id": "photo123"}]

    with (
        patch(
            "app.routes.telegram.UserService.get_or_create_telegram_user",
            new_callable=AsyncMock,
        ) as mock_user,
        patch(
            "app.routes.telegram.MessageService.chat",
            new_callable=AsyncMock,
        ) as mock_chat,
        patch(
            "app.routes.telegram.send_telegram_message",
            new_callable=AsyncMock,
        ) as mock_send,
    ):
        response = await client.post(
            WEBHOOK_URL,
            json=telegram_payload,
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    assert response.json() == {"ok": True}

    mock_user.assert_awaited_once()
    mock_chat.assert_not_awaited()
    mock_send.assert_not_awaited()


@pytest.mark.asyncio
async def test_update_without_message_is_ignored(client):
    response = await client.post(
        WEBHOOK_URL,
        json={"update_id": 123456},
        headers=VALID_HEADERS,
    )

    assert response.status_code == 200
    assert response.json() == {"ok": True}


@pytest.mark.asyncio
@pytest.mark.parametrize("missing_field", ["from", "chat"])
async def test_message_without_sender_or_chat_is_ignored(
    client, telegram_payload, missing_field
):
    del telegram_payload["message"][missing_field]

    with patch(
        "app.routes.telegram.UserService.get_or_create_telegram_user",
        new_callable=AsyncMock,
    ) as mock_user:
        response = await client.post(
            WEBHOOK_URL,
            json=telegram_payload,
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    assert response.json() == {"ok": True}
    mock_user.assert_not_awaited()


@pytest.mark.asyncio
async def test_sender_without_first_name_uses_default_name(
    client, telegram_payload
):
    del telegram_payload["message"]["from"]["first_name"]

    with (
        patch(
            "app.routes.telegram.UserService.get_or_create_telegram_user",
            new_callable=AsyncMock,
        ) as mock_user,
        patch(
            "app.routes.telegram.MessageService.chat",
            new_callable=AsyncMock,
        ) as mock_chat,
        patch(
            "app.routes.telegram.send_telegram_message",
            new_callable=AsyncMock,
        ),
    ):
        mock_user.return_value = AsyncMock(id=2)
        mock_chat.return_value = "Hello!"

        response = await client.post(
            WEBHOOK_URL,
            json=telegram_payload,
            headers=VALID_HEADERS,
        )

    assert response.status_code == 200
    assert mock_user.call_args.kwargs["name"] == "User"


@pytest.mark.asyncio
async def test_failed_processing_releases_update(
    client, telegram_payload, mock_update_repository
):
    _, mock_release = mock_update_repository

    with (
        patch(
            "app.routes.telegram.UserService.get_or_create_telegram_user",
            new_callable=AsyncMock,
            side_effect=RuntimeError("Database failure"),
        ),
    ):
        response = await client.post(
            WEBHOOK_URL,
            json=telegram_payload,
            headers=VALID_HEADERS,
        )

    assert response.status_code == 500
    mock_release.assert_awaited_once_with(
        mock_release.call_args.args[0],
        telegram_payload["update_id"],
    )
