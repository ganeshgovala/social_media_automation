"""
LinkedIn Best-Practices Research.

Fetches current LinkedIn writing guidance from the open web, distills it with
the LLM into a structured playbook, and caches it in the best_practice_guides
collection.
"""

import json
import logging
import os
from datetime import datetime, timedelta

from ..database.db import get_database
from ..trends.fetcher import fetch_best_practice_articles, fetch_topic_news
from .retriever import extract_keywords

logger = logging.getLogger(__name__)

BP_REFRESH_DAYS = int(os.getenv("BP_REFRESH_DAYS", "3"))
BP_MAX_AGE_DAYS = int(os.getenv("BP_MAX_AGE_DAYS", "14"))

_PLAYBOOK_KEYS = (
    "hooks", "structures", "formatting", "ideal_length",
    "hashtag_norms", "trending_keywords", "engagement_tips",
)

_topic_keyword_cache: dict[str, list] = {}
_TOPIC_CACHE_MAX = 256  # evict oldest entries beyond this size

_HEADLINE_NOISE = {
    "says", "said", "like", "star", "report", "reports", "amid", "vs", "top",
    "best", "way", "ways", "things", "may", "could", "first", "year", "years",
    "day", "days", "week", "time", "make", "get", "use", "using", "according",
}


def _build_distill_prompt(articles):
    lines = []
    for i, a in enumerate(articles, 1):
        title = (a.get("title") or "").strip()
        summary = (a.get("summary") or "").strip()
        if summary and summary.lower() != title.lower():
            lines.append(f"{i}. {title} — {summary[:300]}")
        else:
            lines.append(f"{i}. {title}")
    sources_block = "\n".join(lines) if lines else "(no sources fetched)"

    return f"""You are a LinkedIn content strategist. Below are recent article
headlines and excerpts about how to write high-performing LinkedIn posts.

SOURCE MATERIAL:
{sources_block}

Distill this into a concise, ACTIONABLE playbook a copywriter can apply right now.
Base it on the source material above; do not invent fake statistics.

Output JSON EXACTLY in this shape (arrays of short strings unless noted):
{{
  "hooks": ["current high-performing opening-line patterns"],
  "structures": ["trending post structures, e.g. hook → story → lesson → CTA"],
  "formatting": ["formatting rules, e.g. short 1-2 line paragraphs, white space"],
  "ideal_length": "<one short phrase on the recommended length>",
  "hashtag_norms": "<one short phrase on how many/what hashtags to use>",
  "trending_keywords": ["broadly trending LinkedIn keywords/phrases"],
  "engagement_tips": ["tactics that drive comments/reach right now"]
}}

Keep each list to 3-6 crisp items. Respond with ONLY the JSON object."""


def _distill_playbook(articles):
    from ..ai.generator import chat_completion
    response = chat_completion(
        [
            {"role": "system", "content": "You are a JSON-producing LinkedIn content strategist."},
            {"role": "user", "content": _build_distill_prompt(articles)},
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
        max_tokens=900,
    )
    data = json.loads(response.choices[0].message.content)
    playbook = {}
    for k in _PLAYBOOK_KEYS:
        v = data.get(k)
        if k in ("ideal_length", "hashtag_norms"):
            playbook[k] = (v or "").strip() if isinstance(v, str) else ""
        else:
            playbook[k] = [str(x).strip() for x in v if str(x).strip()] if isinstance(v, list) else []
    return playbook


def _latest_guide(db):
    return db["best_practice_guides"].find_one(sort=[("created_at", -1)])


def refresh_best_practices(force=False):
    """Fetch → distill → cache a fresh LinkedIn best-practices playbook."""
    db = get_database()
    try:
        latest = _latest_guide(db)
        if not force and latest and latest.get("created_at"):
            age = datetime.utcnow() - latest["created_at"]
            if age < timedelta(days=BP_REFRESH_DAYS):
                logger.info("Best-practices playbook is fresh (%.1fd old); skipping",
                            age.total_seconds() / 86400)
                return {"refreshed": False, "reason": "fresh", "guide_id": str(latest["_id"])}

        try:
            articles = fetch_best_practice_articles() or []
        except Exception:
            logger.exception("Best-practice fetch failed")
            articles = []

        if not articles:
            logger.warning("No best-practice articles fetched; keeping previous playbook")
            return {"refreshed": False, "reason": "no_sources"}

        try:
            playbook = _distill_playbook(articles)
        except Exception:
            logger.exception("Best-practice distillation failed")
            return {"refreshed": False, "reason": "distill_failed"}

        if not any(playbook.get(k) for k in _PLAYBOOK_KEYS):
            logger.warning("Distilled playbook is empty; keeping previous playbook")
            return {"refreshed": False, "reason": "empty_playbook"}

        doc = {
            "playbook": playbook,
            "raw_sources": [
                {"title": a["title"], "url": a.get("url"), "source": a.get("source")}
                for a in articles
            ],
            "source_count": len(articles),
            "created_at": datetime.utcnow(),
        }
        result = db["best_practice_guides"].insert_one(doc)
        logger.info("Refreshed best-practices playbook from %d sources", len(articles))
        return {"refreshed": True, "guide_id": str(result.inserted_id), "source_count": len(articles)}
    except Exception:
        logger.exception("refresh_best_practices failed")
        return {"refreshed": False, "reason": "error"}


def get_active_playbook(db=None, max_age_days=BP_MAX_AGE_DAYS):
    """Return the latest playbook dict within the freshness window, else None."""
    db = db or get_database()
    try:
        latest = _latest_guide(db)
        if not latest or not latest.get("playbook"):
            return None
        created = latest.get("created_at")
        if created and (datetime.utcnow() - created) > timedelta(days=max_age_days):
            logger.info("Best-practices playbook is stale (> %dd); ignoring", max_age_days)
            return None
        return latest["playbook"]
    except Exception:
        logger.exception("get_active_playbook failed")
        return None


def research_topic_keywords(topic, limit=8):
    """Surface fresh trending keywords for *topic* from live news headlines."""
    if not topic or not topic.strip():
        return []
    key = topic.strip().lower()
    if key in _topic_keyword_cache:
        return _topic_keyword_cache[key]

    keywords = []
    try:
        headlines = fetch_topic_news(topic, limit=15) or []
        if headlines:
            topic_tokens = set(extract_keywords(topic, limit=20))
            candidates = extract_keywords(" ".join(headlines), limit=limit + len(topic_tokens) + 15)
            keywords = [w for w in candidates
                        if w not in topic_tokens
                        and w not in _HEADLINE_NOISE
                        and not w.isdigit()][:limit]
    except Exception:
        logger.exception("research_topic_keywords failed for '%s'", topic)
        keywords = []

    # Evict oldest entry when the cache is full (simple FIFO bound)
    if len(_topic_keyword_cache) >= _TOPIC_CACHE_MAX:
        _topic_keyword_cache.pop(next(iter(_topic_keyword_cache)))
    _topic_keyword_cache[key] = keywords
    return keywords


if __name__ == "__main__":
    print("Fetching + distilling LinkedIn best practices...\n")
    result = refresh_best_practices(force=True)
    print("refresh:", result)
    pb = get_active_playbook()
    print("\nactive playbook:")
    print(json.dumps(pb, indent=2))
    print("\ntopic keywords for 'AI agents':", research_topic_keywords("AI agents"))
