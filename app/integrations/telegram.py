import httpx
from app.core.config import settings

TELEGRAM_API_URL = (f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage")

async def send_telegram_message(chat_id: str, message: str) -> bool:
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(
            TELEGRAM_API_URL,
            json={
                "chat_id": chat_id,
                "text": message,
            },
        )
        response.raise_for_status()
        result = response.json()
        if not result.get("ok"):
            raise RuntimeError(result.get("description", "Telegram message delivery failed")
            )
        return True
