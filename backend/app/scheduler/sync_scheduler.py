import asyncio
import logging
from typing import Optional

from apscheduler.schedulers.background import BackgroundScheduler

from app.core.config import get_settings
from app.database.mongodb import get_db
from app.services.sync_service import run_user_sync

logger = logging.getLogger(__name__)

_scheduler: Optional[BackgroundScheduler] = None


def _run_scheduled_sync_all() -> None:
    """Sync all users with auto_sync enabled and valid GitHub tokens."""
    try:
        db = get_db()
        accounts = list(db.github_accounts.find({"token_status": "valid"}, {"user_id": 1}))
        if not accounts:
            return

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            for acc in accounts:
                user_id = acc.get("user_id")
                if not user_id:
                    continue
                # Respect per-user auto_sync preference
                from bson import ObjectId
                oid = ObjectId(user_id) if ObjectId.is_valid(user_id) else user_id
                user = db.users.find_one({"_id": oid}, {"preferences": 1})
                prefs = (user or {}).get("preferences") or {}
                if prefs.get("auto_sync_enabled", True) is False:
                    continue
                try:
                    loop.run_until_complete(run_user_sync(db, user_id, is_manual=False))
                except Exception as exc:
                    logger.warning("Scheduled sync error for user_id=%s: %s", user_id, exc)
        finally:
            loop.close()
    except Exception as exc:
        logger.error("Scheduled sync loop error: %s", exc)


def start_scheduler() -> None:
    global _scheduler
    settings = get_settings()
    if not settings.sync_enabled:
        logger.info("Background sync scheduler disabled by configuration.")
        return
    if _scheduler is not None and _scheduler.running:
        return
    _scheduler = BackgroundScheduler()
    _scheduler.add_job(
        _run_scheduled_sync_all,
        trigger="interval",
        minutes=max(5, settings.sync_interval_minutes),
        id="devpulse_periodic_sync",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
    )
    _scheduler.start()
    logger.info("Background sync scheduler started (interval=%dm)", settings.sync_interval_minutes)


def stop_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
        logger.info("Background sync scheduler stopped.")
