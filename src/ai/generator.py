import logging
import os
import re
import json
import random
from openai import OpenAI
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv()

# Initialize OpenAI client pointing to OpenRouter
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY", "dummy_key_for_testing"),
)

# Primary model: an instruction-following (non-reasoning) model that returns the
# finished post directly. The previous Nemotron model is a reasoning model that
# leaked its chain-of-thought instead of the post, so it's only a last resort.
MODEL = os.getenv("LLM_MODEL", "google/gemma-4-31b-it:free")
# Tried in order on failure (free-tier models are frequently rate-limited / 429).
FALLBACK_MODELS = [
    "openai/gpt-oss-120b:free",
    "qwen/qwen3-next-80b-a3b-instruct:free",
    "nousresearch/hermes-3-llama-3.1-405b:free",
    "nvidia/nemotron-3-super-120b-a12b:free",
]

_MODEL_KEY = "_active_model"
_runtime_model: str | None = None


def _load_persisted_model():
    """Load active model from MongoDB (shared across all workers/containers)."""
    global _runtime_model
    try:
        from src.database.db import get_database
        doc = get_database()["ai_insights"].find_one({"key": _MODEL_KEY})
        if doc:
            _runtime_model = doc.get("value")
    except Exception:
        pass  # DB unavailable at import time — fall back to env/default


def _save_persisted_model(model_id: str):
    """Persist active model to MongoDB so all processes stay in sync."""
    try:
        from datetime import datetime
        from src.database.db import get_database
        get_database()["ai_insights"].update_one(
            {"key": _MODEL_KEY},
            {"$set": {"key": _MODEL_KEY, "value": model_id, "updated_at": datetime.utcnow()}},
            upsert=True,
        )
    except Exception as exc:
        logger.warning("Could not persist model setting: %s", exc)


def get_current_model() -> str:
    return _runtime_model or os.getenv("LLM_MODEL", "google/gemma-4-31b-it:free")


def set_current_model(model_id: str):
    global _runtime_model
    _runtime_model = model_id
    _save_persisted_model(model_id)


_load_persisted_model()


def _usable_content(response):
    """Return the message content if the response actually has text, else None."""
    try:
        if response and response.choices:
            content = response.choices[0].message.content
            if content and content.strip():
                return content
    except (AttributeError, IndexError, TypeError):
        pass
    return None


def chat_completion(messages, **kwargs):
    """Call the LLM, falling back through models until one returns real content.

    Free-tier models are frequently rate-limited (429) or occasionally return an
    empty/None body; both are treated as failures so the next model is tried.
    Returns the OpenAI response object. Raises the last error only if every
    model fails to produce content.
    """
    last_error = None
    for model in [get_current_model(), *FALLBACK_MODELS]:
        try:
            response = client.chat.completions.create(model=model, messages=messages, **kwargs)
            if _usable_content(response) is not None:
                return response
            last_error = RuntimeError(f"{model} returned no content")
            logger.warning("model '%s' returned empty content; trying next", model)
        except Exception as e:  # noqa: BLE001 — try the next model
            last_error = e
            logger.warning("model '%s' failed (%s); trying next", model, str(e)[:80])
    raise last_error if last_error else RuntimeError("All models failed")

# Import trending content hooks and templates
try:
    from .content_hooks import (
        HOOK_TEMPLATES, STRUCTURE_TEMPLATES, HIGH_PERFORMANCE_OPENERS,
        TREND_CATEGORIES, ENGAGEMENT_MULTIPLIERS, HASHTAG_STRATEGIES,
        CTA_TEMPLATES, get_hook_template, get_structure_template
    )
except ImportError:
    # Fallback if content_hooks not available
    HOOK_TEMPLATES = []
    STRUCTURE_TEMPLATES = {"story_lesson": {"pattern": "hook → story → lesson"}}

def evaluate_trend_relevance(trend_title, core_service="AI Voice Agents"):
    """
    Evaluates if a trending topic can be logically connected to the core service.
    Returns a score (0-10) and a brief reasoning.
    """
    prompt = f"""
    You are an expert tech marketing strategist. 
    Evaluate how relevant or easily connectable the following trending news topic is to our core service: "{core_service}".
    
    Trending Topic: "{trend_title}"
    
    Output JSON exactly in this format:
    {{
        "relevance_score": <int 0-10>,
        "reasoning": "<string why it is or isn't connectable>"
    }}
    """
    try:
        response = chat_completion(
            [
                {"role": "system", "content": "You are a helpful JSON-producing marketing assistant."},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.3,
        )
        content = response.choices[0].message.content
        return json.loads(content)
    except Exception as e:
        logger.error("Error evaluating trend '%s': %s", trend_title, e)
        return {"relevance_score": 0, "reasoning": "Error during evaluation"}

def categorize_trend(trend_title):
    """Categorize a trend to match appropriate hook templates."""
    trend_lower = trend_title.lower()
    for category, keywords in TREND_CATEGORIES.items():
        if any(kw in trend_lower for kw in keywords):
            return category
    return "general"

def get_optimal_hook_for_trend(trend_title):
    """Select the best performing hook template based on trend category."""
    category = categorize_trend(trend_title)

    hook_mapping = {
        "ai_ml": "curiosity",
        "business_growth": "specificity",
        "career_advice": "vulnerability",
        "productivity": "contrarian",
        "leadership": "contrarian",
        "general": "vulnerability"
    }

    hook_type = hook_mapping.get(category, "vulnerability")
    return get_hook_template(hook_type), category

def build_learning_block(trend_title, use_learning=True):
    """Build the 'Audience Insights' + retrieved-articles prompt block.

    Isolated + fully guarded so a learning/DB failure never blocks generation.
    """
    if not use_learning:
        return ""
    try:
        from .context_builder import build_generation_context, render_context_prompt
        return render_context_prompt(build_generation_context(topic=trend_title))
    except Exception as e:
        logger.warning("learning context unavailable: %s", e)
        return ""


def clean_post_output(text):
    """Strip any stray reasoning / labels / fences a model may leak.

    Safety net for models that ignore "output only the post". If the model dumped
    a planning preamble, we drop obvious meta lines; if it used an explicit
    "final post" marker, we keep only what follows it.
    """
    if not text:
        return ""
    text = text.strip()
    # Remove code fences.
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z]*\n?|\n?```$", "", text).strip()
    # If the model announced the final post, keep only what's after the marker.
    markers = ["output exactly:", "final post:", "here is the post:", "here's the post:",
               "post:\n"]
    low = text.lower()
    for mk in markers:
        idx = low.rfind(mk)
        if idx != -1:
            text = text[idx + len(mk):].strip()
            low = text.lower()
    # Drop leading reasoning/meta lines (planning chatter).
    meta_starts = ("we need", "we have", "let's", "let us", "i need to", "first,", "okay",
                   "sure,", "structure:", "now ", "count:", "check ", "make sure", "note:",
                   "alternatively", "paragraph ", "heading:", "body:", "hashtags:", "good.",
                   "the user", "i'll ", "i will ")
    lines = text.splitlines()
    while lines and (not lines[0].strip() or lines[0].strip().lower().startswith(meta_starts)):
        lines.pop(0)
    text = "\n".join(lines).strip()
    # Strip wrapping quotes.
    if len(text) >= 2 and text[0] in "\"'" and text[-1] in "\"'":
        text = text[1:-1].strip()
    return text


def generate_linkedin_post(trend_title, core_service="AI Voice Agents", use_hooks=True,
                           use_learning=True):
    """
    Generates a structured LinkedIn post connecting the trend to the core service.
    Uses trending content hooks and algorithm-optimized structure.

    When ``use_learning`` is True (default), the post is grounded in the
    account's own performance history + retrieved trend articles via the
    Generation Context Builder — making generation data-driven and
    self-improving rather than relying solely on the LLM's pretrained knowledge.

    The output is shaped as: a catchy heading, 2-3 short body paragraphs, and a
    line of relevant hashtags.
    """
    # Get optimal hook and structure based on trend
    optimal_hook, category = get_optimal_hook_for_trend(trend_title)
    structure = get_structure_template("trend_analysis")

    # Select appropriate hashtags
    hashtag_strategy = "niche_specific" if category == "ai_ml" else "trending_combo"
    hashtags = HASHTAG_STRATEGIES.get(hashtag_strategy, HASHTAG_STRATEGIES["high_volume"])

    prompt = f"""Write a LinkedIn post about this exact topic:

TOPIC: "{trend_title}"

Every line must be specifically about "{trend_title}". Write the post itself — do
NOT write about LinkedIn, social media, or how to write a post.

Shape:
- Line 1: a scroll-stopping hook headline, 6-12 words, no label. Hook angle to adapt: "{optimal_hook}".
- Then 2-4 short paragraphs (1-3 sentences each): a specific insight about {trend_title},
  at least one concrete number/data point, and a forward-looking observation.
- End with a question that invites comments.
- Final line: 3-5 relevant hashtags like #Example (mix niche + broad).

Style: confident, professional, specific. At most 1 emoji. No marketing fluff,
no generic filler.

OUTPUT RULES (critical):
- Respond with ONLY the finished post text, ready to publish.
- Do NOT show any reasoning, planning, word counts, or commentary.
- Do NOT include labels ("Heading:", "Body:", "Output:") or wrap text in quotes/markdown.
- Do NOT mention any company, product, or service."""

    # Prepend learned, account-specific guidance + retrieved facts (Phase 5/6).
    learning_block = build_learning_block(trend_title, use_learning=use_learning)
    if learning_block:
        prompt = f"{learning_block}\n\n--- TASK ---\n{prompt}"

    try:
        response = chat_completion(
            [
                {"role": "system", "content": "You are an expert LinkedIn copywriter. You reply with ONLY the finished post — never your reasoning, planning, or any commentary."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            max_tokens=600,
        )
        return clean_post_output(response.choices[0].message.content)
    except Exception as e:
        logger.error("Error generating post for '%s': %s", trend_title, e)
        return ""

if __name__ == "__main__":
    trend = "Alphabet plans to raise $80B to pay for AI buildout"
    print(f"Evaluating: {trend}")
    eval_result = evaluate_trend_relevance(trend)
    print("Evaluation:", eval_result)
    
    if eval_result.get("relevance_score", 0) > 5:
        print("\nGenerating Post:")
        post = generate_linkedin_post(trend)
        print(post)
