import hmac
from fastapi import APIRouter, Request, HTTPException, status
from app.core.config import settings
from app.database.dependencies import DbSession
from app.repositories.telegram import TelegramRepository
from app.services.users import UserService
from app.services.messages import MessageService
from app.integrations.telegram import send_telegram_message

router = APIRouter(prefix="/telegram", tags=["Telegram"])

@router.post("/webhook")
async def telegram_webhook(request: Request, db: DbSession):
    # 1. Authenticate Telegram webhook
    secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
    if not secret or not hmac.compare_digest(
        secret, settings.TELEGRAM_WEBHOOK_SECRET
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid webhook secret.",)
    # 2. Read update
    update = await request.json()
    update_id = update.get("update_id")
    if update_id is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing Telegram update_id.",)
    # 3. Atomically claim update
    is_new = await TelegramRepository.claim_update(db, update_id)
    if not is_new:
        return {"ok": True, "duplicate": True}

    try:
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

        # 4. Get or create Telegram user
        user = await UserService.get_or_create_telegram_user(db=db, telegram_id=telegram_id, name=name,)

        # 5. Handle /start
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

        # 6. Process normal message
        reply = await MessageService.chat(db=db, user_id=user.id, content=content,)
        await send_telegram_message(chat_id, reply)
        return {"ok": True}
    except Exception:
        # Allow Telegram to retry if processing fails
        await TelegramRepository.release_update(db, update_id)
        raise
