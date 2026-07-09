"""AI Insights Engine — correlates content features against engagement."""

import json
import logging
from datetime import datetime
from pymongo.database import Database

from src.database.models import PostStatus
from src.services.analytics_service import _latest_snapshots_by_post

logger = logging.getLogger(__name__)


def _upsert_insight(db: Database, key: str, value: object) -> None:
    db["ai_insights"].update_one(
        {"key": key},
        {"$set": {"key": key, "value": json.dumps(value), "updated_at": datetime.utcnow()}},
        upsert=True,
    )


def get_insights(db: Database) -> dict:
    docs = list(db["ai_insights"].find())
    result = {}
    for d in docs:
        try:
            result[d["key"]] = json.loads(d["value"])
        except Exception:
            result[d["key"]] = d.get("value")
    return result


def refresh_insights(db: Database) -> dict:
    """Recompute all insights and upsert into ai_insights collection."""
    posts = list(db["posts"].find({"status": PostStatus.PUBLISHED, "content_feature": {"$ne": None}}))
    latest = _latest_snapshots_by_post(db)

    def metric(post_id: int, field: str):
        snap = latest.get(post_id)
        return snap.get(field) if snap else None

    # Best posting time by hour
    hour_scores: dict[int, list] = {}
    for p in posts:
        pt = p.get("published_time")
        er = metric(p["id"], "engagement_rate")
        if pt and er is not None:
            hour_scores.setdefault(pt.hour, []).append(er)
    best_times = sorted(
        [{"hour": h, "avg_engagement": sum(v) / len(v), "sample": len(v)} for h, v in hour_scores.items() if len(v) >= 3],
        key=lambda x: x["avg_engagement"],
        reverse=True,
    )[:3]

    # Best category
    cat_scores: dict[str, list] = {}
    for p in posts:
        cat = (p.get("content_feature") or {}).get("category")
        er = metric(p["id"], "engagement_rate")
        if cat and er is not None:
            cat_scores.setdefault(cat, []).append(er)
    best_categories = sorted(
        [{"category": c, "avg_engagement": sum(v) / len(v), "sample": len(v)} for c, v in cat_scores.items() if len(v) >= 2],
        key=lambda x: x["avg_engagement"],
        reverse=True,
    )[:5]

    _upsert_insight(db, "best_posting_times", best_times)
    _upsert_insight(db, "best_categories", best_categories)
    _upsert_insight(db, "last_computed", datetime.utcnow().isoformat())

    return {"posting_times": len(best_times), "categories": len(best_categories)}
