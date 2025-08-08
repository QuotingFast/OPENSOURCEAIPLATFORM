from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db import get_db
from ..services.analytics import daily_summary

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.get("/daily")
def daily(db: Session = Depends(get_db)):
    return daily_summary(db)

