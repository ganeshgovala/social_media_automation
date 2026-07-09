"""Dashboard endpoint — all KPIs, activity, upcoming schedule, and analytics in
three MongoDB round-trips (one $facet on posts, one on accounts, one aggregation
on analytics_snapshots)."""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from pymongo.database import Database

from api.deps import get_db
from src.database.models import PostStatus

router = APIRouter(tags=["dashboard"])


def _post_out(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "topic": doc.get("topic", ""),
        "platform": doc.get("platform", "LinkedIn"),
        "content": doc.get("content", ""),
        "status": doc.get("status", ""),
        "created_at": doc.get("created_at"),
        "scheduled_time": doc.get("scheduled_time"),
        "published_time": doc.get("published_time"),
        "external_url": doc.get("external_url"),
        "error_message": doc.get("error_message"),
        "selected_creative_path": doc.get("selected_creative_path"),
    }


@router.get("/api/dashboard")
def get_dashboard(db: Database = Depends(get_db)):
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    cutoff_14d = now - timedelta(days=14)

    # ── Round-trip 1: all post-related counts + lists in one $facet ──────────
    facet_result = list(db["posts"].aggregate([{"$facet": {
        "status_counts": [
            {"$group": {"_id": "$status", "n": {"$sum": 1}}},
        ],
        "published_today": [
            {"$match": {"status": PostStatus.PUBLISHED,
                        "published_time": {"$gte": today_start}}},
            {"$count": "n"},
        ],
        "activity_14d": [
            {"$match": {"status": PostStatus.PUBLISHED,
                        "published_time": {"$gte": cutoff_14d, "$ne": None}}},
            {"$group": {
                "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$published_time"}},
                "published": {"$sum": 1},
            }},
            {"$sort": {"_id": 1}},
        ],
        "upcoming": [
            {"$match": {"status": PostStatus.APPROVED,
                        "scheduled_time": {"$gte": now, "$ne": None}}},
            {"$sort": {"scheduled_time": 1}},
            {"$limit": 5},
        ],
        "recent_drafts": [
            {"$match": {"status": PostStatus.DRAFT}},
            {"$sort": {"created_at": -1}},
            {"$limit": 5},
        ],
    }}]))[0]

    counts = {row["_id"]: row["n"] for row in facet_result["status_counts"]}
    draft_count     = counts.get(PostStatus.DRAFT, 0)
    approved_count  = counts.get(PostStatus.APPROVED, 0)
    published_count = counts.get(PostStatus.PUBLISHED, 0)
    failed_count    = counts.get(PostStatus.FAILED, 0)
    published_today = (facet_result["published_today"][0]["n"]
                       if facet_result["published_today"] else 0)
    activity        = [{"date": r["_id"], "published": r["published"]}
                       for r in facet_result["activity_14d"]]
    upcoming        = facet_result["upcoming"]
    recent_drafts   = facet_result["recent_drafts"]

    # ── Round-trip 2: active account count ───────────────────────────────────
    account_count = db["accounts"].count_documents({"is_active": True})

    # ── Round-trip 3: analytics totals via aggregation ────────────────────────
    analytics_pipeline = [
        {"$sort": {"captured_at": -1}},
        {"$group": {"_id": "$post_id", "snap": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$snap"}},
        {"$group": {
            "_id": None,
            "impressions":          {"$sum": {"$ifNull": ["$impressions", 0]}},
            "engagements":          {"$sum": {"$ifNull": ["$likes", 0]}},
            "avg_engagement_rate":  {"$avg": "$engagement_rate"},
            "count":                {"$sum": 1},
        }},
    ]
    totals_raw = list(db["analytics_snapshots"].aggregate(analytics_pipeline))
    totals = totals_raw[0] if totals_raw else {}
    totals.pop("_id", None)

    return {
        "summary": {
            "draft_count":     draft_count,
            "approved_count":  approved_count,
            "published_count": published_count,
            "failed_count":    failed_count,
            "account_count":   account_count,
        },
        "posted_so_far":      published_count,
        "published_today":    published_today,
        "scheduled_upcoming": approved_count,
        "totals": {
            "impressions":            totals.get("impressions", 0),
            "engagements":            totals.get("engagements", 0),
            "average_engagement_rate": totals.get("avg_engagement_rate") or 0.0,
            "analysed_posts":         totals.get("count", 0),
        },
        "status_breakdown": [
            {"label": "Drafts",    "count": draft_count},
            {"label": "Approved",  "count": approved_count},
            {"label": "Published", "count": published_count},
            {"label": "Failed",    "count": failed_count},
        ],
        "activity":      activity,
        "upcoming":      [_post_out(d) for d in upcoming],
        "recent_drafts": [_post_out(d) for d in recent_drafts],
    }
