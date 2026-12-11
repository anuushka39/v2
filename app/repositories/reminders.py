from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import selectinload
from app.database.models import Reminder, User


class ReminderRepository:

    @staticmethod
    async def user_exists(db: AsyncSession, user_id: int) -> bool:
        return await db.get(User, user_id) is not None

    @staticmethod
    async def create(db: AsyncSession, reminder: Reminder,) -> Reminder:
        db.add(reminder)
        await db.commit()
        await db.refresh(reminder)
        return reminder

    @staticmethod
    async def get_by_id( db: AsyncSession, reminder_id: int, user_id: int,) -> Reminder | None:
        result = await db.execute(
            select(Reminder).where(
                Reminder.id == reminder_id,
                Reminder.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_user(db: AsyncSession, user_id: int, limit: int, offset: int, reminder_type: str | None = None, is_active: bool | None = None,) -> list[Reminder]:
        query = select(Reminder).where(
            Reminder.user_id == user_id
        )
        if reminder_type is not None:
            query = query.where(
                Reminder.reminder_type == reminder_type
            )
        if is_active is not None:
            query = query.where(
                Reminder.is_active == is_active
            )
        result = await db.execute(
            query
            .order_by(
                Reminder.scheduled_at.asc(),
                Reminder.id.asc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())

    @staticmethod
    async def update(db: AsyncSession, reminder: Reminder, updates: dict,) -> Reminder:
        for field, value in updates.items():
            setattr(reminder, field, value)
        await db.commit()
        await db.refresh(reminder)
        return reminder

    @staticmethod
    async def get_due_reminders(db: AsyncSession, now: datetime) -> list[Reminder]:
        result = await db.execute(
            select(Reminder).where(
                Reminder.is_active.is_(True),
                Reminder.scheduled_at <= now,
                or_(
                    Reminder.last_sent_at.is_(None),
                    Reminder.last_sent_at <= now - timedelta(minutes=15),
                ),
            )
            .options(selectinload(Reminder.user))
            .order_by(Reminder.scheduled_at.asc())
        )
        return list(result.scalars().all())

    @staticmethod
    async def mark_as_sent(db: AsyncSession, reminder: Reminder, sent_at: datetime) -> None:
        reminder.last_sent_at = sent_at
        await db.commit()
