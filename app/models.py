from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from .db import Base

class Lead(Base):
    __tablename__ = "leads"
    id = Column(Integer, primary_key=True)
    phone = Column(String, index=True, nullable=False)
    name = Column(String)
    state = Column(String(2))
    source = Column(String)
    insurer_guess = Column(String)
    vehicles_guess = Column(Integer)
    tenure_guess = Column(String)
    tcpa_url = Column(String)
    score = Column(Float, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class Campaign(Base):
    __tablename__ = "campaigns"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)
    goal = Column(String)  # transfer / inbound
    model = Column(String)
    voice = Column(String)
    schedule_json = Column(JSON)
    concurrency_cap = Column(Integer, default=5)
    status = Column(String, default="active")

class Buyer(Base):
    __tablename__ = "buyers"
    id = Column(Integer, primary_key=True)
    name = Column(String, unique=True)
    payout = Column(Float, default=0)
    buffer_sec = Column(Integer, default=120)
    hours_json = Column(JSON)
    state_filters = Column(JSON)
    caps_json = Column(JSON)
    active = Column(Boolean, default=True)

class RoutingRule(Base):
    __tablename__ = "routing_rules"
    id = Column(Integer, primary_key=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"))
    priority = Column(Integer, index=True)
    rule_json = Column(JSON)  # declarative filters
    buyer_id = Column(Integer, ForeignKey("buyers.id"))

class Call(Base):
    __tablename__ = "calls"
    id = Column(Integer, primary_key=True)
    lead_id = Column(Integer, ForeignKey("leads.id"))
    campaign_id = Column(Integer, ForeignKey("campaigns.id"))
    buyer_id = Column(Integer, ForeignKey("buyers.id"), nullable=True)
    status = Column(String, index=True)
    started_at = Column(DateTime, default=datetime.utcnow)
    connected_at = Column(DateTime)
    transferred_at = Column(DateTime)
    billable_at = Column(DateTime)
    duration_sec = Column(Integer, default=0)
    billable_sec = Column(Integer, default=0)
    payout = Column(Float, default=0)
    cost = Column(Float, default=0)
    result_code = Column(String)

class CallEvent(Base):
    __tablename__ = "call_events"
    id = Column(Integer, primary_key=True)
    call_id = Column(Integer, ForeignKey("calls.id"))
    t = Column(DateTime, default=datetime.utcnow)
    type = Column(String)
    payload_json = Column(JSON)

class Transcript(Base):
    __tablename__ = "transcripts"
    id = Column(Integer, primary_key=True)
    call_id = Column(Integer, ForeignKey("calls.id"))
    role = Column(String)  # user/agent
    t = Column(DateTime, default=datetime.utcnow)
    text = Column(String)
    confidence = Column(Float)
    sentiment = Column(String)

class Scorecard(Base):
    __tablename__ = "scorecards"
    id = Column(Integer, primary_key=True)
    call_id = Column(Integer, ForeignKey("calls.id"))
    disclosure_ok = Column(Boolean, default=False)
    consent_ok = Column(Boolean, default=False)
    accuracy_score = Column(Float, default=0)
    notes = Column(String)

class DNC(Base):
    __tablename__ = "dnc"
    phone = Column(String, primary_key=True)
    added_by = Column(String)
    reason = Column(String)
    ts = Column(DateTime, default=datetime.utcnow)

