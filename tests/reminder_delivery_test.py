from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock
import pytest
import app.services.reminders as reminder_service

# Test helpers
class FakeDateTime(datetime):
    current_time = datetime(2026, 12, 11, 10, 0, 0)

    @classmethod
    def now(cls, tz=None):
        return cls.current_time


class FakeSession:
    def __init__(self):
        self.rollback = AsyncMock()

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc, tb):
        return False


class FakeSessionContext:
    def __init__(self, session):
        self.session = session

    async def __aenter__(self):
        return self.session

    async def __aexit__(self, exc_type, exc, tb):
        return False


def create_reminder(
    reminder_id=1,
    telegram_id="123456",
    is_active=True,
    last_sent_at=None,
    scheduled_at=None,
):
    user = SimpleNamespace(
        id=1,
        telegram_id=telegram_id,
    )

    return SimpleNamespace(
        id=reminder_id,
        user_id=1,
        user=user,
        reminder_type="water",
        message="Time to drink water!",
        is_active=is_active,
        scheduled_at=scheduled_at or FakeDateTime.current_time,
        last_sent_at=last_sent_at,
    )


@pytest.fixture
def reminder_setup(monkeypatch):
    session = FakeSession()
    reminders = [
        create_reminder()
    ]

    clock = FakeDateTime.current_time

    monkeypatch.setattr(
        reminder_service,
        "datetime",
        FakeDateTime,
    )

    monkeypatch.setattr(
        reminder_service,
        "SessionFactory",
        lambda: FakeSessionContext(session),
    )

    async def get_due_reminders(db, now):
        return [
            reminder
            for reminder in reminders
            if (
                reminder.is_active
                and reminder.scheduled_at <= now
                and (
                    reminder.last_sent_at is None
                    or reminder.last_sent_at <= now - timedelta(minutes=15)
                )
            )
        ]

    async def mark_as_sent(db, reminder, sent_at):
        reminder.last_sent_at = sent_at
    monkeypatch.setattr(
        reminder_service.ReminderRepository,
        "get_due_reminders",
        staticmethod(get_due_reminders),
    )
    monkeypatch.setattr(reminder_service.ReminderRepository,"mark_as_sent",staticmethod(mark_as_sent),)
    sender = AsyncMock(return_value=True)
    monkeypatch.setattr(reminder_service,"send_telegram_message",sender,)
    return SimpleNamespace( session=session, reminders=reminders, sender=sender, clock=clock,)

# 1. Successful Telegram delivery
@pytest.mark.asyncio
async def test_successful_telegram_delivery(reminder_setup):
    reminder = reminder_setup.reminders[0]

    result = await reminder_service.ReminderService.check_due_reminders()

    reminder_setup.sender.assert_awaited_once_with(
        "123456",
        "Time to drink water!",
    )

    assert len(result) == 1
    assert result[0].id == reminder.id

# 2. last_sent_at updates only after success

@pytest.mark.asyncio
async def test_last_sent_at_updated_after_success(reminder_setup):
    reminder = reminder_setup.reminders[0]

    assert reminder.last_sent_at is None

    await reminder_service.ReminderService.check_due_reminders()

    assert reminder.last_sent_at == FakeDateTime.current_time


# 3. Failed delivery does not update last_sent_at

@pytest.mark.asyncio
async def test_failed_delivery_keeps_last_sent_at_unchanged(
    reminder_setup,
):
    reminder = reminder_setup.reminders[0]

    reminder_setup.sender.side_effect = RuntimeError(
        "Telegram API unavailable"
    )

    result = await reminder_service.ReminderService.check_due_reminders()

    assert result == []
    assert reminder.last_sent_at is None

    reminder_setup.session.rollback.assert_awaited_once()

# 4. Failed reminder remains eligible for retry
@pytest.mark.asyncio
async def test_failed_delivery_can_be_retried(reminder_setup):
    reminder = reminder_setup.reminders[0]

    reminder_setup.sender.side_effect = [
        RuntimeError("Telegram API unavailable"),
        True,
    ]

    first_result = (
        await reminder_service.ReminderService.check_due_reminders()
    )

    assert first_result == []
    assert reminder.last_sent_at is None

    second_result = (
        await reminder_service.ReminderService.check_due_reminders()
    )

    assert len(second_result) == 1
    assert reminder.last_sent_at == FakeDateTime.current_time
    assert reminder_setup.sender.await_count == 2

# 5. Missing Telegram ID skips delivery
@pytest.mark.asyncio
async def test_missing_telegram_id_skips_delivery(reminder_setup):
    reminder = reminder_setup.reminders[0]
    reminder.user.telegram_id = None

    result = await reminder_service.ReminderService.check_due_reminders()

    assert result == []
    reminder_setup.sender.assert_not_awaited()
    assert reminder.last_sent_at is None

# 6. Inactive reminders are not delivered
@pytest.mark.asyncio
async def test_inactive_reminder_is_not_delivered(reminder_setup):
    reminder = reminder_setup.reminders[0]
    reminder.is_active = False

    result = await reminder_service.ReminderService.check_due_reminders()

    assert result == []
    reminder_setup.sender.assert_not_awaited()
    assert reminder.last_sent_at is None

# 7. Reminder repeats after 15 minutes
@pytest.mark.asyncio
async def test_reminder_repeats_after_15_minutes(reminder_setup):
    reminder = reminder_setup.reminders[0]

    # First delivery
    first_result = (
        await reminder_service.ReminderService.check_due_reminders()
    )

    assert len(first_result) == 1
    assert reminder.last_sent_at == FakeDateTime.current_time

    # 14 minutes later: should not send again.
    FakeDateTime.current_time += timedelta(minutes=14)

    second_result = (
        await reminder_service.ReminderService.check_due_reminders()
    )

    assert second_result == []
    assert reminder_setup.sender.await_count == 1

    # 15 minutes after first delivery: send again.
    FakeDateTime.current_time += timedelta(minutes=1)

    third_result = (
        await reminder_service.ReminderService.check_due_reminders()
    )

    assert len(third_result) == 1
    assert reminder_setup.sender.await_count == 2
    assert reminder.last_sent_at == FakeDateTime.current_time
