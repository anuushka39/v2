from datetime import date, datetime, time, timedelta
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Meal, User
from app.repositories.meals import MealRepository
from app.schemas.schemas import MealCreate, MealDailySummary

from app.integrations.gemini import analyze_meal
from app.schemas.schemas import MealAnalysisResponse

class MealService:
    @staticmethod
    async def create_meal(db: AsyncSession, data: MealCreate,) -> Meal:
        user = await db.get(User, data.user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.",)
        meal_data = data.model_dump()
        meal_data["items"] = [
            item.model_dump(mode="json") for item in data.items
        ] if data.items else None
        meal = Meal(**meal_data)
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

    
    @staticmethod
    async def analyze_and_create_meal(
        db: AsyncSession,
        user_id: int,
        prompt: str,
        image_bytes: bytes | None = None,
        mime_type: str | None = None,
        consumed_at: datetime | None = None,
    ) -> Meal:
        user = await db.get(User, user_id)
        if user is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
        analysis = await analyze_meal(prompt=prompt, image_bytes=image_bytes, mime_type=mime_type)
        meal_data = MealCreate(
            user_id=user_id,
            meal_type=analysis.meal_type,
            description=analysis.description,
            items=analysis.items,
            calories=analysis.calories,
            protein=analysis.protein,
            carbohydrates=analysis.carbohydrates,
            fats=analysis.fats,
            consumed_at=consumed_at or datetime.now()
        )
        return await MealService.create_meal(db, meal_data)

