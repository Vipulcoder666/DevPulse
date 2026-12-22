from typing import Optional

from fastapi import APIRouter, Depends, Query
from pymongo import DESCENDING
from pymongo.database import Database

from app.api.deps import get_current_user
from app.core.exceptions import NotFoundException
from app.core.security import decrypt_token
from app.database.mongodb import get_db
from app.services.contribution_service import compute_language_distribution
from app.services.github_service import GitHubService
from app.utils.helpers import serialize_activity_doc, serialize_repo_doc

router = APIRouter(tags=["Repositories & Languages"])


@router.get("/repositories")
def list_repositories(
    search: Optional[str] = Query(default=None, max_length=100),
    language: Optional[str] = Query(default=None, max_length=60),
    sort: str = Query(default="updated", pattern="^(updated|stars|forks|name)$"),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=20, ge=1, le=100),
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, _ = auth
    user_id = str(user_doc["_id"])

    query = {"user_id": user_id}
    if language and language.lower() != "all":
        query["language"] = language
    if search:
        safe = search.strip()
        query["$or"] = [
            {"name": {"$regex": safe, "$options": "i"}},
            {"description": {"$regex": safe, "$options": "i"}},
            {"topics": {"$regex": safe, "$options": "i"}},
        ]

    sort_map = {
        "updated": [("pushed_at", DESCENDING), ("stargazers_count", DESCENDING)],
        "stars": [("stargazers_count", DESCENDING), ("pushed_at", DESCENDING)],
        "forks": [("forks_count", DESCENDING), ("stargazers_count", DESCENDING)],
        "name": [("name", 1)],
    }

    total = db.repositories.count_documents(query)
    skip = (page - 1) * per_page
    docs = list(db.repositories.find(query).sort(sort_map[sort]).skip(skip).limit(per_page))

    available_languages = sorted(
        {
            lang
            for lang in db.repositories.distinct("language", {"user_id": user_id})
            if lang and lang != "Unknown"
        }
    )

    return {
        "success": True,
        "data": [serialize_repo_doc(d) for d in docs],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": max(1, (total + per_page - 1) // per_page),
            "available_languages": available_languages,
        },
    }


@router.get("/repositories/{owner}/{repo}")
async def get_repository_detail(
    owner: str,
    repo: str,
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, account_doc = auth
    user_id = str(user_doc["_id"])
    full_name = f"{owner}/{repo}"

    doc = db.repositories.find_one({"user_id": user_id, "full_name": full_name})
    if not doc:
        raise NotFoundException(f"Repository '{full_name}' not found in your synced repositories.")

    activities = list(
        db.activities.find({"user_id": user_id, "repo_name": full_name})
        .sort("created_at", DESCENDING)
        .limit(20)
    )

    recent_commits = []
    if account_doc.get("encrypted_access_token") and account_doc.get("token_status") == "valid":
        try:
            token = decrypt_token(account_doc["encrypted_access_token"])
            gh = GitHubService(access_token=token)
            raw_commits = await gh.get_repository_commits(full_name, per_page=10)
            for c in raw_commits:
                commit_info = c.get("commit") or {}
                author_info = commit_info.get("author") or {}
                recent_commits.append(
                    {
                        "sha": (c.get("sha") or "")[:7],
                        "message": (commit_info.get("message") or "").splitlines()[0],
                        "author": author_info.get("name") or (c.get("author") or {}).get("login") or "Unknown",
                        "date": author_info.get("date"),
                        "url": c.get("html_url"),
                    }
                )
        except Exception:
            recent_commits = []

    return {
        "success": True,
        "data": {
            "repository": serialize_repo_doc(doc),
            "recent_commits": recent_commits,
            "recent_activity": [serialize_activity_doc(a) for a in activities],
        },
    }


@router.get("/languages")
def language_analytics(
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, _ = auth
    user_id = str(user_doc["_id"])
    repos = list(db.repositories.find({"user_id": user_id}))
    distribution = compute_language_distribution(repos)
    return {
        "success": True,
        "data": {
            **distribution,
            "total_repositories": len(repos),
            "source_note": "Language byte distributions come from the GitHub Repository Languages API.",
        },
    }
