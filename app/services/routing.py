from typing import Optional
from sqlalchemy.orm import Session
from ..models import RoutingRule, Buyer

# Very simple rule matcher; expand as needed

def choose_buyer(db: Session, campaign_id: int, lead_payload: dict) -> Optional[Buyer]:
    rules = db.query(RoutingRule).filter(RoutingRule.campaign_id == campaign_id).order_by(RoutingRule.priority.asc()).all()
    for r in rules:
        rule = r.rule_json or {}
        state_ok = True
        if (st := rule.get("states")):
            state_ok = (lead_payload.get("state") in st)
        min_score_ok = True
        if (ms := rule.get("min_score")) is not None:
            min_score_ok = (lead_payload.get("score", 0) >= ms)
        if state_ok and min_score_ok:
            return db.get(Buyer, r.buyer_id)
    return None

