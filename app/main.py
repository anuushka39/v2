from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.core.config import settings

from app.database.connection import engine
from app.jobs.reminders import process_reminders

from app.routes.health import router as health_router
from app.routes.users import router as users_router
from app.routes.meals import router as meals_router
from app.routes.messages import router as messages_router
from app.routes.reminders import router as reminders_router
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from app.routes.telegram import router as telegram_router

scheduler = AsyncIOScheduler()


@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler.add_job(process_reminders, trigger="interval", minutes=1, id="reminder_checker", replace_existing=True, max_instances=1, coalesce=True,)
    scheduler.start()
    yield
    scheduler.shutdown(wait=False)
    await engine.dispose()

app = FastAPI( title="VitaMind", version="2.0.0", debug=True,lifespan=lifespan,)

app.include_router(health_router)
app.include_router(users_router)
app.include_router(meals_router)
app.include_router(messages_router)
app.include_router(health_router)
app.include_router(reminders_router)
app.include_router(telegram_router)