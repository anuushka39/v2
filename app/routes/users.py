from fastapi import APIRouter, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.dependencies import DbSession
from app.database.models import User
from app.schemas.schemas import UserCreate, UserResponse


router = APIRouter(prefix="/users", tags=["Users"])


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED,)
async def create_user(user_data: UserCreate, db: DbSession,):
    user = User(**user_data.model_dump())

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return user
