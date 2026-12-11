from datetime import date
from fastapi import APIRouter, Query, status

from app.database.dependencies import DbSession
from app.schemas.schemas import MealCreate, MealResponse, MealDailySummary
from app.services.meals import MealService

router = APIRouter(prefix="/meals", tags=["Meals"])

# Create a meal
@router.post("/", response_model=MealResponse, status_code=status.HTTP_201_CREATED,)
async def create_meal(data: MealCreate, db: DbSession):
    return await MealService.create_meal(db, data)

# Get a meal by ID
@router.get("/{meal_id}", response_model=MealResponse)
async def get_meal(meal_id: int, db: DbSession):
    return await MealService.get_meal(db, meal_id)

# Get meals for a user
@router.get("/", response_model=list[MealResponse])
async def get_meals(user_id: int, db: DbSession, limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0),):
    return await MealService.get_user_meals(db, user_id, limit, offset)

# Daily nutrition summary
@router.get("/daily-summary/{user_id}", response_model=MealDailySummary)
async def get_daily_summary(user_id: int, day: date, db: DbSession):
    return await MealService.get_daily_summary(db, user_id, day)
