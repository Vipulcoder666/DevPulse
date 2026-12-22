from typing import Dict, Tuple

from bson import ObjectId
from fastapi import Depends, Request
from pymongo.database import Database

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException
from app.core.security import decode_session_token
from app.database.mongodb import get_db


def _extract_token(request: Request) -> str:
    settings = get_settings()
    token = request.cookies.get(settings.session_cookie_name)
    if not token:
        auth_header = request.headers.get("Authorization", "")
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
    if not token:
        raise UnauthorizedException("Please sign in with GitHub to access this resource.")
    return token


def get_current_user(
    request: Request,
    db: Database = Depends(get_db),
) -> Tuple[Dict, Dict]:
    """Authenticate the request and return (user_doc, github_account_doc)."""
    token = _extract_token(request)
    payload = decode_session_token(token)
    if not payload or not payload.get("sub"):
        raise UnauthorizedException("Your session has expired or is invalid. Please sign in again.")

    user_id = str(payload["sub"])
    user_oid = ObjectId(user_id) if ObjectId.is_valid(user_id) else user_id
    user_doc = db.users.find_one({"_id": user_oid})
    if not user_doc:
        raise UnauthorizedException("User account no longer exists.")

    account_doc = db.github_accounts.find_one({"user_id": user_id}) or {}
    return user_doc, account_doc
