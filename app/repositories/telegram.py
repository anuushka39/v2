
from sqlalchemy import delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import TelegramUpdate

class TelegramRepository:
    @staticmethod
    async def claim_update(db: AsyncSession, update_id: int) -> bool:
        update = TelegramUpdate(update_id=update_id)
        db.add(update)
        try:
            await db.commit()
            return True
        except IntegrityError:
            await db.rollback()
            return False

    @staticmethod
    async def release_update(db: AsyncSession, update_id: int) -> None:
        await db.execute(
            delete(TelegramUpdate).where(
                TelegramUpdate.update_id == update_id
            )
        )
        await db.commit()
