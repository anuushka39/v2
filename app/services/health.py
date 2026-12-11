
from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import HealthLog
from app.repositories.health import HealthLogRepository
from app.schemas.schemas import HealthLogCreate


class HealthLogService:

    @staticmethod
    async def create_log(db: AsyncSession, data: HealthLogCreate,) -> HealthLog:
        if not await HealthLogRepository.user_exists(db, data.user_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
        health_log = HealthLog(**data.model_dump())
        return await HealthLogRepository.create(db, health_log)

    @staticmethod
    async def get_log(db: AsyncSession, log_id: int, user_id: int,) -> HealthLog:
        health_log = await HealthLogRepository.get_by_id(db, log_id, user_id)
        if health_log is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Health log not found.",)
        return health_log

    @staticmethod
    async def get_user_logs(db: AsyncSession, user_id: int, limit: int, offset: int, log_type: str | None = None, start_date: datetime | None = None, end_date: datetime | None = None,) -> list[HealthLog]:
        if not await HealthLogRepository.user_exists(db, user_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
        if (
            start_date is not None
            and end_date is not None
            and start_date > end_date
        ):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="start_date must be earlier than or equal to end_date.",)
        return await HealthLogRepository.get_by_user(db=db, user_id=user_id, limit=limit, offset=offset, log_type=log_type, start_date=start_date, end_date=end_date,)
