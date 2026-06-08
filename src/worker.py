import sys
import os
import time
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

# Add parent directory to Python path to enable relative imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.db import SessionLocal
from src.database.models import Post, Account, PostStatus
from src.trends.fetcher import get_combined_trends
from src.ai.generator import evaluate_trend_relevance, generate_linkedin_post
from src.publisher.linkedin import LinkedInPublisher

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def generate_drafts_job():
    """Fetches trends, evaluates them, and generates DB drafts for the dashboard."""
    logger.info("Starting generate_drafts_job...")
    db = SessionLocal()
    try:
        trends = get_combined_trends()
        if not trends:
            logger.info("No trends found.")
            return

        for trend in trends[:5]:  # Limit to top 5 to save API costs
            # Check if we already processed this trend to avoid duplicates
            existing = db.query(Post).filter(Post.topic == trend).first()
            if existing:
                continue

            logger.info(f"Evaluating trend: {trend}")
            eval_result = evaluate_trend_relevance(trend)
            score = eval_result.get("relevance_score", 0)

            logger.info(f"Trend '{trend}' evaluated with score: {score}. Generating draft...")
            content = generate_linkedin_post(trend)
            
            if content:
                final_content = f"[AI Relevance Score: {score}/10]\n\n{content}"
                new_post = Post(
                    topic=trend,
                    content=final_content,
                    status=PostStatus.DRAFT.value
                )
                db.add(new_post)
                db.commit()
                logger.info(f"Draft saved for topic: {trend}")
                
    except Exception as e:
        logger.error(f"Error in generate_drafts_job: {e}")
    finally:
        db.close()
        logger.info("Finished generate_drafts_job.")

def publish_scheduled_posts_job():
    """Checks the database for approved posts that are due to be published."""
    logger.info("Running publish_scheduled_posts_job...")
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        # Find approved posts where scheduled_time is less than or equal to current time
        due_posts = db.query(Post).filter(
            Post.status == PostStatus.APPROVED.value,
            Post.scheduled_time <= now
        ).all()

        if not due_posts:
            return

        # Get first active LinkedIn account
        account = db.query(Account).filter(Account.platform == 'LinkedIn', Account.is_active == 1).first()
        if not account:
            logger.error("No active LinkedIn account found. Cannot publish.")
            return
            
        publisher = LinkedInPublisher(account.access_token, account.platform_user_id)

        for post in due_posts:
            logger.info(f"Publishing post ID {post.id}...")
            
            result = publisher.publish_text_post(post.content)
            
            if result.get("success"):
                post.status = PostStatus.PUBLISHED.value
                post.published_time = datetime.utcnow()
                post.external_url = result.get("post_url")
                logger.info(f"Successfully published post ID {post.id}")
            else:
                post.status = PostStatus.FAILED.value
                post.error_message = result.get("error")
                logger.error(f"Failed to publish post ID {post.id}: {post.error_message}")
                
            db.commit()
            
    except Exception as e:
        logger.error(f"Error in publish_scheduled_posts_job: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    logger.info("Initializing Background Worker...")
    
    scheduler = BackgroundScheduler()
    
    # News/draft generation is intentionally NOT run automatically. It happens
    # only on demand from the app (the "Fetch Trends" / "Generate Content"
    # actions). On startup the worker does not fetch any news — it stays alive
    # purely to publish posts that have already been scheduled.
    # (To re-enable automatic generation, uncomment the job below.)
    # scheduler.add_job(generate_drafts_job, 'interval', hours=4, id='draft_gen')

    # Check for scheduled posts that are due, every minute.
    scheduler.add_job(publish_scheduled_posts_job, 'interval', minutes=1, id='publisher')

    scheduler.start()
    logger.info("Scheduler started — publishing scheduled posts only (no automatic news fetching).")

    try:
        # Keep the main thread alive
        while True:
            time.sleep(2)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("Scheduler shutdown.")
