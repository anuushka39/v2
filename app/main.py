from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.core.config import settings
from app.database.connection import engine
from app.routes.health import router as health_router
from app.routes.users import router as users_router
from app.routes.meals import router as meals_router
from app.routes.messages import router as messages_router
from app.routes.health import router as health_router
from app.routes.reminders import router as reminders_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()

app = FastAPI( title="VitaMind", version="2.0.0", debug=True,lifespan=lifespan,)

app.include_router(health_router)
app.include_router(users_router)
app.include_router(meals_router)
app.include_router(messages_router)
app.include_router(health_router)
app.include_router(reminders_router)