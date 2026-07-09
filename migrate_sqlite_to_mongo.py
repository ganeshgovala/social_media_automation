"""
One-time migration: copy SQLite data into MongoDB.

Usage:
    python migrate_sqlite_to_mongo.py [--db path/to/social_automation.db]

Requires both the old SQLite file and a running MongoDB instance configured
via MONGODB_URL / MONGODB_DB in .env.
"""

import argparse
import json
import logging
import os
import sqlite3
from datetime import datetime

from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger(__name__)

MONGODB_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "social_media")


def _row_to_dict(cursor, row):
    return {d[0]: row[i] for i, d in enumerate(cursor.description)}


def _parse_json(val):
    if val is None:
        return val
    if isinstance(val, (dict, list)):
        return val
    try:
        return json.loads(val)
    except Exception:
        return val


def migrate(sqlite_path: str):
    import pymongo

    if not os.path.exists(sqlite_path):
        logger.error("SQLite file not found: %s", sqlite_path)
        return False

    mongo = pymongo.MongoClient(MONGODB_URL)
    mdb = mongo[MONGODB_DB]
    sqlite = sqlite3.connect(sqlite_path)
    sqlite.row_factory = sqlite3.Row

    # ------------------------------------------------------------------ #
    # Ensure sequences collection exists
    # ------------------------------------------------------------------ #
    if not mdb["sequences"].find_one({"_id": "posts"}):
        mdb["sequences"].insert_one({"_id": "posts", "seq": 0})
    if not mdb["sequences"].find_one({"_id": "accounts"}):
        mdb["sequences"].insert_one({"_id": "accounts", "seq": 0})

    # ------------------------------------------------------------------ #
    # Accounts
    # ------------------------------------------------------------------ #
    cur = sqlite.execute("SELECT * FROM accounts")
    accounts = [dict(r) for r in cur.fetchall()]
    inserted_accounts = 0
    max_account_id = 0
    for a in accounts:
        if mdb["accounts"].find_one({"id": a["id"]}):
            continue
        mdb["accounts"].insert_one({
            "id": a["id"],
            "platform": a.get("platform"),
            "account_name": a.get("account_name"),
            "platform_user_id": a.get("platform_user_id"),
            "access_token": a.get("access_token"),
            "refresh_token": a.get("refresh_token"),
            "token_expires_at": a.get("token_expires_at"),
            "organization_urn": a.get("organization_urn"),
            "profile_picture": a.get("profile_picture"),
            "is_active": bool(a.get("is_active", False)),
            "created_at": datetime.utcnow(),
        })
        inserted_accounts += 1
        max_account_id = max(max_account_id, a["id"])
    mdb["sequences"].update_one(
        {"_id": "accounts"},
        {"$max": {"seq": max_account_id}},
        upsert=True,
    )
    logger.info("Accounts: migrated %d (of %d)", inserted_accounts, len(accounts))

    # ------------------------------------------------------------------ #
    # Posts (with embedded creatives + content_feature)
    # ------------------------------------------------------------------ #
    cur = sqlite.execute("SELECT * FROM posts")
    posts = [dict(r) for r in cur.fetchall()]

    # Pre-load creatives
    try:
        cur = sqlite.execute("SELECT * FROM postcreative ORDER BY post_id, id")
        creatives_rows = [dict(r) for r in cur.fetchall()]
    except sqlite3.OperationalError:
        creatives_rows = []

    # Pre-load content features
    try:
        cur = sqlite.execute("SELECT * FROM contentfeature")
        cf_rows = {r["post_id"]: dict(r) for r in cur.fetchall()}
    except sqlite3.OperationalError:
        cf_rows = {}

    creatives_by_post = {}
    for c in creatives_rows:
        creatives_by_post.setdefault(c["post_id"], []).append(c)

    inserted_posts = 0
    max_post_id = 0
    for p in posts:
        if mdb["posts"].find_one({"id": p["id"]}):
            continue
        raw_cf = cf_rows.get(p["id"])
        content_feature = None
        if raw_cf:
            content_feature = {k: _parse_json(v) for k, v in raw_cf.items()
                               if k not in ("id", "post_id")}

        raw_creatives = creatives_by_post.get(p["id"], [])
        creatives = []
        for i, c in enumerate(raw_creatives):
            creatives.append({
                "id": p["id"] * 10 + (i + 1),
                "post_id": p["id"],
                "variant_id": c.get("variant_id") or f"creative_{i+1}",
                "layout": c.get("layout"),
                "image_path": c.get("image_path"),
                "headline": c.get("headline"),
                "caption": c.get("caption"),
                "cta": c.get("cta"),
                "image_query": c.get("image_query"),
                "pexels_image_id": c.get("pexels_image_id"),
                "photographer": c.get("photographer"),
                "image_url": c.get("image_url"),
                "source_image_url": c.get("source_image_url"),
                "selected": bool(c.get("selected", False)),
            })

        mdb["posts"].insert_one({
            "id": p["id"],
            "topic": p.get("topic"),
            "platform": p.get("platform"),
            "content": p.get("content"),
            "status": p.get("status"),
            "created_at": p.get("created_at") or datetime.utcnow(),
            "scheduled_time": p.get("scheduled_time"),
            "published_time": p.get("published_time"),
            "linkedin_post_id": p.get("linkedin_post_id"),
            "external_url": p.get("external_url"),
            "error_message": p.get("error_message"),
            "account_id": p.get("account_id"),
            "selected_creative_path": p.get("selected_creative_path"),
            "content_feature": content_feature,
            "creatives": creatives,
        })
        inserted_posts += 1
        max_post_id = max(max_post_id, p["id"])
    mdb["sequences"].update_one(
        {"_id": "posts"},
        {"$max": {"seq": max_post_id}},
        upsert=True,
    )
    logger.info("Posts: migrated %d (of %d)", inserted_posts, len(posts))

    # ------------------------------------------------------------------ #
    # Analytics snapshots
    # ------------------------------------------------------------------ #
    try:
        cur = sqlite.execute("SELECT * FROM analyticssnapshot")
        snaps = [dict(r) for r in cur.fetchall()]
    except sqlite3.OperationalError:
        snaps = []

    inserted_snaps = 0
    for s in snaps:
        if mdb["analytics_snapshots"].find_one({"post_id": s["post_id"], "captured_at": s.get("captured_at")}):
            continue
        mdb["analytics_snapshots"].insert_one({
            "post_id": s["post_id"],
            "linkedin_post_id": s.get("linkedin_post_id"),
            "impressions": s.get("impressions"),
            "likes": s.get("likes"),
            "comments": s.get("comments"),
            "shares": s.get("shares"),
            "clicks": s.get("clicks"),
            "engagement_rate": s.get("engagement_rate"),
            "captured_at": s.get("captured_at") or datetime.utcnow(),
        })
        inserted_snaps += 1
    logger.info("Analytics snapshots: migrated %d (of %d)", inserted_snaps, len(snaps))

    # ------------------------------------------------------------------ #
    # AI insights
    # ------------------------------------------------------------------ #
    try:
        cur = sqlite.execute("SELECT * FROM aiinsight")
        insights = [dict(r) for r in cur.fetchall()]
    except sqlite3.OperationalError:
        insights = []

    for ins in insights:
        mdb["ai_insights"].update_one(
            {"key": ins["key"]},
            {"$setOnInsert": {
                "key": ins["key"],
                "value": ins.get("value"),
                "updated_at": ins.get("updated_at") or datetime.utcnow(),
            }},
            upsert=True,
        )
    logger.info("AI insights: migrated %d", len(insights))

    sqlite.close()
    mongo.close()
    logger.info("Migration complete.")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Migrate SQLite → MongoDB")
    parser.add_argument("--db", default="social_automation.db",
                        help="Path to the SQLite database file")
    args = parser.parse_args()
    ok = migrate(args.db)
    raise SystemExit(0 if ok else 1)
