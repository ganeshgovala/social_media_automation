"""Weekly report service — rolls up the last 7 days of published posts."""

import logging
from datetime import datetime, timedelta
from pymongo.database import Database

from src.database.models import PostStatus, new_weekly_report

logger = logging.getLogger(__name__)


def generate_weekly_report(db: Database) -> dict:
    now = datetime.utcnow()
    week_start = now - timedelta(days=7)

    posts = list(db["posts"].find({
        "status": PostStatus.PUBLISHED,
        "published_time": {"$gte": week_start, "$lte": now},
    }))

    if not posts:
        return {"message": "No published posts this week"}

    post_ids = [p["id"] for p in posts]
    pipeline = [
        {"$match": {"post_id": {"$in": post_ids}}},
        {"$sort": {"captured_at": -1}},
        {"$group": {"_id": "$post_id", "doc": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$doc"}},
    ]
    snaps = {s["post_id"]: s for s in db["analytics_snapshots"].aggregate(pipeline)}

    total_impressions = sum(snaps.get(p["id"], {}).get("impressions") or 0 for p in posts)
    total_likes = sum(snaps.get(p["id"], {}).get("likes") or 0 for p in posts)
    total_comments = sum(snaps.get(p["id"], {}).get("comments") or 0 for p in posts)
    rates = [snaps[p["id"]]["engagement_rate"] for p in posts if snaps.get(p["id"], {}).get("engagement_rate") is not None]
    avg_rate = sum(rates) / len(rates) if rates else 0.0

    best_post = max(posts, key=lambda p: snaps.get(p["id"], {}).get("engagement_rate") or 0, default=None)
    lowest_post = min(posts, key=lambda p: snaps.get(p["id"], {}).get("engagement_rate") or 0, default=None)

    doc = new_weekly_report(
        db,
        week_start_date=week_start,
        week_end_date=now,
        total_posts=len(posts),
        total_impressions=total_impressions,
        total_likes=total_likes,
        total_comments=total_comments,
        average_engagement_rate=avg_rate,
        best_performing_post_id=best_post["id"] if best_post else None,
        lowest_performing_post_id=lowest_post["id"] if lowest_post else None,
        recommendations=None,
        generated_at=now,
    )
    db["weekly_reports"].insert_one(doc)
    return doc


def get_weekly_reports(db: Database, limit: int = 12) -> list[dict]:
    docs = list(db["weekly_reports"].find().sort("created_at", -1).limit(limit))
    for d in docs:
        d.pop("_id", None)
    return docs
