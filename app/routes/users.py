from fastapi import APIRouter, status,  HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.database.dependencies import DbSession
from app.database.models import User
from app.schemas.schemas import UserCreate, UserResponse


router = APIRouter(prefix="/users", tags=["Users"])

#create user
@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED,)
async def create_user(user_data: UserCreate, db: DbSession,):
    user = User(**user_data.model_dump())

    db.add(user)
    try:
        await db.commit()
        await db.refresh(user)
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Telegram ID already exists.",)
    return user

# Get User by ID
@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: DbSession):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
    return user


# Get All Users
@router.get("/", response_model=list[UserResponse])
async def get_users(db: DbSession):
    result = await db.execute(select(User).order_by(User.id))
    return result.scalars().all()
