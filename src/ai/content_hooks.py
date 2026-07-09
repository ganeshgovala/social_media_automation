"""
LinkedIn Trending Content Hooks & Templates

Based on analysis of high-performing LinkedIn posts (2024-2025):
- Viral hooks that drive early engagement
- Content structure templates for algorithm optimization
- Trending content formats and patterns
"""

# Hook Templates - First 1-2 lines that grab attention
HOOK_TEMPLATES = [
    # Vulnerability/Authenticity hooks (highest engagement)
    "I made a mistake that cost my company ${amount}...",
    "I was wrong about {topic} for years...",
    "Three years ago, I couldn't afford {basic_thing}. Here's the story.",
    "This unpopular opinion got me fired...",

    # Contrarian hooks
    "Most people are doing {activity} wrong...",
    "Everything you know about {topic} is outdated...",
    "Why I stopped {common_practice} and my revenue doubled...",

    # Specificity hooks
    "Here's what {number} hours of testing revealed about {topic}...",
    "In {year}, I predicted {something}. Now I was proven wrong.",
    "The {unexpected_number} things nobody tells you about {topic}...",

    # Curiosity gap hooks
    "The secret to {desired_outcome} isn't what you think...",
    "There's an 80/20 rule for {topic}. Most miss #2...",
    "What if I told you {desirable_thing}?"
]

# Post Structure Templates for Algorithm Optimization
STRUCTURE_TEMPLATES = {
    "story_lesson": {
        "pattern": "hook → personal_story → lesson → action",
        "description": "Highest performing format - personal narrative drives connection"
    },
    "mistake_post": {
        "pattern": "hook → mistake → learning → advice → cta",
        "description": "Vulnerability + value = viral potential"
    },
    "trend_analysis": {
        "pattern": "hook → trend_context → implications → opportunities → cta",
        "description": "For news/trend based content"
    },
    "list_framework": {
        "pattern": "hook → item_1 → item_2 → item_3 → bonus_item → cta",
        "description": "Skimmable, high engagement"
    }
}

# High-engagement opening lines (extracted from viral posts)
HIGH_PERFORMANCE_OPENERS = [
    "I spent {time} researching {topic}. Here's what I found.",
    "Yesterday, something changed everything I thought I knew about {topic}.",
    "Stop doing {common_practice}. Start doing {better_alternative}.",
    "I've been tracking {topic} for {time}. The pattern is clear:",
    "Most {role}s won't admit this about {topic}...",
    "Here's a {percentage}% better way to approach {topic}.",
    "This {recent_event} reveals something about {topic} we all missed.",
    "I have {number} data points to back this up...",
]

# Trending Content Categories (for matching topics)
TREND_CATEGORIES = {
    "ai_ml": ["ai", "artificial intelligence", "machine learning", "llm", "gpt", "tech", "automation"],
    "business_growth": ["revenue", "growth", "$", "funding", "acquisition", "startup", "scale"],
    "career_advice": ["career", "job", "work", "hiring", "layoff", "promotion", "skill"],
    "productivity": ["productivity", "habit", "routine", "efficiency", "tool", "workflow"],
    "leadership": ["leadership", "team", "management", "culture", "ceo", "founder"]
}

# Engagement Multipliers (based on post characteristics)
ENGAGEMENT_MULTIPLIERS = {
    "has_question": 1.8,  # Posts with questions get 80% more comments
    "has_data_point": 1.5,  # Specific numbers increase trust
    "has_personal_story": 2.2,  # Personal stories drive 2x reactions
    "has_controversial_take": 2.5,  # Contrarian views spark discussion
    "has_actionable_takeaway": 1.7,  # Lists with actions get saves
    "under_90_seconds_read": 1.3,  # Skimmable = more completions
    "has_emoji": 1.1,  # 1 emoji per 100 words optimal
}

# Optimal Hashtag Patterns
HASHTAG_STRATEGIES = {
    "high_volume": ["#AI", "#Technology", "#Innovation"],  # Broad reach
    "niche_specific": ["#VoiceAI", "#ConversationalAI", "#VoiceAgents"],  # Targeted audience
    "trending_combo": ["#FutureOfWork", "#AIRevolution", "#TechTrends"],  # Trend + niche
}

# CTA Templates for maximum engagement
CTA_TEMPLATES = [
    "What's your experience with {topic}? Let me know below.",
    "Save this for when you need {benefit} later.",
    "Share this with someone who needs to hear about {topic}.",
    "What would you add to this list? Comment below.",
    "Agree or disagree? Let's discuss.",
]

def get_hook_template(hook_type="vulnerability"):
    """Return a random hook template based on type."""
    hooks_by_type = {
        "vulnerability": [h for h in HOOK_TEMPLATES if "mistake" in h.lower() or "wrong" in h.lower()],
        "contrarian": [h for h in HOOK_TEMPLATES if "most" in h.lower() or "wrong" in h.lower()],
        "specificity": [h for h in HOOK_TEMPLATES if "number" in h.lower() or "amount" in h.lower()],
        "curiosity": [h for h in HOOK_TEMPLATES if "secret" in h.lower() or "tell" in h.lower()],
    }
    import random
    return random.choice(hooks_by_type.get(hook_type, HOOK_TEMPLATES))

def get_structure_template(template_name="story_lesson"):
    """Return a structure template for the post."""
    return STRUCTURE_TEMPLATES.get(template_name, STRUCTURE_TEMPLATES["story_lesson"])