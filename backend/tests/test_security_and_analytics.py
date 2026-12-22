from datetime import date, timedelta

from app.core.security import (
    create_session_token,
    decode_session_token,
    decrypt_token,
    encrypt_token,
    generate_oauth_state,
    sign_oauth_state,
    verify_oauth_state,
)
from app.services.contribution_service import (
    calculate_streaks,
    compute_language_distribution,
    find_most_productive_day,
    group_contributions_by_month,
    group_contributions_by_week,
)
from app.services.github_service import normalize_github_event
from app.utils.helpers import sanitize_csv_cell


def test_token_encryption_roundtrip():
    raw = "gho_secret_oauth_token_example"
    encrypted = encrypt_token(raw)
    assert encrypted != raw
    assert decrypt_token(encrypted) == raw


def test_oauth_state_signing_and_verification():
    state = generate_oauth_state()
    signed = sign_oauth_state(state)
    assert verify_oauth_state(signed, state) is True
    assert verify_oauth_state(signed, "tampered-state") is False
    assert verify_oauth_state("bad.sig", state) is False
    assert verify_oauth_state(None, state) is False


def test_jwt_session_token():
    token = create_session_token("user-abc", "devuser")
    payload = decode_session_token(token)
    assert payload is not None
    assert payload["sub"] == "user-abc"
    assert payload["username"] == "devuser"
    assert decode_session_token("invalid.jwt.token") is None


def test_calculate_streaks():
    today = date(2026, 5, 10)
    days = [
        {"date": (today - timedelta(days=10)).isoformat(), "count": 2},
        {"date": (today - timedelta(days=9)).isoformat(), "count": 5},
        {"date": (today - timedelta(days=8)).isoformat(), "count": 1},
        {"date": (today - timedelta(days=7)).isoformat(), "count": 3},
        {"date": (today - timedelta(days=6)).isoformat(), "count": 0},
        {"date": (today - timedelta(days=2)).isoformat(), "count": 4},
        {"date": (today - timedelta(days=1)).isoformat(), "count": 1},
        {"date": today.isoformat(), "count": 2},
    ]
    current, longest = calculate_streaks(days, today=today)
    assert current == 3
    assert longest == 4


def test_calculate_streaks_empty():
    assert calculate_streaks([]) == (0, 0)


def test_find_most_productive_day():
    days = [
        {"date": "2026-05-04", "count": 2},  # Monday
        {"date": "2026-05-05", "count": 9},  # Tuesday
        {"date": "2026-05-12", "count": 4},  # Tuesday
    ]
    result = find_most_productive_day(days)
    assert result["weekday"] == "Tuesday"
    assert result["weekday_total"] == 13
    assert result["peak_date"] == "2026-05-05"
    assert result["peak_count"] == 9


def test_group_weekly_and_monthly():
    days = [
        {"date": "2026-05-04", "count": 3},
        {"date": "2026-05-06", "count": 2},
        {"date": "2026-06-01", "count": 5},
    ]
    weekly = group_contributions_by_week(days)
    monthly = group_contributions_by_month(days)
    assert len(weekly) == 2
    assert weekly[0]["contributions"] == 5
    assert monthly == [
        {"period": "2026-05", "contributions": 5},
        {"period": "2026-06", "contributions": 5},
    ]


def test_compute_language_distribution():
    repos = [
        {"language": "Python", "stargazers_count": 10, "languages": {"Python": 800, "Shell": 200}},
        {"language": "TypeScript", "stargazers_count": 5, "languages": {"TypeScript": 1000}},
    ]
    dist = compute_language_distribution(repos)
    assert dist["total_bytes"] == 2000
    assert dist["most_used"] == "TypeScript"
    assert dist["languages"][0]["percentage"] == 50.0


def test_normalize_github_event_push():
    event = {
        "id": "999",
        "type": "PushEvent",
        "repo": {"name": "octodev/devpulse"},
        "payload": {
            "ref": "refs/heads/main",
            "size": 2,
            "commits": [{"message": "feat: add charts"}],
        },
        "created_at": "2026-05-10T10:00:00Z",
    }
    norm = normalize_github_event(event)
    assert norm["category"] == "commit"
    assert "2 commits" in norm["title"]
    assert norm["repo_name"] == "octodev/devpulse"


def test_sanitize_csv_cell():
    assert sanitize_csv_cell("=SUM(A1:A2)") == "'=SUM(A1:A2)"
    assert sanitize_csv_cell("normal") == "normal"
