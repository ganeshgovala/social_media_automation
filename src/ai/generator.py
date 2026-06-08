import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

# Initialize OpenAI client pointing to OpenRouter
client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY", "dummy_key_for_testing"),
)

MODEL = "nvidia/nemotron-3-super-120b-a12b:free"  # Updated free model for testing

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
        response = client.chat.completions.create(
            model=MODEL,
            response_format={ "type": "json_object" },
            messages=[
                {"role": "system", "content": "You are a helpful JSON-producing marketing assistant."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.3
        )
        print(response)
        content = response.choices[0].message.content
        return json.loads(content)
    except Exception as e:
        print(f"Error evaluating trend '{trend_title}': {e}")
        return {"relevance_score": 0, "reasoning": "Error during evaluation"}

def generate_linkedin_post(trend_title, core_service="AI Voice Agents"):
    """
    Generates a structured LinkedIn post connecting the trend to the core service.
    The output is shaped as: a catchy heading, 2-3 short body paragraphs, and a
    line of relevant hashtags.
    """
    prompt = f"""
    You are an expert LinkedIn copywriter who writes scroll-stopping posts.

    Write a LinkedIn post about the following topic:

    "{trend_title}"

    Your goal is to create an engaging, insightful, and shareable post that helps professionals understand the significance, impact, or implications of the topic.

    Structure the post in EXACTLY three parts, in this order:

    1. CATCHY HEADING

    * A single punchy line (6–10 words).
    * Designed to immediately capture attention and encourage further reading.
    * Do NOT prefix it with labels such as "Heading:".

    2. BODY

    * 2 to 4 short, skimmable paragraphs (1–3 sentences each).
    * Explain why the topic matters, what is changing, and what professionals, businesses, or individuals should pay attention to.
    * Include a unique insight, perspective, observation, or takeaway rather than simply summarizing the news.
    * Use a confident, professional, forward-looking tone.
    * One or two tasteful emojis are allowed if they fit naturally.
    * Avoid excessive hype, clickbait, or generic statements.

    3. HASHTAGS

    * A final line containing 3 to 5 highly relevant hashtags related to the topic.

    Formatting rules (follow precisely):

    * First line: the heading only.
    * Then one blank line.
    * Then the body paragraphs (paragraphs separated by blank lines).
    * Then one blank line.
    * Then all hashtags together on a single final line.
    * Output ONLY the post text.
    * Do NOT include labels, explanations, introductions, notes, quotation marks, or markdown formatting.
    * Do NOT reference any company, product, service, or offering unless explicitly mentioned in the topic.

    """
    try:
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": "You are an expert social media copywriter."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        print(f"Error generating post for '{trend_title}': {e}")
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
