from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from pymongo.database import Database

from app.services.contribution_service import (
    calculate_streaks,
    compute_language_distribution,
    find_most_productive_day,
    group_contributions_by_month,
    group_contributions_by_week,
    group_contributions_by_weekday,
)
from app.utils.helpers import iso_utc, safe_pct_change, serialize_repo_doc

RANGE_DAYS = {"7d": 7, "30d": 30, "90d": 90, "365d": 365}


def _get_contribution_days(
    db: Database,
    user_id: str,
    days_count: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[Dict[str, Any]]:
    query: Dict[str, Any] = {"user_id": user_id}
    date_filter: Dict[str, str] = {}
    if start_date:
        date_filter["$gte"] = start_date
    elif days_count:
        cutoff = (datetime.now(timezone.utc).date() - timedelta(days=days_count - 1)).isoformat()
        date_filter["$gte"] = cutoff
    if end_date:
        date_filter["$lte"] = end_date
    if date_filter:
        query["date"] = date_filter

    cursor = db.contributions.find(query, {"_id": 0, "date": 1, "count": 1, "level": 1, "color": 1}).sort("date", 1)
    return list(cursor)


def get_dashboard_summary(db: Database, user_id: str, range_key: str = "30d") -> Dict[str, Any]:
    days_count = RANGE_DAYS.get(range_key, 30)
    now = datetime.now(timezone.utc)
    cutoff_dt = now - timedelta(days=days_count)

    user = db.users.find_one({"_id": user_id}) or db.users.find_one({"_id": _maybe_oid(user_id)})
    repos = list(db.repositories.find({"user_id": user_id}))
    public_repos = [r for r in repos if not r.get("private")]

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    total_forks = sum(int(r.get("forks_count", 0)) for r in repos)
    total_open_issues = sum(int(r.get("open_issues_count", 0)) for r in repos)

    all_days = _get_contribution_days(db, user_id, days_count=365)
    period_days = _get_contribution_days(db, user_id, days_count=days_count)
    current_streak, longest_streak = calculate_streaks(all_days, today=now.date())
    total_contributions_period = sum(int(d.get("count", 0)) for d in period_days)

    # Latest GraphQL snapshot totals (clearly attributed as GitHub-reported)
    snapshot = db.analytics_snapshots.find_one(
        {"user_id": user_id, "period_type": "github_graphql_yearly"},
        sort=[("computed_at", -1)],
    )
    gh_totals = (snapshot or {}).get("metrics", {})

    # Activity counts within selected range
    activities = list(
        db.activities.find(
            {"user_id": user_id, "created_at": {"$gte": cutoff_dt}},
            {"_id": 0, "category": 1, "metadata": 1, "repo_name": 1, "created_at": 1},
        )
    )
    pr_events = sum(1 for a in activities if a.get("category") == "pull_request")
    issue_events = sum(1 for a in activities if a.get("category") == "issue")
    push_commits = sum(
        int((a.get("metadata") or {}).get("commit_count", 0))
        for a in activities
        if a.get("category") == "commit"
    )

    # Most active repositories (by activity events + recent push recency)
    repo_activity_counts: Dict[str, int] = defaultdict(int)
    for a in activities:
        if a.get("repo_name"):
            repo_activity_counts[a["repo_name"]] += 1

    most_active_sorted = sorted(
        repos,
        key=lambda r: (
            repo_activity_counts.get(r.get("full_name", ""), 0),
            int(r.get("recent_commits_count", 0)),
            int(r.get("stargazers_count", 0)),
        ),
        reverse=True,
    )[:5]

    most_active_repos = []
    for r in most_active_sorted:
        serialized = serialize_repo_doc(r)
        serialized["activity_count"] = repo_activity_counts.get(r.get("full_name", ""), 0)
        most_active_repos.append(serialized)

    lang_dist = compute_language_distribution(repos)
    weekly = group_contributions_by_week(all_days)[-12:]
    monthly = group_contributions_by_month(all_days)[-12:]

    return {
        "range": range_key,
        "overview": {
            "public_repositories": len(public_repos) if repos else (user or {}).get("public_repos", 0),
            "total_repositories": len(repos),
            "total_stars": total_stars,
            "total_forks": total_forks,
            "open_issues": total_open_issues,
            "contributions_in_period": total_contributions_period,
            "commits_reported_yearly": gh_totals.get("total_commit_contributions"),
            "commits_in_events_period": push_commits,
            "pull_requests_yearly": gh_totals.get("total_pull_request_contributions"),
            "pull_requests_events_period": pr_events,
            "issues_yearly": gh_totals.get("total_issue_contributions"),
            "issues_events_period": issue_events,
            "reviews_yearly": gh_totals.get("total_pull_request_review_contributions"),
            "current_streak": current_streak,
            "longest_streak": longest_streak,
        },
        "data_attribution": {
            "contributions_source": "github_graphql" if snapshot else "unavailable",
            "events_note": "Activity events reflect GitHub Public Events API (max 300 events / 90 days).",
            "coding_hours_note": "DevPulse does not measure or estimate actual coding hours.",
        },
        "daily_activity": period_days,
        "weekly_activity": weekly,
        "monthly_activity": monthly,
        "top_languages": lang_dist["languages"][:8],
        "most_active_repositories": most_active_repos,
        "last_synced_at": iso_utc((user or {}).get("last_synced_at")),
        "has_synced_data": bool(repos or all_days or activities),
    }


def get_contributions_analytics(
    db: Database,
    user_id: str,
    range_key: str = "365d",
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> Dict[str, Any]:
    days_count = RANGE_DAYS.get(range_key, 365)
    all_days = _get_contribution_days(db, user_id, days_count=365)
    filtered_days = _get_contribution_days(
        db,
        user_id,
        days_count=None if start_date else days_count,
        start_date=start_date,
        end_date=end_date,
    )

    total = sum(int(d.get("count", 0)) for d in filtered_days)
    active_days = sum(1 for d in filtered_days if int(d.get("count", 0)) > 0)
    avg_per_day = round(total / len(filtered_days), 2) if filtered_days else 0.0
    current_streak, longest_streak = calculate_streaks(all_days)
    most_productive = find_most_productive_day(filtered_days)

    snapshot = db.analytics_snapshots.find_one(
        {"user_id": user_id, "period_type": "github_graphql_yearly"},
        sort=[("computed_at", -1)],
    )
    gh_metrics = (snapshot or {}).get("metrics", {})

    return {
        "range": range_key,
        "calendar": all_days,
        "filtered_daily": filtered_days,
        "weekly": group_contributions_by_week(filtered_days),
        "monthly": group_contributions_by_month(filtered_days),
        "by_weekday": group_contributions_by_weekday(filtered_days),
        "summary": {
            "total_contributions": total,
            "active_days": active_days,
            "days_in_range": len(filtered_days),
            "average_per_day": avg_per_day,
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "most_productive_day": most_productive,
        },
        "github_reported": {
            "total_commit_contributions": gh_metrics.get("total_commit_contributions"),
            "total_pull_request_contributions": gh_metrics.get("total_pull_request_contributions"),
            "total_issue_contributions": gh_metrics.get("total_issue_contributions"),
            "total_pull_request_review_contributions": gh_metrics.get("total_pull_request_review_contributions"),
            "total_repository_contributions": gh_metrics.get("total_repository_contributions"),
            "restricted_contributions_count": gh_metrics.get("restricted_contributions_count"),
            "source_available": snapshot is not None,
        },
        "notes": {
            "github_vs_calculated": "Totals under github_reported come directly from GitHub GraphQL. Streaks, averages, and weekday totals are calculated by DevPulse from daily contribution counts.",
            "coding_hours": "Actual coding hours are not measured.",
        },
    }


def get_weekly_report(db: Database, user_id: str, week_offset: int = 0) -> Dict[str, Any]:
    """Build a factual weekly productivity report compared against the previous week."""
    today = datetime.now(timezone.utc).date()
    current_monday = today - timedelta(days=today.weekday())
    start_date = current_monday - timedelta(weeks=max(0, week_offset))
    end_date = start_date + timedelta(days=6)
    prev_start = start_date - timedelta(days=7)
    prev_end = start_date - timedelta(days=1)

    curr_days = _get_contribution_days(
        db, user_id, start_date=start_date.isoformat(), end_date=end_date.isoformat()
    )
    prev_days = _get_contribution_days(
        db, user_id, start_date=prev_start.isoformat(), end_date=prev_end.isoformat()
    )

    curr_total = sum(int(d.get("count", 0)) for d in curr_days)
    prev_total = sum(int(d.get("count", 0)) for d in prev_days)

    curr_start_dt = datetime(start_date.year, start_date.month, start_date.day, tzinfo=timezone.utc)
    curr_end_dt = datetime(end_date.year, end_date.month, end_date.day, 23, 59, 59, tzinfo=timezone.utc)
    prev_start_dt = datetime(prev_start.year, prev_start.month, prev_start.day, tzinfo=timezone.utc)
    prev_end_dt = datetime(prev_end.year, prev_end.month, prev_end.day, 23, 59, 59, tzinfo=timezone.utc)

    curr_events = list(
        db.activities.find({"user_id": user_id, "created_at": {"$gte": curr_start_dt, "$lte": curr_end_dt}})
    )
    prev_events = list(
        db.activities.find({"user_id": user_id, "created_at": {"$gte": prev_start_dt, "$lte": prev_end_dt}})
    )

    def _summarize_events(events: List[Dict[str, Any]]) -> Dict[str, Any]:
        repo_counts: Dict[str, int] = defaultdict(int)
        commits = 0
        prs = 0
        issues = 0
        for e in events:
            rn = e.get("repo_name")
            if rn:
                repo_counts[rn] += 1
            cat = e.get("category")
            if cat == "commit":
                commits += int((e.get("metadata") or {}).get("commit_count", 1))
            elif cat == "pull_request":
                prs += 1
            elif cat == "issue":
                issues += 1
        return {
            "active_repos": sorted(repo_counts.items(), key=lambda x: x[1], reverse=True),
            "commits": commits,
            "pull_requests": prs,
            "issues": issues,
            "total_events": len(events),
        }

    curr_summary = _summarize_events(curr_events)
    prev_summary = _summarize_events(prev_events)

    # Determine most active repo & language based on user's repos
    repos_by_name = {
        r["full_name"]: r
        for r in db.repositories.find({"user_id": user_id}, {"full_name": 1, "language": 1})
    }
    most_active_repo = (
        curr_summary["active_repos"][0][0] if curr_summary["active_repos"] else None
    )

    lang_weights: Dict[str, int] = defaultdict(int)
    for repo_name, count in curr_summary["active_repos"]:
        repo_doc = repos_by_name.get(repo_name)
        lang = (repo_doc or {}).get("language")
        if lang and lang != "Unknown":
            lang_weights[lang] += count
    most_active_language = (
        max(lang_weights.items(), key=lambda x: x[1])[0] if lang_weights else None
    )

    return {
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "previous_start_date": prev_start.isoformat(),
            "previous_end_date": prev_end.isoformat(),
            "week_offset": week_offset,
        },
        "metrics": {
            "total_contributions": curr_total,
            "active_repositories_count": len(curr_summary["active_repos"]),
            "commits_from_events": curr_summary["commits"],
            "pull_requests_from_events": curr_summary["pull_requests"],
            "issues_from_events": curr_summary["issues"],
            "most_active_repository": most_active_repo,
            "most_active_language": most_active_language,
        },
        "comparison": {
            "previous_total_contributions": prev_total,
            "contributions_delta": curr_total - prev_total,
            "contributions_pct_change": safe_pct_change(curr_total, prev_total),
            "previous_active_repositories_count": len(prev_summary["active_repos"]),
            "previous_commits_from_events": prev_summary["commits"],
            "previous_pull_requests_from_events": prev_summary["pull_requests"],
            "previous_issues_from_events": prev_summary["issues"],
        },
        "daily_breakdown": curr_days,
        "active_repositories": [
            {
                "full_name": name,
                "events": count,
                "language": (repos_by_name.get(name) or {}).get("language") or "Unknown",
            }
            for name, count in curr_summary["active_repos"][:10]
        ],
        "limitations": (
            "Commits, pull requests, and issues counts reflect GitHub Public Events API data "
            "within the selected week (limited to the last 90 days / 300 events by GitHub). "
            "Total contributions come from the GitHub GraphQL contribution calendar."
        ),
    }


def _maybe_oid(val: str):
    from bson import ObjectId
    try:
        return ObjectId(val)
    except Exception:
        return val
