from typing import AsyncIterator
from typing import Annotated
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.connection import SessionFactory


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionFactory() as session:
        yield session

DbSession = Annotated[AsyncSession, Depends(get_db)]
