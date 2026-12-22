import logging
from urllib.parse import urlencode

from fastapi import APIRouter, BackgroundTasks, Depends, Request, Response
from fastapi.responses import RedirectResponse
from pymongo.database import Database

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.exceptions import AppException, GitHubOAuthNotConfiguredException
from app.core.security import (
    create_session_token,
    encrypt_token,
    generate_oauth_state,
    sign_oauth_state,
    verify_oauth_state,
)
from app.database.mongodb import get_db
from app.services.github_service import GitHubService
from app.services.sync_service import run_user_sync
from app.utils.helpers import serialize_user_doc, utc_now

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])


def _set_cookie(response: Response, name: str, value: str, max_age: int) -> None:
    settings = get_settings()
    response.set_cookie(
        key=name,
        value=value,
        max_age=max_age,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        domain=settings.cookie_domain or None,
        path="/",
    )


def _delete_cookie(response: Response, name: str) -> None:
    settings = get_settings()
    response.delete_cookie(
        key=name,
        domain=settings.cookie_domain or None,
        path="/",
    )


@router.get("/config")
def auth_config():
    """Return non-sensitive auth configuration status for the login UI."""
    settings = get_settings()
    return {
        "success": True,
        "data": {
            "github_oauth_configured": settings.github_oauth_configured,
            "scopes": settings.github_oauth_scopes.split(),
        },
    }


@router.get("/github/login")
def github_login():
    """Initiate GitHub OAuth 2.0 login with CSRF state cookie."""
    settings = get_settings()
    if not settings.github_oauth_configured:
        raise GitHubOAuthNotConfiguredException()

    state = generate_oauth_state()
    signed_state = sign_oauth_state(state)
    params = urlencode(
        {
            "client_id": settings.github_client_id,
            "redirect_uri": settings.github_oauth_redirect_uri,
            "scope": settings.github_oauth_scopes,
            "state": state,
        }
    )
    authorize_url = f"https://github.com/login/oauth/authorize?{params}"
    redirect = RedirectResponse(url=authorize_url, status_code=302)
    _set_cookie(redirect, settings.oauth_state_cookie_name, signed_state, max_age=600)
    return redirect


@router.get("/github/callback")
async def github_callback(
    request: Request,
    background_tasks: BackgroundTasks,
    code: str = "",
    state: str = "",
    error: str = "",
    db: Database = Depends(get_db),
):
    """Handle GitHub OAuth callback, validate state, encrypt token, create session."""
    settings = get_settings()
    if error:
        return RedirectResponse(url=f"{settings.frontend_url}/login?error={error}", status_code=302)

    if not settings.github_oauth_configured:
        return RedirectResponse(
            url=f"{settings.frontend_url}/login?error=oauth_not_configured", status_code=302
        )

    signed_cookie = request.cookies.get(settings.oauth_state_cookie_name)
    if not verify_oauth_state(signed_cookie, state):
        logger.warning("Invalid OAuth state received during GitHub callback.")
        resp = RedirectResponse(
            url=f"{settings.frontend_url}/login?error=invalid_state", status_code=302
        )
        _delete_cookie(resp, settings.oauth_state_cookie_name)
        return resp

    if not code:
        return RedirectResponse(
            url=f"{settings.frontend_url}/login?error=missing_code", status_code=302
        )

    try:
        token_data = await GitHubService().exchange_code_for_token(code)
        access_token = token_data["access_token"]
        scope_str = token_data.get("scope", settings.github_oauth_scopes)
        scopes = [s.strip() for s in scope_str.replace(",", " ").split() if s.strip()]

        gh = GitHubService(access_token=access_token)
        profile = await gh.get_authenticated_user()
        email = profile.get("email") or await gh.get_primary_email()

        now = utc_now()
        github_id = profile["id"]
        username = profile["login"]

        existing = db.users.find_one({"github_id": github_id})
        if existing:
            user_id = str(existing["_id"])
            db.users.update_one(
                {"_id": existing["_id"]},
                {
                    "$set": {
                        "username": username,
                        "display_name": existing.get("display_name") or profile.get("name") or username,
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
                        "updated_at": now,
                    }
                },
            )
        else:
            res = db.users.insert_one(
                {
                    "github_id": github_id,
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
                    "last_synced_at": None,
                    "preferences": {
                        "default_date_range": "30d",
                        "auto_sync_enabled": True,
                        "sync_interval_minutes": settings.sync_interval_minutes,
                        "timezone": "UTC",
                        "compact_charts": False,
                    },
                    "created_at": now,
                    "updated_at": now,
                }
            )
            user_id = str(res.inserted_id)

        encrypted = encrypt_token(access_token)
        db.github_accounts.update_one(
            {"user_id": user_id},
            {
                "$set": {
                    "user_id": user_id,
                    "github_id": github_id,
                    "encrypted_access_token": encrypted,
                    "scopes": scopes,
                    "token_status": "valid",
                    "last_validated_at": now,
                    "updated_at": now,
                },
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
        )

        # Trigger initial sync in the background
        background_tasks.add_task(run_user_sync, db, user_id, is_manual=True)

        session_jwt = create_session_token(user_id=user_id, username=username)
        resp = RedirectResponse(url=f"{settings.frontend_url}/dashboard", status_code=302)
        _set_cookie(
            resp,
            settings.session_cookie_name,
            session_jwt,
            max_age=settings.session_expire_hours * 3600,
        )
        _delete_cookie(resp, settings.oauth_state_cookie_name)
        return resp

    except AppException as exc:
        logger.warning("GitHub OAuth callback error: %s", exc.code)
        resp = RedirectResponse(
            url=f"{settings.frontend_url}/login?error={exc.code.lower()}", status_code=302
        )
        _delete_cookie(resp, settings.oauth_state_cookie_name)
        return resp


@router.get("/me")
def get_me(auth=Depends(get_current_user)):
    user_doc, account_doc = auth
    return {
        "success": True,
        "data": serialize_user_doc(user_doc, account_doc),
    }


@router.post("/logout")
def logout(response: Response):
    settings = get_settings()
    _delete_cookie(response, settings.session_cookie_name)
    _delete_cookie(response, settings.oauth_state_cookie_name)
    return {"success": True, "message": "Signed out successfully."}


@router.delete("/disconnect")
def disconnect_github(
    response: Response,
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    """Remove stored GitHub token and clear all synced data for the authenticated user."""
    user_doc, _ = auth
    user_id = str(user_doc["_id"])

    db.github_accounts.delete_many({"user_id": user_id})
    db.repositories.delete_many({"user_id": user_id})
    db.contributions.delete_many({"user_id": user_id})
    db.activities.delete_many({"user_id": user_id})
    db.analytics_snapshots.delete_many({"user_id": user_id})
    db.sync_jobs.delete_many({"user_id": user_id})
    db.users.delete_one({"_id": user_doc["_id"]})

    settings = get_settings()
    _delete_cookie(response, settings.session_cookie_name)
    return {"success": True, "message": "GitHub account disconnected and local data removed."}
