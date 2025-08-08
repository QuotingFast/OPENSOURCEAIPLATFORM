from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from .db import Base, engine, SessionLocal
from . import models
from .routes import leads, calls, routing, analytics, admin
from .services import twilio
import time

# Retry DB init to avoid race with Postgres container startup
for _attempt in range(30):
    try:
        Base.metadata.create_all(bind=engine)
        # Minimal seed to allow quick testing
        try:
            db = SessionLocal()
            if db.query(models.Campaign).count() == 0:
                default_campaign = models.Campaign(name="Default", goal="transfer", model="gpt-4o-mini", voice="coqui", schedule_json=None, concurrency_cap=5, status="active")
                db.add(default_campaign)
                db.commit()
        finally:
            try:
                db.close()
            except Exception:
                pass
        break
    except Exception:
        time.sleep(2)
else:
    Base.metadata.create_all(bind=engine)

app = FastAPI(title="AI Caller API")
app.include_router(leads.router)
app.include_router(calls.router)
app.include_router(routing.router)
app.include_router(analytics.router)
app.include_router(admin.router)
app.include_router(twilio.router)

app.mount("/", StaticFiles(directory="app/static", html=True), name="static")

