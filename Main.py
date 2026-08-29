from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import os
import sys

# Ensure backend dir is on path (fixes reload import issues)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

load_dotenv()

from database import client, events_col
from recommender import refresh_cache
from scheduler import setup_scheduler

from routes.auth_routes import router as auth_router
from routes.user_routes import router as user_router
from routes.event_routes import router as event_router
from routes.notification_routes import router as notification_router
from routes.agent_routes import router as agent_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # --- STARTUP ---
    print("=" * 50)
    print("  EventConnect API v2.0 Starting...")
    print("=" * 50)

    # Remove any leftover static/dummy events from old seeding
    deleted = await events_col.delete_many({"source": "Static"})
    if deleted.deleted_count:
        print(f"[Startup] Removed {deleted.deleted_count} old static/dummy events")

    await refresh_cache()
    setup_scheduler()

    total = await events_col.count_documents({"is_active": True})
    print(f"[Startup] Ready — {total} active events loaded")
    print("=" * 50)

    yield  # App is running

    # --- SHUTDOWN ---
    from scheduler import scheduler
    if scheduler.running:
        scheduler.shutdown(wait=False)
    client.close()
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
app.include_router(agent_router)


@app.get("/")
async def root():
    total = await events_col.count_documents({"is_active": True})
    return {"message": "EventConnect API v2.0 Running", "total_active_events": total, "docs": "/docs"}


@app.post("/admin/scrape")
async def trigger_scrape():
    """Manually trigger a scrape run."""
    try:
        from scrapers.scraper_manager import run_all_scrapers
        import asyncio
        asyncio.create_task(run_all_scrapers())
        return {"message": "Scrape started in background"}
    except Exception as e:
        return {"error": str(e)}


@app.post("/admin/archive")
async def trigger_archive():
    """Manually trigger archiving of past events."""
    try:
        from notifier import archive_past_events
        await archive_past_events(delete_immediately=True)
        return {"message": "Immediate archive cleanup complete"}
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        timeout_graceful_shutdown=5,
    )
