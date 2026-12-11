from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.database.models import User
from app.repositories.users import UserRepository
from app.schemas.schemas import UserCreate


class UserService:

    @staticmethod
    async def create_user(db: AsyncSession, data: UserCreate) -> User:
        user = User(**data.model_dump())
        try:
            return await UserRepository.create(db, user)
        except IntegrityError:
            await db.rollback()
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Telegram ID already exists.",)

    @staticmethod
    async def get_or_create_telegram_user( db: AsyncSession, telegram_id: str, name: str,) -> User:
        user = await UserRepository.get_by_telegram_id(db, telegram_id)
        if user is not None:
            return user
        user = User(name=name, telegram_id=telegram_id,)
        try:
            return await UserRepository.create(db, user)
        except IntegrityError:
            # Another request may have registered this user
            # at the same time.
            await db.rollback()
            user = await UserRepository.get_by_telegram_id(db, telegram_id)
            if user is not None:
                return user
            raise
