from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import set_committed_value
from cryptography.fernet import Fernet

from app.database.models import ConversationMessage, User
from app.core.config import settings

cipher = Fernet(settings.ENCRYPTION_KEY.encode())

def encrypt_message(content: str) -> str:
    return cipher.encrypt(content.encode()).decode()

def decrypt_message(content: str) -> str:
    return cipher.decrypt(content.encode()).decode()

class MessageRepository:

    @staticmethod
    async def user_exists(db: AsyncSession, user_id: int) -> bool:
        return await db.get(User, user_id) is not None

    @staticmethod
    async def create(db: AsyncSession, message: ConversationMessage,) -> ConversationMessage:
        original_content = message.content
        message.content = encrypt_message(original_content)

        db.add(message)
        await db.commit()
        await db.refresh(message)
        # Keep plaintext in the returned ORM object,
        # without marking it as a pending database update.
        set_committed_value(message, "content", original_content)
        return message

    @staticmethod
    async def get_by_id(db: AsyncSession, message_id: int, user_id: int,) -> ConversationMessage | None:
        result = await db.execute(
            select(ConversationMessage).where(
                ConversationMessage.id == message_id,
                ConversationMessage.user_id == user_id,
            )
        )
        message = result.scalar_one_or_none()
        if message is not None:
            set_committed_value( message, "content", decrypt_message(message.content))
        return message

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
        messages = list(result.scalars().all())
        for message in messages:
            set_committed_value(message, "content", decrypt_message(message.content))
        return messages
