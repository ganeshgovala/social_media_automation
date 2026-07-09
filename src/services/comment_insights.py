"""Comment Intelligence — pulls comments from top posts and mines audience signals."""

import json
import logging
from collections import Counter
from datetime import datetime
from pymongo.database import Database

from src.services.analytics_service import get_top_posts

logger = logging.getLogger(__name__)


def collect_comments(db: Database, top_n: int = 5) -> int:
    top = get_top_posts(db, metric="engagement_rate", limit=top_n)
    saved = 0
    for entry in top:
        post_id = entry["post_id"]
        post = db["posts"].find_one({"id": post_id})
        if not post or not post.get("linkedin_post_id"):
            continue
        account = None
        if post.get("account_id"):
            account = db["accounts"].find_one({"id": post["account_id"]})
        if not account:
            account = db["accounts"].find_one({"platform": "LinkedIn", "is_active": True})
        if not account:
            continue
        try:
            from src.publisher.linkedin import LinkedInPublisher
            pub = LinkedInPublisher(account["access_token"], account.get("platform_user_id"))
            comments = pub.get_post_comments(post["linkedin_post_id"]) or []
            for c in comments:
                cid = c.get("id") or c.get("comment_id")
                if cid and db["post_comments"].find_one({"comment_id": cid}):
                    continue
                db["post_comments"].insert_one({
                    "post_id": post_id,
                    "linkedin_post_id": post["linkedin_post_id"],
                    "comment_id": cid,
                    "author": c.get("author"),
                    "text": c.get("text", ""),
                    "created_at": datetime.utcnow(),
                })
                saved += 1
        except Exception as exc:
            logger.error("Comment fetch failed for post %s: %s", post_id, exc)
    return saved


def analyze_comments(db: Database) -> dict:
    # Cap at 5 000 most-recent comments — prevents unbounded memory growth
    comments = list(
        db["post_comments"]
        .find({}, {"text": 1})
        .sort("created_at", -1)
        .limit(5000)
    )
    texts = [c["text"] for c in comments if c.get("text")]
    questions = [t for t in texts if "?" in t]
    words = []
    for t in texts:
        words.extend(w.lower() for w in t.split() if len(w) > 4)
    top_words = [w for w, _ in Counter(words).most_common(20)]
    return {
        "question_count": len(questions),
        "top_words": top_words,
        "sample_questions": questions[:5],
    }


def get_comment_insights(db: Database) -> dict:
    return analyze_comments(db)


def refresh_comment_insights(db: Database) -> None:
    analysis = analyze_comments(db)
    db["ai_insights"].update_one(
        {"key": "comment_analysis"},
        {"$set": {"key": "comment_analysis", "value": json.dumps(analysis), "updated_at": datetime.utcnow()}},
        upsert=True,
    )
