from datetime import datetime
from typing import Literal
from fastapi import APIRouter, Query, status
from app.database.dependencies import DbSession
from app.schemas.schemas import HealthLogCreate, HealthLogResponse
from app.services.health import HealthLogService


router = APIRouter( prefix="/health", tags=["Health"],)

# Create a health log
@router.post( "/", response_model=HealthLogResponse, status_code=status.HTTP_201_CREATED,)
async def create_health_log(data: HealthLogCreate, db: DbSession,):
    return await HealthLogService.create_log(db, data)

# Get a specific health log
@router.get("/{log_id}", response_model=HealthLogResponse)
async def get_health_log(log_id: int, user_id: int, db: DbSession,):
    return await HealthLogService.get_log(db, log_id, user_id)

# Get health logs for a user
@router.get("/", response_model=list[HealthLogResponse])
async def get_health_logs(user_id: int, db: DbSession, log_type: Literal["water", "sleep", "exercise", "weight"] | None = None, start_date: datetime | None = None, end_date: datetime | None = None, limit: int = Query(default=20, ge=1, le=100), offset: int = Query(default=0, ge=0),):
    return await HealthLogService.get_user_logs(
        db=db,
        user_id=user_id,
        limit=limit,
        offset=offset,
        log_type=log_type,
        start_date=start_date,
        end_date=end_date,
    )
