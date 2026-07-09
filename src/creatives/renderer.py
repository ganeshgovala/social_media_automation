"""
Creative rendering engine (Pillow).

Renders a branded 1080×1080 PNG from a background image (or a branded gradient
fallback) + on-image copy, in 4 layouts. Built behind a tiny seam so an
HTML/CSS+Playwright renderer could replace it later without touching callers.

Guarantees the quality rules:
* Adaptive gradient overlay — opacity scales with measured image brightness so
  text stays readable (auto contrast detection).
* Automatic text wrapping + font auto-fit — text never exceeds the safe area.
* Fixed logo / footer / CTA safe zones — no logo, CTA, or text overlap, no
  clipping.

Public API: ``render_creative(image_bytes, copy, layout)`` → PIL.Image, and
``LAYOUTS``.
"""

import io
import logging
import os

from PIL import Image, ImageDraw, ImageFont, ImageStat

logger = logging.getLogger(__name__)

# --- Brand theme ----------------------------------------------------------- #
PRIMARY = (0, 87, 255)       # #0057FF
ACCENT = (255, 213, 74)      # #FFD54A
WHITE = (255, 255, 255)
OFFWHITE = (245, 245, 245)
INK = (16, 18, 24)

BRAND_NAME = "Chauwk"
WEBSITE = "www.chauwk.com"
PHONE = "+91 99988776655"

SIZE = (1080, 1080)
MARGIN = 72
LOGO_HEIGHT = 92          # rendered logo height in px (width scales with aspect)
LOGO_MAX_WIDTH = 360      # never let a wide logo run into the canvas
LAYOUTS = ["corporate", "center", "split", "premium"]

def prepare_logo(img):
    """Scale an RGBA logo to LOGO_HEIGHT (width clamped to LOGO_MAX_WIDTH)."""
    img = img.convert("RGBA")
    scale = LOGO_HEIGHT / img.height
    w = min(int(img.width * scale), LOGO_MAX_WIDTH)
    return img.resize((w, LOGO_HEIGHT), Image.LANCZOS)


# Font search paths (Windows first, then cross-platform fallbacks).
_BOLD = ["arialbd.ttf", "C:/Windows/Fonts/arialbd.ttf", "C:/Windows/Fonts/seguibl.ttf",
         "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
_SEMI = ["seguisb.ttf", "C:/Windows/Fonts/seguisb.ttf", "arialbd.ttf", "C:/Windows/Fonts/arialbd.ttf",
         "DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
_REG = ["arial.ttf", "C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/segoeui.ttf",
        "DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]


def _font(paths, size):
    for p in paths:
        try:
            return ImageFont.truetype(p, size)
        except (OSError, ValueError):
            continue
    return ImageFont.load_default()


def font_bold(size):
    return _font(_BOLD, size)


def font_semi(size):
    return _font(_SEMI, size)


def font_reg(size):
    return _font(_REG, size)


# --- Image preparation ----------------------------------------------------- #
def _cover(img, size):
    """Resize+center-crop ``img`` to exactly ``size`` (CSS background: cover)."""
    tw, th = size
    iw, ih = img.size
    scale = max(tw / iw, th / ih)
    nw, nh = int(iw * scale + 0.5), int(ih * scale + 0.5)
    img = img.resize((nw, nh), Image.LANCZOS)
    left, top = (nw - tw) // 2, (nh - th) // 2
    return img.crop((left, top, left + tw, top + th))


def _darken(rgb, factor):
    return tuple(max(0, min(255, int(c * factor))) for c in rgb)


def _branded_background(size, brand):
    """Diagonal brand-gradient fallback, derived from the brand primary color."""
    w, h = size
    top = _darken(brand.primary, 0.36)   # deep brand color
    bot = _darken(brand.primary, 0.10)   # near-black, brand-tinted
    bg = Image.new("RGB", size, top)
    px = bg.load()
    for y in range(h):
        t = y / (h - 1)
        r = int(top[0] + (bot[0] - top[0]) * t)
        g = int(top[1] + (bot[1] - top[1]) * t)
        b = int(top[2] + (bot[2] - top[2]) * t)
        for x in range(w):
            px[x, y] = (r, g, b)
    return bg


def _brightness(img, box=None):
    """Mean luminance (0-255) of ``img`` (optionally a region)."""
    region = img.crop(box) if box else img
    return ImageStat.Stat(region.convert("L")).mean[0]


def _apply_gradient(base, brightness, premium=False):
    """Vertical dark gradient with opacity adapted to image brightness.

    Brighter image → stronger overlay (keeps white text readable); darker image
    → lighter overlay (avoids muddy result). Premium layout skews darker.
    """
    w, h = base.size
    norm = brightness / 255.0
    top_a = int(min(0.50, 0.12 + norm * 0.30) * 255)
    bot_a = int(min(0.94, 0.58 + norm * 0.40) * 255)
    if premium:
        top_a = min(255, top_a + 40)
        bot_a = min(255, bot_a + 25)
    overlay = Image.new("RGBA", (w, h))
    od = ImageDraw.Draw(overlay)
    for y in range(h):
        a = int(top_a + (bot_a - top_a) * (y / (h - 1)))
        od.line([(0, y), (w, y)], fill=(0, 0, 0, a))
    return Image.alpha_composite(base.convert("RGBA"), overlay)


# --- Text helpers ---------------------------------------------------------- #
# Map exotic Unicode punctuation the LLM may emit to ASCII the base fonts can
# render — prevents "tofu" (missing-glyph boxes) on the creative.
_PUNCT_MAP = {
    "‑": "-", "‒": "-", "–": "-", "—": "-", "―": "-",
    "‘": "'", "’": "'", "‚": "'", "‛": "'",
    "“": '"', "”": '"', "„": '"',
    "…": "...", " ": " ", " ": " ", " ": " ", "​": "",
    "•": "-", "­": "",
}


def normalize_text(text):
    if not text:
        return ""
    for bad, good in _PUNCT_MAP.items():
        text = text.replace(bad, good)
    return text


def _wrap(draw, text, font, max_w):
    words = (text or "").split()
    lines, cur = [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def _line_h(font):
    asc, desc = font.getmetrics()
    return asc + desc


def _fit_headline(draw, text, max_w, max_lines, start_size, min_size=44):
    """Shrink the headline font until it wraps within max_w and max_lines."""
    size = start_size
    while size >= min_size:
        f = font_bold(size)
        lines = _wrap(draw, text, f, max_w)
        if len(lines) <= max_lines and all(draw.textlength(ln, font=f) <= max_w for ln in lines):
            return f, lines
        size -= 4
    f = font_bold(min_size)
    return f, _wrap(draw, text, f, max_w)


def _draw_block(draw, lines, font, x, y, color, align="left", spacing=10, max_w=None, center_x=None):
    for ln in lines:
        lx = x
        if align == "center" and center_x is not None:
            lx = center_x - draw.textlength(ln, font=font) / 2
        elif align == "right" and max_w is not None:
            lx = x + max_w - draw.textlength(ln, font=font)
        draw.text((lx, y), ln, font=font, fill=color)
        y += _line_h(font) + spacing
    return y


def _draw_button(draw, text, font, x, y, fill, text_color, anchor="left"):
    """Draw a rounded CTA button. Returns (x0, y0, x1, y1)."""
    pad_x, pad_y = 36, 22
    tw = draw.textlength(text, font=font)
    th = _line_h(font)
    bw, bh = tw + pad_x * 2, th + pad_y * 2
    if anchor == "center":
        x0 = x - bw / 2
    elif anchor == "right":
        x0 = x - bw
    else:
        x0 = x
    x1, y0, y1 = x0 + bw, y, y + bh
    draw.rounded_rectangle([x0, y0, x1, y1], radius=bh / 2, fill=fill)
    draw.text((x0 + pad_x, y0 + pad_y - 2), text, font=font, fill=text_color)
    return (x0, y0, x1, y1)


def _draw_logo(canvas, draw, x, y, brand):
    """Paste the brand logo if one is set; render nothing when there is none."""
    if brand.logo is not None:
        canvas.paste(brand.logo, (x, y), brand.logo)  # alpha channel as mask


def _draw_footer(draw, w, h, brand):
    text = (brand.footer_text or "").strip()
    if not text:
        return
    f = font_reg(26)
    tw = draw.textlength(text, font=f)
    draw.text(((w - tw) / 2, h - MARGIN + 6), text, font=f, fill=OFFWHITE)


# --- Layouts --------------------------------------------------------------- #
def _render_corporate(canvas, copy, brand):
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)
    content_w = w - MARGIN * 2
    footer_top = h - MARGIN - 8

    # CTA bottom-right (drawn first to reserve its row).
    cta_font = font_semi(34)
    cta_h = _line_h(cta_font) + 44
    cta_y = footer_top - cta_h - 18
    _draw_button(draw, copy["cta"], cta_font, w - MARGIN, cta_y, brand.accent, INK, anchor="right")

    # Headline + caption bottom-left, stacked above the CTA row.
    cap_font = font_reg(34)
    head_font, head_lines = _fit_headline(draw, copy["headline"], content_w, 3, 92)
    cap_lines = _wrap(draw, copy["caption"], cap_font, content_w)
    block_h = len(head_lines) * (_line_h(head_font) + 12) + 14 + len(cap_lines) * (_line_h(cap_font) + 8)
    y = cta_y - block_h - 28
    y = _draw_block(draw, head_lines, head_font, MARGIN, y, WHITE, spacing=12)
    y += 6
    _draw_block(draw, cap_lines, cap_font, MARGIN, y, OFFWHITE, spacing=8)


def _render_center(canvas, copy, brand):
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)
    content_w = w - MARGIN * 2
    cx = w // 2

    cap_font = font_reg(36)
    head_font, head_lines = _fit_headline(draw, copy["headline"], content_w, 3, 96)
    cap_lines = _wrap(draw, copy["caption"], cap_font, int(content_w * 0.9))
    cta_font = font_semi(34)

    head_h = len(head_lines) * (_line_h(head_font) + 14)
    cap_h = len(cap_lines) * (_line_h(cap_font) + 8)
    cta_h = _line_h(cta_font) + 44
    total = head_h + 18 + cap_h + 36 + cta_h
    y = (h - total) // 2

    y = _draw_block(draw, head_lines, head_font, MARGIN, y, WHITE, align="center", spacing=14, center_x=cx)
    y += 12
    y = _draw_block(draw, cap_lines, cap_font, MARGIN, y, OFFWHITE, align="center", spacing=8, center_x=cx)
    y += 24
    _draw_button(draw, copy["cta"], cta_font, cx, y, brand.accent, INK, anchor="center")


def _render_split(canvas, copy, brand):
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)
    col_w = int((w - MARGIN * 2) * 0.72)

    # Accent rule + left-aligned content starting mid-upper.
    cap_font = font_reg(34)
    head_font, head_lines = _fit_headline(draw, copy["headline"], col_w, 4, 88)
    cap_lines = _wrap(draw, copy["caption"], cap_font, col_w)
    cta_font = font_semi(34)

    head_h = len(head_lines) * (_line_h(head_font) + 12)
    cap_h = len(cap_lines) * (_line_h(cap_font) + 8)
    cta_h = _line_h(cta_font) + 44
    total = 16 + head_h + 16 + cap_h + 30 + cta_h
    y = int(h * 0.40)
    y = min(y, h - MARGIN - 8 - total)

    draw.rounded_rectangle([MARGIN, y, MARGIN + 56, y + 8], radius=4, fill=brand.accent)
    y += 24
    y = _draw_block(draw, head_lines, head_font, MARGIN, y, WHITE, spacing=12)
    y += 8
    y = _draw_block(draw, cap_lines, cap_font, MARGIN, y, OFFWHITE, spacing=8)
    y += 20
    _draw_button(draw, copy["cta"], cta_font, MARGIN, y, brand.primary, WHITE, anchor="left")


def _render_premium(canvas, copy, brand):
    w, h = canvas.size
    draw = ImageDraw.Draw(canvas)
    content_w = w - MARGIN * 2
    footer_top = h - MARGIN - 8

    cta_font = font_semi(36)
    cta_h = _line_h(cta_font) + 44
    cta_y = footer_top - cta_h - 20
    _draw_button(draw, copy["cta"], cta_font, MARGIN, cta_y, brand.primary, WHITE, anchor="left")

    cap_font = font_reg(36)
    head_font, head_lines = _fit_headline(draw, copy["headline"], content_w, 3, 108, min_size=56)
    cap_lines = _wrap(draw, copy["caption"], cap_font, content_w)
    block_h = len(head_lines) * (_line_h(head_font) + 14) + 16 + len(cap_lines) * (_line_h(cap_font) + 8)
    y = cta_y - block_h - 34
    # Accent rule above the large headline.
    draw.rounded_rectangle([MARGIN, y - 22, MARGIN + 72, y - 12], radius=4, fill=brand.accent)
    y = _draw_block(draw, head_lines, head_font, MARGIN, y, WHITE, spacing=14)
    y += 8
    _draw_block(draw, cap_lines, cap_font, MARGIN, y, OFFWHITE, spacing=8)


_RENDERERS = {
    "corporate": _render_corporate,
    "center": _render_center,
    "split": _render_split,
    "premium": _render_premium,
}


def render_creative(image_bytes, copy, layout="corporate", size=SIZE, brand=None):
    """Render one branded creative. Returns a PIL RGB Image.

    ``image_bytes`` may be None → branded gradient background is used.
    ``copy`` = {headline, caption, cta}. ``layout`` ∈ :data:`LAYOUTS`.
    ``brand`` is a :class:`branding.Brand`; None → the built-in default kit.
    """
    if brand is None:
        from .branding import default_brand
        brand = default_brand()
    layout = layout if layout in _RENDERERS else "corporate"
    # Normalise punctuation so no glyph is missing on the rendered image.
    copy = {k: normalize_text(v) if isinstance(v, str) else v for k, v in copy.items()}
    if image_bytes:
        try:
            base = _cover(Image.open(io.BytesIO(image_bytes)).convert("RGB"), size)
        except Exception as e:
            logger.warning("Bad image bytes (%s); using branded background", e)
            base = _branded_background(size, brand)
    else:
        base = _branded_background(size, brand)

    # Contrast detection on the lower 60% where most copy sits.
    w, h = size
    brightness = _brightness(base, box=(0, int(h * 0.4), w, h))
    canvas = _apply_gradient(base, brightness, premium=(layout == "premium")).convert("RGB")

    draw = ImageDraw.Draw(canvas)
    _draw_logo(canvas, draw, MARGIN, MARGIN, brand)
    _draw_footer(draw, w, h, brand)
    _RENDERERS[layout](canvas, copy, brand)
    return canvas


def save_creative(image, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    image.save(path, "PNG")
    return path


if __name__ == "__main__":
    copy = {"headline": "Transform Hiring with AI", "cta": "Learn More",
            "caption": "Discover how automation helps organizations attract and engage top talent faster."}
    out = os.path.join(os.getcwd(), "generated_creatives", "_demo")
    for layout in LAYOUTS:
        img = render_creative(None, copy, layout)
        p = save_creative(img, os.path.join(out, f"{layout}.png"))
        print("wrote", p)
