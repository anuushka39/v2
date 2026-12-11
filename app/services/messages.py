from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import ConversationMessage
from app.repositories.messages import MessageRepository
from app.schemas.schemas import MessageCreate
from app.integrations.gemini import generate_response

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
    async def get_conversation_history(db: AsyncSession, user_id: int, limit: int, offset: int, latest: bool = False) -> list[ConversationMessage]:
        if not await MessageRepository.user_exists(db, user_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
        return await MessageRepository.get_by_user(db, user_id, limit, offset, latest)

    
    @staticmethod
    async def chat(db: AsyncSession, user_id: int, content: str) -> str:
        # Save user's message
        user_message = await MessageService.create_message(db, MessageCreate( user_id=user_id, role="user", content=content))

    # Fetch conversation history
        history = await MessageService.get_conversation_history(db, user_id=user_id, limit=20, offset=0, latest=True)

    # Prepare conversation for Gemini
        conversation = "\n".join(f"{message.role}: {message.content}"
        for message in history
    )
        prompt = f"""
        You are VitaMind, a helpful personal health and nutrition assistant.
        Use the conversation history to understand the user's context.
        Respond naturally and consider previous messages when relevant.
        Conversation History:
        {conversation}
        Assistant:
    """
        # Generate Gemini response
        reply = await generate_response(prompt)
        # Save assistant's response
        await MessageService.create_message(db, MessageCreate(user_id=user_id, role="assistant", content=reply))
        return reply

