import asyncio
import logging
from typing import Any, Dict, List

from bson import ObjectId
from pymongo.database import Database

from app.core.exceptions import (
    AppException,
    GitHubRateLimitException,
    GitHubTokenInvalidException,
    SyncInProgressException,
)
from app.core.security import decrypt_token
from app.services.github_service import GitHubService, normalize_github_event
from app.utils.helpers import parse_github_datetime, utc_now

logger = logging.getLogger(__name__)

# In-process lock map to prevent overlapping syncs per user
_active_sync_users: set[str] = set()
_lock = asyncio.Lock()


async def run_user_sync(
    db: Database,
    user_id: str,
    *,
    is_manual: bool = False,
) -> Dict[str, Any]:
    """Synchronize profile, repositories, languages, contributions, and events for a user."""
    async with _lock:
        if user_id in _active_sync_users:
            raise SyncInProgressException()
        _active_sync_users.add(user_id)

    started_at = utc_now()
    job_doc = {
        "user_id": user_id,
        "status": "running",
        "is_manual": is_manual,
        "started_at": started_at,
        "finished_at": None,
        "records_synced": {},
        "error": None,
        "warnings": [],
    }
    job_id = db.sync_jobs.insert_one(job_doc).inserted_id
    warnings: List[str] = []

    try:
        user_oid = ObjectId(user_id) if ObjectId.is_valid(user_id) else user_id
        user_doc = db.users.find_one({"_id": user_oid})
        account_doc = db.github_accounts.find_one({"user_id": user_id})

        if not user_doc or not account_doc:
            raise AppException("GitHub account is not linked.", status_code=404, code="ACCOUNT_NOT_LINKED")

        access_token = decrypt_token(account_doc["encrypted_access_token"])
        gh = GitHubService(access_token=access_token)

        # 1. Refresh profile
        profile = await gh.get_authenticated_user()
        email = profile.get("email") or await gh.get_primary_email()
        username = profile["login"]

        db.users.update_one(
            {"_id": user_oid},
            {
                "$set": {
                    "username": username,
                    "display_name": profile.get("name") or username,
                    "email": email,
                    "avatar_url": profile.get("avatar_url"),
                    "bio": profile.get("bio"),
                    "company": profile.get("company"),
                    "location": profile.get("location"),
                    "blog": profile.get("blog"),
                    "html_url": profile.get("html_url"),
                    "public_repos": profile.get("public_repos", 0),
                    "public_gists": profile.get("public_gists", 0),
                    "followers": profile.get("followers", 0),
                    "following": profile.get("following", 0),
                    "github_created_at": profile.get("created_at"),
                    "updated_at": utc_now(),
                }
            },
        )
        db.github_accounts.update_one(
            {"user_id": user_id},
            {"$set": {"token_status": "valid", "last_validated_at": utc_now()}},
        )

        # 2. Fetch repositories
        repos = await gh.get_repositories(max_pages=5)
        synced_repos = 0
        # Sort by pushed_at to fetch language stats for the top 30 most recently active repos
        repos_sorted = sorted(repos, key=lambda r: r.get("pushed_at") or "", reverse=True)
        lang_fetch_targets = {r["full_name"] for r in repos_sorted[:30] if r.get("full_name")}

        for repo in repos:
            full_name = repo.get("full_name", "")
            languages: Dict[str, int] = {}
            if full_name in lang_fetch_targets and not repo.get("archived"):
                languages = await gh.get_repository_languages(full_name)

            update_doc = {
                "user_id": user_id,
                "github_repo_id": repo["id"],
                "name": repo["name"],
                "full_name": full_name,
                "owner": (repo.get("owner") or {}).get("login", username),
                "description": repo.get("description") or "",
                "language": repo.get("language") or (max(languages, key=languages.get) if languages else "Unknown"),
                "stargazers_count": repo.get("stargazers_count", 0),
                "forks_count": repo.get("forks_count", 0),
                "watchers_count": repo.get("watchers_count", 0),
                "open_issues_count": repo.get("open_issues_count", 0),
                "size": repo.get("size", 0),
                "default_branch": repo.get("default_branch", "main"),
                "html_url": repo.get("html_url", ""),
                "visibility": repo.get("visibility", "private" if repo.get("private") else "public"),
                "private": bool(repo.get("private", False)),
                "fork": bool(repo.get("fork", False)),
                "archived": bool(repo.get("archived", False)),
                "topics": repo.get("topics") or [],
                "repo_created_at": parse_github_datetime(repo.get("created_at")),
                "repo_updated_at": parse_github_datetime(repo.get("updated_at")),
                "pushed_at": parse_github_datetime(repo.get("pushed_at")),
                "updated_at": utc_now(),
            }
            if languages:
                update_doc["languages"] = languages

            db.repositories.update_one(
                {"user_id": user_id, "github_repo_id": repo["id"]},
                {"$set": update_doc, "$setOnInsert": {"created_at": utc_now()}},
                upsert=True,
            )
            synced_repos += 1

        if len(repos) > 30:
            warnings.append(
                f"Language byte breakdowns were refreshed for the 30 most recently active repositories out of {len(repos)}."
            )

        # 3. Fetch GitHub GraphQL contributions (last 365 days)
        synced_days = 0
        try:
            contrib = await gh.get_contributions_graphql(username)
            if contrib:
                calendar = contrib.get("contributionCalendar") or {}
                for week in calendar.get("weeks") or []:
                    for day in week.get("contributionDays") or []:
                        count = int(day.get("contributionCount", 0))
                        level = 0 if count == 0 else 1 if count <= 2 else 2 if count <= 5 else 3 if count <= 10 else 4
                        db.contributions.update_one(
                            {"user_id": user_id, "date": day["date"]},
                            {
                                "$set": {
                                    "user_id": user_id,
                                    "date": day["date"],
                                    "count": count,
                                    "level": level,
                                    "color": day.get("color", "#161b22"),
                                    "weekday": day.get("weekday", 0),
                                    "source": "github_graphql",
                                    "updated_at": utc_now(),
                                }
                            },
                            upsert=True,
                        )
                        synced_days += 1

                # Store yearly GraphQL summary snapshot
                now = utc_now()
                db.analytics_snapshots.update_one(
                    {
                        "user_id": user_id,
                        "period_type": "github_graphql_yearly",
                        "period_key": now.strftime("%Y"),
                    },
                    {
                        "$set": {
                            "metrics": {
                                "total_contributions": calendar.get("totalContributions", 0),
                                "total_commit_contributions": contrib.get("totalCommitContributions", 0),
                                "total_pull_request_contributions": contrib.get("totalPullRequestContributions", 0),
                                "total_issue_contributions": contrib.get("totalIssueContributions", 0),
                                "total_pull_request_review_contributions": contrib.get("totalPullRequestReviewContributions", 0),
                                "total_repository_contributions": contrib.get("totalRepositoryContributions", 0),
                                "restricted_contributions_count": contrib.get("restrictedContributionsCount", 0),
                            },
                            "computed_at": now,
                        }
                    },
                    upsert=True,
                )
            else:
                warnings.append("GitHub GraphQL contribution data was unavailable for this sync.")
        except GitHubRateLimitException:
            warnings.append("GitHub API rate limit reached while fetching contributions.")

        # 4. Fetch recent public events
        synced_events = 0
        try:
            events = await gh.get_public_events(username, max_pages=3)
            for raw_event in events:
                norm = normalize_github_event(raw_event)
                if not norm.get("event_id"):
                    continue
                created_dt = parse_github_datetime(norm.get("created_at")) or utc_now()
                db.activities.update_one(
                    {"user_id": user_id, "event_id": norm["event_id"]},
                    {
                        "$set": {
                            "user_id": user_id,
                            "event_id": norm["event_id"],
                            "event_type": norm["event_type"],
                            "category": norm["category"],
                            "repo_name": norm["repo_name"],
                            "title": norm["title"],
                            "summary": norm["summary"],
                            "url": norm["url"],
                            "metadata": norm["metadata"],
                            "created_at": created_dt,
                        }
                    },
                    upsert=True,
                )
                synced_events += 1
        except GitHubRateLimitException:
            warnings.append("GitHub API rate limit reached while fetching public events.")

        finished_at = utc_now()
        records_synced = {
            "repositories": synced_repos,
            "contribution_days": synced_days,
            "activities": synced_events,
        }
        db.users.update_one({"_id": user_oid}, {"$set": {"last_synced_at": finished_at}})
        db.sync_jobs.update_one(
            {"_id": job_id},
            {
                "$set": {
                    "status": "completed",
                    "finished_at": finished_at,
                    "records_synced": records_synced,
                    "warnings": warnings,
                }
            },
        )
        return {
            "job_id": str(job_id),
            "status": "completed",
            "records_synced": records_synced,
            "warnings": warnings,
            "finished_at": finished_at.isoformat(),
        }

    except GitHubTokenInvalidException as exc:
        db.github_accounts.update_one(
            {"user_id": user_id},
            {"$set": {"token_status": "revoked", "last_validated_at": utc_now()}},
        )
        db.sync_jobs.update_one(
            {"_id": job_id},
            {"$set": {"status": "failed", "finished_at": utc_now(), "error": exc.message}},
        )
        raise

    except Exception as exc:
        err_msg = exc.message if isinstance(exc, AppException) else str(exc)
        logger.warning("Sync failed for user_id=%s error=%s", user_id, err_msg)
        db.sync_jobs.update_one(
            {"_id": job_id},
            {"$set": {"status": "failed", "finished_at": utc_now(), "error": err_msg}},
        )
        raise

    finally:
        async with _lock:
            _active_sync_users.discard(user_id)
