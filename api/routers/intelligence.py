"""Content Intelligence endpoints — aggregate read + recompute."""

from fastapi import APIRouter, BackgroundTasks, Depends
from pymongo.database import Database

from api.deps import get_db
from src.services.performance_learning import (
    get_best_hooks,
    get_best_ctas,
    get_best_content_lengths,
    get_top_performing_posts,
)
from src.services.comment_insights import get_comment_insights
from src.ai.insights_engine import get_insights
from src.services.content_intelligence import run_learning_cycle

router = APIRouter(prefix="/api/intelligence", tags=["intelligence"])


@router.get("")
def intelligence(db: Database = Depends(get_db)):
    return {
        "best_hooks": get_best_hooks(db),
        "best_ctas": get_best_ctas(db),
        "best_lengths": get_best_content_lengths(db),
        "top_posts": get_top_performing_posts(db, limit=10),
        "comments": get_comment_insights(db),
        "recommendations": get_insights(db),
    }


@router.post("/recompute")
async def recompute(background_tasks: BackgroundTasks, db: Database = Depends(get_db)):
    """Kick off the learning cycle in the background and return immediately."""
    background_tasks.add_task(run_learning_cycle, db)
    return {"ok": True, "message": "Recompute started in background"}
