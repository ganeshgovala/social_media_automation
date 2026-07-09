"""Content Intelligence orchestrator — runs the full self-improving feedback loop."""

import logging
from datetime import datetime
from pymongo.database import Database

from src.database.models import new_sync_log
from src.services.content_features import backfill_content_features
from src.services.performance_learning import run_performance_learning
from src.ai.insights_engine import refresh_insights
from src.services.comment_insights import refresh_comment_insights
from src.knowledge.retriever import ingest_trend_articles

logger = logging.getLogger(__name__)


def run_learning_cycle(db: Database) -> dict:
    log = new_sync_log("content_intelligence")
    db["sync_logs"].insert_one(log)
    results = {}
    try:
        results["backfilled"] = backfill_content_features(db)
        results["learning"] = run_performance_learning(db)
        results["insights"] = refresh_insights(db)
        refresh_comment_insights(db)
        ingest_trend_articles(db)
        status = "success"
    except Exception as exc:
        logger.error("Content intelligence cycle failed: %s", exc)
        status = "failed"
        results["error"] = str(exc)
    db["sync_logs"].update_one(
        {"_id": log["_id"]},
        {"$set": {"status": status, "completed_at": datetime.utcnow()}},
    )
    return results
