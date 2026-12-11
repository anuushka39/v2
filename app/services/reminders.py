from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime
from app.database.connection import SessionFactory

from app.database.models import Reminder
from app.repositories.reminders import ReminderRepository
from app.schemas.schemas import ReminderCreate, ReminderUpdate

class ReminderService:

    @staticmethod
    async def create_reminder(db: AsyncSession, data: ReminderCreate,) -> Reminder:
        if not await ReminderRepository.user_exists(db, data.user_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
        reminder = Reminder(**data.model_dump())
        return await ReminderRepository.create(db, reminder)

    @staticmethod
    async def get_reminder(db: AsyncSession, reminder_id: int, user_id: int,) -> Reminder:
        reminder = await ReminderRepository.get_by_id(db, reminder_id, user_id)
        if reminder is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.",)
        return reminder

    @staticmethod
    async def get_user_reminders(db: AsyncSession, user_id: int, limit: int, offset: int, reminder_type: str | None = None, is_active: bool | None = None,
    ) -> list[Reminder]:
        if not await ReminderRepository.user_exists(db, user_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found.",)
        return await ReminderRepository.get_by_user(db=db, user_id=user_id, limit=limit, offset=offset, reminder_type=reminder_type, is_active=is_active,)

    @staticmethod
    async def update_reminder(db: AsyncSession, reminder_id: int, user_id: int, data: ReminderUpdate,) -> Reminder:
        reminder = await ReminderRepository.get_by_id(db, reminder_id, user_id)
        if reminder is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reminder not found.",)
        updates = data.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException( status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="At least one field must be provided.",)
        if "scheduled_at" in updates and updates["scheduled_at"] is None:
            raise HTTPException( status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="scheduled_at cannot be null.",)
        return await ReminderRepository.update(db, reminder, updates)

    @staticmethod
    async def check_due_reminders():
        async with SessionFactory() as db:
            now = datetime.now()
            return await ReminderRepository.get_due_reminders(db, now)
