import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.main import app
from app.database.base import Base
from app.database.dependencies import get_db
@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def test_engine(anyio_backend):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def client(test_engine):
    TestSessionFactory = async_sessionmaker( test_engine, class_=AsyncSession, expire_on_commit=False,)

    async def override_get_db():
        async with TestSessionFactory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        async with AsyncClient( transport=ASGITransport(app=app), base_url="http://test",) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
