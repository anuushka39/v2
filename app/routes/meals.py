from datetime import date, datetime, time, timedelta
from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.database.dependencies import DbSession
from app.database.models import Meal, User
from app.schemas.schemas import (
    MealCreate,
    MealResponse,
    MealDailySummary,
)


router = APIRouter(prefix="/meals", tags=["Meals"])


# Create a meal
@router.post(
    "/",
    response_model=MealResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_meal(data: MealCreate, db: DbSession):

    user = await db.get(User, data.user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    meal = Meal(**data.model_dump())

    db.add(meal)
    await db.commit()
    await db.refresh(meal)

    return meal


# Get a meal by ID
@router.get("/{meal_id}", response_model=MealResponse)
async def get_meal(meal_id: int, db: DbSession):

    meal = await db.get(Meal, meal_id)

    if meal is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Meal not found.",
        )

    return meal


# Get meals for a user
@router.get("/", response_model=list[MealResponse])
async def get_meals(
    user_id: int,
    db: DbSession,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):

    user = await db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    result = await db.execute(
        select(Meal)
        .where(Meal.user_id == user_id)
        .order_by(Meal.consumed_at.desc())
        .limit(limit)
        .offset(offset)
    )

    return result.scalars().all()


# Daily nutrition summary
@router.get(
    "/daily-summary/{user_id}",
    response_model=MealDailySummary,
)
async def get_daily_summary(
    user_id: int,
    day: date,
    db: DbSession,
):

    user = await db.get(User, user_id)

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )

    start = datetime.combine(day, time.min)
    end = start + timedelta(days=1)

    result = await db.execute(
        select(
            func.count(Meal.id),
            func.coalesce(func.sum(Meal.calories), 0),
            func.coalesce(func.sum(Meal.protein), 0),
            func.coalesce(func.sum(Meal.carbohydrates), 0),
            func.coalesce(func.sum(Meal.fats), 0),
        ).where(
            Meal.user_id == user_id,
            Meal.consumed_at >= start,
            Meal.consumed_at < end,
        )
    )

    count, calories, protein, carbohydrates, fats = result.one()

    return MealDailySummary(
        user_id=user_id,
        day=day,
        meal_count=count,
        calories=float(calories),
        protein=float(protein),
        carbohydrates=float(carbohydrates),
        fats=float(fats),
    )
