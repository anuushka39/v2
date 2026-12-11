from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import ConversationMessage, User


class MessageRepository:

    @staticmethod
    async def user_exists(db: AsyncSession, user_id: int) -> bool:
        return await db.get(User, user_id) is not None

    @staticmethod
    async def create(db: AsyncSession, message: ConversationMessage,) -> ConversationMessage:
        db.add(message)
        await db.commit()
        await db.refresh(message)
        return message

    @staticmethod
    async def get_by_id(db: AsyncSession, message_id: int, user_id: int,) -> ConversationMessage | None:
        result = await db.execute(
            select(ConversationMessage).where(
                ConversationMessage.id == message_id,
                ConversationMessage.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def get_by_user(db: AsyncSession, user_id: int, limit: int, offset: int,) -> list[ConversationMessage]:
        result = await db.execute(
            select(ConversationMessage)
            .where(ConversationMessage.user_id == user_id)
            .order_by(
                ConversationMessage.created_at.asc(),
                ConversationMessage.id.asc(),
            )
            .limit(limit)
            .offset(offset)
        )
        return list(result.scalars().all())
