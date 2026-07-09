import os
import re
import requests
import xml.etree.ElementTree as ET
import logging
import urllib.parse
from dotenv import load_dotenv
from datetime import datetime, timedelta
import hashlib

load_dotenv()
logger = logging.getLogger(__name__)

_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
       "(KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")


def _strip_source(title):
    """Google News appends ' - Publisher'; drop it for a cleaner topic seed."""
    if " - " in title:
        head, tail = title.rsplit(" - ", 1)
        # Only strip if the tail looks like a short publisher name, not part of the headline.
        if head and len(tail.split()) <= 5:
            return head.strip()
    return title.strip()


def _rss_titles(url, timeout=10):
    """Fetch an RSS feed and return its <item><title> texts. Raises on failure."""
    response = requests.get(url, headers={"User-Agent": _UA}, timeout=timeout)
    response.raise_for_status()
    root = ET.fromstring(response.content)
    titles = []
    for item in root.findall(".//item"):
        title = item.find("title")
        if title is not None and title.text and title.text.strip():
            titles.append(_strip_source(title.text))
    return titles


def _rss_items(url, limit=20, timeout=10):
    """Fetch an RSS/Atom feed and return [{title, summary, url}] per item.

    Unlike ``_rss_titles`` this also captures the description/summary text, so the
    best-practices distiller has real article content to work with — not just
    headlines. Handles both RSS (<item>) and Atom (<entry>) layouts. Raises on
    network failure (callers guard with try/except).
    """
    response = requests.get(url, headers={"User-Agent": _UA}, timeout=timeout)
    response.raise_for_status()
    root = ET.fromstring(response.content)

    def _text(el):
        return el.text.strip() if el is not None and el.text else ""

    def _strip_html(s):
        return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s or "")).replace("&nbsp;", " ").strip()

    # RSS uses <item>; Atom uses (namespaced) <entry>.
    nodes = root.findall(".//item") or root.findall(".//{*}entry")
    items = []
    for node in nodes[:limit]:
        title_text = _text(node.find("title")) or _text(node.find("{*}title"))
        if not title_text:
            continue
        # NB: an Element with no children is falsy, so use explicit `is not None`
        # checks rather than `a or b` (which would silently drop text-only nodes).
        desc = node.find("description")
        if desc is None:
            desc = node.find("{*}summary")
        if desc is None:
            desc = node.find("{*}content")
        link_el = node.find("link")
        link_text = _text(link_el)
        if not link_text and link_el is not None:
            link_text = (link_el.get("href") or "").strip()  # Atom <link href="...">
        items.append({
            "title": _strip_source(title_text),
            "summary": _strip_html(_text(desc)),
            "url": link_text,
        })
    return items


def fetch_topic_news(query, limit=10):
    """Fetch recent news headlines about a SPECIFIC topic.

    No API key required. Tries multiple free news sources in order and returns
    the first that yields results, so one source being slow/rate-limited (e.g.
    Google News) doesn't break the feature. Returns a de-duplicated list of
    headline strings, or [] if the query is empty or every source fails.
    """
    if not query or not query.strip():
        return []
    q = urllib.parse.quote(query.strip())
    sources = [
        ("Bing News", f"https://www.bing.com/news/search?q={q}&format=rss"),
        ("Google News", f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"),
    ]
    for name, url in sources:
        try:
            titles = _rss_titles(url, timeout=8)
            if titles:
                deduped = list(dict.fromkeys(titles))[:limit]
                logger.info("Topic news for '%s' via %s: %d headlines", query, name, len(deduped))
                return deduped
        except Exception as e:
            logger.warning("Topic news source %s failed for '%s': %s", name, query, e)
    logger.error("All topic-news sources failed for '%s'", query)
    return []


# --------------------------------------------------------------------------- #
# LinkedIn best-practice research (free RSS — no API key required)
# --------------------------------------------------------------------------- #
# Curated feeds that publish social-media / LinkedIn best-practice content.
# Dead or blocked feeds are skipped at runtime; news-search RSS is the fallback.
BEST_PRACTICE_SOURCES = [
    ("Social Media Examiner", "https://www.socialmediaexaminer.com/feed/"),
    ("Buffer", "https://buffer.com/resources/feed/"),
    ("Hootsuite", "https://blog.hootsuite.com/feed/"),
    ("Sprout Social", "https://sproutsocial.com/insights/feed/"),
]

# News-search queries (Google News RSS) for fresh, dated LinkedIn writing advice.
# These are the most on-topic source, so they're fetched first / prioritised.
BEST_PRACTICE_QUERIES = [
    "LinkedIn post best practices",
    "LinkedIn viral post structure",
    "LinkedIn post hook examples",
    "LinkedIn content strategy trends",
]

# Curated marketing blogs publish lots of non-LinkedIn content; keep only items
# whose title/summary look relevant to writing high-performing posts.
_BP_RELEVANCE_TERMS = (
    "linkedin", "post", "posting", "content", "hook", "engagement", "engage",
    "algorithm", "reach", "hashtag", "caption", "copywriting", "viral", "audience",
)


def _looks_relevant(item):
    text = f"{item.get('title', '')} {item.get('summary', '')}".lower()
    return any(term in text for term in _BP_RELEVANCE_TERMS)


def fetch_best_practice_articles(limit=30):
    """Gather current LinkedIn best-practice guidance from free RSS sources.

    Prioritises LinkedIn-specific news-search RSS (most on-topic) and supplements
    with curated social-media-marketing blog feeds (filtered for relevance), so
    the distiller is grounded in *current* advice rather than the LLM's training.
    No API key required. Each source is individually guarded — one failing never
    breaks the rest. Returns a de-duplicated list of
    ``{title, summary, url, source}`` dicts (or [] if every source fails).
    """
    seen = set()

    def _collect(out, title, summary, url, source):
        key = (title or "").strip().lower()
        if not key or key in seen:
            return
        seen.add(key)
        out.append({
            "title": title.strip(),
            "summary": (summary or "").strip(),
            "url": url or "",
            "source": source,
        })

    # 1. LinkedIn-specific news-search RSS (most on-topic; always works).
    news = []
    for query in BEST_PRACTICE_QUERIES:
        q = urllib.parse.quote(query)
        url = f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en"
        try:
            for it in _rss_items(url, limit=8, timeout=8):
                _collect(news, it["title"], it["summary"], it["url"], "Google News")
        except Exception as e:
            logger.warning("Best-practice search '%s' failed: %s", query, e)

    # 2. Curated marketing-blog feeds (richer article excerpts), filtered for relevance.
    blogs = []
    for name, url in BEST_PRACTICE_SOURCES:
        try:
            for it in _rss_items(url, limit=12, timeout=8):
                if _looks_relevant(it):
                    _collect(blogs, it["title"], it["summary"], it["url"], name)
        except Exception as e:
            logger.warning("Best-practice feed %s failed: %s", name, e)

    # Blend: reserve room for both on-topic headlines and substantive excerpts,
    # then top up from whichever has more if the other came up short.
    news_quota = (limit * 2) // 3
    articles = news[:news_quota] + blogs[:limit - news_quota]
    if len(articles) < limit:
        remaining = [a for a in (news + blogs) if a not in articles]
        articles += remaining[:limit - len(articles)]

    logger.info("Fetched %d best-practice articles (%d news, %d blogs)",
                len(articles), len(news), len(blogs))
    return articles[:limit]


# Trending content sources for real-time analysis
TRENDING_SOURCES = {
    "tech_news": [
        "https://techcrunch.com/feed/",
        "https://feeds.bbci.co.uk/news/technology/rss.xml",
        "https://www.theverge.com/rss/index.xml",
    ],
    "business_news": [
        "https://feeds.reuters.com/reuters/businessNews/rss",
        "https://www.bloomberg.com/feeds/professional.xml",
    ],
    "ai_news": [
        "https://www.reddit.com/r/MachineLearning/.rss",
        "https://www.reddit.com/r/artificial/.rss",
    ]
}

def fetch_trending_topics(url="https://techcrunch.com/feed/"):
    """Fetch trending topics from a Tech News RSS feed (TechCrunch by default)."""
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        root = ET.fromstring(response.content)
        trends = []
        for item in root.findall('.//item'):
            title = item.find('title')
            if title is not None and title.text:
                trends.append(title.text)
                
        return trends[:10]
    except Exception as e:
        logger.error(f"Error fetching RSS: {e}")
        return []

def fetch_techcrunch_trends():
    """Fetch trending AI/business topics from TechCrunch."""
    return fetch_trending_topics("https://techcrunch.com/feed/")

def fetch_reddit_trends(subreddit="MachineLearning"):
    """Fetch trending topics from Reddit AI/ML communities."""
    try:
        url = f"https://www.reddit.com/r/{subreddit}/.rss"
        headers = {'User-Agent': 'Mozilla/5.0 (compatible; SocialBot 1.0)'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()

        root = ET.fromstring(response.content)
        trends = []
        for item in root.findall('.//item')[:15]:
            title = item.find('title')
            if title is not None and title.text:
                trends.append(title.text)
        return trends[:10]
    except Exception as e:
        logger.error(f"Error fetching Reddit trends: {e}")
        return []

def analyze_trending_patterns(trends_list):
    """
    Analyze trends to identify patterns in high-performing content.
    Returns insights about what topics are currently trending.
    """
    patterns = {
        "ai_focused": [],
        "business_focused": [],
        "high_engagement_potential": [],
        "categories": {}
    }

    ai_keywords = ["ai", "artificial", "machine learning", "llm", "gpt", "chatbot", "automation"]
    business_keywords = ["funding", "raises", "$", "revenue", "growth", "acquisition", "startup"]

    for trend in trends_list:
        trend_lower = trend.lower()

        # Categorize trends
        if any(kw in trend_lower for kw in ai_keywords):
            patterns["ai_focused"].append(trend)
            patterns["categories"].setdefault("ai_ml", []).append(trend)

        if any(kw in trend_lower for kw in business_keywords):
            patterns["business_focused"].append(trend)
            patterns["categories"].setdefault("business_growth", []).append(trend)

    # High engagement potential = topics with both AI and business impact
    for trend in trends_list:
        trend_lower = trend.lower()
        has_ai = any(kw in trend_lower for kw in ai_keywords)
        has_business = any(kw in trend_lower for kw in business_keywords)
        if has_ai and has_business:
            patterns["high_engagement_potential"].append(trend)

    return patterns

def get_combined_trends():
    """Aggregate trends from multiple sources."""
    trends = []

    # 1. RSS Feed (Robust alternative to Google Trends 404s)
    rss_trends = fetch_techcrunch_trends()
    if rss_trends:
        trends.extend(rss_trends)

    # 2. Reddit AI trends (optional, for more relevance)
    try:
        reddit_trends = fetch_reddit_trends()
        trends.extend(reddit_trends)
    except Exception as e:
        logger.warning("Reddit trends source failed, continuing without it: %s", e)

    # Remove duplicates
    trends = list(dict.fromkeys(trends))
    return trends[:15]

def get_trending_insights():
    """Get analyzed trending insights for content generation."""
    trends = get_combined_trends()
    patterns = analyze_trending_patterns(trends)
    return {
        "raw_trends": trends,
        "patterns": patterns,
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    t = get_combined_trends()
    print("Fetched Trends:", t)
