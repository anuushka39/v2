
import pytest
from sqlalchemy import select
from app.database.models import ConversationMessage
from app.repositories.messages import MessageRepository
from sqlalchemy.ext.asyncio import async_sessionmaker, AsyncSession
from tests.messages_test import create_test_user
@pytest.mark.anyio
async def test_message_is_encrypted_in_database(client, test_engine):
    user_id = await create_test_user(client)

    response = await client.post(
        "/messages/",
        json={
            "user_id": user_id,
            "role": "user",
            "content": "My health details are private."
        }
    )

    assert response.status_code == 201

    async with async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )() as db:
        result = await db.execute(
            select(ConversationMessage).where(
                ConversationMessage.user_id == user_id
            )
        )
        message = result.scalar_one()

        assert message.content != "My health details are private."


@pytest.mark.anyio
async def test_message_decrypts_when_retrieved(client):
    user_id = await create_test_user(client)

    content = "I had dal and rice today."

    created = await client.post(
        "/messages/",
        json={
            "user_id": user_id,
            "role": "user",
            "content": content
        }
    )

    message_id = created.json()["id"]

    response = await client.get(
        f"/messages/{message_id}?user_id={user_id}"
    )

    assert response.status_code == 200
    assert response.json()["content"] == content


@pytest.mark.anyio
async def test_conversation_history_decrypts(client):
    user_id = await create_test_user(client)

    contents = ["Hello", "How are you?", "Goodbye"]

    for content in contents:
        await client.post(
            "/messages/",
            json={
                "user_id": user_id,
                "role": "user",
                "content": content
            }
        )

    response = await client.get(
        f"/messages/?user_id={user_id}"
    )

    assert response.status_code == 200
    assert [
        message["content"] for message in response.json()
    ] == contents
