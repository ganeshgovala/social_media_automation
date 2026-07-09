"""
Platform-agnostic publishing & analytics interfaces.

This module defines the contracts every social platform integration must
implement. The analytics module is built entirely against these interfaces so
that LinkedIn, X/Twitter, Instagram and Facebook can be added without touching
the service / dashboard layers.

Design notes
------------
* ``PublishResult`` is the single shape returned by every publisher. The
  analytics pipeline depends on ``post_id`` being present: a post is NEVER
  treated as successfully published unless a platform identifier was captured.
* ``AnalyticsResult`` carries explicit availability flags. Different platforms
  (and even different post types on the same platform) expose different metric
  sets — e.g. LinkedIn member posts expose reactions/comments but NOT
  impressions. ``None`` means "the platform did not provide this metric", which
  is deliberately distinct from ``0`` ("the platform reported zero").
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional, Dict, Any


class Platform(str, Enum):
    """Supported (and planned) social platforms."""
    LINKEDIN = "LinkedIn"
    TWITTER = "X"
    INSTAGRAM = "Instagram"
    FACEBOOK = "Facebook"


class MetricSource(str, Enum):
    """Where a given analytics snapshot's numbers came from.

    This lets the dashboard/monitoring layer explain *why* impressions may be
    missing for a post and what would unlock them.
    """
    MEMBER_SOCIAL = "member_social"            # LinkedIn personal post: reactions/comments only
    ORGANIZATION_STATS = "organization_stats"  # LinkedIn company page: full incl. impressions
    PLATFORM_INSIGHTS = "platform_insights"    # generic full insights (X/IG/FB)
    SIMULATED = "simulated"                    # placeholder data (demo only)
    UNAVAILABLE = "unavailable"                # nothing could be collected


@dataclass
class PublishResult:
    """Uniform result of a publish attempt across all platforms."""
    success: bool
    post_id: Optional[str] = None          # platform-native id (URN, tweet id, …)
    post_url: Optional[str] = None
    error: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None    # original API payload, for debugging

    @property
    def has_identifier(self) -> bool:
        """True only when a usable platform identifier was captured."""
        return bool(self.post_id) and self.post_id != "Unknown ID"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class AnalyticsResult:
    """Uniform analytics payload for a single post at a point in time.

    ``None`` for a metric == "not provided by the platform"; this is preserved
    all the way to the database (the snapshot column stays NULL) so we never
    fabricate engagement rates from missing data.
    """
    success: bool
    metric_source: MetricSource = MetricSource.UNAVAILABLE

    impressions: Optional[int] = None
    unique_impressions: Optional[int] = None
    likes: Optional[int] = None
    reactions: Optional[int] = None
    comments: Optional[int] = None
    reposts: Optional[int] = None
    shares: Optional[int] = None
    clicks: Optional[int] = None
    follower_gain: Optional[int] = None

    error: Optional[str] = None
    raw: Optional[Dict[str, Any]] = None

    @property
    def total_engagement(self) -> int:
        """Engagement actions we *do* have, treating missing as zero."""
        return (self.reactions or self.likes or 0) + (self.comments or 0) + (self.reposts or self.shares or 0)

    @property
    def engagement_rate(self) -> Optional[float]:
        """(engagement / impressions) * 100, or ``None`` if impressions unknown."""
        if not self.impressions:
            return None
        return round(self.total_engagement / self.impressions * 100, 2)

    @property
    def click_through_rate(self) -> Optional[float]:
        if not self.impressions or self.clicks is None:
            return None
        return round(self.clicks / self.impressions * 100, 2)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class BasePublisher(ABC):
    """Contract for publishing content to a platform."""

    platform: Platform

    @abstractmethod
    def publish_text_post(self, text_content: str) -> PublishResult:
        """Publish a text post and return a :class:`PublishResult`.

        Implementations MUST set ``success=False`` if no platform identifier
        could be captured, even when the underlying API call succeeded.
        """
        raise NotImplementedError


class BaseAnalyticsProvider(ABC):
    """Contract for collecting analytics for a previously-published post."""

    platform: Platform

    @abstractmethod
    def get_post_analytics(self, platform_post_id: str) -> AnalyticsResult:
        """Return current analytics for ``platform_post_id``.

        Should never raise for ordinary API failures — return an
        ``AnalyticsResult(success=False, error=...)`` instead so the sync engine
        can record the failure and continue.
        """
        raise NotImplementedError
