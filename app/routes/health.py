from fastapi import APIRouter
from sqlalchemy import text

from app.database.dependencies import DbSession
router = APIRouter(tags=["Health"])

@router.get("/health")
def health_check():
    return { "status": "healthy", "app": "VitaMind"}

@router.get("/db")
async def check_database(db: DbSession):
    result = await db.execute(text("SELECT 1"))
    return {"database": "connected", "result": result.scalar_one(),}