"""Analytics endpoints — thin wrappers over analytics_service read functions."""

from fastapi import APIRouter, BackgroundTasks, Depends
from pymongo.database import Database

from api.deps import get_db
from src.services.analytics_service import (
    get_summary, get_trends, get_top_posts, get_monitoring, run_hourly_sync,
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/summary")
def analytics_summary(db: Database = Depends(get_db)):
    return get_summary(db)


@router.get("/trends")
def analytics_trends(days: int = 30, db: Database = Depends(get_db)):
    return get_trends(db, days)


@router.get("/top-posts")
def top_posts(metric: str = "impressions", limit: int = 10, db: Database = Depends(get_db)):
    return get_top_posts(db, metric, limit)


@router.get("/monitoring")
def monitoring(db: Database = Depends(get_db)):
    return get_monitoring(db)


@router.post("/sync-now")
async def sync_now(background_tasks: BackgroundTasks, db: Database = Depends(get_db)):
    """Kick off an analytics sync in the background and return immediately."""
    background_tasks.add_task(run_hourly_sync, db)
    return {"ok": True, "message": "Analytics sync started in background"}
