import sys
import os
import time
import logging
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.database.db import get_database
from src.database.models import PostStatus, new_post
from src.trends.fetcher import get_combined_trends
from src.ai.generator import evaluate_trend_relevance, generate_linkedin_post
from src.services.publishing_service import publish_post
from src.services.analytics_service import run_hourly_sync
from src.ai.insights_engine import refresh_insights
from src.services.report_service import generate_weekly_report
from src.services.content_intelligence import run_learning_cycle
from src.knowledge.best_practices import refresh_best_practices

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def generate_drafts_job():
    """Fetches trends, evaluates them, and generates DB drafts for the dashboard."""
    logger.info("Starting generate_drafts_job...")
    db = get_database()
    try:
        trends = get_combined_trends()
        if not trends:
            logger.info("No trends found.")
            return

        for trend in trends[:5]:
            if db["posts"].find_one({"topic": trend}):
                continue

            logger.info("Evaluating trend: %s", trend)
            eval_result = evaluate_trend_relevance(trend)
            score = eval_result.get("relevance_score", 0)

            logger.info("Trend '%s' evaluated with score: %s. Generating draft...", trend, score)
            content = generate_linkedin_post(trend)

            if content:
                final_content = f"[AI Relevance Score: {score}/10]\n\n{content}"
                doc = new_post(db, topic=trend, content=final_content, status=PostStatus.DRAFT)
                db["posts"].insert_one(doc)
                logger.info("Draft saved for topic: %s", trend)

    except Exception as e:
        logger.error("Error in generate_drafts_job: %s", e)
    logger.info("Finished generate_drafts_job.")


def publish_scheduled_posts_job():
    """Checks the database for approved posts that are due to be published."""
    logger.info("Running publish_scheduled_posts_job...")
    db = get_database()
    try:
        now = datetime.utcnow()
        due_posts = list(db["posts"].find({
            "status": PostStatus.APPROVED,
            "scheduled_time": {"$lte": now},
        }))

        if not due_posts:
            return

        for post in due_posts:
            logger.info("Publishing post ID %s...", post["id"])
            # Prefer the account the post was created with; fall back to any active account
            account = None
            if post.get("account_id"):
                account = db["accounts"].find_one({"id": post["account_id"], "is_active": True})
            if not account:
                account = db["accounts"].find_one({"platform": "LinkedIn", "is_active": True})
            if not account:
                logger.error("No active LinkedIn account for post %s. Skipping.", post["id"])
                continue
            updated_doc, error = publish_post(db, post, account)
            if error:
                logger.error("Failed to publish post %s: %s", post["id"], error)
            else:
                logger.info("Published post %s → %s", post["id"], updated_doc.get("linkedin_post_id"))

    except Exception as e:
        logger.error("Error in publish_scheduled_posts_job: %s", e)


def _run_insights():
    refresh_insights(get_database())


def _run_learning_cycle():
    run_learning_cycle(get_database())


def _run_weekly_report():
    generate_weekly_report(get_database())


if __name__ == "__main__":
    logger.info("Initializing Background Worker...")

    scheduler = BackgroundScheduler()

    scheduler.add_job(publish_scheduled_posts_job, 'interval', minutes=1, id='publisher')
    scheduler.add_job(run_hourly_sync, 'interval', hours=1, id='analytics_sync',
                      next_run_time=datetime.utcnow())
    scheduler.add_job(_run_insights, 'interval', hours=24, id='ai_insights')
    scheduler.add_job(_run_learning_cycle, 'interval', hours=6, id='content_intelligence')
    scheduler.add_job(refresh_best_practices, 'interval', hours=24, id='bp_research',
                      next_run_time=datetime.utcnow())
    scheduler.add_job(_run_weekly_report, 'cron', day_of_week='mon', hour=6, id='weekly_report')
    scheduler.add_job(generate_drafts_job, 'interval', hours=8, id='draft_generator',
                      next_run_time=datetime.utcnow())

    scheduler.start()
    logger.info("Scheduler started.")

    try:
        while True:
            time.sleep(2)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("Scheduler shutdown.")
