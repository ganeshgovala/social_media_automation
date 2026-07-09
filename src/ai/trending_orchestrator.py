"""
Trending-Aware Content Orchestrator

Analyzes trending content and generates LinkedIn posts optimized for:
1. Current trending topics and patterns
2. LinkedIn algorithm hooks and engagement formulas
3. Content structure that drives viral distribution
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from src.trends.fetcher import get_trending_insights, fetch_techcrunch_trends
from src.ai.generator import generate_linkedin_post, evaluate_trend_relevance, categorize_trend
from src.ai.content_hooks import (
    HOOK_TEMPLATES, STRUCTURE_TEMPLATES, HIGH_PERFORMANCE_OPENERS,
    TREND_CATEGORIES, ENGAGEMENT_MULTIPLIERS
)

import random
from datetime import datetime


def score_trend_virality(trend_title):
    """Score how viral-worthy a trend is based on hook potential and engagement factors."""
    score = 0
    hooks_matched = []

    # Check for high-engagement hook patterns
    for hook in HOOK_TEMPLATES:
        if any(word in trend_title.lower() for word in hook.lower().split() if len(word) > 3):
            score += 2
            hooks_matched.append(hook[:30])

    # Check for specificity (numbers, $ amounts)
    if any(c.isdigit() for c in trend_title) or '$' in trend_title:
        score += 3

    # Check for AI/business relevance (highest engagement on LinkedIn)
    if any(kw in trend_title.lower() for kw in ['ai', 'artificial', 'automation', 'revenue', 'funding']):
        score += 2

    # Check for contrarian potential
    if any(word in trend_title.lower() for word in ['wrong', 'mistake', 'cost', 'failed']):
        score += 2

    return {"score": score, "hooks_matched": hooks_matched, "category": categorize_trend(trend_title)}


def select_best_trends(trends, top_n=3):
    """Select the most viral-worthy trends based on scoring."""
    scored = [(t, score_trend_virality(t)) for t in trends]
    scored.sort(key=lambda x: x[1]["score"], reverse=True)
    return scored[:top_n]


def generate_algorithm_optimized_post(trend_title, core_service="AI Voice Agents"):
    """
    Generate a post using trending-optimized prompts.
    """
    virality_score = score_trend_virality(trend_title)

    # Select hook type based on category
    hook_type_map = {
        "ai_ml": "curiosity",
        "business_growth": "specificity",
        "career_advice": "vulnerability",
        "general": "vulnerability"
    }

    hook_type = hook_type_map.get(virality_score["category"], "vulnerability")

    return generate_linkedin_post(trend_title, core_service, use_hooks=True)


def generate_trending_report():
    """Generate a full report of trending insights and optimized post suggestions."""
    insights = get_trending_insights()
    trends = insights["raw_trends"]
    patterns = insights["patterns"]

    report = {
        "generated_at": datetime.now().isoformat(),
        "trending_sources": ["TechCrunch", "Reddit ML"],
        "top_trends": [],
        "post_suggestions": [],
        "algorithm_tips": [
            "Posts with questions get 2x comments",
            "AI + Business topics = highest reach",
            "Hook within first 3 words for stop-the-scroll effect",
            "Include specific numbers for 1.5x saves",
            "End with CTA for engagement boost"
        ]
    }

    best_trends = select_best_trends(trends)

    for trend, score_info in best_trends:
        report["top_trends"].append({
            "trend": trend,
            "virality_score": score_info["score"],
            "category": score_info["category"]
        })

        post = generate_algorithm_optimized_post(trend)
        report["post_suggestions"].append({
            "trend": trend,
            "post": post,
            "estimated_hooks": score_info["hooks_matched"][:2]
        })

    return report


if __name__ == "__main__":
    print("Fetching trending insights...")
    report = generate_trending_report()
    print(f"\nTop trends for {datetime.now().strftime('%Y-%m-%d')}:")
    for t in report["top_trends"]:
        print(f"  - {t['trend']} (Score: {t['virality_score']}, Category: {t['category']})")

    print("\nGenerated posts:")
    for p in report["post_suggestions"]:
        print(f"\n--- For: {p['trend']} ---")
        print(p['post'][:200] + "..." if len(p['post']) > 200 else p['post'])
        print(f"Hooks used: {p['estimated_hooks']}")
