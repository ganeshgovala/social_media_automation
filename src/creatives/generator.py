"""
Creatives orchestrator.

Ties together copy generation → Pexels image search → Pillow rendering, and
persists the 4 design variations as embedded dicts in posts["creatives"].

Supports the regeneration modes:
* ``mode="all"``     — new copy + new images + render 4
* ``mode="images"``  — keep copy, fetch different images, re-render
* ``mode="copy"``    — new copy, reuse images, re-render
* per-card ``set_creative_layout()`` — switch one card's design variation

creative_id encoding: post_id * 10 + variant_index (1-4), making it a stable
globally-unique integer without a sequences collection.
"""

import logging
import os

from .renderer import render_creative, save_creative, LAYOUTS
from .creative_content import generate_creative_content
from . import pexels
from . import branding

logger = logging.getLogger(__name__)

VARIANT_IDS = ["creative_1", "creative_2", "creative_3", "creative_4"]


def _output_dir(post_id):
    return os.path.join(os.getcwd(), "generated_creatives", f"post_{post_id}")


def _image_pool(image_query, count=4, offset=0):
    results = pexels.search_images(image_query, want=12) if image_query else []
    pool = []
    for i in range(count):
        if results:
            meta = results[(offset + i) % len(results)]
            data = pexels.download_image(meta.get("download_url"))
            pool.append((meta if data else None, data))
        else:
            pool.append((None, None))
    return pool


def _copy_from_existing(creatives):
    if not creatives:
        return None
    c = creatives[0]
    return {
        "headline": c.get("headline"),
        "caption": c.get("caption"),
        "cta": c.get("cta"),
        "image_query": c.get("image_query"),
    }


def _creative_id(post_id, variant_index_1based):
    return post_id * 10 + variant_index_1based


def get_creatives(db, post_id):
    post = db["posts"].find_one({"id": post_id})
    if not post:
        return []
    return post.get("creatives") or []


def generate_creatives(db, post, post_content=None, mode="all", offset=0):
    """Generate (or regenerate) the 4 creatives for *post*. Returns the dicts."""
    post_id = post["id"]
    topic = post.get("topic") or (post.get("content") or "")[:60]
    existing = get_creatives(db, post_id)

    if mode == "images":
        copy = _copy_from_existing(existing) or generate_creative_content(topic, post_content)
        pool = _image_pool(copy["image_query"], len(LAYOUTS), offset=offset or 4)
    elif mode == "copy":
        copy = generate_creative_content(topic, post_content)
        pool = _image_pool(copy["image_query"], len(LAYOUTS), offset=0)
    else:  # "all"
        copy = generate_creative_content(topic, post_content)
        pool = _image_pool(copy["image_query"], len(LAYOUTS), offset=0)

    out_dir = _output_dir(post_id)
    brand = branding.load_brand(db)
    rows = []
    for i, layout in enumerate(LAYOUTS):
        meta, data = pool[i] if i < len(pool) else (None, None)
        img = render_creative(data, copy, layout, brand=brand)
        path = save_creative(img, os.path.join(out_dir, f"{VARIANT_IDS[i]}_{layout}.png"))
        rows.append({
            "id": _creative_id(post_id, i + 1),
            "post_id": post_id,
            "variant_id": VARIANT_IDS[i],
            "layout": layout,
            "image_path": path,
            "headline": copy.get("headline"),
            "caption": copy.get("caption"),
            "cta": copy.get("cta"),
            "image_query": copy.get("image_query"),
            "pexels_image_id": (meta or {}).get("id") if meta else None,
            "photographer": (meta or {}).get("photographer") if meta else None,
            "image_url": (meta or {}).get("image_url") if meta else None,
            "source_image_url": (meta or {}).get("download_url") if meta else None,
            "selected": False,
        })

    db["posts"].update_one({"id": post_id}, {"$set": {"creatives": rows}})
    logger.info("Generated %s creatives for post %s (mode=%s)", len(rows), post_id, mode)
    return rows


def set_creative_layout(db, creative_id, new_layout):
    """Switch a single creative's design variation, reusing its copy + image."""
    if new_layout not in LAYOUTS:
        return None
    post_id = creative_id // 10
    variant_idx = (creative_id % 10) - 1  # 0-based
    post = db["posts"].find_one({"id": post_id})
    if not post:
        return None
    creatives = post.get("creatives") or []
    if variant_idx < 0 or variant_idx >= len(creatives):
        return None
    c = creatives[variant_idx]

    data = pexels.download_image(c.get("source_image_url")) if c.get("source_image_url") else None
    copy = {"headline": c.get("headline"), "caption": c.get("caption"), "cta": c.get("cta")}
    img = render_creative(data, copy, new_layout, brand=branding.load_brand(db))
    path = save_creative(img, os.path.join(_output_dir(post_id), f"{c['variant_id']}_{new_layout}.png"))

    c["layout"] = new_layout
    c["image_path"] = path
    db["posts"].update_one({"id": post_id}, {"$set": {"creatives": creatives}})
    return c


def select_creative(db, post, creative_id):
    """Mark one creative selected (single-select) and attach it to the post."""
    post_id = post["id"]
    creatives = post.get("creatives") or []
    chosen = None
    for c in creatives:
        c["selected"] = c.get("id") == creative_id
        if c["selected"]:
            chosen = c
    db["posts"].update_one(
        {"id": post_id},
        {"$set": {
            "creatives": creatives,
            "selected_creative_path": chosen["image_path"] if chosen else None,
        }},
    )
    return chosen


def get_selected_creative(db, post_id):
    post = db["posts"].find_one({"id": post_id})
    if not post:
        return None
    for c in (post.get("creatives") or []):
        if c.get("selected"):
            return c
    return None
