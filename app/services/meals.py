from datetime import date, datetime, time, timedelta
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Meal, User
from app.repositories.meals import MealRepository
from app.schemas.schemas import MealCreate, MealDailySummary


class MealService:
    @staticmethod
    async def create_meal(db: AsyncSession, data: MealCreate,) -> Meal:
        user = await db.get(User, data.user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
        meal = Meal(**data.model_dump())
        return await MealRepository.create(db, meal)

    @staticmethod
    async def get_meal(db: AsyncSession, meal_id: int,) -> Meal:
        meal = await MealRepository.get_by_id(db, meal_id)
        if meal is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Meal not found.",)
        return meal

    @staticmethod
    async def get_user_meals(db: AsyncSession, user_id: int, limit: int, offset: int,) -> list[Meal]:
        user = await db.get(User, user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
        return await MealRepository.get_by_user(
            db, user_id, limit, offset
        )

    @staticmethod
    async def get_daily_summary( db: AsyncSession, user_id: int, day: date,) -> MealDailySummary:
        user = await db.get(User, user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        start = datetime.combine(day, time.min)
        end = start + timedelta(days=1)

        count, calories, protein, carbohydrates, fats = (
            await MealRepository.get_daily_summary(db, user_id, start, end)
        )
        return MealDailySummary(user_id=user_id, day=day, meal_count=count, calories=float(calories), protein=float(protein), carbohydrates=float(carbohydrates), fats=float(fats))
