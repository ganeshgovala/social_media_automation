# Project Guide

This document gives an AI model an overview of the repository layout, key modules, and how they interact. It is meant for automated assistants that may refer back to it when needing context.

## Repository Layout
```
social_media_automation/
├── app.py                 # Streamlit web dashboard
├── social_automation.db   # SQLite database file
├── requirements.txt       # Python dependencies
└── src/
    ├── ai/
    │   └── generator.py   # AI content generation & relevance check
    ├── database/
    │   ├── db.py          # SQLAlchemy session and engine
    │   └── models.py      # SQLAlchemy ORM models (Post, Account, PostStatus)
    ├── publisher/
    │   ├── linkedin.py   # LinkedIn API client for posting content
    │   └── linkedin_auth.py # OAuth2 flow and helper URLs
    ├── trends/
    │   └── fetcher.py    # Fetch trending topics from TechCrunch RSS and Google Trends
    └── worker.py          # Background job scheduler (APScheduler)
```

## Core Components
- **app.py** – Runs the Dashboard using Streamlit. Provides CRUD for posts, scheduling, account linking and shows metrics.
- **src/database/** – Defines `Post`, `Account` models and `PostStatus` enum. `SessionLocal` provides a database session.
- **src/ai/generator.py** – Uses OpenRouter/Nvidia nemotron to generate LinkedIn posts and evaluate trend relevance.
- **src/trends/fetcher.py** – Aggregates trending topics from multiple sources and returns a list of strings.
- **src/publisher/** – Handles LinkedIn OAuth flow, token exchange and posting functions.
- **src/worker.py** – Runs scheduled jobs (trend fetch, AI generation, posting) using APScheduler.

## Typical Flow
1. **Dashboard** – User fetches trends, approves/edits drafts, schedules posts.
2. **Background worker** – Periodically fetches trends, generates drafts, updates DB.
3. **LinkedIn integration** – Users connect accounts via OAuth; posts are sent via `linkedin.py`.

## Usage Notes for Models
- The repository expects environment variables in `.env`: `OPENROUTER_API_KEY`, LinkedIn credentials, `DATABASE_URL`.
- AI generation is performed via `src/ai/generator.py`. Call `generate_linkedin_post(topic)` to obtain post text.
- Relevance filtering uses `evaluate_trend_relevance(title)`.
- All data persisted in `social_automation.db` or the URL specified.
- Scheduling is handled by APScheduler in `worker.py`; adjustments can be made by editing the schedule definitions.

# End of Guide
