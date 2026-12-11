import pytest
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database.models import Reminder
from app.repositories.reminders import ReminderRepository

async def create_test_user(client):
    response = await client.post(
        "/users/",
        json={
            "name": "Reminder Test User",
            "telegram_id": "reminder-test-user",
        },
    )
    assert response.status_code == 201
    return response.json()["id"]

async def create_test_reminder(client, user_id):
    return await client.post(
        "/reminders/",
        json={
            "user_id": user_id,
            "reminder_type": "water",
            "message": "Drink water",
            "scheduled_at": "2026-12-12T09:00:00",
        },
    )

@pytest.mark.anyio
async def test_create_reminder(client):
    user_id = await create_test_user(client)
    response = await create_test_reminder(client, user_id)
    assert response.status_code == 201
    data = response.json()
    assert data["user_id"] == user_id
    assert data["reminder_type"] == "water"
    assert data["message"] == "Drink water"
    assert data["is_active"] is True

@pytest.mark.anyio
async def test_create_reminder_for_nonexistent_user(client):
    response = await client.post(
        "/reminders/",
        json={
            "user_id": 99999,
            "reminder_type": "water",
            "message": "Drink water",
            "scheduled_at": "2026-12-12T09:00:00",
        },
    )
    assert response.status_code == 404

@pytest.mark.anyio
async def test_create_reminder_invalid_type(client):
    user_id = await create_test_user(client)
    response = await client.post(
        "/reminders/",
        json={
            "user_id": user_id,
            "reminder_type": "invalid",
            "scheduled_at": "2026-12-12T09:00:00",
        },
    )
    assert response.status_code == 422

@pytest.mark.anyio
async def test_get_existing_reminder(client):
    user_id = await create_test_user(client)
    created = await create_test_reminder(client, user_id)
    reminder_id = created.json()["id"]
    response = await client.get(
        f"/reminders/{reminder_id}?user_id={user_id}"
    )
    assert response.status_code == 200
    assert response.json()["id"] == reminder_id

@pytest.mark.anyio
async def test_get_reminder_for_wrong_user(client):
    user_id = await create_test_user(client)
    another_user = await client.post(
        "/users/",
        json={
            "name": "Another User",
            "telegram_id": "another-reminder-user",
        },
    )
    another_user_id = another_user.json()["id"]
    created = await create_test_reminder(client, user_id)
    reminder_id = created.json()["id"]
    response = await client.get(
        f"/reminders/{reminder_id}?user_id={another_user_id}"
    )
    assert response.status_code == 404

@pytest.mark.anyio
async def test_get_user_reminders(client):
    user_id = await create_test_user(client)
    for reminder_type in ["water", "meal", "sleep"]:
        await client.post(
            "/reminders/",
            json={
                "user_id": user_id,
                "reminder_type": reminder_type,
                "scheduled_at": "2026-12-12T09:00:00",
            },
        )
    response = await client.get(
        f"/reminders/?user_id={user_id}"
    )
    assert response.status_code == 200
    assert len(response.json()) == 3

@pytest.mark.anyio
async def test_filter_reminders_by_type(client):
    user_id = await create_test_user(client)
    for reminder_type in ["water", "meal", "water"]:
        await client.post(
            "/reminders/",
            json={
                "user_id": user_id,
                "reminder_type": reminder_type,
                "scheduled_at": "2026-12-12T09:00:00",
            },
        )
    response = await client.get(
        f"/reminders/?user_id={user_id}&reminder_type=water"
    )
    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.anyio
async def test_filter_active_reminders(client):
    user_id = await create_test_user(client)
    await client.post(
        "/reminders/",
        json={
            "user_id": user_id,
            "reminder_type": "water",
            "scheduled_at": "2026-12-12T09:00:00",
            "is_active": True,
        },
    )
    await client.post(
        "/reminders/",
        json={
            "user_id": user_id,
            "reminder_type": "meal",
            "scheduled_at": "2026-12-12T10:00:00",
            "is_active": False,
        },
    )
    response = await client.get(
        f"/reminders/?user_id={user_id}&is_active=true"
    )
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["is_active"] is True

@pytest.mark.anyio
async def test_update_reminder(client):
    user_id = await create_test_user(client)
    created = await create_test_reminder(client, user_id)
    reminder_id = created.json()["id"]
    response = await client.patch(
        f"/reminders/{reminder_id}?user_id={user_id}",
        json={
            "message": "Drink 500ml water",
            "is_active": False,
        },
    )
    assert response.status_code == 200
    assert response.json()["message"] == "Drink 500ml water"
    assert response.json()["is_active"] is False


@pytest.mark.anyio
async def test_update_reminder_empty_payload(client):
    user_id = await create_test_user(client)
    created = await create_test_reminder(client, user_id)
    reminder_id = created.json()["id"]
    response = await client.patch(
        f"/reminders/{reminder_id}?user_id={user_id}",
        json={},
    )
    assert response.status_code == 422


@pytest.mark.anyio
async def test_get_reminders_empty_history(client):
    user_id = await create_test_user(client)
    response = await client.get(
        f"/reminders/?user_id={user_id}"
    )
    assert response.status_code == 200
    assert response.json() == []

@pytest.mark.anyio
async def test_get_due_reminders(client, test_engine):
    user_id = await create_test_user(client)
    now = datetime.now()

    session_factory = async_sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )

    async with session_factory() as db:
        reminders = [
            Reminder(
                user_id=user_id,
                reminder_type="water",
                scheduled_at=now - timedelta(minutes=30),
                last_sent_at=None,
                is_active=True,
            ),
            Reminder(
                user_id=user_id,
                reminder_type="meal",
                scheduled_at=now - timedelta(minutes=30),
                last_sent_at=now - timedelta(minutes=16),
                is_active=True,
            ),
            Reminder(
                user_id=user_id,
                reminder_type="sleep",
                scheduled_at=now - timedelta(minutes=30),
                last_sent_at=now - timedelta(minutes=5),
                is_active=True,
            ),
            Reminder(
                user_id=user_id,
                reminder_type="exercise",
                scheduled_at=now + timedelta(minutes=10),
                is_active=True,
            ),
            Reminder(
                user_id=user_id,
                reminder_type="custom",
                scheduled_at=now - timedelta(minutes=30),
                is_active=False,
            ),
        ]

        db.add_all(reminders)
        await db.commit()

        due = await ReminderRepository.get_due_reminders(db, now)

        assert len(due) == 2
        assert {r.reminder_type for r in due} == {"water", "meal"}
