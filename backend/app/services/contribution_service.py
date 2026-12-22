from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def calculate_streaks(
    days: List[Dict[str, Any]],
    today: Optional[date] = None,
) -> Tuple[int, int]:
    """
    Calculate (current_streak, longest_streak) from sorted contribution day entries.
    Each item has keys: 'date' (YYYY-MM-DD) and 'count' (int).
    """
    if not days:
        return 0, 0

    count_by_date: Dict[date, int] = {}
    for entry in days:
        try:
            d = date.fromisoformat(entry["date"])
            count_by_date[d] = count_by_date.get(d, 0) + int(entry.get("count", 0))
        except (KeyError, ValueError, TypeError):
            continue

    if not count_by_date:
        return 0, 0

    sorted_dates = sorted(count_by_date.keys())
    longest = 0
    running = 0
    prev_date: Optional[date] = None

    for d in sorted_dates:
        if count_by_date[d] > 0:
            if prev_date is not None and (d - prev_date).days == 1:
                running += 1
            else:
                running = 1
            if running > longest:
                longest = running
        else:
            running = 0
        prev_date = d

    # Current streak checks backwards from today (or yesterday if today has 0 so far)
    ref_today = today or datetime.now(timezone.utc).date()
    current = 0
    cursor = ref_today
    if count_by_date.get(cursor, 0) == 0:
        cursor = ref_today - timedelta(days=1)

    while count_by_date.get(cursor, 0) > 0:
        current += 1
        cursor -= timedelta(days=1)

    return current, longest


def find_most_productive_day(days: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Return the weekday with highest total contributions and the single peak date."""
    if not days:
        return {"weekday": None, "weekday_total": 0, "peak_date": None, "peak_count": 0}

    weekday_totals = defaultdict(int)
    peak_date = None
    peak_count = 0

    for entry in days:
        try:
            d = date.fromisoformat(entry["date"])
            count = int(entry.get("count", 0))
        except (KeyError, ValueError, TypeError):
            continue
        weekday_totals[d.weekday()] += count
        if count > peak_count:
            peak_count = count
            peak_date = entry["date"]

    if not weekday_totals or max(weekday_totals.values()) == 0:
        return {"weekday": None, "weekday_total": 0, "peak_date": None, "peak_count": 0}

    best_wd = max(weekday_totals.items(), key=lambda item: item[1])
    return {
        "weekday": DAY_NAMES[best_wd[0]],
        "weekday_total": best_wd[1],
        "peak_date": peak_date,
        "peak_count": peak_count,
    }


def group_contributions_by_week(days: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    buckets: Dict[str, int] = defaultdict(int)
    for entry in days:
        try:
            d = date.fromisoformat(entry["date"])
            count = int(entry.get("count", 0))
        except (KeyError, ValueError, TypeError):
            continue
        week_start = d - timedelta(days=d.weekday())
        buckets[week_start.isoformat()] += count
    return [{"period": k, "contributions": v} for k, v in sorted(buckets.items())]


def group_contributions_by_month(days: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    buckets: Dict[str, int] = defaultdict(int)
    for entry in days:
        raw_date = entry.get("date", "")
        if len(raw_date) < 7:
            continue
        month_key = raw_date[:7]
        buckets[month_key] += int(entry.get("count", 0))
    return [{"period": k, "contributions": v} for k, v in sorted(buckets.items())]


def group_contributions_by_weekday(days: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    totals = [0] * 7
    counts = [0] * 7
    for entry in days:
        try:
            d = date.fromisoformat(entry["date"])
            c = int(entry.get("count", 0))
        except (KeyError, ValueError, TypeError):
            continue
        totals[d.weekday()] += c
        counts[d.weekday()] += 1
    return [
        {
            "day": DAY_NAMES[i][:3],
            "full_day": DAY_NAMES[i],
            "total": totals[i],
            "average": round(totals[i] / counts[i], 2) if counts[i] else 0.0,
        }
        for i in range(7)
    ]


def compute_language_distribution(repos: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Aggregate repository primary languages and byte-level language statistics."""
    byte_totals: Dict[str, int] = defaultdict(int)
    repo_counts: Dict[str, int] = defaultdict(int)
    stars_by_lang: Dict[str, int] = defaultdict(int)

    for repo in repos:
        primary = repo.get("language") or "Unknown"
        if primary and primary != "Unknown":
            repo_counts[primary] += 1
            stars_by_lang[primary] += int(repo.get("stargazers_count", 0))

        langs = repo.get("languages") or {}
        if langs:
            for lang, num_bytes in langs.items():
                if isinstance(num_bytes, (int, float)) and num_bytes > 0:
                    byte_totals[lang] += int(num_bytes)
        elif primary and primary != "Unknown":
            # Keep language visible even if byte stats were not yet fetched
            byte_totals.setdefault(primary, 0)

    total_bytes = sum(byte_totals.values())
    all_langs = set(byte_totals.keys()) | set(repo_counts.keys())

    languages = []
    for lang in all_langs:
        b = byte_totals.get(lang, 0)
        rc = repo_counts.get(lang, 0)
        pct = round((b / total_bytes) * 100.0, 2) if total_bytes > 0 else 0.0
        languages.append(
            {
                "language": lang,
                "bytes": b,
                "percentage": pct,
                "repo_count": rc,
                "stars": stars_by_lang.get(lang, 0),
            }
        )

    languages.sort(key=lambda item: (item["bytes"], item["repo_count"], item["stars"]), reverse=True)
    return {
        "total_bytes": total_bytes,
        "total_languages": len(languages),
        "most_used": languages[0]["language"] if languages else None,
        "languages": languages,
    }
