"""Content feature extraction — embedded directly into the post document."""

import re
from datetime import datetime
from pymongo.database import Database

LENGTH_BUCKET_RANGES = {
    "very_short": "< 50 words",
    "short": "50–150 words",
    "medium": "150–300 words",
    "long": "> 300 words",
}


def extract_content_features(post: dict) -> dict:
    """Extract structured features from a post document. Returns a plain dict."""
    content = post.get("content", "") or ""
    words = content.split()
    word_count = len(words)
    paragraphs = [p.strip() for p in content.split("\n\n") if p.strip()]
    paragraph_count = len(paragraphs) or 1

    hashtags = re.findall(r"#\w+", content)

    if word_count < 50:
        length_bucket = "very_short"
    elif word_count < 150:
        length_bucket = "short"
    elif word_count < 300:
        length_bucket = "medium"
    else:
        length_bucket = "long"

    hook_type = "generic"
    first_line = paragraphs[0].lower() if paragraphs else ""
    if "?" in first_line:
        hook_type = "question"
    elif any(w in first_line for w in ["%", "billion", "million", "trillion"]):
        hook_type = "statistic"
    elif any(w in first_line for w in ["i ", "we ", "my ", "our "]):
        hook_type = "story"
    elif any(w in first_line for w in ["will ", "going to", "future", "predict"]):
        hook_type = "prediction"

    last_para = paragraphs[-1].lower() if paragraphs else ""
    cta_type = "none"
    if "follow" in last_para:
        cta_type = "follow"
    elif "comment" in last_para or "thoughts?" in last_para:
        cta_type = "comment"
    elif "share" in last_para:
        cta_type = "share"
    elif "?" in last_para:
        cta_type = "ask_question"

    return {
        "hook_type": hook_type,
        "cta_type": cta_type,
        "word_count": word_count,
        "length_bucket": length_bucket,
        "paragraph_count": paragraph_count,
        "contains_question": "?" in content,
        "contains_numbers": bool(re.search(r"\d", content)),
        "contains_emoji": bool(re.search(r"[^\w\s,.\-!?\"'@#]", content)),
        "hashtags": hashtags,
        "category": post.get("topic", "general"),
        "updated_at": datetime.utcnow(),
    }


def persist_content_features(db: Database, post: dict) -> None:
    """Extract features and embed them into the post document."""
    features = extract_content_features(post)
    db["posts"].update_one({"id": post["id"]}, {"$set": {"content_feature": features}})


def backfill_content_features(db: Database) -> int:
    """Embed features for published posts that don't have them yet."""
    posts = list(db["posts"].find({
        "status": "published",
        "linkedin_post_id": {"$ne": None},
        "content_feature": None,
    }))
    for post in posts:
        persist_content_features(db, post)
    return len(posts)
