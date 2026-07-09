"""Brand kit resolution for image creatives."""

import logging
import os
from dataclasses import dataclass
from datetime import datetime

from PIL import Image

from ..database.db import get_database
from . import renderer as r

logger = logging.getLogger(__name__)

ASSETS_DIR = os.path.join(os.getcwd(), "assets")
UPLOADED_LOGO_PATH = os.path.join(ASSETS_DIR, "brand_logo.png")

_logo_cache = {}  # path -> RGBA Image or None


@dataclass
class Brand:
    primary: tuple
    accent: tuple
    logo: object   # PIL.Image.Image or None
    footer_text: str


def _hex_to_rgb(value, fallback=None):
    if fallback is None:
        fallback = r.PRIMARY
    try:
        s = (value or "").strip().lstrip("#")
        if len(s) == 3:
            s = "".join(c * 2 for c in s)
        if len(s) != 6:
            return fallback
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return fallback


def _load_logo_image(path):
    if not path or not os.path.exists(path):
        return None
    if path in _logo_cache:
        return _logo_cache[path]
    try:
        img = r.prepare_logo(Image.open(path))
        _logo_cache[path] = img
        return img
    except Exception as e:
        logger.warning("Could not load logo '%s': %s", path, e)
        _logo_cache[path] = None
        return None


def _legacy_logo():
    for path in [os.getenv("CHAUWK_LOGO_PATH", ""),
                 os.path.join(os.getcwd(), "assets", "logo_white.png"),
                 os.path.join(os.getcwd(), "assets", "logo.png"),
                 os.path.join(os.getcwd(), "logo.png")]:
        img = _load_logo_image(path)
        if img is not None:
            return img
    return None


def default_brand():
    return Brand(primary=r.PRIMARY, accent=r.ACCENT,
                 logo=_legacy_logo(),
                 footer_text=f"{r.WEBSITE}   ·   {r.PHONE}")


def load_brand(db=None):
    """Resolve the saved brand kit into a Brand (or defaults). Always safe."""
    try:
        db = db or get_database()
        doc = db["brand_settings"].find_one({"_id": "singleton"})
        if not doc:
            return default_brand()
        return Brand(
            primary=_hex_to_rgb(doc.get("primary_color")),
            accent=r.ACCENT,
            logo=_load_logo_image(doc.get("logo_path")),
            footer_text=doc.get("footer_text") or "",
        )
    except Exception:
        logger.exception("load_brand failed; using defaults")
        return default_brand()


def save_brand(db, *, primary_color=None, footer_text=None,
               logo_bytes=None, remove_logo=False):
    """Upsert the singleton brand kit."""
    updates = {"updated_at": datetime.utcnow()}
    if primary_color is not None:
        updates["primary_color"] = primary_color
    if footer_text is not None:
        updates["footer_text"] = footer_text
    if remove_logo:
        updates["logo_path"] = None
    elif logo_bytes is not None:
        os.makedirs(ASSETS_DIR, exist_ok=True)
        with open(UPLOADED_LOGO_PATH, "wb") as f:
            f.write(logo_bytes)
        _logo_cache.pop(UPLOADED_LOGO_PATH, None)
        updates["logo_path"] = UPLOADED_LOGO_PATH
    db["brand_settings"].update_one(
        {"_id": "singleton"},
        {"$set": updates},
        upsert=True,
    )
