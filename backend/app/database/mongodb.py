import logging
from typing import Optional

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.database import Database

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class MongoDBManager:
    def __init__(self) -> None:
        self._client: Optional[MongoClient] = None
        self._db: Optional[Database] = None

    def connect(self) -> Database:
        settings = get_settings()
        if self._client is None:
            logger.info("Connecting to MongoDB database=%s", settings.mongodb_db_name)
            self._client = MongoClient(
                settings.mongodb_uri,
                serverSelectionTimeoutMS=5000,
                connectTimeoutMS=5000,
                tz_aware=True,
            )
            self._db = self._client[settings.mongodb_db_name]
            self.ensure_indexes(self._db)
        return self._db

    def set_database(self, db: Database, client: Optional[MongoClient] = None) -> None:
        """Allow dependency injection (e.g., mongomock in tests)."""
        self._db = db
        self._client = client
        self.ensure_indexes(db)

    def get_database(self) -> Database:
        if self._db is None:
            return self.connect()
        return self._db

    def ping(self) -> bool:
        try:
            db = self.get_database()
            db.command("ping")
            return True
        except Exception as exc:
            logger.warning("MongoDB ping failed: %s", exc)
            return False

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None
            self._db = None
            logger.info("MongoDB connection closed")

    @staticmethod
    def ensure_indexes(db: Database) -> None:
        # users
        db.users.create_index([("github_id", ASCENDING)], unique=True, name="uniq_github_id")
        db.users.create_index([("username", ASCENDING)], unique=True, name="uniq_username")

        # github_accounts
        db.github_accounts.create_index([("user_id", ASCENDING)], unique=True, name="uniq_account_user")

        # repositories
        db.repositories.create_index(
            [("user_id", ASCENDING), ("github_repo_id", ASCENDING)],
            unique=True,
            name="uniq_user_repo",
        )
        db.repositories.create_index(
            [("user_id", ASCENDING), ("full_name", ASCENDING)],
            name="idx_user_repo_fullname",
        )
        db.repositories.create_index(
            [("user_id", ASCENDING), ("stargazers_count", DESCENDING)],
            name="idx_user_repo_stars",
        )
        db.repositories.create_index(
            [("user_id", ASCENDING), ("pushed_at", DESCENDING)],
            name="idx_user_repo_pushed",
        )
        db.repositories.create_index(
            [("user_id", ASCENDING), ("language", ASCENDING)],
            name="idx_user_repo_language",
        )

        # contributions
        db.contributions.create_index(
            [("user_id", ASCENDING), ("date", ASCENDING)],
            unique=True,
            name="uniq_user_contribution_date",
        )

        # activities
        db.activities.create_index(
            [("user_id", ASCENDING), ("event_id", ASCENDING)],
            unique=True,
            name="uniq_user_event",
        )
        db.activities.create_index(
            [("user_id", ASCENDING), ("created_at", DESCENDING)],
            name="idx_user_activity_created",
        )
        db.activities.create_index(
            [("user_id", ASCENDING), ("category", ASCENDING)],
            name="idx_user_activity_category",
        )
        db.activities.create_index(
            [("user_id", ASCENDING), ("repo_name", ASCENDING)],
            name="idx_user_activity_repo",
        )

        # analytics_snapshots
        db.analytics_snapshots.create_index(
            [("user_id", ASCENDING), ("period_type", ASCENDING), ("period_key", ASCENDING)],
            unique=True,
            name="uniq_user_snapshot",
        )

        # sync_jobs
        db.sync_jobs.create_index(
            [("user_id", ASCENDING), ("started_at", DESCENDING)],
            name="idx_user_sync_started",
        )
        db.sync_jobs.create_index(
            [("user_id", ASCENDING), ("status", ASCENDING)],
            name="idx_user_sync_status",
        )


mongo_manager = MongoDBManager()


def get_db() -> Database:
    return mongo_manager.get_database()
