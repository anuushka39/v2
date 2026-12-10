from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.core.config import settings

engine = create_async_engine(settings.DB_URL, pool_pre_ping=True,)
SessionFactory = async_sessionmaker(bind=engine,class_=AsyncSession,expire_on_commit=False)
