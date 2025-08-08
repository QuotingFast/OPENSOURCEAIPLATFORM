from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db import get_db
from ..services.routing import choose_buyer
from .. import models, schemas

router = APIRouter(prefix="/routing", tags=["routing"])

@router.post("/simulate")
def simulate(req: schemas.RouteSimRequest, db: Session = Depends(get_db)):
    buyer = choose_buyer(db, req.lead.get("campaign_id", 1), req.lead)
    if not buyer:
        return {"match": False}
    return {"match": True, "buyer": {"id": buyer.id, "name": buyer.name, "payout": buyer.payout}}

