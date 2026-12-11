from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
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
        db.expunge(message)
        message.content = original_content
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
            encrypted_content = message.content
            db.expunge(message)
            message.content = decrypt_message(encrypted_content)
        return message

    @staticmethod
    async def get_by_user(db: AsyncSession, user_id: int, limit: int, offset: int, latest: bool = False) -> list[ConversationMessage]:
        order = (ConversationMessage.created_at.desc(), ConversationMessage.id.desc()
                 ) if latest else (ConversationMessage.created_at.asc(), ConversationMessage.id.asc())

        result = await db.execute(
            select(ConversationMessage)
            .where(ConversationMessage.user_id == user_id)
            .order_by(*order)
            .limit(limit)
            .offset(offset)
        )
        messages = list(result.scalars().all())
        if latest:
            messages.reverse()

        for message in messages:
            encrypted_content = message.content
            db.expunge(message)
            message.content = decrypt_message(encrypted_content)

        return messages

    
    @staticmethod
    async def get_for_memory(
        db: AsyncSession,
        user_id: int,
        after_id: int = 0,
        limit: int = 64,
    ) -> list[ConversationMessage]:

        result = await db.execute(
            select(ConversationMessage)
            .where(
                ConversationMessage.user_id == user_id,
                ConversationMessage.role == "user",
                ConversationMessage.id > after_id,
            )
            .order_by(ConversationMessage.id.asc())
            .limit(limit)
        )

        messages = list(result.scalars().all())

        for message in messages:
            encrypted_content = message.content
            db.expunge(message)
            message.content = decrypt_message(encrypted_content)

        return messages

    @staticmethod
    async def get_by_ids(
        db: AsyncSession,
        user_id: int,
        message_ids: list[int],
    ) -> list[ConversationMessage]:

        if not message_ids:
            return []

        result = await db.execute(
            select(ConversationMessage).where(
                ConversationMessage.user_id == user_id,
                ConversationMessage.id.in_(message_ids),
            )
        )

        messages = list(result.scalars().all())

        message_map = {}

        for message in messages:
            encrypted_content = message.content
            db.expunge(message)
            message.content = decrypt_message(encrypted_content)
            message_map[message.id] = message

        # Preserve semantic retrieval order.
        return [
            message_map[message_id]
            for message_id in message_ids
            if message_id in message_map
        ]

    
    @staticmethod
    async def get_for_memory(
        db: AsyncSession,
        user_id: int,
        after_id: int = 0,
        limit: int = 64,
    ) -> list[ConversationMessage]:

        result = await db.execute(
            select(ConversationMessage)
            .where(
                ConversationMessage.user_id == user_id,
                ConversationMessage.role == "user",
                ConversationMessage.id > after_id,
            )
            .order_by(ConversationMessage.id.asc())
            .limit(limit)
        )

        messages = list(result.scalars().all())

        for message in messages:
            encrypted_content = message.content
            db.expunge(message)
            message.content = decrypt_message(encrypted_content)

        return messages

    @staticmethod
    async def get_by_ids(
        db: AsyncSession,
        user_id: int,
        message_ids: list[int],
    ) -> list[ConversationMessage]:

        if not message_ids:
            return []

        result = await db.execute(
            select(ConversationMessage).where(
                ConversationMessage.user_id == user_id,
                ConversationMessage.id.in_(message_ids),
            )
        )

        messages = list(result.scalars().all())

        message_map = {}

        for message in messages:
            encrypted_content = message.content
            db.expunge(message)
            message.content = decrypt_message(encrypted_content)
            message_map[message.id] = message

        # Preserve semantic retrieval order.
        return [
            message_map[message_id]
            for message_id in message_ids
            if message_id in message_map
        ]

