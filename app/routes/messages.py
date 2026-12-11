from fastapi import APIRouter, Query, status
from app.database.dependencies import DbSession
from app.schemas.schemas import MessageCreate, MessageResponse, ChatRequest, ChatResponse
from app.services.messages import MessageService

router = APIRouter(prefix="/messages", tags=["Messages"])

# Create a conversation message
@router.post("/", response_model=MessageResponse, status_code=status.HTTP_201_CREATED,)
async def create_message(data: MessageCreate, db: DbSession):
    return await MessageService.create_message(db, data)

@router.post("/chat", response_model=ChatResponse)
async def chat(data: ChatRequest, db: DbSession):
    reply = await MessageService.chat(db=db, user_id=data.user_id, content=data.content)
    return ChatResponse(reply=reply)

# Get a specific message belonging to a user
@router.get("/{message_id}", response_model=MessageResponse)
async def get_message(message_id: int, user_id: int, db: DbSession,):
    return await MessageService.get_message(db, message_id, user_id)

# Get conversation history for a user
@router.get("/", response_model=list[MessageResponse])
async def get_conversation_history(user_id: int, db: DbSession, limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0),):
    return await MessageService.get_conversation_history(db, user_id, limit, offset)

