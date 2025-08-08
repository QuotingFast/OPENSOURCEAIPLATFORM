from pydantic import BaseModel
from typing import Optional, Any, List

class LeadIn(BaseModel):
    phone: str
    name: Optional[str] = None
    state: Optional[str] = None
    source: Optional[str] = None

class LeadOut(LeadIn):
    id: int
    class Config:
        from_attributes = True

class DialRequest(BaseModel):
    lead_id: int
    campaign_id: int

class RouteSimRequest(BaseModel):
    lead: dict

class TTSRequest(BaseModel):
    text: str
    voice: str = "coqui"

class TwilioConfigureIn(BaseModel):
    phone: str

