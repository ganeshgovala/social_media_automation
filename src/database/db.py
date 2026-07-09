import os
import threading
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.database import Database

_client: MongoClient | None = None
_lock = threading.Lock()


def get_client() -> MongoClient:
    global _client
    if _client is None:
        with _lock:
            if _client is None:
                url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
                _client = MongoClient(
                    url,
                    serverSelectionTimeoutMS=5000,
                    connectTimeoutMS=5000,
                    socketTimeoutMS=10000,
                )
    return _client


def get_database() -> Database:
    db_name = os.getenv("MONGODB_DB", "social_media")
    return get_client()[db_name]


def init_indexes() -> None:
    """Create all collection indexes. Safe to call on every startup (idempotent)."""
    db = get_database()

    db["posts"].create_index("id", unique=True)
    db["posts"].create_index("status")
    db["posts"].create_index("topic")
    db["posts"].create_index([("created_at", DESCENDING)])
    db["posts"].create_index("scheduled_time")
    db["posts"].create_index("account_id")
    db["posts"].create_index("linkedin_post_id")

    db["accounts"].create_index("id", unique=True)
    db["accounts"].create_index("platform_user_id")

    db["analytics_snapshots"].create_index("post_id")
    db["analytics_snapshots"].create_index("linkedin_post_id")
    db["analytics_snapshots"].create_index([("captured_at", DESCENDING)])
    db["analytics_snapshots"].create_index(
        [("post_id", ASCENDING), ("captured_at", DESCENDING)]
    )

    db["ai_insights"].create_index("key", unique=True)

    db["post_comments"].create_index("post_id")
    db["post_comments"].create_index("comment_id", unique=True, sparse=True)

    db["trend_articles"].create_index("content_hash", unique=True)
    db["trend_articles"].create_index([("created_at", DESCENDING)])
    db["trend_articles"].create_index("keywords")  # multikey index for keyword overlap queries

    db["weekly_reports"].create_index("id", unique=True)
    db["weekly_reports"].create_index([("created_at", DESCENDING)])

    db["best_practice_guides"].create_index([("created_at", DESCENDING)])

    db["sequences"].create_index("_id")

    # Auto-expire sync logs after 30 days
    db["sync_logs"].create_index("started_at", expireAfterSeconds=60 * 60 * 24 * 30)

    # OAuth CSRF nonces — auto-expire after 10 minutes
    db["oauth_states"].create_index("created_at", expireAfterSeconds=60 * 10)
    db["oauth_states"].create_index("state", unique=True)

    _heal_sequences(db)


def _heal_sequences(db: Database) -> None:
    """Ensure sequence counters are at least as large as the real max id in each
    collection. Protects against id collisions if the sequences doc was ever lost."""
    for coll in ("posts", "accounts", "weekly_reports"):
        doc = db[coll].find_one(sort=[("id", -1)], projection={"id": 1})
        if not doc:
            continue
        db["sequences"].update_one(
            {"_id": coll},
            {"$max": {"seq": doc["id"]}},
            upsert=True,
        )
