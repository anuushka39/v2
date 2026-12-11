from fastapi import APIRouter, status,  HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from app.database.dependencies import DbSession
from app.database.models import User
from app.schemas.schemas import UserCreate, UserResponse
from app.services.users import UserService
from app.repositories.users import UserRepository

router = APIRouter(prefix="/users", tags=["Users"])

#create user
@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED,)
async def create_user(user_data: UserCreate, db: DbSession,):
    return await UserService.create_user(db, user_data)


# Get User by ID
@router.get("/{user_id}", response_model=UserResponse)
async def get_user(user_id: int, db: DbSession):
    user = await UserRepository.get_by_id(db, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
    return user


# Get All Users
@router.get("/", response_model=list[UserResponse])
async def get_users(db: DbSession):
    return await UserRepository.get_all(db)