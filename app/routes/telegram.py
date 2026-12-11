import hmac
from fastapi import APIRouter, Request, HTTPException, status

from app.core.config import settings
from app.database.dependencies import DbSession
from app.services.users import UserService
from app.services.messages import MessageService
from app.integrations.telegram import send_telegram_message

router = APIRouter(prefix="/telegram", tags=["Telegram"])

@router.post("/webhook")
async def telegram_webhook(request: Request, db: DbSession):
     # Verify that the request came from Telegram
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if not secret or not hmac.compare_digest(
        secret, settings.TELEGRAM_WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid webhook secret.",)
    
    update = await request.json()
    message = update.get("message")

    if not message:
        return {"ok": True}

    sender = message.get("from")
    chat = message.get("chat")
    content = message.get("text")

    if not sender or not chat:
        return {"ok": True}

    telegram_id = str(sender["id"])
    chat_id = str(chat["id"])
    name = sender.get("first_name") or "User"

    # Automatically register or retrieve the user
    user = await UserService.get_or_create_telegram_user(db=db, telegram_id=telegram_id, name=name,)
    # Handle first-time onboarding
    if content == "/start":
        await send_telegram_message(
            chat_id,
            f"Hey {name}! Welcome to VitaMind. "
            "I'm your personal health and nutrition assistant. "
            "How can I help you today?"
        )
        return {"ok": True}
    if not content:
        return {"ok": True}

    # Reuse existing Gemini conversation logic
    reply = await MessageService.chat(db=db, user_id=user.id, content=content,)
    await send_telegram_message(chat_id, reply)
    return {"ok": True}
