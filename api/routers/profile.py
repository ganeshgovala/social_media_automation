"""Profile endpoints: AI model selection and OpenRouter model list."""

import os

import httpx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/api/profile", tags=["profile"])

_OPENROUTER_MODELS_URL = "https://openrouter.ai/api/v1/models"


class ModelSetting(BaseModel):
    model: str


@router.get("/models")
async def list_models():
    """Proxy the OpenRouter model catalogue to the frontend."""
    api_key = os.getenv("OPENROUTER_API_KEY", "")
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        async with httpx.AsyncClient(timeout=15) as http:
            resp = await http.get(_OPENROUTER_MODELS_URL, headers=headers)
            resp.raise_for_status()
            return resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"OpenRouter unreachable: {exc}") from exc


@router.get("/settings")
def get_settings():
    from src.ai.generator import get_current_model
    return {"model": get_current_model()}


@router.put("/settings")
def update_settings(body: ModelSetting):
    if not body.model.strip():
        raise HTTPException(status_code=422, detail="model must not be empty")
    from src.ai.generator import set_current_model
    set_current_model(body.model.strip())
    return {"model": body.model.strip()}
