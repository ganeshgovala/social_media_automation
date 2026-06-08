from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, inspect, text
import enum
from datetime import datetime
from .db import Base, engine

class PostStatus(str, enum.Enum):
    DRAFT = "Draft"
    APPROVED = "Approved"
    PUBLISHED = "Published"
    REJECTED = "Rejected"
    FAILED = "Failed"

class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    topic = Column(String, index=True)
    platform = Column(String, default="LinkedIn")
    content = Column(Text)
    status = Column(String, default=PostStatus.DRAFT.value)
    created_at = Column(DateTime, default=datetime.utcnow)
    scheduled_time = Column(DateTime, nullable=True)
    published_time = Column(DateTime, nullable=True)
    external_url = Column(String, nullable=True)
    error_message = Column(Text, nullable=True)

class Account(Base):
    __tablename__ = "accounts"

    id = Column(Integer, primary_key=True, index=True)
    platform = Column(String)  # e.g., 'LinkedIn'
    account_name = Column(String)
    access_token = Column(String)
    platform_user_id = Column(String, nullable=True) # e.g. URN for LinkedIn
    profile_picture = Column(String, nullable=True)   # URL to the account's avatar
    is_active = Column(Integer, default=1)

# Create tables
Base.metadata.create_all(bind=engine)

# Lightweight migration: add newly-introduced columns to pre-existing tables.
def _ensure_columns():
    try:
        existing = {c["name"] for c in inspect(engine).get_columns("accounts")}
        if "profile_picture" not in existing:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE accounts ADD COLUMN profile_picture VARCHAR"))
    except Exception:
        pass

_ensure_columns()
