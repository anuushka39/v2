
import pytest


async def create_chat_user(client):
    response = await client.post(
        "/users/",
        json={
            "name": "Chat Test User",
            "telegram_id": "chat-test-user"
        }
    )
    assert response.status_code == 201
    return response.json()["id"]


@pytest.mark.anyio
async def test_chat_saves_both_messages(client, monkeypatch):

    async def mock_generate_response(prompt):
        assert "Hello VitaMind!" in prompt
        return "Hello! How can I help you?"

    monkeypatch.setattr(
        "app.services.messages.generate_response",
        mock_generate_response
    )

    user_id = await create_chat_user(client)

    response = await client.post(
        "/messages/chat",
        json={
            "user_id": user_id,
            "content": "Hello VitaMind!"
        }
    )

    assert response.status_code == 200
    assert response.json()["reply"] == "Hello! How can I help you?"

    history = await client.get(
        f"/messages/?user_id={user_id}"
    )

    messages = history.json()

    assert len(messages) == 2
    assert messages[0]["role"] == "user"
    assert messages[0]["content"] == "Hello VitaMind!"
    assert messages[1]["role"] == "assistant"
    assert messages[1]["content"] == "Hello! How can I help you?"


@pytest.mark.anyio
async def test_chat_remembers_previous_messages(client, monkeypatch):

    prompts = []

    async def mock_generate_response(prompt):
        prompts.append(prompt)
        return f"Reply {len(prompts)}"

    monkeypatch.setattr(
        "app.services.messages.generate_response",
        mock_generate_response
    )

    user_id = await create_chat_user(client)

    # First conversation
    await client.post(
        "/messages/chat",
        json={
            "user_id": user_id,
            "content": "I had dal and rice for lunch."
        }
    )

    # Follow-up conversation
    response = await client.post(
        "/messages/chat",
        json={
            "user_id": user_id,
            "content": "What did I eat for lunch?"
        }
    )

    assert response.status_code == 200

    second_prompt = prompts[1]

    assert "I had dal and rice for lunch." in second_prompt
    assert "Reply 1" in second_prompt
    assert "What did I eat for lunch?" in second_prompt
