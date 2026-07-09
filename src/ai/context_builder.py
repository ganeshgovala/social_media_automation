"""
Generation Context Builder.

Assembles everything the self-improving generator needs into one structured
object: best-performing hooks / CTAs / lengths, top post examples, AI insights,
audience signals from comments, and topic-relevant retrieved articles.

``build_generation_context(topic=...)`` is the single call the generator makes
before writing a post.
"""

import logging

from ..database.db import get_database
from ..services import performance_learning as pl
from ..services.comment_insights import get_comment_insights
from ..ai.insights_engine import get_insights
from ..knowledge.retriever import retrieve_relevant_articles
from ..knowledge.best_practices import get_active_playbook, research_topic_keywords
from ..services.content_features import LENGTH_BUCKET_RANGES

logger = logging.getLogger(__name__)

TOP_EXAMPLE_COUNT = 3


def _first_value(ranked_list):
    """Return the top-ranked value from a performance_learning result list."""
    return ranked_list[0]["value"] if ranked_list else None


def _first_avg(ranked_list):
    return ranked_list[0]["avg"] if ranked_list else None


def build_generation_context(topic=None, db=None, example_count=TOP_EXAMPLE_COUNT):
    """Return the structured learning context for content generation.

    Degrades gracefully: with little/no history, fields are None/empty and
    the generator falls back to its base behaviour.
    """
    db = db or get_database()
    try:
        hooks = pl.get_best_hooks(db)
        ctas = pl.get_best_ctas(db)
        lengths = pl.get_best_content_lengths(db)
        top_posts = pl.get_top_performing_posts(db, metric="engagement_rate", limit=example_count)
        comment_signals = get_comment_insights(db)
        insights = get_insights(db)
        posting_times = insights.get("best_posting_times") or []
        categories = insights.get("best_categories") or []

        best_length = _first_value(lengths)
        articles = retrieve_relevant_articles(db, topic) if topic else []

        best_practices = get_active_playbook(db)
        trending_keywords = research_topic_keywords(topic) if topic else []

        # Build top examples: look up full post docs for content + features
        top_examples = []
        for entry in top_posts:
            post = db["posts"].find_one({"id": entry.get("post_id")})
            if not post:
                continue
            feat = post.get("content_feature") or {}
            top_examples.append({
                "content": post.get("content", ""),
                "hook_type": feat.get("hook_type"),
                "cta_type": feat.get("cta_type"),
                "engagement_rate": entry.get("engagement_rate"),
            })

        return {
            "topic": topic,
            "has_history": bool(top_posts),
            "best_practices": best_practices,
            "trending_keywords": trending_keywords,
            "sample_size": sum(r.get("sample_size", 0) for r in hooks),
            "best_hook": _first_value(hooks),
            "best_hook_engagement_rate": _first_avg(hooks),
            "best_cta": _first_value(ctas),
            "best_cta_engagement_rate": _first_avg(ctas),
            "best_length": best_length,
            "best_length_range": LENGTH_BUCKET_RANGES.get(best_length) if best_length else None,
            "best_time": posting_times[0]["hour"] if posting_times else None,
            "best_category": categories[0]["category"] if categories else None,
            "top_examples": top_examples,
            "ai_insights": list(insights.values()),
            "comment_signals": comment_signals,
            "retrieved_articles": articles,
            "breakdowns": {
                "hooks": hooks,
                "ctas": ctas,
                "lengths": lengths,
                "times": posting_times,
                "categories": categories,
            },
        }
    except Exception:
        logger.exception("build_generation_context failed; returning empty context")
        return {
            "topic": topic,
            "has_history": False,
            "best_practices": None,
            "trending_keywords": [],
            "top_examples": [],
            "ai_insights": [],
            "comment_signals": {},
            "retrieved_articles": [],
        }


def _render_best_practices(context):
    pb = context.get("best_practices") or {}
    topic_kws = context.get("trending_keywords") or []
    lines = []

    if pb:
        lines.append("LinkedIn Best Practices (from current web research — apply these):")
        if pb.get("hooks"):
            lines.append("- Current high-performing hooks: " + "; ".join(pb["hooks"][:4]))
        if pb.get("structures"):
            lines.append("- Trending post structures: " + "; ".join(pb["structures"][:3]))
        if pb.get("formatting"):
            lines.append("- Formatting that works now: " + "; ".join(pb["formatting"][:4]))
        if pb.get("ideal_length"):
            lines.append(f"- Ideal length: {pb['ideal_length']}")
        if pb.get("hashtag_norms"):
            lines.append(f"- Hashtags: {pb['hashtag_norms']}")
        if pb.get("engagement_tips"):
            lines.append("- Engagement tactics: " + "; ".join(pb["engagement_tips"][:4]))
        if pb.get("trending_keywords"):
            lines.append("- Generally trending keywords on LinkedIn: "
                         + ", ".join(pb["trending_keywords"][:6]))

    if topic_kws:
        lines.append("- Trending keywords for this topic (weave in naturally where relevant): "
                     + ", ".join(topic_kws[:8]))

    return "\n".join(lines)


def render_context_prompt(context):
    """Turn a context object into the prompt block prepended to generation."""
    if not context:
        return ""

    sections = []

    bp_block = _render_best_practices(context)
    if bp_block:
        sections.append(bp_block)

    if context.get("has_history"):
        lines = ["Audience Insights (learned from this account's own performance):"]

        if context.get("best_hook"):
            er = context.get("best_hook_engagement_rate")
            lines.append(f"- {context['best_hook'].replace('_', ' ').title()} hooks perform best"
                         + (f" (avg engagement rate {er:.1%})." if er is not None else "."))
        if context.get("best_cta") and context["best_cta"] != "none":
            er = context.get("best_cta_engagement_rate")
            lines.append(f"- '{context['best_cta'].replace('_', ' ')}' CTAs perform best"
                         + (f" (avg engagement rate {er:.1%})." if er is not None else "."))
        if context.get("best_length_range"):
            lines.append(f"- Best-performing length: {context['best_length_range']}.")
        if context.get("best_time") is not None:
            lines.append(f"- Best posting window: hour {context['best_time']}:00 UTC.")
        if context.get("best_category"):
            lines.append(f"- Best-performing topic area: {context['best_category'].replace('_', ' ')}.")

        cs = context.get("comment_signals") or {}
        if cs.get("sample_questions"):
            lines.append("- Audience frequently asks: " + "; ".join(cs["sample_questions"][:3]))

        examples = context.get("top_examples") or []
        if examples:
            lines.append("\nTop Performing Examples (emulate the style, do NOT copy):")
            for i, ex in enumerate(examples, 1):
                snippet = (ex["content"] or "").strip().replace("\n", " ")
                snippet = snippet[:280] + ("…" if len(snippet) > 280 else "")
                hook = ex.get("hook_type") or "unknown"
                cta = ex.get("cta_type") or "unknown"
                lines.append(f"<Example {i} — hook: {hook}, cta: {cta}>\n{snippet}")

        sections.append("\n".join(lines))

    articles = context.get("retrieved_articles") or []
    if articles:
        from ..knowledge.retriever import format_articles_for_prompt
        sections.append(format_articles_for_prompt(articles))

    if not sections:
        return ""

    sections.append("Generate a new, original LinkedIn post that applies these successful "
                    "patterns and current best practices while remaining fresh and authentic.")
    return "\n\n".join(sections)


if __name__ == "__main__":
    import json
    ctx = build_generation_context(topic="AI agents")
    print(json.dumps({k: v for k, v in ctx.items() if k != "breakdowns"}, indent=2, default=str))
