"""
Creative copy generation.

A dedicated LLM prompt (separate from the post-body generator) that turns a
topic — or the already-generated post content — into short, on-image copy:

    {"headline": "...", "caption": "...", "cta": "...", "image_query": "..."}

Constraints (headline 3-8 words, caption 15-30 words, CTA 2-5 words, no emojis,
professional, concise enough to fit on an image) are enforced both in the prompt
and by a post-processing clamp, so downstream rendering always gets usable text
even if the model drifts. Falls back to a deterministic template if the LLM is
unavailable.
"""

import json
import logging
import re

from ..ai.generator import chat_completion

logger = logging.getLogger(__name__)

_EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF\U00002190-\U000021FF\U00002B00-\U00002BFF️]",
    flags=re.UNICODE)


def _strip_emoji(text):
    return _EMOJI_RE.sub("", text or "").strip()


def _clamp_words(text, lo, hi):
    """Trim text to at most ``hi`` words (keeps at least what's there if < lo)."""
    words = (text or "").split()
    if len(words) > hi:
        words = words[:hi]
    return " ".join(words).strip()


def _sanitize(data, topic):
    """Enforce length rules + strip emojis; fill any missing field."""
    headline = _clamp_words(_strip_emoji(data.get("headline", "")), 3, 8) or topic.title()[:60]
    caption = _strip_emoji(data.get("caption", "")) or f"A closer look at {topic}."
    caption = _clamp_words(caption, 15, 30)
    cta = _clamp_words(_strip_emoji(data.get("cta", "")), 2, 5) or "Learn More"
    image_query = _strip_emoji(data.get("image_query", "")) or f"professional {topic}"
    # Image queries work best as a few concrete visual nouns.
    image_query = " ".join(image_query.split()[:6])
    return {"headline": headline, "caption": caption, "cta": cta, "image_query": image_query}


def _fallback(topic):
    return _sanitize({
        "headline": topic,
        "caption": f"Practical insights on {topic} for forward-thinking professionals and teams.",
        "cta": "Learn More",
        "image_query": f"professional {topic} business",
    }, topic)


def generate_creative_content(topic, post_content=None):
    """Return on-image copy for ``topic`` (optionally informed by post_content)."""
    context = f'\n\nThe LinkedIn post it accompanies:\n"""\n{post_content[:1200]}\n"""' if post_content else ""
    prompt = f"""You write concise, professional copy for a branded LinkedIn marketing image.

Topic: "{topic}"{context}

Return STRICT JSON only, no prose:
{{
  "headline": "3-8 words, bold and clear",
  "caption": "15-30 words, supporting line",
  "cta": "2-5 words, action phrase",
  "image_query": "highly visual stock-photo search query (concrete nouns, a scene)"
}}

Rules:
- Professional tone for a LinkedIn audience.
- NO emojis. No hashtags. Avoid hype/marketing fluff ("revolutionary", "game-changing").
- Keep text short enough to fit on an image.
- image_query must describe a real, photographable scene (e.g. "professional recruitment technology team").
"""
    try:
        response = chat_completion(
            [
                {"role": "system", "content": "You output only valid JSON for ad creatives."},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.6,
        )
        data = json.loads(response.choices[0].message.content)
        return _sanitize(data, topic)
    except Exception as e:
        logger.warning("Creative copy LLM failed, using fallback: %s", e)
        return _fallback(topic)


if __name__ == "__main__":
    print(json.dumps(generate_creative_content("AI in recruitment"), indent=2))
