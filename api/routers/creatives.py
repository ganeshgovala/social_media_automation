"""Creatives endpoints: list / generate / switch-layout / select.

Wraps src.creatives.generator. Rendered PNGs live under generated_creatives/ and
are served by the /creatives static mount, so disk image_path is mapped to a web
URL for the SPA."""

from fastapi import APIRouter, Depends, HTTPException
from pymongo.database import Database

from api.deps import get_db
from api.schemas import CreativeOut, LayoutRequest
from src.creatives.generator import (
    get_creatives,
    generate_creatives,
    set_creative_layout,
    select_creative,
)

router = APIRouter(prefix="/api", tags=["creatives"])


def _web_url(image_path):
    if not image_path:
        return None
    norm = str(image_path).replace("\\", "/")
    marker = "generated_creatives/"
    idx = norm.find(marker)
    tail = norm[idx + len(marker):] if idx != -1 else norm.split("/")[-1]
    return f"/creatives/{tail}"


def _out(c: dict) -> CreativeOut:
    return CreativeOut(
        id=c["id"],
        post_id=c["post_id"],
        variant_id=c.get("variant_id"),
        layout=c.get("layout"),
        headline=c.get("headline"),
        caption=c.get("caption"),
        cta=c.get("cta"),
        image_query=c.get("image_query"),
        image_url=_web_url(c.get("image_path")),
        selected=bool(c.get("selected", False)),
    )


def _get_post_or_404(db, post_id):
    post = db["posts"].find_one({"id": post_id})
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


@router.get("/posts/{post_id}/creatives", response_model=list[CreativeOut])
def list_creatives(post_id: int, db: Database = Depends(get_db)):
    return [_out(c) for c in get_creatives(db, post_id)]


@router.post("/posts/{post_id}/creatives/generate", response_model=list[CreativeOut],
             status_code=201)
def generate(post_id: int, mode: str = "all", db: Database = Depends(get_db)):
    post = _get_post_or_404(db, post_id)
    rows = generate_creatives(db, post, mode=mode)
    return [_out(c) for c in rows]


@router.post("/posts/{post_id}/creatives/{creative_id}/select", response_model=CreativeOut)
def select(post_id: int, creative_id: int, db: Database = Depends(get_db)):
    post = _get_post_or_404(db, post_id)
    chosen = select_creative(db, post, creative_id)
    if not chosen:
        raise HTTPException(status_code=404, detail="Creative not found")
    return _out(chosen)


@router.post("/creatives/{creative_id}/layout", response_model=CreativeOut)
def change_layout(creative_id: int, body: LayoutRequest, db: Database = Depends(get_db)):
    c = set_creative_layout(db, creative_id, body.layout)
    if not c:
        raise HTTPException(status_code=400, detail="Invalid layout or creative not found")
    return _out(c)
