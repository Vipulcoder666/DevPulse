from typing import Optional

from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app.api.deps import get_current_user
from app.database.mongodb import get_db
from app.services.analytics_service import (
    get_contributions_analytics,
    get_dashboard_summary,
)

router = APIRouter(tags=["Analytics"])


@router.get("/dashboard/summary")
def dashboard_summary(
    range: str = Query(default="30d", pattern="^(7d|30d|90d|365d)$"),
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, _ = auth
    data = get_dashboard_summary(db, str(user_doc["_id"]), range_key=range)
    return {"success": True, "data": data}


@router.get("/contributions")
def contributions_analytics(
    range: str = Query(default="365d", pattern="^(7d|30d|90d|365d)$"),
    start_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    end_date: Optional[str] = Query(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$"),
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, _ = auth
    data = get_contributions_analytics(
        db,
        str(user_doc["_id"]),
        range_key=range,
        start_date=start_date,
        end_date=end_date,
    )
    return {"success": True, "data": data}
