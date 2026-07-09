"""Publishing service — single source of truth for the publish invariant.

A post is marked PUBLISHED only when a platform post ID is captured and stored.
Otherwise it is marked FAILED with an error message.
"""

import logging
from datetime import datetime

from pymongo.database import Database

from src.database.models import PostStatus
from src.publisher.base import Platform

logger = logging.getLogger(__name__)


def _provider_for_account(account: dict):
    from src.publisher.linkedin import LinkedInPublisher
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
    """Publish *post* via *account*. Returns (updated_post_doc, error_or_None)."""
    provider = _provider_for_account(account)
    if provider is None:
        error = f"No publisher for platform {account.get('platform')}"
        db["posts"].update_one(
            {"id": post["id"]},
            {"$set": {"status": PostStatus.FAILED, "error_message": error}},
        )
        return db["posts"].find_one({"id": post["id"]}), error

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
        return db["posts"].find_one({"id": post["id"]}), error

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
        try:
            from src.services.content_features import persist_content_features
            updated = db["posts"].find_one({"id": post["id"]})
            persist_content_features(db, updated)
        except Exception:
            # Feature extraction is analytics-only; never fail a successful publish over it.
            logger.exception("persist_content_features failed for post %s", post["id"])
        return db["posts"].find_one({"id": post["id"]}), None
    else:
        error = result.error or "Publish returned no post ID"
        db["posts"].update_one(
            {"id": post["id"]},
            {"$set": {"status": PostStatus.FAILED, "error_message": error}},
        )
        return db["posts"].find_one({"id": post["id"]}), error
