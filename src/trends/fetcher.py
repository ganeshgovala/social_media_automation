import os
import requests
import xml.etree.ElementTree as ET
import logging
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

def fetch_trending_topics():
    """Fetch trending topics from Tech News RSS as a robust fallback."""
    try:
        # Using TechCrunch RSS as a source for tech/AI related trending topics
        url = "https://techcrunch.com/feed/"
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        root = ET.fromstring(response.content)
        trends = []
        for item in root.findall('.//item'):
            title = item.find('title')
            if title is not None and title.text:
                trends.append(title.text)
                
        return trends[:10]
    except Exception as e:
        logger.error(f"Error fetching RSS: {e}")
        return []

def get_combined_trends():
    """Aggregate trends from multiple sources."""
    trends = []
    
    # 1. RSS Feed (Robust alternative to Google Trends 404s)
    rss_trends = fetch_trending_topics()
    if rss_trends:
        trends.extend(rss_trends)
        
    # Remove duplicates
    trends = list(dict.fromkeys(trends))
    return trends

if __name__ == "__main__":
    t = get_combined_trends()
    print("Fetched Trends:", t)
