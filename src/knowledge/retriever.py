"""
Trend RAG — lightweight, dependency-free retrieval.

Ingests trend headlines/articles into the trend_articles collection, then
retrieves the most relevant ones for a given topic at generation time.
Retrieval is pure-Python keyword scoring (token overlap + recency boost).
"""

import hashlib
import logging
import math
import re
from datetime import datetime, timedelta

from ..database.db import get_database

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "to", "of", "in", "on", "for", "with",
    "is", "are", "was", "were", "be", "by", "at", "as", "it", "its", "this",
    "that", "these", "those", "from", "into", "about", "how", "why", "what",
    "new", "will", "has", "have", "you", "your", "they", "their", "we", "our",
    "can", "could", "should", "would", "after", "over", "more", "most", "than",
}
RECENCY_HALF_LIFE_DAYS = 7


def _tokenize(text):
    return [t for t in _TOKEN_RE.findall((text or "").lower()) if t not in _STOPWORDS and len(t) > 2]


def extract_keywords(text, limit=12):
    """Top distinct keywords from a piece of text (frequency-ranked)."""
    counts = {}
    for tok in _tokenize(text):
        counts[tok] = counts.get(tok, 0) + 1
    return [w for w, _ in sorted(counts.items(), key=lambda kv: kv[1], reverse=True)[:limit]]


def _hash(text):
    return hashlib.sha256((text or "").strip().lower().encode("utf-8")).hexdigest()[:32]


def ingest_articles(db, articles, source="rss"):
    """Upsert a list of article dicts/strings into the knowledge base.

    De-duplicated by content hash. Returns the number of new documents inserted.
    """
    inserted = 0
    for item in articles:
        if isinstance(item, str):
            item = {"title": item}
        title = (item.get("title") or "").strip()
        if not title:
            continue
        h = _hash(title)
        if db["trend_articles"].find_one({"content_hash": h}):
            continue
        summary = item.get("summary") or title
        db["trend_articles"].insert_one({
            "source": item.get("source", source),
            "title": title,
            "url": item.get("url"),
            "summary": summary,
            "keywords": extract_keywords(f"{title} {summary}"),
            "content_hash": h,
            "published_at": item.get("published_at"),
            "created_at": datetime.utcnow(),
        })
        inserted += 1
    return inserted


def ingest_trend_articles(db=None):
    """Pull current trends from the live sources into the KB. Scheduled entry point."""
    from ..trends.fetcher import get_combined_trends
    db = db or get_database()
    try:
        trends = get_combined_trends() or []
    except Exception:
        logger.exception("Trend fetch failed during ingestion")
        trends = []
    inserted = ingest_articles(db, trends, source="rss")
    logger.info("Ingested %s new trend articles", inserted)
    return {"ingested": inserted}


def _recency_weight(created_at):
    if not created_at:
        return 0.5
    age_days = max(0.0, (datetime.utcnow() - created_at).total_seconds() / 86400)
    return 0.5 ** (age_days / RECENCY_HALF_LIFE_DAYS)


def _score(query_tokens, article):
    kws = set(article.get("keywords") or []) | set(_tokenize(article.get("title") or ""))
    if not kws or not query_tokens:
        return 0.0
    overlap = query_tokens & kws
    if not overlap:
        return 0.0
    base = sum(1.0 + math.log(1 + len(t)) for t in overlap) / len(query_tokens)
    return base * _recency_weight(article.get("created_at"))


def retrieve_relevant_articles(db, topic, limit=5, lookback_days=30):
    """Return the most relevant recent articles for *topic* as dicts."""
    query_tokens = set(_tokenize(topic))
    if not query_tokens:
        return []
    cutoff = datetime.utcnow() - timedelta(days=lookback_days)
    # keyword $in pre-filter uses the multikey index — avoids a full collection scan
    candidates = list(db["trend_articles"].find({
        "created_at": {"$gte": cutoff},
        "keywords": {"$in": list(query_tokens)},
    }))
    scored = [(art, _score(query_tokens, art)) for art in candidates]
    scored = [(a, s) for a, s in scored if s > 0]
    scored.sort(key=lambda x: x[1], reverse=True)
    return [{
        "title": a.get("title"),
        "url": a.get("url"),
        "summary": a.get("summary"),
        "source": a.get("source"),
        "score": round(s, 3),
        "published_at": a.get("published_at") or a.get("created_at"),
    } for a, s in scored[:limit]]


def format_articles_for_prompt(articles):
    """Render retrieved articles as a compact context block for the LLM."""
    if not articles:
        return ""
    lines = ["Recent, relevant developments (use these facts, do not invent):"]
    for a in articles:
        src = f" ({a['source']})" if a.get("source") else ""
        lines.append(f"- {a['title']}{src}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(ingest_trend_articles())
