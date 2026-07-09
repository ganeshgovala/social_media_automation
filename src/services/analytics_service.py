"""Analytics service — sync engine + dashboard read functions."""

import logging
import time
from datetime import datetime, timedelta
from pymongo.database import Database

from src.database.db import get_database
from src.database.models import PostStatus, new_analytics_snapshot, new_sync_log
from src.publisher.base import Platform, MetricSource
from src.publisher.linkedin import LinkedInPublisher

logger = logging.getLogger(__name__)
MAX_RETRIES = 3
RETRY_BACKOFF_SECONDS = 2
FRESHNESS_THRESHOLD_HOURS = 2


def _provider_for_account(account: dict):
    platform = (account.get("platform") or "").lower()
    if platform == Platform.LINKEDIN.value.lower():
        org_urn = account.get("organization_urn")
        return LinkedInPublisher(
            account["access_token"],
            account.get("platform_user_id"),
            organization_urn=org_urn,
        )
    return None


def _latest_snapshots_by_post(db: Database) -> dict[int, dict]:
    """Return {post_id: latest_snapshot_doc} via aggregation — replaces the SQL GROUP BY subquery."""
    pipeline = [
        {"$sort": {"captured_at": -1}},
        {"$group": {"_id": "$post_id", "doc": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$doc"}},
    ]
    return {s["post_id"]: s for s in db["analytics_snapshots"].aggregate(pipeline)}


class AnalyticsService:
    def __init__(self, db: Database | None = None):
        self.db = db or get_database()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass  # PyMongo manages its own connection pool

    def get_published_posts(self, hours_old: int | None = None) -> list[dict]:
        query = {"status": PostStatus.PUBLISHED, "linkedin_post_id": {"$ne": None}}
        if hours_old:
            cutoff = datetime.utcnow() - timedelta(hours=hours_old)
            query["published_time"] = {"$gte": cutoff}
        return list(self.db["posts"].find(query))

    def collect_post_analytics(self, post: dict) -> dict | None:
        if not post.get("linkedin_post_id"):
            return None
        account = None
        if post.get("account_id"):
            account = self.db["accounts"].find_one({"id": post["account_id"]})
        if not account:
            account = self.db["accounts"].find_one({"platform": "LinkedIn", "is_active": True})
        if not account:
            logger.error("No valid account for post %s", post["id"])
            return None

        provider = _provider_for_account(account)
        if not provider:
            return None

        result = self._fetch_with_retries(provider, post["linkedin_post_id"])
        if not result or not result.success:
            return None

        snapshot = new_analytics_snapshot(
            post_id=post["id"],
            linkedin_post_id=post["linkedin_post_id"],
            platform=post.get("platform") or account.get("platform", "LinkedIn"),
            metric_source=result.metric_source.value if isinstance(result.metric_source, MetricSource) else str(result.metric_source),
            impressions=result.impressions,
            unique_impressions=result.unique_impressions,
            likes=result.likes,
            reactions=result.reactions if result.reactions is not None else result.likes,
            comments=result.comments,
            reposts=result.reposts if result.reposts is not None else result.shares,
            shares=result.shares if result.shares is not None else result.reposts,
            clicks=result.clicks,
            follower_gain=result.follower_gain,
            engagement_rate=result.engagement_rate,
            click_through_rate=result.click_through_rate,
            captured_at=datetime.utcnow(),
        )
        self.db["analytics_snapshots"].insert_one(snapshot)
        return snapshot

    def _fetch_with_retries(self, provider, post_id: str):
        for attempt in range(MAX_RETRIES):
            try:
                return provider.get_post_analytics(post_id)
            except Exception as exc:
                if attempt < MAX_RETRIES - 1:
                    time.sleep(RETRY_BACKOFF_SECONDS ** attempt)
                else:
                    logger.error("Analytics fetch failed after %d retries: %s", MAX_RETRIES, exc)
        return None

    def run_sync(self) -> dict:
        log = new_sync_log("hourly_analytics")
        self.db["sync_logs"].insert_one(log)
        posts = self.get_published_posts()
        processed = errors = 0
        for post in posts:
            try:
                self.collect_post_analytics(post)
                processed += 1
            except Exception as exc:
                logger.error("Sync error for post %s: %s", post["id"], exc)
                errors += 1
        self.db["sync_logs"].update_one(
            {"_id": log["_id"]},
            {"$set": {
                "status": "success" if errors == 0 else "partial",
                "posts_processed": processed,
                "errors_count": errors,
                "completed_at": datetime.utcnow(),
            }},
        )
        return {"processed": processed, "errors": errors}


# ---------------------------------------------------------------------------
# Dashboard read functions
# ---------------------------------------------------------------------------

def get_summary(db: Database) -> dict:
    latest = _latest_snapshots_by_post(db)
    total_impressions = sum(s.get("impressions") or 0 for s in latest.values())
    total_engagements = sum((s.get("likes") or 0) + (s.get("comments") or 0) for s in latest.values())
    rates = [s["engagement_rate"] for s in latest.values() if s.get("engagement_rate") is not None]
    avg_rate = sum(rates) / len(rates) if rates else 0.0
    last_snap = db["analytics_snapshots"].find_one(sort=[("captured_at", -1)])
    return {
        "total_posts": db["posts"].count_documents({"status": PostStatus.PUBLISHED}),
        "total_impressions": total_impressions,
        "total_engagements": total_engagements,
        "average_engagement_rate": avg_rate,
        "analysed_posts": len(latest),
        "last_sync": last_snap["captured_at"].isoformat() if last_snap else None,
    }


def get_trends(db: Database, days: int = 30) -> dict:
    cutoff = datetime.utcnow() - timedelta(days=days)
    pipeline = [
        {"$match": {"captured_at": {"$gte": cutoff}}},
        {"$group": {
            "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$captured_at"}},
            "impressions": {"$sum": {"$ifNull": ["$impressions", 0]}},
            "likes": {"$sum": {"$ifNull": ["$likes", 0]}},
            "comments": {"$sum": {"$ifNull": ["$comments", 0]}},
            "engagement_rate": {"$avg": "$engagement_rate"},
        }},
        {"$sort": {"_id": 1}},
    ]
    series = [
        {
            "date": row["_id"],
            "impressions": row["impressions"],
            "likes": row["likes"],
            "comments": row["comments"],
            "engagement_rate": row.get("engagement_rate") or 0.0,
        }
        for row in db["analytics_snapshots"].aggregate(pipeline)
    ]
    return {"series": series}


def get_top_posts(db: Database, metric: str = "impressions", limit: int = 10) -> list[dict]:
    VALID = {"impressions", "likes", "comments", "engagement_rate"}
    if metric not in VALID:
        metric = "impressions"
    pipeline = [
        {"$sort": {"captured_at": -1}},
        {"$group": {"_id": "$post_id", "snap": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$snap"}},
        {"$match": {metric: {"$ne": None}}},
        {"$sort": {metric: -1}},
        {"$limit": limit},
        {"$lookup": {"from": "posts", "localField": "post_id", "foreignField": "id", "as": "post_docs"}},
        {"$unwind": {"path": "$post_docs", "preserveNullAndEmptyArrays": True}},
    ]
    results = []
    for row in db["analytics_snapshots"].aggregate(pipeline):
        post_doc = row.get("post_docs") or {}
        results.append({
            "post_id": row["post_id"],
            "topic": post_doc.get("topic", ""),
            "content_preview": (post_doc.get("content") or "")[:120],
            metric: row.get(metric),
            "published_time": post_doc.get("published_time"),
        })
    return results


def get_monitoring(db: Database) -> dict:
    now = datetime.utcnow()
    cutoff_24h = now - timedelta(hours=24)
    freshness_cutoff = now - timedelta(hours=FRESHNESS_THRESHOLD_HOURS)

    # Project only the two fields we actually inspect — avoids loading content/creatives
    published_posts = list(db["posts"].find(
        {"status": PostStatus.PUBLISHED},
        {"id": 1, "linkedin_post_id": 1, "_id": 0},
    ))
    latest_by_post = _latest_snapshots_by_post(db)
    failed_syncs = db["sync_logs"].count_documents({"status": "failed", "started_at": {"$gte": cutoff_24h}})
    last_success = db["sync_logs"].find_one({"status": "success"}, sort=[("completed_at", -1)])

    missing_post_id = [p["id"] for p in published_posts if not p.get("linkedin_post_id")]
    never_synced = [p["id"] for p in published_posts if p["id"] not in latest_by_post and p.get("linkedin_post_id")]
    stale = [pid for pid, s in latest_by_post.items() if s.get("captured_at") and s["captured_at"] < freshness_cutoff]

    return {
        "last_successful_sync": last_success["completed_at"].isoformat() if last_success and last_success.get("completed_at") else None,
        "failed_syncs_24h": failed_syncs,
        "missing_post_id_count": len(missing_post_id),
        "missing_post_ids": missing_post_id,
        "never_synced_count": len(never_synced),
        "stale_posts_count": len(stale),
    }


def run_hourly_sync(db: Database | None = None) -> dict:
    with AnalyticsService(db) as svc:
        return svc.run_sync()
