from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import json
import os
import sys

# Ensure backend dir is on path (fixes reload import issues)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

from database import events_col
from recommender import refresh_cache
from scheduler import setup_scheduler

from routes.auth_routes import router as auth_router
from routes.user_routes import router as user_router
from routes.event_routes import router as event_router
from routes.notification_routes import router as notification_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- STARTUP ---
    print("=" * 50)
    print("  EventConnect API v2.0 Starting...")
    print("=" * 50)

    count = await events_col.count_documents({})
    if count == 0:
        print("[Startup] Seeding events from events_database.json...")
        try:
            json_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "events_database.json")
            with open(json_path, "r") as f:
                static_events = json.load(f)
            for event in static_events:
                doc = {
                    "title": event.get("title", ""),
                    "description": event.get("description", ""),
                    "type": event.get("type", "Event"),
                    "tags": event.get("tags", []),
                    "city": event.get("city", "Online"),
                    "mode": "online",
                    "registration_deadline": event.get("date", ""),
                    "event_date": event.get("date", ""),
                    "registration_link": event.get("link", ""),
                    "source": "Static",
                    "source_id": f"static_{event.get('id', '')}",
                    "is_active": True,
                    "deadline_passed": False,
                    "scraped_at": ""
                }
                await events_col.insert_one(doc)
            print(f"[Startup] Seeded {len(static_events)} static events")
        except Exception as e:
            print(f"[Startup] Seeding error: {e}")

    await refresh_cache()
    setup_scheduler()

    total = await events_col.count_documents({"is_active": True})
    print(f"[Startup] Ready — {total} active events loaded")
    print("=" * 50)

    yield  # App is running

    # --- SHUTDOWN ---
    from scheduler import scheduler
    if scheduler.running:
        scheduler.shutdown()
    print("[Shutdown] EventConnect API stopped")


app = FastAPI(title="EventConnect API", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(user_router)
app.include_router(event_router)
app.include_router(notification_router)


@app.get("/")
async def root():
    total = await events_col.count_documents({"is_active": True})
    return {"message": "EventConnect API v2.0 Running", "total_active_events": total, "docs": "/docs"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)
