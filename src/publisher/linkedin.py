"""
LinkedIn publisher + analytics provider.

Implements the platform-agnostic contracts in :mod:`src.publisher.base`.

Analytics on LinkedIn come from two different APIs depending on who owns the
post:

* **Member posts** (personal profile, ``w_member_social`` scope) — the
  ``socialActions`` endpoint exposes reactions and comment counts, but NOT
  impressions / unique impressions / clicks. Those simply do not exist for
  member posts at this scope, so we return them as ``None``.
* **Organization posts** (company page, ``r_organization_social`` scope) — the
  ``organizationalEntityShareStatistics`` endpoint exposes the full funnel
  including impressions, unique impressions and clicks. We collect these when
  an ``organization_urn`` is configured, layering them on top of the social
  action counts.

The class is intentionally tolerant: any API/network failure returns a
structured failure result instead of raising, so the background sync engine can
log it and keep going.
"""

import os
import logging

import requests

from .base import (
    BasePublisher,
    BaseAnalyticsProvider,
    Platform,
    PublishResult,
    AnalyticsResult,
    MetricSource,
)

logger = logging.getLogger(__name__)

API_BASE = "https://api.linkedin.com/v2"
REST_BASE = "https://api.linkedin.com/rest"
DEFAULT_TIMEOUT = 15


class LinkedInPublisher(BasePublisher, BaseAnalyticsProvider):
    platform = Platform.LINKEDIN

    def __init__(self, access_token, person_urn, organization_urn=None):
        self.access_token = access_token
        self.person_urn = person_urn
        # When set (e.g. "urn:li:organization:12345"), enables the company-page
        # statistics path that unlocks impressions/CTR.
        self.organization_urn = organization_urn
        self.headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }
        self.api_url = f"{API_BASE}/ugcPosts"

    # ------------------------------------------------------------------ publish
    def publish_text_post(self, text_content) -> PublishResult:
        """Publish a simple text post.

        Returns ``success=False`` unless a LinkedIn identifier was captured —
        the caller must never mark a post published without one.
        """
        payload = {
            "author": self.person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": text_content},
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }

        try:
            response = requests.post(self.api_url, headers=self.headers, json=payload, timeout=DEFAULT_TIMEOUT)
            response.raise_for_status()

            if response.status_code == 201:
                # LinkedIn returns the created entity id in this header.
                raw_id = response.headers.get("x-restli-id") or response.headers.get("X-RestLi-Id")
                if raw_id and raw_id != "Unknown ID":
                    urn = raw_id if raw_id.startswith("urn:") else f"urn:li:share:{raw_id}"
                    url = f"https://www.linkedin.com/feed/update/{urn}"
                    logger.info("Published to LinkedIn. Post URN: %s", urn)
                    return PublishResult(success=True, post_id=urn, post_url=url,
                                         raw={"x-restli-id": raw_id})
                return PublishResult(
                    success=False,
                    error="Post ID not captured from LinkedIn response — refusing to mark as published.",
                )
            return PublishResult(success=False, error=f"Unexpected status: {response.status_code}")

        except requests.exceptions.RequestException as e:
            status_code = getattr(getattr(e, "response", None), "status_code", None)
            if getattr(e, "response", None) is not None:
                logger.error("LinkedIn publish error %s: %s", status_code, e.response.text)
            else:
                logger.error("LinkedIn publish error: %s", e)
            safe_msg = f"LinkedIn API error {status_code}" if status_code else "LinkedIn request failed"
            return PublishResult(success=False, error=safe_msg)

    # ----------------------------------------------------------------- analytics
    @staticmethod
    def normalize_urn(post_id) -> str:
        """Ensure a value is a LinkedIn share URN."""
        if not post_id:
            return post_id
        return post_id if str(post_id).startswith("urn:") else f"urn:li:share:{post_id}"

    def get_post_analytics(self, platform_post_id) -> AnalyticsResult:
        """Collect analytics for ``platform_post_id``.

        Always attempts social action counts (reactions/comments). If an
        organization URN is configured, additionally fetches impressions/clicks
        and upgrades the metric source accordingly.
        """
        urn = self.normalize_urn(platform_post_id)

        social = self._get_social_actions(urn)
        if not social.success:
            # Even if social actions failed, try org stats — they may succeed.
            if self.organization_urn:
                org = self._get_organization_statistics(urn)
                if org.success:
                    return org
            return social

        # Layer organization impressions/clicks on top of the member counts.
        if self.organization_urn:
            org = self._get_organization_statistics(urn)
            if org.success:
                social.impressions = org.impressions
                social.unique_impressions = org.unique_impressions
                social.clicks = org.clicks
                social.follower_gain = org.follower_gain
                # Prefer org-reported engagement counts when present.
                social.likes = org.likes if org.likes is not None else social.likes
                social.reactions = org.reactions if org.reactions is not None else social.reactions
                social.comments = org.comments if org.comments is not None else social.comments
                social.reposts = org.reposts if org.reposts is not None else social.reposts
                social.shares = org.shares if org.shares is not None else social.shares
                social.metric_source = MetricSource.ORGANIZATION_STATS
        return social

    def _get_social_actions(self, urn) -> AnalyticsResult:
        """Reactions + comments for a member or org post (no impressions)."""
        url = f"{API_BASE}/socialActions/{urn}"
        try:
            response = requests.get(url, headers=self.headers, timeout=DEFAULT_TIMEOUT)
            response.raise_for_status()
            data = response.json()

            likes_summary = data.get("likesSummary") or data.get("likeSummary") or {}
            comments_summary = data.get("commentsSummary") or data.get("commentSummary") or {}

            likes = likes_summary.get("totalLikes", likes_summary.get("aggregatedTotalLikes", 0))
            comments = comments_summary.get("totalFirstLevelComments",
                                            comments_summary.get("count",
                                                                  comments_summary.get("totalComments", 0)))

            return AnalyticsResult(
                success=True,
                metric_source=MetricSource.MEMBER_SOCIAL,
                likes=likes,
                reactions=likes,        # likesSummary already aggregates all reaction types
                comments=comments,
                # impressions / clicks deliberately left as None — unavailable here
                raw=data,
            )
        except requests.exceptions.RequestException as e:
            logger.error("Error fetching social actions for %s: %s", urn, e)
            return AnalyticsResult(success=False, metric_source=MetricSource.UNAVAILABLE, error=str(e))

    def _register_and_upload_image(self, image_path):
        """Register an image upload + push the bytes. Returns the asset URN or None."""
        register_url = f"{API_BASE}/assets?action=registerUpload"
        body = {
            "registerUploadRequest": {
                "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                "owner": self.person_urn,
                "serviceRelationships": [{
                    "relationshipType": "OWNER",
                    "identifier": "urn:li:userGeneratedContent",
                }],
            }
        }
        try:
            reg = requests.post(register_url, headers=self.headers, json=body, timeout=DEFAULT_TIMEOUT)
            reg.raise_for_status()
            value = reg.json().get("value", {})
            asset = value.get("asset")
            upload_url = (value.get("uploadMechanism", {})
                         .get("com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest", {})
                         .get("uploadUrl"))
            if not asset or not upload_url:
                logger.error("registerUpload returned no asset/uploadUrl")
                return None
            with open(image_path, "rb") as f:
                data = f.read()
            up = requests.put(upload_url, headers={"Authorization": f"Bearer {self.access_token}"},
                              data=data, timeout=30)
            up.raise_for_status()
            return asset
        except (requests.exceptions.RequestException, OSError) as e:
            logger.error("Image upload failed: %s", e)
            return None

    def publish_image_post(self, text_content, image_path, title="") -> PublishResult:
        """Publish a post with a single image creative attached.

        Falls back semantics identical to text posts: ``success=False`` unless a
        Post ID is captured.
        """
        asset = self._register_and_upload_image(image_path)
        if not asset:
            return PublishResult(success=False, error="Could not upload image to LinkedIn.")

        payload = {
            "author": self.person_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": text_content},
                    "shareMediaCategory": "IMAGE",
                    "media": [{
                        "status": "READY",
                        "media": asset,
                        "title": {"text": title or "Creative"},
                    }],
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }
        try:
            response = requests.post(self.api_url, headers=self.headers, json=payload, timeout=DEFAULT_TIMEOUT)
            response.raise_for_status()
            if response.status_code == 201:
                raw_id = response.headers.get("x-restli-id") or response.headers.get("X-RestLi-Id")
                if raw_id and raw_id != "Unknown ID":
                    urn = raw_id if raw_id.startswith("urn:") else f"urn:li:share:{raw_id}"
                    url = f"https://www.linkedin.com/feed/update/{urn}"
                    return PublishResult(success=True, post_id=urn, post_url=url, raw={"x-restli-id": raw_id})
                return PublishResult(success=False, error="Image post created but no Post ID returned.")
            return PublishResult(success=False, error=f"Unexpected status: {response.status_code}")
        except requests.exceptions.RequestException as e:
            status_code = getattr(getattr(e, "response", None), "status_code", None)
            if getattr(e, "response", None) is not None:
                logger.error("LinkedIn image post error %s: %s", status_code, e.response.text)
            else:
                logger.error("LinkedIn image post error: %s", e)
            safe_msg = f"LinkedIn API error {status_code}" if status_code else "LinkedIn request failed"
            return PublishResult(success=False, error=safe_msg)

    def get_post_comments(self, platform_post_id, limit=100):
        """Fetch comments on a post (best-effort).

        Returns a list of ``{comment_id, author, text}`` dicts, or ``[]`` on
        failure / when the API does not expose them at the current scope.
        """
        urn = self.normalize_urn(platform_post_id)
        url = f"{API_BASE}/socialActions/{urn}/comments"
        try:
            response = requests.get(url, headers=self.headers, params={"count": limit},
                                    timeout=DEFAULT_TIMEOUT)
            response.raise_for_status()
            data = response.json()
            out = []
            for el in data.get("elements", []):
                message = (el.get("message") or {}).get("text", "")
                if not message:
                    continue
                out.append({
                    "comment_id": el.get("$URN") or el.get("id"),
                    "author": el.get("actor"),
                    "text": message,
                })
            return out
        except requests.exceptions.RequestException as e:
            logger.warning("Could not fetch comments for %s: %s", urn, e)
            return []

    def _get_organization_statistics(self, urn) -> AnalyticsResult:
        """Full funnel (impressions/clicks/engagement) for a company-page share.

        Requires the ``r_organization_social`` scope and an organization URN.
        """
        if not self.organization_urn:
            return AnalyticsResult(success=False, error="No organization URN configured")

        url = f"{REST_BASE}/organizationalEntityShareStatistics"
        params = {
            "q": "organizationalEntity",
            "organizationalEntity": self.organization_urn,
            "shares[0]": urn,
        }
        headers = dict(self.headers)
        # The /rest endpoints are versioned; this date is a safe recent default.
        headers["LinkedIn-Version"] = os.getenv("LINKEDIN_API_VERSION", "202401")
        try:
            response = requests.get(url, headers=headers, params=params, timeout=DEFAULT_TIMEOUT)
            response.raise_for_status()
            data = response.json()
            elements = data.get("elements", [])
            if not elements:
                return AnalyticsResult(success=False, error="No statistics returned for share", raw=data)

            stats = (elements[0] or {}).get("totalShareStatistics", {})
            impressions = stats.get("impressionCount")
            unique = stats.get("uniqueImpressionsCount")
            clicks = stats.get("clickCount")
            likes = stats.get("likeCount")
            comments = stats.get("commentCount")
            shares = stats.get("shareCount")

            return AnalyticsResult(
                success=True,
                metric_source=MetricSource.ORGANIZATION_STATS,
                impressions=impressions,
                unique_impressions=unique,
                clicks=clicks,
                likes=likes,
                reactions=likes,
                comments=comments,
                reposts=shares,
                shares=shares,
                raw=data,
            )
        except requests.exceptions.RequestException as e:
            logger.error("Error fetching organization statistics for %s: %s", urn, e)
            return AnalyticsResult(success=False, error=str(e))


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    token = os.getenv("LINKEDIN_ACCESS_TOKEN", "dummy")
    urn = os.getenv("LINKEDIN_PERSON_URN", "urn:li:person:dummy")
    publisher = LinkedInPublisher(token, urn, organization_urn=os.getenv("LINKEDIN_ORG_URN"))
    print("Publisher initialized. Provide valid tokens in .env to test actual publishing.")
