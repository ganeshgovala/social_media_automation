"""Strategy endpoints — LinkedIn best-practices playbook + manual refresh."""

from datetime import datetime, timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pymongo.database import Database

from api.deps import get_db
from src.knowledge.best_practices import refresh_best_practices, get_active_playbook

router = APIRouter(prefix="/api/strategy", tags=["strategy"])

_REFRESH_COOLDOWN = timedelta(minutes=5)


@router.get("/playbook")
def playbook(db: Database = Depends(get_db)):
    latest = db["best_practice_guides"].find_one(sort=[("created_at", -1)])
    if not latest:
        return {
            "playbook": None,
            "active": False,
            "last_refreshed": None,
            "age_days": None,
            "source_count": 0,
            "sources": [],
        }

    age_days = None
    created = latest.get("created_at")
    if created:
        age_days = (datetime.utcnow() - created).days

    active = get_active_playbook(db) is not None

    return {
        "playbook": latest.get("playbook"),
        "active": active,
        "last_refreshed": created,
        "age_days": age_days,
        "source_count": latest.get("source_count") or 0,
        "sources": latest.get("raw_sources") or [],
    }


@router.post("/refresh")
async def refresh(background_tasks: BackgroundTasks, db: Database = Depends(get_db)):
    """Force a fresh web research + distillation pass (slow: network + LLM)."""
    last = db["best_practice_guides"].find_one(sort=[("created_at", -1)], projection={"created_at": 1})
    if last and last.get("created_at"):
        age = datetime.utcnow() - last["created_at"]
        if age < _REFRESH_COOLDOWN:
            remaining = int((_REFRESH_COOLDOWN - age).total_seconds() / 60) + 1
            raise HTTPException(
                status_code=429,
                detail=f"Strategy refresh on cooldown — try again in {remaining} minute(s)",
            )
    background_tasks.add_task(refresh_best_practices, force=True)
    return {"ok": True, "message": "Strategy refresh started in background"}
