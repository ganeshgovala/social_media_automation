"""FastAPI application for the Social Media Automation dashboard.

Thin layer: every endpoint opens a DB session and calls existing service/model
code. No business logic lives here. Run with:

    uvicorn api.main:app --reload --port 8000
"""

import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from src.database.db import init_indexes

logger = logging.getLogger(__name__)

_ENV = os.getenv("ENVIRONMENT", "development")

# Warn at startup about missing required env vars rather than failing silently.
_REQUIRED_ENV: dict[str, str] = {
    "OPENROUTER_API_KEY": "AI generation",
    "LINKEDIN_CLIENT_ID": "LinkedIn OAuth",
    "LINKEDIN_CLIENT_SECRET": "LinkedIn OAuth",
    "MONGODB_URL": "database connection",
}


@asynccontextmanager
async def lifespan(app: FastAPI):
    missing = [k for k in _REQUIRED_ENV if not os.getenv(k)]
    if missing:
        for k in missing:
            logger.warning(
                "Required env var %s (%s) is not set — dependent features will fail",
                k, _REQUIRED_ENV[k],
            )
    init_indexes()
    yield


app = FastAPI(title="Social Media Automation API", version="1.0.0", lifespan=lifespan)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})

# In production, require an explicit FRONTEND_ORIGINS; in dev fall back to Vite defaults.
if _ENV == "production":
    _raw_origins = os.getenv("FRONTEND_ORIGINS", "")
    _allow_methods = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"]
    _allow_headers = ["Authorization", "Content-Type", "Accept"]
else:
    _raw_origins = os.getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    _allow_methods = ["*"]
    _allow_headers = ["*"]

_origins = [o.strip() for o in _raw_origins.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_origins,
    allow_credentials=True,
    allow_methods=_allow_methods,
    allow_headers=_allow_headers,
)

# Serve generated creative images so the SPA can render attached creatives.
_creatives_dir = os.getenv("CREATIVES_DIR", "generated_creatives")
if os.path.isdir(_creatives_dir):
    app.mount("/creatives", StaticFiles(directory=_creatives_dir), name="creatives")


@app.get("/health")
def health():
    from datetime import datetime, timezone
    from fastapi import HTTPException
    from src.database.db import get_client

    try:
        get_client().admin.command("ping")
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"MongoDB unavailable: {exc}")
    return {"status": "ok", "timestamp": datetime.now(timezone.utc).isoformat()}


from api.routers import (
    dashboard, posts, generate, analytics, accounts, creatives, intelligence,
    reports, strategy, profile,
)

app.include_router(dashboard.router)
app.include_router(posts.router)
app.include_router(generate.router)
app.include_router(analytics.router)
app.include_router(accounts.router)
app.include_router(creatives.router)
app.include_router(intelligence.router)
app.include_router(reports.router)
app.include_router(strategy.router)
app.include_router(profile.router)
