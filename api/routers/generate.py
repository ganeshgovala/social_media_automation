"""Generate Content endpoints: trends list + AI draft generation."""

import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from api.deps import get_db
from api.schemas import GenerateRequest, GenerateResponse, TrendsResponse
from src.database.models import PostStatus, new_post
from src.trends.fetcher import get_combined_trends
from src.ai.generator import generate_linkedin_post

logger = logging.getLogger(__name__)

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
async def get_trends():
    # RSS fetches are blocking HTTP — run off the event loop
    trends = await asyncio.to_thread(get_combined_trends)
    return {"trends": trends}


@router.post("/api/generate", response_model=GenerateResponse, status_code=201)
async def generate_post(body: GenerateRequest, db: Database = Depends(get_db)):
    topic = (body.topic or "").strip()
    if not topic:
        raise HTTPException(status_code=400, detail="topic is required")

    # Quick pre-check for early 409 before the expensive LLM call.
    if db["posts"].find_one({"topic": topic}):
        raise HTTPException(status_code=409, detail="A post with this topic already exists")

    # All LLM calls are blocking HTTP — run the full generate+critic block in a thread
    use_critic = body.use_critic

    def _generate_and_critique():
        content = generate_linkedin_post(topic)
        score = None
        if use_critic:
            try:
                from src.ai.critic import review_post, generate_improved_post
                original_score = review_post(content)
                improved = generate_improved_post(topic, content)
                final_score = review_post(improved)
                if final_score > original_score:
                    return improved, {
                        "original_score": original_score,
                        "final_score": final_score,
                        "improved": True,
                    }
                else:
                    score = {"original_score": original_score, "final_score": original_score, "improved": False}
            except Exception:
                # Critic is best-effort: the draft is still usable without a score.
                logger.exception("Critic pass failed for topic %r; returning unscored draft", topic)
        return content, score

    try:
        content, score = await asyncio.to_thread(_generate_and_critique)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Generation failed: {exc}")

    doc = new_post(db, topic=topic, content=content)
    # Atomic dedup: $setOnInsert only writes when no document with this topic exists.
    result = db["posts"].update_one(
        {"topic": topic},
        {"$setOnInsert": doc},
        upsert=True,
    )
    if result.upserted_id is None:
        raise HTTPException(status_code=409, detail="A post with this topic already exists")
    return {"post": _post_out(doc), "score": score}
