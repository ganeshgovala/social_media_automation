"""Pydantic response/request models for the API.

These mirror the JSON shapes the React SPA consumes. They are deliberately
permissive (Optional everywhere the DB column is nullable) to match the
existing data model exactly."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class DashboardSummary(BaseModel):
    draft_count: int
    approved_count: int
    published_count: int
    failed_count: int
    account_count: int


class PostOut(BaseModel):
    id: int
    topic: Optional[str] = None
    platform: Optional[str] = None
    content: Optional[str] = None
    status: Optional[str] = None
    created_at: Optional[datetime] = None
    scheduled_time: Optional[datetime] = None
    published_time: Optional[datetime] = None
    external_url: Optional[str] = None
    error_message: Optional[str] = None
    selected_creative_path: Optional[str] = None

    class Config:
        from_attributes = True  # allow PostOut.model_validate(orm_post)


class DashboardResponse(BaseModel):
    summary: DashboardSummary
    recent_drafts: list[PostOut]


class PostUpdate(BaseModel):
    topic: Optional[str] = None
    content: Optional[str] = None


class ScheduleRequest(BaseModel):
    scheduled_time: datetime


class BulkScheduleItem(BaseModel):
    date: str
    topic: str


class BulkScheduleRequest(BaseModel):
    items: list[BulkScheduleItem]


class BulkScheduleResult(BaseModel):
    scheduled: int
    drafts: int
    failed: int
    total: int


class PublishResultOut(BaseModel):
    published: bool
    post: PostOut
    error: Optional[str] = None


class TrendsResponse(BaseModel):
    trends: list[str]


class GenerateRequest(BaseModel):
    topic: str
    use_critic: bool = True


class GenerateScore(BaseModel):
    original_score: float
    final_score: float
    improved: bool


class GenerateResponse(BaseModel):
    post: PostOut
    score: Optional[GenerateScore] = None


class AccountOut(BaseModel):
    id: int
    platform: Optional[str] = None
    account_name: Optional[str] = None
    platform_user_id: Optional[str] = None
    profile_picture: Optional[str] = None
    is_active: Optional[int] = None

    class Config:
        from_attributes = True


class ManualAccountCreate(BaseModel):
    account_name: str
    platform_user_id: str
    access_token: str


class AuthUrlResponse(BaseModel):
    auth_url: str
    configured: bool


class CreativeOut(BaseModel):
    id: int
    post_id: int
    variant_id: Optional[str] = None
    layout: Optional[str] = None
    headline: Optional[str] = None
    caption: Optional[str] = None
    cta: Optional[str] = None
    image_query: Optional[str] = None
    image_url: Optional[str] = None  # web path to the rendered PNG (/creatives/...)
    selected: bool = False


class LayoutRequest(BaseModel):
    layout: str
