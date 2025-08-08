from fastapi import APIRouter, Depends, WebSocket
from sqlalchemy.orm import Session
from ..db import get_db
from .. import models, schemas
from ..websocket import ws_manager
import anyio

router = APIRouter(prefix="/calls", tags=["calls"])

@router.post("/dial")
def dial(req: schemas.DialRequest, db: Session = Depends(get_db)):
    call = models.Call(lead_id=req.lead_id, campaign_id=req.campaign_id, status="DIALING")
    db.add(call)
    db.commit()
    db.refresh(call)
    # Notify UI from sync context
    anyio.from_thread.run(ws_manager.broadcast, {"type":"call_status","id":call.id,"status":"DIALING"})
    return {"call_id": call.id}

@router.websocket("/ws")
async def calls_ws(ws: WebSocket):
    await ws_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()  # keepalive; ignore client msgs
    except Exception:
        ws_manager.disconnect(ws)

