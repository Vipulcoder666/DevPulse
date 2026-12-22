from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from pymongo import DESCENDING
from pymongo.database import Database

from app.api.deps import get_current_user
from app.database.mongodb import get_db
from app.services.analytics_service import get_weekly_report
from app.services.report_export import build_weekly_report_csv, build_weekly_report_pdf
from app.utils.helpers import serialize_activity_doc

router = APIRouter(tags=["Activity & Reports"])


@router.get("/activity")
def get_activity_timeline(
    category: Optional[str] = Query(default=None),
    repo: Optional[str] = Query(default=None, max_length=150),
    days: int = Query(default=90, ge=1, le=365),
    page: int = Query(default=1, ge=1),
    per_page: int = Query(default=25, ge=1, le=100),
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, _ = auth
    user_id = str(user_doc["_id"])
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    query = {"user_id": user_id, "created_at": {"$gte": cutoff}}
    if category and category != "all":
        query["category"] = category
    if repo and repo != "all":
        query["repo_name"] = repo

    total = db.activities.count_documents(query)
    skip = (page - 1) * per_page
    docs = list(db.activities.find(query).sort("created_at", DESCENDING).skip(skip).limit(per_page))

    # Build category & repo summary across the date range
    base_query = {"user_id": user_id, "created_at": {"$gte": cutoff}}
    all_in_range = list(db.activities.find(base_query, {"category": 1, "repo_name": 1}))
    by_category = defaultdict(int)
    by_repo = defaultdict(int)
    for item in all_in_range:
        by_category[item.get("category", "other")] += 1
        if item.get("repo_name"):
            by_repo[item["repo_name"]] += 1

    return {
        "success": True,
        "data": [serialize_activity_doc(d) for d in docs],
        "meta": {
            "page": page,
            "per_page": per_page,
            "total": total,
            "total_pages": max(1, (total + per_page - 1) // per_page),
            "by_category": dict(by_category),
            "top_repos": [
                {"repo_name": k, "count": v}
                for k, v in sorted(by_repo.items(), key=lambda x: x[1], reverse=True)[:10]
            ],
            "limitations": "GitHub's Public Events API retains up to 300 events from the last 90 days.",
        },
    }


@router.get("/reports/weekly")
def weekly_report(
    week_offset: int = Query(default=0, ge=0, le=52),
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, _ = auth
    report = get_weekly_report(db, str(user_doc["_id"]), week_offset=week_offset)
    return {"success": True, "data": report}


@router.get("/reports/weekly/export")
def export_weekly_report(
    format: str = Query(default="csv", pattern="^(csv|pdf)$"),
    week_offset: int = Query(default=0, ge=0, le=52),
    auth=Depends(get_current_user),
    db: Database = Depends(get_db),
):
    user_doc, _ = auth
    username = user_doc.get("username", "developer")
    report = get_weekly_report(db, str(user_doc["_id"]), week_offset=week_offset)
    start = report["period"]["start_date"]

    if format == "csv":
        content = build_weekly_report_csv(report, username)
        return Response(
            content=content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="devpulse-weekly-{start}.csv"'
            },
        )

    pdf_bytes = build_weekly_report_pdf(report, username)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="devpulse-weekly-{start}.pdf"'
        },
    )
