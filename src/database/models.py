from datetime import datetime
from pymongo import ReturnDocument
from pymongo.database import Database


# ---------------------------------------------------------------------------
# Status constants (replaces the PostStatus enum)
# ---------------------------------------------------------------------------
class PostStatus:
    DRAFT = "draft"
    APPROVED = "approved"
    PUBLISHED = "published"
    REJECTED = "rejected"
    FAILED = "failed"
    ANALYTICS_PENDING = "analytics_pending"


# ---------------------------------------------------------------------------
# Auto-increment integer IDs (for frontend URL compatibility)
# ---------------------------------------------------------------------------
def next_id(db: Database, collection: str) -> int:
    """Atomically increment and return the next integer ID for *collection*."""
    result = db["sequences"].find_one_and_update(
        {"_id": collection},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return result["seq"]


# ---------------------------------------------------------------------------
# Document constructors — return plain dicts ready for insert_one()
# ---------------------------------------------------------------------------
def new_post(
    db: Database,
    topic: str,
    content: str,
    platform: str = "LinkedIn",
    status: str = PostStatus.DRAFT,
    scheduled_time=None,
    account_id: int | None = None,
) -> dict:
    return {
        "id": next_id(db, "posts"),
        "topic": topic,
        "platform": platform,
        "content": content,
        "status": status,
        "created_at": datetime.utcnow(),
        "scheduled_time": scheduled_time,
        "published_time": None,
        "external_url": None,
        "linkedin_post_id": None,
        "error_message": None,
        "selected_creative_path": None,
        "account_id": account_id,
        # Embedded sub-documents populated by their respective services
        "content_feature": None,
        "creatives": [],
    }


def new_account(
    db: Database,
    platform: str,
    account_name: str,
    access_token: str,
    platform_user_id: str | None = None,
    profile_picture: str | None = None,
) -> dict:
    return {
        "id": next_id(db, "accounts"),
        "platform": platform,
        "account_name": account_name,
        "access_token": access_token,
        "platform_user_id": platform_user_id,
        "profile_picture": profile_picture,
        "is_active": True,
    }


def new_analytics_snapshot(
    post_id: int,
    linkedin_post_id: str,
    platform: str = "LinkedIn",
    metric_source: str = "unavailable",
    **metrics,
) -> dict:
    now = datetime.utcnow()
    return {
        "post_id": post_id,
        "linkedin_post_id": linkedin_post_id,
        "platform": platform,
        "metric_source": metric_source,
        "impressions": metrics.get("impressions"),
        "unique_impressions": metrics.get("unique_impressions"),
        "likes": metrics.get("likes"),
        "reactions": metrics.get("reactions"),
        "comments": metrics.get("comments"),
        "reposts": metrics.get("reposts"),
        "shares": metrics.get("shares"),
        "clicks": metrics.get("clicks"),
        "follower_gain": metrics.get("follower_gain"),
        "engagement_rate": metrics.get("engagement_rate"),
        "click_through_rate": metrics.get("click_through_rate"),
        "captured_at": metrics.get("captured_at", now),
        "created_at": now,
    }


def new_sync_log(cycle_type: str, status: str = "running", details: str | None = None) -> dict:
    now = datetime.utcnow()
    return {
        "sync_type": cycle_type,
        "status": status,
        "posts_processed": 0,
        "errors_count": 0,
        "error_details": details,
        "started_at": now,
        "completed_at": None,
    }


def new_weekly_report(db: Database, **fields) -> dict:
    return {
        "id": next_id(db, "weekly_reports"),
        "created_at": datetime.utcnow(),
        **fields,
    }
