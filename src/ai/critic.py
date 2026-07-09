"""
AI Critic + Rewriter (Phases 7 & 8).

* ``review_post(content)`` — scores a draft (hook / clarity / engagement /
  virality / overall, 0-10) and returns concrete recommendations.
* ``improve_post(content, critic_feedback)`` — rewrites the draft applying the
  feedback.
* ``generate_improved_post(topic)`` — the full Writer → Critic → Rewriter loop,
  returning both versions with their scores; keeps whichever scores higher.

Per the chosen policy, the loop is **on-demand** (the dashboard "Generate" path
and explicit calls). Bulk/worker generation stays single-pass with learned
context only, to control token cost. All LLM calls degrade gracefully: a failed
critic returns a neutral heuristic score so the pipeline never hard-fails.
"""

import json
import logging
import re

from .generator import chat_completion, generate_linkedin_post, clean_post_output

logger = logging.getLogger(__name__)

SCORE_KEYS = ["hook_score", "clarity_score", "engagement_score", "virality_score"]


def _heuristic_review(content):
    """Cheap deterministic fallback when the LLM critic is unavailable."""
    text = (content or "").strip()
    words = len(re.findall(r"\b\w+\b", text))
    has_q = "?" in text
    has_num = bool(re.search(r"\d", text))
    first_line = text.splitlines()[0] if text else ""
    hook = 7 if 0 < len(first_line) <= 90 else 5
    engagement = 7 if has_q else 5
    virality = 7 if has_num else 5
    clarity = 7 if 60 <= words <= 320 else 5
    overall = round((hook + clarity + engagement + virality) / 4, 1)
    recs = []
    if not has_q:
        recs.append("Add a question CTA to spark comments.")
    if not has_num:
        recs.append("Include a concrete number or data point for credibility.")
    if len(first_line) > 90:
        recs.append("Tighten the opening hook to a single punchy line.")
    return {
        "hook_score": hook, "clarity_score": clarity, "engagement_score": engagement,
        "virality_score": virality, "overall_score": overall,
        "recommendations": recs or ["Solid draft; minor polish only."],
        "source": "heuristic",
    }


def review_post(content):
    """Score a post and return recommendations. Falls back to a heuristic."""
    prompt = f"""You are a ruthless LinkedIn content critic. Score the post below on a 0-10 scale.

Return STRICT JSON only:
{{
  "hook_score": <0-10>,
  "clarity_score": <0-10>,
  "engagement_score": <0-10>,
  "virality_score": <0-10>,
  "overall_score": <0-10 float>,
  "recommendations": ["short, specific, actionable", ...]
}}

Judge: hook strength (first line), clarity/skimmability, comment-driving power,
and shareability. Be critical — most posts are 5-7. Recommendations must be
concrete (e.g. "Opening paragraph is too long", "CTA is weak").

POST:
\"\"\"
{content}
\"\"\"
"""
    try:
        response = chat_completion(
            [
                {"role": "system", "content": "You are a strict, concise content critic that outputs only JSON."},
                {"role": "user", "content": prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
        data = json.loads(response.choices[0].message.content)
        # Normalise / clamp.
        for k in SCORE_KEYS:
            data[k] = max(0, min(10, float(data.get(k, 5))))
        if "overall_score" not in data:
            data["overall_score"] = round(sum(data[k] for k in SCORE_KEYS) / 4, 1)
        else:
            data["overall_score"] = max(0, min(10, float(data["overall_score"])))
        data.setdefault("recommendations", [])
        data["source"] = "llm"
        return data
    except Exception as e:
        logger.warning("LLM critic failed, using heuristic: %s", e)
        return _heuristic_review(content)


def improve_post(content, critic_feedback=None):
    """Rewrite ``content`` applying the critic's recommendations."""
    if critic_feedback is None:
        critic_feedback = review_post(content)
    recs = critic_feedback.get("recommendations", [])
    rec_text = "\n".join(f"- {r}" for r in recs) or "- Sharpen the hook and CTA."

    prompt = f"""Rewrite the LinkedIn post below to fix these specific weaknesses while
keeping its core message and voice:

{rec_text}

Rules:
- Keep the heading → body → hashtags structure.
- Stronger first-line hook, tighter paragraphs, a clear comment-driving CTA.
- Output ONLY the rewritten post text. No labels, notes, or quotes.

ORIGINAL POST:
\"\"\"
{content}
\"\"\"
"""
    try:
        response = chat_completion(
            [
                {"role": "system", "content": "You are an expert LinkedIn copywriter who rewrites posts to maximise engagement. Reply with ONLY the rewritten post — no reasoning or commentary."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.6,
            max_tokens=600,
        )
        return clean_post_output(response.choices[0].message.content)
    except Exception as e:
        logger.warning("Rewriter failed, returning original: %s", e)
        return content


def generate_improved_post(trend_title, core_service="AI Voice Agents", max_rewrites=1):
    """Writer → Critic → Rewriter loop. Returns both versions + scores.

    Keeps the highest-scoring version as ``final_content``.
    """
    original = generate_linkedin_post(trend_title, core_service=core_service, use_learning=True)
    if not original:
        return {"final_content": "", "original_content": "", "original_score": 0,
                "final_score": 0, "critic_feedback": {}, "rewrites": 0}

    original_review = review_post(original)
    best_content = original
    best_score = original_review["overall_score"]
    last_review = original_review

    for _ in range(max_rewrites):
        candidate = improve_post(best_content, last_review)
        candidate_review = review_post(candidate)
        last_review = candidate_review
        if candidate_review["overall_score"] >= best_score:
            best_content, best_score = candidate, candidate_review["overall_score"]
        else:
            break  # rewriting made it worse — stop

    return {
        "original_content": original,
        "final_content": best_content,
        "original_score": original_review["overall_score"],
        "final_score": best_score,
        "critic_feedback": original_review,
        "final_feedback": last_review,
        "rewrites": max_rewrites,
        "improved": best_content != original,
    }


if __name__ == "__main__":
    result = generate_improved_post("AI agents are changing how teams work")
    print("Original score:", result["original_score"], "→ Final score:", result["final_score"])
    print(result["final_content"])
