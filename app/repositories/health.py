from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import HealthLog, User

class HealthLogRepository:

    @staticmethod
    async def user_exists(db: AsyncSession, user_id: int) -> bool:
        return await db.get(User, user_id) is not None

    @staticmethod
    async def create(db: AsyncSession, health_log: HealthLog,) -> HealthLog:
        db.add(health_log)
        await db.commit()
        await db.refresh(health_log)
        return health_log

    @staticmethod
    async def get_by_id(db: AsyncSession, log_id: int, user_id: int,) -> HealthLog | None:
        result = await db.execute(
            select(HealthLog).where(
                HealthLog.id == log_id,
                HealthLog.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_user(db: AsyncSession, user_id: int, limit: int, offset: int, log_type: str | None = None, start_date: datetime | None = None, end_date: datetime | None = None,) -> list[HealthLog]:
        query = select(HealthLog).where(
            HealthLog.user_id == user_id)
        if log_type is not None:
            query = query.where(HealthLog.log_type == log_type)
        if start_date is not None:
            query = query.where(HealthLog.logged_at >= start_date)
        if end_date is not None:
            query = query.where(HealthLog.logged_at <= end_date)
        result = await db.execute(
            query
            .order_by(
                HealthLog.logged_at.desc(),
                HealthLog.id.desc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())
