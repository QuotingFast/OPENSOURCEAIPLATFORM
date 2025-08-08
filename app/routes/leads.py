from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..db import get_db
from .. import models, schemas

router = APIRouter(prefix="/leads", tags=["leads"])

@router.post("/import")
def import_leads(items: list[schemas.LeadIn], db: Session = Depends(get_db)):
    objs = []
    for it in items:
        obj = models.Lead(phone=it.phone, name=it.name, state=it.state, source=it.source)
        db.add(obj)
        objs.append(obj)
    db.commit()
    return {"inserted": len(objs)}

@router.post("/create")
def create_lead(item: schemas.LeadIn, db: Session = Depends(get_db)):
    obj = models.Lead(phone=item.phone, name=item.name, state=item.state, source=item.source)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return {"id": obj.id}

