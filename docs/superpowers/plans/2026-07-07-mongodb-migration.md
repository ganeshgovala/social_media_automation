# MongoDB Migration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace SQLite + SQLAlchemy with MongoDB + PyMongo across every file that touches the database, preserving all existing FastAPI route contracts and frontend behaviour.

**Architecture:** Use the sync PyMongo driver (avoids an async refactor of all 29 files). The `get_db()` dependency returns a `pymongo.database.Database` instead of an SQLAlchemy `Session` — callers look identical. Embed `content_feature` (1:1) and `creatives` (1:4 array) directly inside each `posts` document to eliminate joins. Keep `analytics_snapshots` as its own collection (append-only time-series). Use a `sequences` collection for atomic integer auto-increment so all existing frontend URL paths (`/drafts/5`, `/posts/3/creatives`) continue to work unchanged.

**Tech Stack:** `pymongo>=4.7`, MongoDB 6+, Python 3.10+

---

## File Map

| Action | File | Responsibility |
|--------|------|----------------|
| **Rewrite** | `src/database/db.py` | MongoClient singleton, `get_database()`, `init_indexes()` |
| **Rewrite** | `src/database/models.py` | Status constants, `next_id()`, document constructor helpers |
| **Delete** | `src/database/analytics_models.py` | All models now in `models.py` or embedded |
| **Rewrite** | `api/deps.py` | `get_db()` returns `Database` |
| **Rewrite** | `src/services/publishing_service.py` | PyMongo updates |
| **Rewrite** | `src/services/content_features.py` | Embed features in post doc |
| **Rewrite** | `src/services/analytics_service.py` | Aggregation pipelines for subqueries, fix N+1 |
| **Rewrite** | `src/services/performance_learning.py` | Bulk aggregations, fix N+1 |
| **Rewrite** | `src/services/report_service.py` | Range queries, fix N+1 |
| **Rewrite** | `src/services/comment_insights.py` | PyMongo CRUD |
| **Rewrite** | `src/services/content_intelligence.py` | SyncLog via PyMongo |
| **Rewrite** | `src/ai/insights_engine.py` | Aggregation pipeline, upsert insights |
| **Rewrite** | `src/knowledge/best_practices.py` | Simple find/insert |
| **Rewrite** | `src/knowledge/retriever.py` | Dedup via unique index |
| **Rewrite** | `src/creatives/generator.py` | Creatives embedded in post doc |
| **Rewrite** | `src/creatives/branding.py` | Singleton doc in `brand_settings` |
| **Rewrite** | `api/routers/accounts.py` | PyMongo CRUD |
| **Rewrite** | `api/routers/generate.py` | PyMongo insert/dedup |
| **Rewrite** | `api/routers/posts.py` | PyMongo filters, sorts |
| **Rewrite** | `api/routers/dashboard.py` | `count_documents`, aggregation |
| **Rewrite** | `api/routers/analytics.py` | Thin wrapper (service already migrated) |
| **Rewrite** | `api/routers/creatives.py` | Embedded creatives |
| **Rewrite** | `api/routers/intelligence.py` | Thin wrapper |
| **Rewrite** | `api/routers/reports.py` | Thin wrapper |
| **Rewrite** | `api/routers/strategy.py` | Simple find |
| **Rewrite** | `api/routers/profile.py` | No DB changes |
| **Rewrite** | `src/worker.py` | `get_database()` instead of `SessionLocal()` |
| **Create** | `migrate_sqlite_to_mongo.py` | One-shot data migration script |
| **Update** | `requirements.txt` | Add `pymongo>=4.7`, remove `sqlalchemy` |
| **Update** | `.env.example` | Add `MONGODB_URL`, `MONGODB_DB` |

---

## Task 1: Install pymongo, update requirements and env

**Files:**
- Modify: `requirements.txt`
- Modify: `.env.example`

- [ ] **Step 1: Update requirements.txt** — remove `sqlalchemy`, add `pymongo`

```text
pymongo>=4.7
pytrends
tweepy
openai
apscheduler
python-dotenv
requests
flask
Pillow
fastapi
uvicorn[standard]
httpx
```

- [ ] **Step 2: Install the new dependency**

```bash
pip install "pymongo>=4.7"
```

Expected: `Successfully installed pymongo-...`

- [ ] **Step 3: Add MongoDB vars to .env.example**

Open `.env.example` and add after the existing DATABASE_URL line:

```env
# MongoDB (replaces DATABASE_URL / SQLite)
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB=social_media
```

- [ ] **Step 4: Verify pymongo import works**

```bash
python -c "import pymongo; print(pymongo.version)"
```

Expected: prints a version string like `4.7.x`

---

## Task 2: Rewrite `src/database/db.py`

**Files:**
- Rewrite: `src/database/db.py`

- [ ] **Step 1: Replace the file entirely**

```python
import os
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.database import Database

_client: MongoClient | None = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        url = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
        _client = MongoClient(url)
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

    db["weekly_reports"].create_index("id", unique=True)
    db["weekly_reports"].create_index([("created_at", DESCENDING)])

    db["best_practice_guides"].create_index([("created_at", DESCENDING)])

    db["sequences"].create_index("_id")
```

- [ ] **Step 2: Verify the module imports cleanly**

```bash
python -c "from src.database.db import get_database, init_indexes; print('OK')"
```

Expected: `OK`

---

## Task 3: Rewrite `src/database/models.py`

**Files:**
- Rewrite: `src/database/models.py`

This file becomes the single source of truth for document shapes and the `next_id` helper. No SQLAlchemy anywhere.

- [ ] **Step 1: Replace the file entirely**

```python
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
        # Embedded sub-documents (populated by their respective services)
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
```

- [ ] **Step 2: Verify import**

```bash
python -c "from src.database.models import PostStatus, next_id, new_post; print('OK')"
```

Expected: `OK`

---

## Task 4: Rewrite `api/deps.py`

**Files:**
- Rewrite: `api/deps.py`

- [ ] **Step 1: Replace the file**

```python
from src.database.db import get_database
from pymongo.database import Database


def get_db() -> Database:
    return get_database()
```

- [ ] **Step 2: Verify**

```bash
python -c "from api.deps import get_db; print(type(get_db()))"
```

Expected: `<class 'pymongo.database.Database'>`

---

## Task 5: Rewrite `api/routers/accounts.py`

**Files:**
- Rewrite: `api/routers/accounts.py`

SQLAlchemy → PyMongo translation for all account CRUD and LinkedIn OAuth.

- [ ] **Step 1: Replace the file**

```python
import os
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from api.deps import get_db
from api.schemas import AccountOut, ManualAccountCreate, AuthUrlResponse
from src.database.models import new_account
from src.publisher.linkedin_auth import get_authorization_url, exchange_code_for_token, fetch_linkedin_profile

router = APIRouter(prefix="/api/accounts", tags=["accounts"])

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")


def _out(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "platform": doc.get("platform", ""),
        "account_name": doc.get("account_name", ""),
        "platform_user_id": doc.get("platform_user_id"),
        "profile_picture": doc.get("profile_picture"),
        "is_active": bool(doc.get("is_active", True)),
    }


@router.get("", response_model=list[AccountOut])
def list_accounts(db: Database = Depends(get_db)):
    return [_out(a) for a in db["accounts"].find()]


@router.post("", response_model=AccountOut, status_code=201)
def add_account(body: ManualAccountCreate, db: Database = Depends(get_db)):
    doc = new_account(
        db,
        platform="LinkedIn",
        account_name=body.account_name,
        access_token=body.access_token,
        platform_user_id=body.platform_user_id,
    )
    db["accounts"].insert_one(doc)
    return _out(doc)


@router.delete("/{account_id}")
def delete_account(account_id: int, db: Database = Depends(get_db)):
    result = db["accounts"].delete_one({"id": account_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Account not found")
    return {"deleted": account_id}


@router.get("/linkedin/authorize", response_model=AuthUrlResponse)
def linkedin_authorize():
    client_id = os.getenv("LINKEDIN_CLIENT_ID", "")
    configured = bool(client_id)
    auth_url = get_authorization_url() if configured else ""
    return {"auth_url": auth_url, "configured": configured}


@router.get("/linkedin/callback")
def linkedin_callback(code: str, state: str = "", db: Database = Depends(get_db)):
    from fastapi.responses import RedirectResponse
    try:
        token_data = exchange_code_for_token(code)
        access_token = token_data.get("access_token", "")
        profile = fetch_linkedin_profile(access_token)
        urn = profile.get("urn") or profile.get("sub") or ""
        name = profile.get("name") or profile.get("localizedFirstName", "LinkedIn User")
        picture = profile.get("picture") or profile.get("profilePicture")

        existing = db["accounts"].find_one({"platform_user_id": urn}) if urn else None
        if existing:
            db["accounts"].update_one(
                {"platform_user_id": urn},
                {"$set": {"access_token": access_token, "account_name": name, "profile_picture": picture, "is_active": True}},
            )
        else:
            doc = new_account(db, "LinkedIn", name, access_token, urn, picture)
            db["accounts"].insert_one(doc)

        return RedirectResponse(f"{FRONTEND_URL}/accounts?connected=1")
    except Exception as exc:
        return RedirectResponse(f"{FRONTEND_URL}/accounts?error={type(exc).__name__}")
```

- [ ] **Step 2: Quick smoke test** — start the FastAPI server and hit the endpoint

```bash
uvicorn api.main:app --port 8001 --reload
# In another terminal:
curl http://localhost:8001/api/accounts
```

Expected: `[]` or a list of accounts

---

## Task 6: Rewrite `api/routers/generate.py`

**Files:**
- Rewrite: `api/routers/generate.py`

- [ ] **Step 1: Replace the file**

```python
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from api.deps import get_db
from api.schemas import GenerateRequest, GenerateResponse, TrendsResponse
from src.database.models import PostStatus, new_post
from src.trends.fetcher import get_combined_trends
from src.ai.generator import generate_linkedin_post
from src.ai.critic import review_post, generate_improved_post

router = APIRouter(tags=["generate"])


def _post_out(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "topic": doc.get("topic", ""),
        "platform": doc.get("platform", "LinkedIn"),
        "content": doc.get("content", ""),
        "status": doc.get("status", PostStatus.DRAFT),
        "created_at": doc.get("created_at"),
        "scheduled_time": doc.get("scheduled_time"),
        "published_time": doc.get("published_time"),
        "external_url": doc.get("external_url"),
        "error_message": doc.get("error_message"),
        "selected_creative_path": doc.get("selected_creative_path"),
    }


@router.get("/api/trends", response_model=TrendsResponse)
def get_trends():
    trends = get_combined_trends()
    return {"trends": trends}


@router.post("/api/generate", response_model=GenerateResponse, status_code=201)
def generate_post(body: GenerateRequest, db: Database = Depends(get_db)):
    topic = (body.topic or "").strip()
    if not topic:
        raise HTTPException(status_code=400, detail="topic is required")

    if db["posts"].find_one({"topic": topic}):
        raise HTTPException(status_code=409, detail="A post with this topic already exists")

    try:
        content = generate_linkedin_post(topic)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Generation failed: {exc}")

    score = None
    if body.use_critic:
        try:
            original_score = review_post(content)
            improved_content = generate_improved_post(topic, content)
            final_score = review_post(improved_content)
            if final_score > original_score:
                content = improved_content
                score = {"original_score": original_score, "final_score": final_score, "improved": True}
            else:
                score = {"original_score": original_score, "final_score": original_score, "improved": False}
        except Exception:
            pass

    doc = new_post(db, topic=topic, content=content)
    db["posts"].insert_one(doc)
    return {"post": _post_out(doc), "score": score}
```

---

## Task 7: Rewrite `api/routers/posts.py`

**Files:**
- Rewrite: `api/routers/posts.py`

- [ ] **Step 1: Replace the file**

```python
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from api.deps import get_db
from api.schemas import PostOut, PostUpdate, ScheduleRequest, BulkScheduleRequest, BulkScheduleResult, PublishResultOut
from src.database.models import PostStatus, new_post
from src.ai.generator import generate_linkedin_post
from src.services.publishing_service import publish_post

router = APIRouter(prefix="/api/posts", tags=["posts"])


def _post_out(doc: dict) -> dict:
    if doc is None:
        return None
    return {
        "id": doc["id"],
        "topic": doc.get("topic", ""),
        "platform": doc.get("platform", "LinkedIn"),
        "content": doc.get("content", ""),
        "status": doc.get("status", PostStatus.DRAFT),
        "created_at": doc.get("created_at"),
        "scheduled_time": doc.get("scheduled_time"),
        "published_time": doc.get("published_time"),
        "external_url": doc.get("external_url"),
        "error_message": doc.get("error_message"),
        "selected_creative_path": doc.get("selected_creative_path"),
    }


@router.get("", response_model=list[PostOut])
def list_posts(status: Optional[str] = None, db: Database = Depends(get_db)):
    query = {"status": status} if status else {}
    docs = db["posts"].find(query).sort("created_at", -1)
    return [_post_out(d) for d in docs]


@router.get("/{post_id}", response_model=PostOut)
def get_post(post_id: int, db: Database = Depends(get_db)):
    doc = db["posts"].find_one({"id": post_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Post not found")
    return _post_out(doc)


@router.patch("/{post_id}", response_model=PostOut)
def edit_post(post_id: int, body: PostUpdate, db: Database = Depends(get_db)):
    updates = {}
    if body.topic is not None:
        updates["topic"] = body.topic
    if body.content is not None:
        updates["content"] = body.content
    if not updates:
        raise HTTPException(status_code=400, detail="Nothing to update")
    result = db["posts"].find_one_and_update(
        {"id": post_id},
        {"$set": updates},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Post not found")
    return _post_out(result)


@router.post("/{post_id}/schedule", response_model=PostOut)
def schedule_post(post_id: int, body: ScheduleRequest, db: Database = Depends(get_db)):
    result = db["posts"].find_one_and_update(
        {"id": post_id},
        {"$set": {"scheduled_time": body.scheduled_time, "status": PostStatus.APPROVED}},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Post not found")
    return _post_out(result)


@router.post("/{post_id}/unschedule", response_model=PostOut)
def unschedule_post(post_id: int, db: Database = Depends(get_db)):
    result = db["posts"].find_one_and_update(
        {"id": post_id},
        {"$set": {"scheduled_time": None, "status": PostStatus.DRAFT}},
        return_document=True,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Post not found")
    return _post_out(result)


@router.post("/bulk-schedule", response_model=BulkScheduleResult)
def bulk_schedule(body: BulkScheduleRequest, db: Database = Depends(get_db)):
    if len(body.items) > 60:
        raise HTTPException(status_code=400, detail="Max 60 items per request")
    scheduled = drafts = failed = 0
    for item in body.items:
        try:
            sched_dt = datetime.fromisoformat(item.date)
        except (ValueError, TypeError):
            failed += 1
            continue
        topic = (item.topic or "").strip()
        if not topic:
            failed += 1
            continue
        try:
            content = generate_linkedin_post(topic)
            doc = new_post(db, topic=topic, content=content, status=PostStatus.APPROVED, scheduled_time=sched_dt)
            db["posts"].insert_one(doc)
            scheduled += 1
        except Exception:
            doc = new_post(db, topic=topic, content="", status=PostStatus.DRAFT)
            db["posts"].insert_one(doc)
            drafts += 1
    return {"scheduled": scheduled, "drafts": drafts, "failed": failed, "total": len(body.items)}


@router.delete("/{post_id}")
def delete_post(post_id: int, db: Database = Depends(get_db)):
    result = db["posts"].delete_one({"id": post_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Post not found")
    return {"deleted": post_id}


@router.post("/{post_id}/publish", response_model=PublishResultOut)
def publish_now(post_id: int, db: Database = Depends(get_db)):
    doc = db["posts"].find_one({"id": post_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Post not found")
    account = db["accounts"].find_one({"platform": "LinkedIn", "is_active": True})
    if not account:
        raise HTTPException(status_code=400, detail="No active LinkedIn account connected")
    updated, error = publish_post(db, doc, account)
    return {"published": error is None, "post": _post_out(updated), "error": error}
```

---

## Task 8: Rewrite `api/routers/dashboard.py`

**Files:**
- Rewrite: `api/routers/dashboard.py`

- [ ] **Step 1: Replace the file**

```python
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends
from pymongo.database import Database

from api.deps import get_db
from src.database.models import PostStatus

router = APIRouter(tags=["dashboard"])


def _post_out(doc: dict) -> dict:
    return {
        "id": doc["id"],
        "topic": doc.get("topic", ""),
        "platform": doc.get("platform", "LinkedIn"),
        "content": doc.get("content", ""),
        "status": doc.get("status", ""),
        "created_at": doc.get("created_at"),
        "scheduled_time": doc.get("scheduled_time"),
        "published_time": doc.get("published_time"),
        "external_url": doc.get("external_url"),
        "error_message": doc.get("error_message"),
        "selected_creative_path": doc.get("selected_creative_path"),
    }


@router.get("/api/dashboard")
def get_dashboard(db: Database = Depends(get_db)):
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    # KPI counts
    draft_count = db["posts"].count_documents({"status": PostStatus.DRAFT})
    approved_count = db["posts"].count_documents({"status": PostStatus.APPROVED})
    published_count = db["posts"].count_documents({"status": PostStatus.PUBLISHED})
    failed_count = db["posts"].count_documents({"status": PostStatus.FAILED})
    account_count = db["accounts"].count_documents({"is_active": True})
    published_today = db["posts"].count_documents({
        "status": PostStatus.PUBLISHED,
        "published_time": {"$gte": today_start},
    })

    # Status breakdown
    status_breakdown = [
        {"label": "Drafts", "count": draft_count},
        {"label": "Approved", "count": approved_count},
        {"label": "Published", "count": published_count},
        {"label": "Failed", "count": failed_count},
    ]

    # Publishing activity — last 14 days
    cutoff = now - timedelta(days=14)
    pub_docs = list(db["posts"].find(
        {"status": PostStatus.PUBLISHED, "published_time": {"$gte": cutoff, "$ne": None}},
        {"published_time": 1},
    ))
    activity_map: dict[str, int] = {}
    for d in pub_docs:
        day = d["published_time"].strftime("%Y-%m-%d")
        activity_map[day] = activity_map.get(day, 0) + 1
    activity = [{"date": k, "published": v} for k, v in sorted(activity_map.items())]

    # Upcoming scheduled posts
    upcoming = list(
        db["posts"].find(
            {"status": PostStatus.APPROVED, "scheduled_time": {"$gte": now, "$ne": None}}
        ).sort("scheduled_time", 1).limit(5)
    )

    # Recent drafts
    recent_drafts = list(
        db["posts"].find({"status": PostStatus.DRAFT}).sort("created_at", -1).limit(5)
    )

    # Analytics totals from latest snapshots
    pipeline = [
        {"$sort": {"captured_at": -1}},
        {"$group": {"_id": "$post_id", "snap": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$snap"}},
        {"$group": {
            "_id": None,
            "impressions": {"$sum": {"$ifNull": ["$impressions", 0]}},
            "engagements": {"$sum": {"$ifNull": ["$likes", 0]}},
            "avg_engagement_rate": {"$avg": "$engagement_rate"},
            "count": {"$sum": 1},
        }},
    ]
    totals_raw = list(db["analytics_snapshots"].aggregate(pipeline))
    totals = totals_raw[0] if totals_raw else {}
    totals.pop("_id", None)

    return {
        "summary": {
            "draft_count": draft_count,
            "approved_count": approved_count,
            "published_count": published_count,
            "failed_count": failed_count,
            "account_count": account_count,
        },
        "posted_so_far": published_count,
        "published_today": published_today,
        "scheduled_upcoming": approved_count,
        "totals": {
            "impressions": totals.get("impressions", 0),
            "engagements": totals.get("engagements", 0),
            "average_engagement_rate": totals.get("avg_engagement_rate") or 0.0,
            "analysed_posts": totals.get("count", 0),
        },
        "status_breakdown": status_breakdown,
        "activity": activity,
        "upcoming": [_post_out(d) for d in upcoming],
        "recent_drafts": [_post_out(d) for d in recent_drafts],
    }
```

---

## Task 9: Rewrite `src/services/publishing_service.py`

**Files:**
- Rewrite: `src/services/publishing_service.py`

The publish invariant: mark PUBLISHED only if a LinkedIn post ID was captured; otherwise FAILED.

- [ ] **Step 1: Replace the file**

```python
from datetime import datetime
from pymongo.database import Database

from src.database.models import PostStatus
from src.publisher.linkedin import LinkedInPublisher
from src.publisher.base import Platform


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


def publish_post(db: Database, post: dict, account: dict) -> tuple[dict, str | None]:
    """Publish *post* via *account*. Returns (updated_post_doc, error_message_or_None)."""
    provider = _provider_for_account(account)
    if provider is None:
        error = f"No publisher for platform {account.get('platform')}"
        db["posts"].update_one(
            {"id": post["id"]},
            {"$set": {"status": PostStatus.FAILED, "error_message": error}},
        )
        updated = db["posts"].find_one({"id": post["id"]})
        return updated, error

    creative_path = post.get("selected_creative_path")
    try:
        if creative_path:
            result = provider.publish_image_post(post["content"], creative_path)
        else:
            result = provider.publish_text_post(post["content"])
    except Exception as exc:
        error = str(exc)
        db["posts"].update_one(
            {"id": post["id"]},
            {"$set": {"status": PostStatus.FAILED, "error_message": error}},
        )
        updated = db["posts"].find_one({"id": post["id"]})
        return updated, error

    if result.success and result.post_id:
        db["posts"].update_one(
            {"id": post["id"]},
            {"$set": {
                "status": PostStatus.PUBLISHED,
                "linkedin_post_id": result.post_id,
                "external_url": result.post_url,
                "published_time": datetime.utcnow(),
                "error_message": None,
            }},
        )
        # Extract content features in background
        try:
            from src.services.content_features import persist_content_features
            updated_post = db["posts"].find_one({"id": post["id"]})
            persist_content_features(db, updated_post)
        except Exception:
            pass
        updated = db["posts"].find_one({"id": post["id"]})
        return updated, None
    else:
        error = result.error or "Publish returned no post ID"
        db["posts"].update_one(
            {"id": post["id"]},
            {"$set": {"status": PostStatus.FAILED, "error_message": error}},
        )
        updated = db["posts"].find_one({"id": post["id"]})
        return updated, error
```

---

## Task 10: Rewrite `src/services/content_features.py`

**Files:**
- Rewrite: `src/services/content_features.py`

Features are now embedded in the post document as `content_feature: {...}`.

- [ ] **Step 1: Replace the file**

```python
import re
from datetime import datetime
from pymongo.database import Database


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
```

---

## Task 11: Rewrite `src/services/analytics_service.py`

**Files:**
- Rewrite: `src/services/analytics_service.py`

This is the most complex file. The SQL GROUP BY subquery becomes a MongoDB aggregation pipeline. All N+1 loops are fixed.

- [ ] **Step 1: Replace the file**

```python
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


# --- Aggregation helper: latest snapshot per post ---
def _latest_snapshots_by_post(db: Database) -> dict[int, dict]:
    """Return {post_id: latest_snapshot_doc} in one aggregation — replaces the SQL GROUP BY subquery."""
    pipeline = [
        {"$sort": {"captured_at": -1}},
        {"$group": {"_id": "$post_id", "doc": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$doc"}},
    ]
    return {s["post_id"]: s for s in db["analytics_snapshots"].aggregate(pipeline)}


class AnalyticsService:
    def __init__(self, db: Database | None = None):
        self._owns_db = db is None
        self.db = db or get_database()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        pass  # PyMongo connection pool — nothing to close per request

    def get_published_posts(self, hours_old: int | None = None) -> list[dict]:
        query = {"status": PostStatus.PUBLISHED, "linkedin_post_id": {"$ne": None}}
        if hours_old:
            cutoff = datetime.utcnow() - timedelta(hours=hours_old)
            query["published_time"] = {"$gte": cutoff}
        return list(self.db["posts"].find(query))

    def collect_post_analytics(self, post: dict) -> dict | None:
        if not post.get("linkedin_post_id"):
            return None
        account = self.db["accounts"].find_one({"id": post.get("account_id")}) if post.get("account_id") else None
        if not account:
            account = self.db["accounts"].find_one({"platform": "LinkedIn", "is_active": True})
        if not account:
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
                logger.error("Analytics sync error for post %s: %s", post["id"], exc)
                errors += 1
        self.db["sync_logs"].update_one(
            {"_id": log["_id"]},
            {"$set": {"status": "success" if errors == 0 else "partial",
                       "posts_processed": processed,
                       "errors_count": errors,
                       "completed_at": datetime.utcnow()}},
        )
        return {"processed": processed, "errors": errors}


# --- Dashboard read functions ---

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
    snaps = list(db["analytics_snapshots"].find(
        {"captured_at": {"$gte": cutoff}}
    ).sort("captured_at", 1))
    day_map: dict[str, dict] = {}
    for s in snaps:
        day = s["captured_at"].strftime("%Y-%m-%d")
        if day not in day_map:
            day_map[day] = {"date": day, "impressions": 0, "likes": 0, "comments": 0, "engagement_rate": 0.0, "count": 0}
        day_map[day]["impressions"] += s.get("impressions") or 0
        day_map[day]["likes"] += s.get("likes") or 0
        day_map[day]["comments"] += s.get("comments") or 0
        if s.get("engagement_rate") is not None:
            day_map[day]["engagement_rate"] += s["engagement_rate"]
            day_map[day]["count"] += 1
    for v in day_map.values():
        if v["count"]:
            v["engagement_rate"] = v["engagement_rate"] / v["count"]
        del v["count"]
    return {"series": list(day_map.values())}


def get_top_posts(db: Database, metric: str = "impressions", limit: int = 10) -> list[dict]:
    VALID_METRICS = {"impressions", "likes", "comments", "engagement_rate"}
    if metric not in VALID_METRICS:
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

    # Get all published posts and latest snapshots in bulk
    published_posts = list(db["posts"].find({"status": PostStatus.PUBLISHED}))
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
```

---

## Task 12: Rewrite `api/routers/analytics.py`

**Files:**
- Rewrite: `api/routers/analytics.py`

Thin wrapper — services already migrated.

- [ ] **Step 1: Replace the file**

```python
from fastapi import APIRouter, Depends
from pymongo.database import Database

from api.deps import get_db
from src.services.analytics_service import (
    get_summary, get_trends, get_top_posts, get_monitoring, run_hourly_sync
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/summary")
def analytics_summary(db: Database = Depends(get_db)):
    return get_summary(db)


@router.get("/trends")
def analytics_trends(days: int = 30, db: Database = Depends(get_db)):
    return get_trends(db, days)


@router.get("/top-posts")
def top_posts(metric: str = "impressions", limit: int = 10, db: Database = Depends(get_db)):
    return get_top_posts(db, metric, limit)


@router.get("/monitoring")
def monitoring(db: Database = Depends(get_db)):
    return get_monitoring(db)


@router.post("/sync-now")
def sync_now(db: Database = Depends(get_db)):
    result = run_hourly_sync(db)
    return {"ok": True, "result": result}
```

---

## Task 13: Rewrite `src/services/performance_learning.py`

**Files:**
- Rewrite: `src/services/performance_learning.py`

Fixes the N+1 by loading all snapshots in one aggregation then joining in Python.

- [ ] **Step 1: Replace the file**

```python
import json
import logging
from datetime import datetime
from pymongo.database import Database

from src.database.models import PostStatus
from src.services.analytics_service import _latest_snapshots_by_post

logger = logging.getLogger(__name__)
MIN_SAMPLE = 5


def _store_insight(db: Database, key: str, value: object) -> None:
    db["ai_insights"].update_one(
        {"key": key},
        {"$set": {"key": key, "value": json.dumps(value), "updated_at": datetime.utcnow()}},
        upsert=True,
    )


def _get_insight(db: Database, key: str):
    doc = db["ai_insights"].find_one({"key": key})
    return json.loads(doc["value"]) if doc else None


def _build_dataset(db: Database) -> list[dict]:
    """Return posts with embedded features AND their latest snapshot — one query each, joined in Python."""
    posts = list(db["posts"].find({"status": PostStatus.PUBLISHED, "content_feature": {"$ne": None}}))
    if not posts:
        return []
    latest = _latest_snapshots_by_post(db)
    dataset = []
    for post in posts:
        snap = latest.get(post["id"])
        if snap:
            dataset.append({"post": post, "features": post["content_feature"], "metrics": snap})
    return dataset


def _rank(items: list[str], dataset: list[dict], key_fn, metric: str = "engagement_rate") -> list[dict]:
    scores: dict[str, list[float]] = {}
    for row in dataset:
        val = key_fn(row)
        m = (row["metrics"] or {}).get(metric)
        if val and m is not None:
            scores.setdefault(val, []).append(m)
    return sorted(
        [{"value": k, "avg": sum(v) / len(v), "sample_size": len(v)} for k, v in scores.items() if len(v) >= MIN_SAMPLE],
        key=lambda x: x["avg"], reverse=True
    )


def get_best_hooks(db: Database) -> list[dict]:
    data = _build_dataset(db)
    return _rank(data, data, lambda r: r["features"].get("hook_type"))


def get_best_ctas(db: Database) -> list[dict]:
    data = _build_dataset(db)
    return _rank(data, data, lambda r: r["features"].get("cta_type"))


def get_best_content_lengths(db: Database) -> list[dict]:
    data = _build_dataset(db)
    return _rank(data, data, lambda r: r["features"].get("length_bucket"))


def get_top_performing_posts(db: Database, metric: str = "engagement_rate", limit: int = 5) -> list[dict]:
    from src.services.analytics_service import get_top_posts
    return get_top_posts(db, metric=metric, limit=limit)


def run_performance_learning(db: Database) -> dict:
    hooks = get_best_hooks(db)
    ctas = get_best_ctas(db)
    lengths = get_best_content_lengths(db)
    _store_insight(db, "best_hooks", hooks)
    _store_insight(db, "best_ctas", ctas)
    _store_insight(db, "best_lengths", lengths)
    return {"hooks": len(hooks), "ctas": len(ctas), "lengths": len(lengths)}
```

---

## Task 14: Rewrite `src/ai/insights_engine.py`

**Files:**
- Rewrite: `src/ai/insights_engine.py`

- [ ] **Step 1: Replace the file**

```python
import json
import logging
from datetime import datetime
from pymongo.database import Database

from src.database.models import PostStatus
from src.services.analytics_service import _latest_snapshots_by_post

logger = logging.getLogger(__name__)


def _upsert_insight(db: Database, key: str, value: object) -> None:
    db["ai_insights"].update_one(
        {"key": key},
        {"$set": {"key": key, "value": json.dumps(value), "updated_at": datetime.utcnow()}},
        upsert=True,
    )


def get_insights(db: Database) -> dict:
    docs = list(db["ai_insights"].find())
    return {d["key"]: json.loads(d["value"]) for d in docs}


def refresh_insights(db: Database) -> dict:
    """Recompute all insights from scratch and upsert into ai_insights collection."""
    posts = list(db["posts"].find({"status": PostStatus.PUBLISHED, "content_feature": {"$ne": None}}))
    latest = _latest_snapshots_by_post(db)

    def metric(post_id: int, field: str):
        snap = latest.get(post_id)
        return snap.get(field) if snap else None

    # Best posting time (by hour of published_time)
    hour_scores: dict[int, list] = {}
    for p in posts:
        pt = p.get("published_time")
        er = metric(p["id"], "engagement_rate")
        if pt and er is not None:
            hour_scores.setdefault(pt.hour, []).append(er)
    best_times = sorted(
        [{"hour": h, "avg_engagement": sum(v) / len(v), "sample": len(v)} for h, v in hour_scores.items() if len(v) >= 3],
        key=lambda x: x["avg_engagement"], reverse=True
    )[:3]

    # Best category
    cat_scores: dict[str, list] = {}
    for p in posts:
        cat = (p.get("content_feature") or {}).get("category")
        er = metric(p["id"], "engagement_rate")
        if cat and er is not None:
            cat_scores.setdefault(cat, []).append(er)
    best_categories = sorted(
        [{"category": c, "avg_engagement": sum(v) / len(v), "sample": len(v)} for c, v in cat_scores.items() if len(v) >= 2],
        key=lambda x: x["avg_engagement"], reverse=True
    )[:5]

    _upsert_insight(db, "best_posting_times", best_times)
    _upsert_insight(db, "best_categories", best_categories)
    _upsert_insight(db, "last_computed", datetime.utcnow().isoformat())

    return {"posting_times": len(best_times), "categories": len(best_categories)}
```

---

## Task 15: Rewrite `src/services/report_service.py`

**Files:**
- Rewrite: `src/services/report_service.py`

Fixes the N+1 inside the weekly report loop.

- [ ] **Step 1: Replace the file**

```python
import json
import logging
from datetime import datetime, timedelta
from pymongo.database import Database

from src.database.models import PostStatus, new_weekly_report
from src.services.analytics_service import _latest_snapshots_by_post

logger = logging.getLogger(__name__)


def generate_weekly_report(db: Database) -> dict:
    now = datetime.utcnow()
    week_start = now - timedelta(days=7)

    posts = list(db["posts"].find({
        "status": PostStatus.PUBLISHED,
        "published_time": {"$gte": week_start, "$lte": now},
    }))

    if not posts:
        return {"message": "No published posts this week"}

    post_ids = [p["id"] for p in posts]
    # Get latest snapshots for this week's posts in one aggregation
    pipeline = [
        {"$match": {"post_id": {"$in": post_ids}}},
        {"$sort": {"captured_at": -1}},
        {"$group": {"_id": "$post_id", "doc": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$doc"}},
    ]
    snaps = {s["post_id"]: s for s in db["analytics_snapshots"].aggregate(pipeline)}

    total_impressions = sum(snaps.get(p["id"], {}).get("impressions") or 0 for p in posts)
    total_likes = sum(snaps.get(p["id"], {}).get("likes") or 0 for p in posts)
    total_comments = sum(snaps.get(p["id"], {}).get("comments") or 0 for p in posts)
    rates = [snaps[p["id"]]["engagement_rate"] for p in posts if snaps.get(p["id"], {}).get("engagement_rate") is not None]
    avg_rate = sum(rates) / len(rates) if rates else 0.0

    best_post = max(posts, key=lambda p: snaps.get(p["id"], {}).get("engagement_rate") or 0, default=None)
    lowest_post = min(posts, key=lambda p: snaps.get(p["id"], {}).get("engagement_rate") or 0, default=None)

    doc = new_weekly_report(
        db,
        week_start_date=week_start,
        week_end_date=now,
        total_posts=len(posts),
        total_impressions=total_impressions,
        total_likes=total_likes,
        total_comments=total_comments,
        average_engagement_rate=avg_rate,
        best_performing_post_id=best_post["id"] if best_post else None,
        lowest_performing_post_id=lowest_post["id"] if lowest_post else None,
        recommendations=None,
        generated_at=now,
    )
    db["weekly_reports"].insert_one(doc)
    return doc


def get_weekly_reports(db: Database, limit: int = 12) -> list[dict]:
    docs = list(db["weekly_reports"].find().sort("created_at", -1).limit(limit))
    for d in docs:
        d.pop("_id", None)
    return docs
```

---

## Task 16: Rewrite `api/routers/reports.py`

**Files:**
- Rewrite: `api/routers/reports.py`

- [ ] **Step 1: Replace the file**

```python
from fastapi import APIRouter, Depends
from pymongo.database import Database

from api.deps import get_db
from src.services.report_service import generate_weekly_report, get_weekly_reports

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("")
def list_reports(limit: int = 12, db: Database = Depends(get_db)):
    return get_weekly_reports(db, limit)


@router.post("/generate", status_code=201)
def create_report(db: Database = Depends(get_db)):
    report = generate_weekly_report(db)
    return {"ok": True, "report_id": report.get("id")}
```

---

## Task 17: Rewrite `src/services/comment_insights.py`

**Files:**
- Rewrite: `src/services/comment_insights.py`

- [ ] **Step 1: Replace the file**

```python
import json
import logging
from datetime import datetime
from collections import Counter
from pymongo.database import Database

from src.services.analytics_service import get_top_posts

logger = logging.getLogger(__name__)


def collect_comments(db: Database, top_n: int = 5) -> int:
    """Fetch and store comments from top-performing posts."""
    top = get_top_posts(db, metric="engagement_rate", limit=top_n)
    saved = 0
    for entry in top:
        post_id = entry["post_id"]
        post = db["posts"].find_one({"id": post_id})
        if not post or not post.get("linkedin_post_id"):
            continue
        account = db["accounts"].find_one({"id": post.get("account_id")}) or \
                  db["accounts"].find_one({"platform": "LinkedIn", "is_active": True})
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
    comments = list(db["post_comments"].find({}, {"text": 1}))
    texts = [c["text"] for c in comments if c.get("text")]
    questions = [t for t in texts if "?" in t]
    words = []
    for t in texts:
        words.extend(w.lower() for w in t.split() if len(w) > 4)
    top_words = [w for w, _ in Counter(words).most_common(20)]
    return {"question_count": len(questions), "top_words": top_words, "sample_questions": questions[:5]}


def refresh_comment_insights(db: Database) -> None:
    analysis = analyze_comments(db)
    db["ai_insights"].update_one(
        {"key": "comment_analysis"},
        {"$set": {"key": "comment_analysis", "value": json.dumps(analysis), "updated_at": datetime.utcnow()}},
        upsert=True,
    )
```

---

## Task 18: Rewrite `src/services/content_intelligence.py`

**Files:**
- Rewrite: `src/services/content_intelligence.py`

- [ ] **Step 1: Replace the file**

```python
import logging
from datetime import datetime
from pymongo.database import Database

from src.database.models import new_sync_log
from src.services.content_features import backfill_content_features
from src.services.performance_learning import run_performance_learning
from src.ai.insights_engine import refresh_insights
from src.services.comment_insights import refresh_comment_insights
from src.knowledge.retriever import ingest_trend_articles

logger = logging.getLogger(__name__)


def run_learning_cycle(db: Database) -> dict:
    log = new_sync_log("content_intelligence")
    db["sync_logs"].insert_one(log)
    results = {}
    try:
        results["backfilled"] = backfill_content_features(db)
        results["learning"] = run_performance_learning(db)
        results["insights"] = refresh_insights(db)
        refresh_comment_insights(db)
        ingest_trend_articles(db)
        status = "success"
    except Exception as exc:
        logger.error("Content intelligence cycle failed: %s", exc)
        status = "failed"
        results["error"] = str(exc)
    db["sync_logs"].update_one(
        {"_id": log["_id"]},
        {"$set": {"status": status, "completed_at": datetime.utcnow()}},
    )
    return results
```

---

## Task 19: Rewrite `api/routers/intelligence.py`

**Files:**
- Rewrite: `api/routers/intelligence.py`

- [ ] **Step 1: Replace the file**

```python
from fastapi import APIRouter, Depends
from pymongo.database import Database

from api.deps import get_db
from src.ai.insights_engine import get_insights, refresh_insights
from src.services.performance_learning import get_best_hooks, get_best_ctas, get_best_content_lengths, get_top_performing_posts

router = APIRouter(prefix="/api/intelligence", tags=["intelligence"])


@router.get("")
def get_intelligence(db: Database = Depends(get_db)):
    stored = get_insights(db)
    return {
        "best_hooks": get_best_hooks(db),
        "best_ctas": get_best_ctas(db),
        "best_lengths": get_best_content_lengths(db),
        "top_posts": get_top_performing_posts(db),
        "comments": stored.get("comment_analysis", {}),
        "recommendations": stored.get("recommendations", []),
    }


@router.post("/recompute")
def recompute(db: Database = Depends(get_db)):
    result = refresh_insights(db)
    return {"ok": True, "result": result}
```

---

## Task 20: Rewrite `src/creatives/generator.py` and `src/creatives/branding.py`

**Files:**
- Rewrite: `src/creatives/generator.py`
- Rewrite: `src/creatives/branding.py`

Creatives are embedded in the post document as `creatives: [...]`.

- [ ] **Step 1: Update `src/creatives/branding.py`** — replace the DB query section only

Find all occurrences of SQLAlchemy session usage in `branding.py` and replace:

```python
# OLD (SQLAlchemy):
# from src.database.analytics_models import BrandSettings
# brand = db.query(BrandSettings).filter(BrandSettings.id == 1).first()
# if not brand: brand = BrandSettings(); db.add(brand); db.commit()

# NEW (PyMongo) — in load_brand():
def load_brand(db):
    doc = db["brand_settings"].find_one({"_id": "singleton"})
    if not doc:
        doc = {
            "_id": "singleton",
            "logo_path": None,
            "primary_color": "#0057FF",
            "footer_text": "www.chauwk.com   ·   +91 99988776655",
        }
        db["brand_settings"].insert_one(doc)
    return Brand(
        logo_path=doc.get("logo_path"),
        primary_color=doc.get("primary_color", "#0057FF"),
        footer_text=doc.get("footer_text", ""),
    )

# In save_brand():
def save_brand(db, **fields):
    db["brand_settings"].update_one(
        {"_id": "singleton"},
        {"$set": fields},
        upsert=True,
    )
```

- [ ] **Step 2: Update `src/creatives/generator.py`** — replace all DB access

```python
# OLD pattern:
# creatives = db.query(PostCreative).filter(PostCreative.post_id == post_id).all()
# db.delete(c); db.commit()
# db.add(PostCreative(...)); db.commit()

# NEW — creatives embedded in post doc as post["creatives"] list

def get_creatives(db, post_id: int) -> list[dict]:
    post = db["posts"].find_one({"id": post_id})
    return (post or {}).get("creatives", [])


def save_creatives(db, post_id: int, creatives: list[dict]) -> None:
    db["posts"].update_one({"id": post_id}, {"$set": {"creatives": creatives}})


def select_creative(db, post_id: int, creative_id: int) -> dict | None:
    post = db["posts"].find_one({"id": post_id})
    if not post:
        return None
    updated = []
    selected = None
    for c in post.get("creatives", []):
        c["selected"] = c["id"] == creative_id
        if c["selected"]:
            selected = c
        updated.append(c)
    selected_path = selected.get("image_path") if selected else None
    db["posts"].update_one(
        {"id": post_id},
        {"$set": {"creatives": updated, "selected_creative_path": selected_path}},
    )
    return selected


def get_selected_creative(db, post_id: int) -> dict | None:
    post = db["posts"].find_one({"id": post_id})
    if not post:
        return None
    return next((c for c in post.get("creatives", []) if c.get("selected")), None)
```

When generating creatives, assign an auto-incremented integer `id` within the embedded array:

```python
# Inside generate_creatives(), for each variant i:
creative_doc = {
    "id": i + 1,  # local ID within the post's creatives array
    "post_id": post["id"],
    "variant_id": f"creative_{i+1}",
    "layout": layout,
    "image_path": path,
    "headline": copy.get("headline"),
    "caption": copy.get("caption"),
    "cta": copy.get("cta"),
    "image_query": copy.get("image_query"),
    "selected": False,
    "created_at": datetime.utcnow(),
}
```

---

## Task 21: Rewrite `api/routers/creatives.py`

**Files:**
- Rewrite: `api/routers/creatives.py`

- [ ] **Step 1: Replace the file**

```python
import os
from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from api.deps import get_db
from api.schemas import CreativeOut, LayoutRequest
from src.creatives.generator import get_creatives, save_creatives, select_creative, get_selected_creative, generate_creatives
from src.creatives.branding import load_brand

router = APIRouter(tags=["creatives"])


def _web_url(image_path: str | None) -> str | None:
    if not image_path:
        return None
    norm = str(image_path).replace("\\", "/")
    marker = "generated_creatives/"
    idx = norm.find(marker)
    tail = norm[idx + len(marker):] if idx != -1 else norm.split("/")[-1]
    return f"/creatives/{tail}"


def _out(c: dict) -> dict:
    return {
        "id": c["id"],
        "post_id": c.get("post_id"),
        "variant_id": c.get("variant_id"),
        "layout": c.get("layout"),
        "headline": c.get("headline"),
        "caption": c.get("caption"),
        "cta": c.get("cta"),
        "image_query": c.get("image_query"),
        "image_url": _web_url(c.get("image_path")),
        "selected": c.get("selected", False),
    }


@router.get("/api/posts/{post_id}/creatives", response_model=list[CreativeOut])
def list_creatives(post_id: int, db: Database = Depends(get_db)):
    return [_out(c) for c in get_creatives(db, post_id)]


@router.post("/api/posts/{post_id}/creatives/generate", response_model=list[CreativeOut], status_code=201)
def generate(post_id: int, mode: str = "all", db: Database = Depends(get_db)):
    post = db["posts"].find_one({"id": post_id})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    brand = load_brand(db)
    creatives = generate_creatives(db, post, brand=brand, mode=mode)
    return [_out(c) for c in creatives]


@router.post("/api/posts/{post_id}/creatives/{creative_id}/select", response_model=CreativeOut)
def select(post_id: int, creative_id: int, db: Database = Depends(get_db)):
    selected = select_creative(db, post_id, creative_id)
    if not selected:
        raise HTTPException(status_code=404, detail="Creative not found")
    return _out(selected)


@router.post("/api/creatives/{creative_id}/layout", response_model=CreativeOut)
def set_layout(creative_id: int, body: LayoutRequest, db: Database = Depends(get_db)):
    VALID_LAYOUTS = {"corporate", "center", "split", "premium"}
    if body.layout not in VALID_LAYOUTS:
        raise HTTPException(status_code=400, detail=f"Invalid layout. Choose from {VALID_LAYOUTS}")
    # Find which post owns this creative
    post = db["posts"].find_one({"creatives.id": creative_id})
    if not post:
        raise HTTPException(status_code=400, detail="Creative not found")
    creatives = post.get("creatives", [])
    target = next((c for c in creatives if c["id"] == creative_id), None)
    if not target:
        raise HTTPException(status_code=400, detail="Creative not found")
    target["layout"] = body.layout
    db["posts"].update_one({"id": post["id"]}, {"$set": {"creatives": creatives}})
    return _out(target)
```

---

## Task 22: Rewrite `src/knowledge/best_practices.py` and `src/knowledge/retriever.py`

**Files:**
- Rewrite: `src/knowledge/best_practices.py`
- Rewrite: `src/knowledge/retriever.py`

- [ ] **Step 1: Update `best_practices.py`** — replace DB query and insert

```python
# OLD:
# guide = db.query(BestPracticeGuide).order_by(BestPracticeGuide.created_at.desc()).first()
# db.add(BestPracticeGuide(playbook=..., raw_sources=..., source_count=...)); db.commit()

# NEW:
def _latest_guide(db):
    return db["best_practice_guides"].find_one(sort=[("created_at", -1)])

def save_guide(db, playbook: dict, raw_sources: list) -> None:
    from datetime import datetime
    db["best_practice_guides"].insert_one({
        "playbook": playbook,
        "raw_sources": raw_sources,
        "source_count": len(raw_sources),
        "created_at": datetime.utcnow(),
    })
```

- [ ] **Step 2: Update `retriever.py`** — replace SQLAlchemy dedup check

```python
# OLD:
# existing = db.query(TrendArticle).filter(TrendArticle.content_hash == h).first()
# db.add(TrendArticle(...)); db.commit()

# NEW (unique index on content_hash prevents duplicates automatically):
def ingest_articles(db, articles: list[dict]) -> int:
    from datetime import datetime
    saved = 0
    for a in articles:
        h = a.get("content_hash")
        if not h:
            continue
        try:
            db["trend_articles"].insert_one({
                "source": a.get("source", ""),
                "title": a.get("title", ""),
                "url": a.get("url"),
                "summary": a.get("summary"),
                "keywords": a.get("keywords", []),
                "content_hash": h,
                "published_at": a.get("published_at"),
                "created_at": datetime.utcnow(),
            })
            saved += 1
        except Exception:
            pass  # duplicate — unique index raises, we skip
    return saved

def retrieve_relevant_articles(db, topic: str, limit: int = 5) -> list[dict]:
    words = topic.lower().split()
    # Keyword match in title or keywords array
    results = list(db["trend_articles"].find(
        {"$or": [
            {"title": {"$regex": "|".join(words), "$options": "i"}},
            {"keywords": {"$in": words}},
        ]}
    ).sort("created_at", -1).limit(limit))
    for r in results:
        r.pop("_id", None)
    return results
```

---

## Task 23: Rewrite `api/routers/strategy.py`

**Files:**
- Rewrite: `api/routers/strategy.py`

- [ ] **Step 1: Replace the file**

```python
from datetime import datetime
from fastapi import APIRouter, Depends
from pymongo.database import Database

from api.deps import get_db

router = APIRouter(prefix="/api/strategy", tags=["strategy"])


@router.get("/playbook")
def get_playbook(db: Database = Depends(get_db)):
    guide = db["best_practice_guides"].find_one(sort=[("created_at", -1)])
    if not guide:
        return {"playbook": None, "active": False, "last_refreshed": None, "age_days": None, "source_count": 0, "sources": []}
    age_days = (datetime.utcnow() - guide["created_at"]).days if guide.get("created_at") else None
    return {
        "playbook": guide.get("playbook"),
        "active": True,
        "last_refreshed": guide.get("created_at"),
        "age_days": age_days,
        "source_count": guide.get("source_count", 0),
        "sources": guide.get("raw_sources", []),
    }


@router.post("/refresh")
def refresh_playbook(db: Database = Depends(get_db)):
    try:
        from src.knowledge.best_practices import refresh_best_practices
        result = refresh_best_practices(db)
        return {"ok": True, "result": result}
    except Exception as exc:
        return {"ok": False, "result": str(exc)}
```

---

## Task 24: Rewrite `src/worker.py`

**Files:**
- Rewrite: `src/worker.py`

- [ ] **Step 1: Replace all `SessionLocal()` calls with `get_database()`**

In `src/worker.py`, find every pattern like:
```python
db = SessionLocal()
try:
    ...
finally:
    db.close()
```

Replace each with:
```python
from src.database.db import get_database
db = get_database()
# No try/finally needed — PyMongo manages its own connection pool
```

Also remove the `from src.database.db import SessionLocal` import and add:
```python
from src.database.db import get_database, init_indexes
```

Call `init_indexes()` once at worker startup (before scheduler starts):
```python
if __name__ == "__main__":
    init_indexes()
    # ... rest of startup
```

---

## Task 25: Call `init_indexes()` at FastAPI startup

**Files:**
- Modify: `api/main.py`

- [ ] **Step 1: Add startup event**

Open `api/main.py` and add a lifespan startup hook that calls `init_indexes()`:

```python
from contextlib import asynccontextmanager
from src.database.db import init_indexes

@asynccontextmanager
async def lifespan(app):
    init_indexes()
    yield

app = FastAPI(title="Social Media Automation API", version="1.0.0", lifespan=lifespan)
```

If `app = FastAPI(...)` already exists, add `lifespan=lifespan` to it.

---

## Task 26: Data migration script (SQLite → MongoDB)

**Files:**
- Create: `migrate_sqlite_to_mongo.py`

Run this once to move existing data into MongoDB before switching live traffic.

- [ ] **Step 1: Create the script**

```python
"""
One-shot migration: SQLite social_automation.db → MongoDB.

Usage:
    python migrate_sqlite_to_mongo.py

Reads from DATABASE_URL (defaults to social_automation.db) and writes to
MONGODB_URL / MONGODB_DB (defaults to localhost:27017 / social_media).
"""

import sqlite3
import json
import os
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

SQLITE_PATH = os.getenv("SQLITE_PATH", "social_automation.db")
MONGO_URL = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
MONGO_DB = os.getenv("MONGODB_DB", "social_media")

from pymongo import MongoClient

def parse_dt(val):
    if val is None:
        return None
    if isinstance(val, datetime):
        return val
    for fmt in ("%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(str(val), fmt)
        except ValueError:
            continue
    return None


def migrate():
    sq = sqlite3.connect(SQLITE_PATH)
    sq.row_factory = sqlite3.Row
    mg = MongoClient(MONGO_URL)[MONGO_DB]

    print("Migrating accounts...")
    rows = sq.execute("SELECT * FROM accounts").fetchall()
    for r in rows:
        d = dict(r)
        mg["accounts"].replace_one({"id": d["id"]}, d, upsert=True)
        mg["sequences"].update_one({"_id": "accounts"}, {"$max": {"seq": d["id"]}}, upsert=True)
    print(f"  {len(rows)} accounts")

    print("Migrating posts...")
    rows = sq.execute("SELECT * FROM posts").fetchall()
    for r in rows:
        d = dict(r)
        for dt_field in ("created_at", "scheduled_time", "published_time"):
            d[dt_field] = parse_dt(d.get(dt_field))
        d.setdefault("content_feature", None)
        d.setdefault("creatives", [])
        mg["posts"].replace_one({"id": d["id"]}, d, upsert=True)
        mg["sequences"].update_one({"_id": "posts"}, {"$max": {"seq": d["id"]}}, upsert=True)
    print(f"  {len(rows)} posts")

    print("Migrating analytics_snapshots...")
    rows = sq.execute("SELECT * FROM analytics_snapshots").fetchall()
    for r in rows:
        d = dict(r)
        for dt_field in ("captured_at", "created_at"):
            d[dt_field] = parse_dt(d.get(dt_field))
        mg["analytics_snapshots"].insert_one(d)
    print(f"  {len(rows)} snapshots")

    print("Migrating content_features → embedding in posts...")
    rows = sq.execute("SELECT * FROM content_features").fetchall()
    for r in rows:
        d = dict(r)
        post_id = d.pop("post_id", None)
        d.pop("id", None)
        if post_id:
            hashtags = d.get("hashtags")
            if isinstance(hashtags, str):
                try:
                    d["hashtags"] = json.loads(hashtags)
                except Exception:
                    d["hashtags"] = []
            mg["posts"].update_one({"id": post_id}, {"$set": {"content_feature": d}})
    print(f"  {len(rows)} features embedded")

    print("Migrating post_creatives → embedding in posts...")
    rows = sq.execute("SELECT * FROM post_creatives").fetchall()
    by_post: dict[int, list] = {}
    for r in rows:
        d = dict(r)
        d["created_at"] = parse_dt(d.get("created_at"))
        pid = d["post_id"]
        by_post.setdefault(pid, []).append(d)
    for post_id, creatives in by_post.items():
        mg["posts"].update_one({"id": post_id}, {"$set": {"creatives": creatives}})
    print(f"  {sum(len(v) for v in by_post.values())} creatives embedded")

    for table, collection in [
        ("ai_insights", "ai_insights_raw"),
        ("weekly_reports", "weekly_reports"),
        ("sync_logs", "sync_logs"),
        ("trend_articles", "trend_articles"),
        ("post_comments", "post_comments"),
        ("best_practice_guides", "best_practice_guides"),
        ("brand_settings", "brand_settings"),
    ]:
        try:
            rows = sq.execute(f"SELECT * FROM {table}").fetchall()
        except sqlite3.OperationalError:
            print(f"  Table {table} not found — skipping")
            continue
        for r in rows:
            d = dict(r)
            for k, v in d.items():
                if "at" in k or "date" in k:
                    d[k] = parse_dt(v) or v
                if isinstance(v, str):
                    try:
                        d[k] = json.loads(v)
                    except Exception:
                        pass
            mg[collection].insert_one(d)
        print(f"  {len(rows)} rows → {collection}")

    # Migrate ai_insights to key/value format
    print("Reshaping ai_insights to key/value format...")
    for raw in mg["ai_insights_raw"].find():
        key = f"{raw.get('insight_type','unknown')}_{raw.get('insight_key','unknown')}"
        mg["ai_insights"].update_one(
            {"key": key},
            {"$set": {"key": key, "value": json.dumps(raw.get("insight_value", "")), "updated_at": raw.get("updated_at", datetime.utcnow())}},
            upsert=True,
        )
    mg["ai_insights_raw"].drop()

    sq.close()
    print("\nMigration complete.")


if __name__ == "__main__":
    migrate()
```

- [ ] **Step 2: Run the migration**

```bash
python migrate_sqlite_to_mongo.py
```

Expected output:
```
Migrating accounts...
  N accounts
Migrating posts...
  N posts
...
Migration complete.
```

- [ ] **Step 3: Verify counts match**

```bash
python -c "
from src.database.db import get_database
db = get_database()
print('posts:', db['posts'].count_documents({}))
print('accounts:', db['accounts'].count_documents({}))
print('snapshots:', db['analytics_snapshots'].count_documents({}))
"
```

---

## Task 27: Cleanup — remove SQLAlchemy, delete analytics_models.py

**Files:**
- Modify: `requirements.txt`
- Delete: `src/database/analytics_models.py`
- Modify: `.env.example`

- [ ] **Step 1: Remove sqlalchemy from requirements.txt** (already done in Task 1 — verify it is absent)

```bash
grep sqlalchemy requirements.txt && echo "STILL THERE" || echo "Clean"
```

Expected: `Clean`

- [ ] **Step 2: Delete the now-empty analytics_models.py**

```bash
del "src\database\analytics_models.py"
```

- [ ] **Step 3: Remove DATABASE_URL from .env.example, confirm MONGODB_URL is present**

```bash
grep MONGODB_URL .env.example
```

Expected: `MONGODB_URL=mongodb://localhost:27017`

- [ ] **Step 4: Full smoke test — start the server and hit every major endpoint**

```bash
uvicorn api.main:app --port 8001 --reload
```

```bash
curl http://localhost:8001/health
curl http://localhost:8001/api/dashboard
curl http://localhost:8001/api/posts
curl http://localhost:8001/api/accounts
curl http://localhost:8001/api/analytics/summary
```

All should return valid JSON with no 500 errors.

- [ ] **Step 5: Start the worker and confirm it runs for 30 seconds without crashing**

```bash
python -m src.worker
# Ctrl-C after 30 seconds
```

Expected: No `ModuleNotFoundError` or `AttributeError` from SQLAlchemy imports.

---

## Self-Review Checklist

| Requirement | Covered by |
|---|---|
| Replace SQLite/SQLAlchemy engine | Task 2 (db.py) |
| Auto-increment integer IDs for URL compat | Task 3 (models.py `next_id`) |
| Indexes created at startup | Task 2 + Task 25 |
| All 8 routers migrated | Tasks 5–9, 12, 16, 19, 21, 23 |
| All 7 services migrated | Tasks 10, 11, 13, 15, 17, 18 |
| Embed content_feature in post doc | Tasks 10, 11 |
| Embed creatives in post doc | Task 20, 21 |
| N+1 loops fixed | Tasks 11, 13, 15 |
| SQL GROUP BY → aggregation pipeline | Task 11 |
| SQLite data preserved | Task 26 |
| analytics_models.py removed | Task 27 |
| `init_indexes()` called at startup | Task 25 |
| Worker uses get_database() | Task 24 |
