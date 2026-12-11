from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import ConversationMessage
from app.repositories.messages import MessageRepository
from app.schemas.schemas import MessageCreate

class MessageService:

    @staticmethod
    async def create_message(db: AsyncSession, data: MessageCreate,) -> ConversationMessage:
        if not await MessageRepository.user_exists(db, data.user_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
        message = ConversationMessage(user_id=data.user_id,role=data.role,content=data.content,)
        return await MessageRepository.create(db, message)

    @staticmethod
    async def get_message(db: AsyncSession, message_id: int, user_id: int,) -> ConversationMessage:
        message = await MessageRepository.get_by_id(db, message_id, user_id)
        if message is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found.",)
        return message

    @staticmethod
    async def get_conversation_history(db: AsyncSession, user_id: int, limit: int, offset: int,) -> list[ConversationMessage]:
        if not await MessageRepository.user_exists(db, user_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
        return await MessageRepository.get_by_user(db, user_id, limit, offset)
