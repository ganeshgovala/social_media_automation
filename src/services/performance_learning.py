"""Performance learning — learns which content attributes drive engagement."""

import json
import logging
from datetime import datetime
from pymongo.database import Database

from src.database.models import PostStatus
from src.services.analytics_service import _latest_snapshots_by_post, get_top_posts

logger = logging.getLogger(__name__)
MIN_SAMPLE = 5


def _store_insight(db: Database, key: str, value: object) -> None:
    db["ai_insights"].update_one(
        {"key": key},
        {"$set": {"key": key, "value": json.dumps(value), "updated_at": datetime.utcnow()}},
        upsert=True,
    )


def _get_insight(db: Database, key: str):
    doc = db["ai_insights"].find_one({"key": key})
    return json.loads(doc["value"]) if doc else None


def _build_dataset(db: Database) -> list[dict]:
    """Posts with embedded features + their latest snapshot — two queries, joined in Python."""
    posts = list(db["posts"].find({"status": PostStatus.PUBLISHED, "content_feature": {"$ne": None}}))
    if not posts:
        return []
    latest = _latest_snapshots_by_post(db)
    return [
        {"post": p, "features": p["content_feature"], "metrics": latest[p["id"]]}
        for p in posts if p["id"] in latest
    ]


def _rank(dataset: list[dict], key_fn, metric: str = "engagement_rate") -> list[dict]:
    scores: dict[str, list[float]] = {}
    for row in dataset:
        val = key_fn(row)
        m = (row["metrics"] or {}).get(metric)
        if val and m is not None:
            scores.setdefault(val, []).append(m)
    return sorted(
        [{"value": k, "avg": sum(v) / len(v), "sample_size": len(v)} for k, v in scores.items() if len(v) >= MIN_SAMPLE],
        key=lambda x: x["avg"],
        reverse=True,
    )


def get_best_hooks(db: Database) -> list[dict]:
    return _rank(_build_dataset(db), lambda r: r["features"].get("hook_type"))


def get_best_ctas(db: Database) -> list[dict]:
    return _rank(_build_dataset(db), lambda r: r["features"].get("cta_type"))


def get_best_content_lengths(db: Database) -> list[dict]:
    return _rank(_build_dataset(db), lambda r: r["features"].get("length_bucket"))


def get_top_performing_posts(db: Database, metric: str = "engagement_rate", limit: int = 5) -> list[dict]:
    return get_top_posts(db, metric=metric, limit=limit)


def run_performance_learning(db: Database) -> dict:
    hooks = get_best_hooks(db)
    ctas = get_best_ctas(db)
    lengths = get_best_content_lengths(db)
    _store_insight(db, "best_hooks", hooks)
    _store_insight(db, "best_ctas", ctas)
    _store_insight(db, "best_lengths", lengths)
    return {"hooks": len(hooks), "ctas": len(ctas), "lengths": len(lengths)}
