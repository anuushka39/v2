from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from app.core.config import settings

engine = create_async_engine(settings.DB_URL, pool_pre_ping=False,)
SessionFactory = async_sessionmaker(bind=engine,expire_on_commit=False)
