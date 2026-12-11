from datetime import datetime, date
from decimal import Decimal
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator


# COMMON SCHEMA
class ORMBaseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# USER SCHEMAS
class UserCreate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    telegram_id: str | None = Field(default=None, max_length=100)
    timezone: str = "Asia/Kolkata"
    preferences: dict[str, Any] | None = None

class UserUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    timezone: str | None = None
    preferences: dict[str, Any] | None = None

class UserResponse(ORMBaseSchema):
    id: int
    name: str | None
    telegram_id: str | None
    timezone: str
    preferences: dict[str, Any] | None
    created_at: datetime
    updated_at: datetime


# MEAL SCHEMAS
class MealItem(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    # quantity: Decimal | None = Field(default=None, gt=0)
    unit: str | None = None
    calories: Decimal | None = Field(default=None, ge=0)
    protein: Decimal | None = Field(default=None, ge=0)
    carbohydrates: Decimal | None = Field(default=None, ge=0)
    fats: Decimal | None = Field(default=None, ge=0)
    
    # @field_validator("quantity")
    # @classmethod
    # def validate_quantity(cls, value):
    #     if value is not None and value <= 0:
    #         raise ValueError("Quantity must be greater than zero.")
    #     return value

# AI MEAL ANALYSIS SCHEMA

class MealAnalysisResponse(BaseModel):
    meal_type: str | None = None
    description: str
    items: list[MealItem]
    calories: Decimal | None = Field(default=None, ge=0)
    protein: Decimal | None = Field(default=None, ge=0)
    carbohydrates: Decimal | None = Field(default=None, ge=0)
    fats: Decimal | None = Field(default=None, ge=0)
    notes: str | None = None

class MealCreate(BaseModel):
    user_id: int
    meal_type: str | None = Field(default=None, max_length=30)
    description: str | None = None
    items: list[MealItem] | None = None
    calories: Decimal | None = Field(default=None, ge=0)
    protein: Decimal | None = Field(default=None, ge=0)
    carbohydrates: Decimal | None = Field(default=None, ge=0)
    fats: Decimal | None = Field(default=None, ge=0)
    consumed_at: datetime

class MealResponse(ORMBaseSchema):
    id: int
    user_id: int
    meal_type: str | None
    description: str | None
    items: list[MealItem] | None
    calories: Decimal | None
    protein: Decimal | None
    carbohydrates: Decimal | None
    fats: Decimal | None
    consumed_at: datetime
    created_at: datetime


# CONVERSATION SCHEMAS
class MessageCreate(BaseModel):
    user_id: int
    role: Literal["user", "assistant", "system", "tool"]
    content: str = Field(min_length=1)

class MessageResponse(ORMBaseSchema):
    id: int
    user_id: int
    role: str
    content: str
    created_at: datetime

class ChatRequest(BaseModel):
    user_id: int
    content: str = Field(min_length=1)


class ChatResponse(BaseModel):
    reply: str
    
# HEALTH LOG SCHEMAS

class HealthLogCreate(BaseModel):
    user_id: int
    log_type: Literal["water", "sleep", "exercise", "weight"]
    value: Decimal | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, max_length=30)
    details: dict[str, Any] | None = None
    logged_at: datetime

class HealthLogResponse(ORMBaseSchema):
    id: int
    user_id: int
    log_type: str
    value: Decimal | None
    unit: str | None
    details: dict[str, Any] | None
    logged_at: datetime
    created_at: datetime


# REMINDER SCHEMAS

class ReminderCreate(BaseModel):
    user_id: int
    reminder_type: Literal["meal", "water", "sleep", "exercise", "custom"]
    message: str | None = Field(default=None, max_length=255)
    scheduled_at: datetime
    is_active: bool = True

class ReminderUpdate(BaseModel):
    message: str | None = Field(default=None, max_length=255)
    scheduled_at: datetime | None = None
    is_active: bool | None = None
    
class ReminderResponse(ORMBaseSchema):
    id: int
    user_id: int
    reminder_type: str
    message: str | None
    scheduled_at: datetime
    is_active: bool
    last_sent_at: datetime | None
    created_at: datetime



class MealDailySummary(BaseModel):
    user_id: int
    day: date
    meal_count: int
    calories: float
    protein: float
    carbohydrates: float
    fats: float

