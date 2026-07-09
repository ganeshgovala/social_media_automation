"""
Pexels stock-image integration.

Searches Pexels for the LLM-generated ``image_query``, fetches at least 10
results, keeps the best 4 (Pexels returns by relevance), and records
attribution (id / photographer / urls). Includes:

* **Caching** — query results and downloaded image bytes are cached on disk so
  repeated regenerations don't re-hit the API.
* **Graceful degradation** — with no ``PEXELS_API_KEY`` (or on any failure),
  returns ``[]`` so the renderer falls back to a branded gradient background.

Set ``PEXELS_API_KEY`` in the environment / ``.env`` to enable real photos.
"""

import hashlib
import json
import logging
import os

import requests
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


def _api_key():
    """Read the key at call time so it works regardless of import order / late .env edits."""
    return os.getenv("PEXELS_API_KEY")


SEARCH_URL = "https://api.pexels.com/v1/search"
CACHE_DIR = os.path.join(os.getcwd(), "generated_creatives", ".cache")
_QUERY_CACHE = os.path.join(CACHE_DIR, "pexels_queries.json")
_TIMEOUT = 15


def _ensure_cache_dir():
    os.makedirs(CACHE_DIR, exist_ok=True)


def _load_query_cache():
    try:
        with open(_QUERY_CACHE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return {}


def _save_query_cache(cache):
    _ensure_cache_dir()
    try:
        with open(_QUERY_CACHE, "w", encoding="utf-8") as f:
            json.dump(cache, f)
    except OSError:
        pass


def search_images(query, per_page=12, want=4, use_cache=True):
    """Return up to ``want`` image dicts for ``query`` (best-first).

    Each dict: ``{id, photographer, image_url, download_url, width, height}``.
    Returns ``[]`` when no API key is set or on any error.
    """
    if not query:
        return []
    cache = _load_query_cache() if use_cache else {}
    key = query.strip().lower()
    if use_cache and key in cache:
        return cache[key][:want]

    api_key = _api_key()
    if not api_key:
        logger.info("PEXELS_API_KEY not set — creatives will use branded backgrounds.")
        return []

    try:
        resp = requests.get(
            SEARCH_URL,
            headers={"Authorization": api_key},
            params={"query": query, "per_page": max(per_page, 10), "orientation": "square"},
            timeout=_TIMEOUT,
        )
        resp.raise_for_status()
        photos = resp.json().get("photos", [])
        results = [{
            "id": str(p.get("id")),
            "photographer": p.get("photographer"),
            "image_url": p.get("url"),
            # 'large2x' is a good balance of quality vs size for a 1080px canvas.
            "download_url": (p.get("src") or {}).get("large2x") or (p.get("src") or {}).get("large"),
            "width": p.get("width"),
            "height": p.get("height"),
        } for p in photos if (p.get("src") or {}).get("large")]

        if use_cache:
            cache[key] = results
            _save_query_cache(cache)
        return results[:want]
    except requests.exceptions.RequestException as e:
        logger.warning("Pexels search failed for '%s': %s", query, e)
        return []


def download_image(download_url, use_cache=True):
    """Download (and cache) image bytes. Returns bytes or ``None``."""
    if not download_url:
        return None
    _ensure_cache_dir()
    fname = hashlib.sha256(download_url.encode("utf-8")).hexdigest()[:24] + ".img"
    path = os.path.join(CACHE_DIR, fname)
    if use_cache and os.path.exists(path):
        try:
            with open(path, "rb") as f:
                return f.read()
        except OSError:
            pass
    try:
        resp = requests.get(download_url, timeout=_TIMEOUT)
        resp.raise_for_status()
        data = resp.content
        try:
            with open(path, "wb") as f:
                f.write(data)
        except OSError:
            pass
        return data
    except requests.exceptions.RequestException as e:
        logger.warning("Image download failed: %s", e)
        return None


def is_configured():
    return bool(_api_key())


if __name__ == "__main__":
    res = search_images("professional recruitment technology team")
    print(f"configured={is_configured()} results={len(res)}")
    for r in res:
        print(r["id"], r["photographer"], r["download_url"])
