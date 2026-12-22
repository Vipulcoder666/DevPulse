from fastapi import APIRouter, Depends
from pymongo import DESCENDING
from pymongo.database import Database

from app.api.deps import get_current_user
from app.database.mongodb import get_db
from app.schemas.common import UserPreferencesUpdate
from app.services.sync_service import run_user_sync
from app.utils.helpers import serialize_sync_job, serialize_user_doc, utc_now

router = APIRouter(tags=["Sync & Settings"])


@router.post("/sync/trigger")
async def trigger_sync(
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, _ = auth
    result = await run_user_sync(db, str(user_doc["_id"]), is_manual=True)
    return {"success": True, "data": result, "message": "GitHub data synchronized successfully."}


@router.get("/sync/status")
def sync_status(
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, account_doc = auth
    user_id = str(user_doc["_id"])
    latest = db.sync_jobs.find_one({"user_id": user_id}, sort=[("started_at", DESCENDING)])
    recent = list(db.sync_jobs.find({"user_id": user_id}).sort("started_at", DESCENDING).limit(10))
    return {
        "success": True,
        "data": {
            "latest_job": serialize_sync_job(latest),
            "history": [serialize_sync_job(j) for j in recent],
            "token_status": account_doc.get("token_status", "unknown"),
        },
    }


@router.patch("/settings/preferences")
def update_preferences(
    body: UserPreferencesUpdate,
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, account_doc = auth
    updates = {}
    prefs = dict(user_doc.get("preferences") or {})

    if body.display_name is not None:
        updates["display_name"] = body.display_name.strip() or user_doc["username"]
    if body.default_date_range is not None:
        prefs["default_date_range"] = body.default_date_range
    if body.auto_sync_enabled is not None:
        prefs["auto_sync_enabled"] = body.auto_sync_enabled
    if body.sync_interval_minutes is not None:
        prefs["sync_interval_minutes"] = body.sync_interval_minutes
    if body.timezone is not None:
        prefs["timezone"] = body.timezone
    if body.compact_charts is not None:
        prefs["compact_charts"] = body.compact_charts

    updates["preferences"] = prefs
    updates["updated_at"] = utc_now()

    db.users.update_one({"_id": user_doc["_id"]}, {"$set": updates})
    refreshed = db.users.find_one({"_id": user_doc["_id"]})
    return {
        "success": True,
        "data": serialize_user_doc(refreshed, account_doc),
        "message": "Preferences saved.",
    }
