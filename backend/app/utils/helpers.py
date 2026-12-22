from datetime import datetime, timezone
from typing import Any, Optional


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def iso_utc(dt: Optional[datetime]) -> Optional[str]:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def parse_github_datetime(value: Optional[str]) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except ValueError:
        return None


def serialize_user_doc(doc: dict, account: Optional[dict] = None) -> dict:
    """Serialize a MongoDB user document safely without any tokens/secrets."""
    return {
        "id": str(doc["_id"]),
        "github_id": doc["github_id"],
        "username": doc["username"],
        "display_name": doc.get("display_name") or doc.get("username"),
        "email": doc.get("email"),
        "avatar_url": doc.get("avatar_url"),
        "bio": doc.get("bio"),
        "company": doc.get("company"),
        "location": doc.get("location"),
        "blog": doc.get("blog"),
        "html_url": doc.get("html_url"),
        "public_repos": doc.get("public_repos", 0),
        "public_gists": doc.get("public_gists", 0),
        "followers": doc.get("followers", 0),
        "following": doc.get("following", 0),
        "github_created_at": doc.get("github_created_at"),
        "token_status": (account or {}).get("token_status", "unknown"),
        "scopes": (account or {}).get("scopes", []),
        "last_synced_at": iso_utc(doc.get("last_synced_at")),
        "created_at": iso_utc(doc.get("created_at")),
        "updated_at": iso_utc(doc.get("updated_at")),
        "preferences": doc.get("preferences", {
            "default_date_range": "30d",
            "auto_sync_enabled": True,
            "sync_interval_minutes": 30,
            "timezone": "UTC",
            "compact_charts": False,
        }),
    }


def serialize_repo_doc(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "github_repo_id": doc["github_repo_id"],
        "name": doc["name"],
        "full_name": doc["full_name"],
        "owner": doc.get("owner", ""),
        "description": doc.get("description") or "",
        "language": doc.get("language") or "Unknown",
        "languages": doc.get("languages") or {},
        "stargazers_count": doc.get("stargazers_count", 0),
        "forks_count": doc.get("forks_count", 0),
        "watchers_count": doc.get("watchers_count", 0),
        "open_issues_count": doc.get("open_issues_count", 0),
        "size": doc.get("size", 0),
        "default_branch": doc.get("default_branch", "main"),
        "html_url": doc.get("html_url", ""),
        "visibility": doc.get("visibility", "private" if doc.get("private") else "public"),
        "private": doc.get("private", False),
        "fork": doc.get("fork", False),
        "archived": doc.get("archived", False),
        "topics": doc.get("topics") or [],
        "created_at": iso_utc(doc.get("repo_created_at")),
        "updated_at": iso_utc(doc.get("repo_updated_at")),
        "pushed_at": iso_utc(doc.get("pushed_at")),
        "recent_commits_count": doc.get("recent_commits_count", 0),
        "recent_activity_at": iso_utc(doc.get("recent_activity_at")),
    }


def serialize_activity_doc(doc: dict) -> dict:
    return {
        "id": str(doc["_id"]),
        "event_id": doc["event_id"],
        "event_type": doc["event_type"],
        "category": doc["category"],
        "repo_name": doc.get("repo_name", ""),
        "title": doc.get("title", ""),
        "summary": doc.get("summary", ""),
        "url": doc.get("url"),
        "metadata": doc.get("metadata") or {},
        "created_at": iso_utc(doc.get("created_at")),
    }


def serialize_sync_job(doc: Optional[dict]) -> Optional[dict]:
    if not doc:
        return None
    return {
        "id": str(doc["_id"]),
        "status": doc.get("status"),
        "is_manual": doc.get("is_manual", False),
        "started_at": iso_utc(doc.get("started_at")),
        "finished_at": iso_utc(doc.get("finished_at")),
        "records_synced": doc.get("records_synced") or {},
        "error": doc.get("error"),
        "warnings": doc.get("warnings") or [],
    }


def safe_pct_change(current: float, previous: float) -> Optional[float]:
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    return round(((current - previous) / previous) * 100.0, 1)


def sanitize_csv_cell(value: Any) -> str:
    """Prevent CSV formula injection in exported files."""
    text = str(value) if value is not None else ""
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text
