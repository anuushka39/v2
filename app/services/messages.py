from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import ConversationMessage
from app.repositories.messages import MessageRepository
from app.schemas.schemas import MessageCreate
from app.integrations.gemini import generate_response
import logging

from langchain_core.prompts import ChatPromptTemplate
from app.services.memory import MemoryService

logger = logging.getLogger(__name__)

CHAT_PROMPT = ChatPromptTemplate.from_template("""
You are VitaMind, a helpful personal health and nutrition assistant.

Use the user's recent conversation and relevant past memories
to provide contextual responses.

Relevant Past Memories:
{memories}

Recent Conversation:
{history}

Instructions:
- Use past memories only when relevant.
- Do not assume older health information is still current.
- Prioritize newer information when memories conflict.
- Never invent personal details.
- Ask for clarification when important information is missing.

Current User Message:
{question}

Assistant:
""")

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
    async def chat(
        db: AsyncSession,
        user_id: int,
        content: str,
    ) -> str:

        # 1. Save the new user message in encrypted MySQL.
        await MessageService.create_message(
            db,
            MessageCreate(
                user_id=user_id,
                role="user",
                content=content,
            ),
        )

        memory_messages = []

        try:
            # 2. Synchronize historical/new messages with Chroma.
            await MemoryService.sync_user_messages(
                db,
                user_id,
            )

            # 3. Retrieve semantically relevant past messages.
            memory_ids = await MemoryService.search(
                user_id=user_id,
                query=content,
                k=4,
            )

            # 4. Retrieve actual decrypted messages from MySQL.
            memory_messages = await MessageRepository.get_by_ids(
                db,
                user_id,
                memory_ids,
            )

        except Exception:
            logger.exception(
                "Semantic memory unavailable for user %s",
                user_id,
            )

        # 5. Get the recent conversation as before.
        history = await MessageService.get_conversation_history(
            db,
            user_id=user_id,
            limit=20,
            offset=0,
            latest=True,
        )

        recent_ids = {
            message.id for message in history
        }

        # Avoid repeating memories already present in recent history.
        relevant_memories = [
            message
            for message in memory_messages
            if message.id not in recent_ids
        ]

        memory_context = "\n".join(
            f"{message.role}: {message.content}"
            for message in relevant_memories
        )

        recent_context = "\n".join(
            f"{message.role}: {message.content}"
            for message in history
        )

        # 6. Build the contextual prompt using LangChain.
        prompt = CHAT_PROMPT.format(
            memories=memory_context or "No relevant past memories.",
            history=recent_context,
            question=content,
        )

        # 7. Generate the response using existing Gemini integration.
        reply = await generate_response(prompt)

        # 8. Save assistant response in MySQL.
        await MessageService.create_message(
            db,
            MessageCreate(
                user_id=user_id,
                role="assistant",
                content=reply,
            ),
        )

        return reply


