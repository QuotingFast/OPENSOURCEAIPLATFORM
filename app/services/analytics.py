from sqlalchemy.orm import Session
from sqlalchemy import func
from ..models import Call

def daily_summary(db: Session):
    q = db.query(
        func.date(Call.started_at).label("day"),
        func.count().label("calls"),
        func.sum(Call.payout).label("revenue"),
        func.avg(Call.billable_sec).label("avg_billable")
    ).group_by(func.date(Call.started_at)).order_by(func.date(Call.started_at).desc())
    return [dict(day=row.day, calls=row.calls, revenue=float(row.revenue or 0), avg_billable=float(row.avg_billable or 0)) for row in q]

