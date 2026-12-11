import pytest

async def create_test_user(client):
    response = await client.post(
        "/users/",
        json={
            "name": "Test User",
            "telegram_id": "test-message-user",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]


@pytest.mark.anyio
async def test_create_message(client):
    user_id = await create_test_user(client)
    response = await client.post(
        "/messages/",
        json={
            "user_id": user_id,
            "role": "user",
            "content": "Hello VitaMind!",
        },
    )
    assert response.status_code == 201
    data = response.json()
    assert data["user_id"] == user_id
    assert data["role"] == "user"
    assert data["content"] == "Hello VitaMind!"
    assert "id" in data
    assert "created_at" in data


@pytest.mark.anyio
async def test_create_message_for_nonexistent_user(client):
    response = await client.post(
        "/messages/",
        json={
            "user_id": 99999,
            "role": "user",
            "content": "Hello!",
        },
    )

    assert response.status_code == 404


@pytest.mark.anyio
async def test_create_message_invalid_role(client):
    user_id = await create_test_user(client)
    response = await client.post(
        "/messages/",
        json={
            "user_id": user_id,
            "role": "invalid",
            "content": "Hello!",
        },
    )
    assert response.status_code == 422


@pytest.mark.anyio
async def test_create_message_empty_content(client):
    user_id = await create_test_user(client)
    response = await client.post(
        "/messages/",
        json={
            "user_id": user_id,
            "role": "user",
            "content": "",
        },
    )
    assert response.status_code == 422


@pytest.mark.anyio
async def test_get_existing_message(client):
    user_id = await create_test_user(client)
    created = await client.post(
        "/messages/",
        json={
            "user_id": user_id,
            "role": "user",
            "content": "Test message",
        },
    )
    message_id = created.json()["id"]
    response = await client.get(f"/messages/{message_id}?user_id={user_id}")
    assert response.status_code == 200
    assert response.json()["id"] == message_id


@pytest.mark.anyio
async def test_get_nonexistent_message(client):
    user_id = await create_test_user(client)
    response = await client.get(f"/messages/99999?user_id={user_id}")
    assert response.status_code == 404


@pytest.mark.anyio
async def test_get_conversation_history(client):
    user_id = await create_test_user(client)
    contents = ["Hello", "How are you?", "Goodbye"]
    for content in contents:
        await client.post(
            "/messages/",
            json={
                "user_id": user_id,
                "role": "user",
                "content": content,
            },
        )

    response = await client.get(f"/messages/?user_id={user_id}")
    assert response.status_code == 200
    messages = response.json()
    assert len(messages) == 3
    assert [message["content"] for message in messages] == contents


@pytest.mark.anyio
async def test_conversation_history_pagination(client):
    user_id = await create_test_user(client)
    for i in range(5):
        await client.post(
            "/messages/",
            json={
                "user_id": user_id,
                "role": "user",
                "content": f"Message {i}",
            },
        )
    response = await client.get(f"/messages/?user_id={user_id}&limit=2&offset=1")
    assert response.status_code == 200
    assert len(response.json()) == 2
    assert response.json()[0]["content"] == "Message 1"
    assert response.json()[1]["content"] == "Message 2"


@pytest.mark.anyio
async def test_conversation_history_empty(client):
    user_id = await create_test_user(client)
    response = await client.get(f"/messages/?user_id={user_id}")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.anyio
async def test_conversation_history_invalid_user(client):
    response = await client.get("/messages/?user_id=99999")
    assert response.status_code == 404
