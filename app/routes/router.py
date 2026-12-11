from fastapi import APIRouter

from app.routes.health import router as health_router
from app.routes.users import router as users_router
from app.routes.meals import router as meals_router
from app.routes.messages import router as messages_router
from app.routes.reminders import router as reminders_router
from app.routes.telegram import router as telegram_router


api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(users_router)
api_router.include_router(meals_router)
api_router.include_router(messages_router)
api_router.include_router(reminders_router)
api_router.include_router(telegram_router)
