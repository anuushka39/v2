from typing import Literal
from fastapi import APIRouter, Query, status

from app.database.dependencies import DbSession
from app.schemas.schemas import ReminderCreate, ReminderUpdate, ReminderResponse
from app.services.reminders import ReminderService

router = APIRouter(prefix="/reminders",tags=["Reminders"],)

# Create a reminder
@router.post("/",response_model=ReminderResponse,status_code=status.HTTP_201_CREATED,)
async def create_reminder(data: ReminderCreate,db: DbSession,):
    return await ReminderService.create_reminder(db, data)

# Get a specific reminder
@router.get("/{reminder_id}", response_model=ReminderResponse)
async def get_reminder(reminder_id: int,user_id: int,db: DbSession,):
    return await ReminderService.get_reminder(db, reminder_id, user_id)

# Get reminders for a user
@router.get("/", response_model=list[ReminderResponse])
async def get_user_reminders(user_id: int,db: DbSession,reminder_type: Literal[
        "meal", "water", "sleep", "exercise", "custom"
    ] | None = None,
    is_active: bool | None = None,
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    return await ReminderService.get_user_reminders(db=db, user_id=user_id, limit=limit, offset=offset, reminder_type=reminder_type, is_active=is_active,)

# Update a reminder
@router.patch("/{reminder_id}",response_model=ReminderResponse,)
async def update_reminder(reminder_id: int,user_id: int,data: ReminderUpdate,db: DbSession,):
    return await ReminderService.update_reminder(db, reminder_id, user_id, data)
