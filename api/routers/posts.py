"""Posts/Drafts endpoints: list, detail, edit, schedule, delete, publish-now."""

import asyncio
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pymongo import ReturnDocument
from pymongo.database import Database

from api.deps import get_db
from api.schemas import PostOut, PostUpdate, ScheduleRequest, BulkScheduleRequest, BulkScheduleResult, PublishResultOut
from src.database.models import PostStatus, new_post
from src.ai.generator import generate_linkedin_post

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
def list_posts(status: Optional[str] = None, limit: int = 100, skip: int = 0,
               db: Database = Depends(get_db)):
    query = {"status": status} if status else {}
    docs = db["posts"].find(query).sort("created_at", -1).skip(skip).limit(limit)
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
        return_document=ReturnDocument.AFTER,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Post not found")
    return _post_out(result)


@router.post("/{post_id}/schedule", response_model=PostOut)
def schedule_post(post_id: int, body: ScheduleRequest, db: Database = Depends(get_db)):
    result = db["posts"].find_one_and_update(
        {"id": post_id},
        {"$set": {"scheduled_time": body.scheduled_time, "status": PostStatus.APPROVED}},
        return_document=ReturnDocument.AFTER,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Post not found")
    return _post_out(result)


@router.post("/{post_id}/unschedule", response_model=PostOut)
def unschedule_post(post_id: int, db: Database = Depends(get_db)):
    result = db["posts"].find_one_and_update(
        {"id": post_id},
        {"$set": {"scheduled_time": None, "status": PostStatus.DRAFT}},
        return_document=ReturnDocument.AFTER,
    )
    if not result:
        raise HTTPException(status_code=404, detail="Post not found")
    return _post_out(result)


@router.post("/bulk-schedule", response_model=BulkScheduleResult)
async def bulk_schedule(body: BulkScheduleRequest, db: Database = Depends(get_db)):
    if len(body.items) > 60:
        raise HTTPException(status_code=400, detail="Max 60 items per request")

    # Each item may trigger a full LLM call — run the whole loop in a thread
    def _run_bulk():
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
                doc = new_post(db, topic=topic, content=content,
                               status=PostStatus.APPROVED, scheduled_time=sched_dt)
                db["posts"].insert_one(doc)
                scheduled += 1
            except Exception:
                doc = new_post(db, topic=topic, content="", status=PostStatus.DRAFT)
                db["posts"].insert_one(doc)
                drafts += 1
        return {"scheduled": scheduled, "drafts": drafts, "failed": failed, "total": len(body.items)}

    return await asyncio.to_thread(_run_bulk)


@router.delete("/{post_id}")
def delete_post(post_id: int, db: Database = Depends(get_db)):
    result = db["posts"].delete_one({"id": post_id})
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Post not found")
    return {"deleted": post_id}


@router.post("/{post_id}/publish", response_model=PublishResultOut)
async def publish_now(post_id: int, db: Database = Depends(get_db)):
    doc = db["posts"].find_one({"id": post_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Post not found")

    account = None
    if doc.get("account_id"):
        account = db["accounts"].find_one({"id": doc["account_id"], "is_active": True})
    if not account:
        account = db["accounts"].find_one({"platform": "LinkedIn", "is_active": True})
    if not account:
        raise HTTPException(status_code=400, detail="No active LinkedIn account connected")

    from src.services.publishing_service import publish_post
    # LinkedIn API call is blocking HTTP — run off the event loop
    updated, error = await asyncio.to_thread(publish_post, db, doc, account)
    return {"published": error is None, "post": _post_out(updated), "error": error}
