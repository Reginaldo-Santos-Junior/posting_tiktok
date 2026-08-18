"""
Runs in the background (started from the Streamlit app or as a standalone
process) and posts one due clip per tick to Instagram and TikTok.
"""
import datetime as dt
import logging

from apscheduler.schedulers.background import BackgroundScheduler

import config
from db import get_session, Clip
from posters import instagram, tiktok

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("scheduler")


def post_next_due_clip():
    session = get_session()
    try:
        now = dt.datetime.utcnow()
        clip = (
            session.query(Clip)
            .filter(Clip.status == "queued")
            .filter((Clip.scheduled_for == None) | (Clip.scheduled_for <= now))  # noqa: E711
            .order_by(Clip.scheduled_for.asc().nulls_first(), Clip.order_index.asc())
            .first()
        )
        if not clip:
            return

        if not clip.public_url:
            logger.warning("Clip %s has no public_url set, skipping", clip.id)
            return

        clip.status = "posting"
        session.commit()

        errors = []
        try:
            instagram.post_reel(clip.public_url, clip.caption)
            clip.posted_instagram = True
        except Exception as e:
            errors.append(f"Instagram: {e}")
            logger.exception("Instagram post failed for clip %s", clip.id)

        try:
            tiktok.post_video(clip.public_url, clip.caption)
            clip.posted_tiktok = True
        except Exception as e:
            errors.append(f"TikTok: {e}")
            logger.exception("TikTok post failed for clip %s", clip.id)

        clip.status = "posted" if not errors else "error"
        clip.error_message = "; ".join(errors)
        session.commit()

    finally:
        session.close()


def start_scheduler() -> BackgroundScheduler:
    sched = BackgroundScheduler()
    sched.add_job(
        post_next_due_clip,
        "interval",
        minutes=config.POST_INTERVAL_MINUTES,
        id="post_next_due_clip",
        replace_existing=True,
    )
    sched.start()
    logger.info("Scheduler started, posting every %s minutes", config.POST_INTERVAL_MINUTES)
    return sched
