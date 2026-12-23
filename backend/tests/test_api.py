from datetime import datetime, timedelta, timezone


def test_health_endpoint(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["service"] == "DevPulse"
    assert body["version"] == "1.0.0"
    assert "timestamp" in body


def test_auth_config(client):
    resp = client.get("/api/v1/auth/config")
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["github_oauth_configured"] is True
    assert "read:user" in data["scopes"]


def test_protected_endpoint_requires_auth(client):
    resp = client.get("/api/v1/dashboard/summary")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHORIZED"


def test_github_login_redirects_with_state_cookie(client):
    resp = client.get("/api/v1/auth/github/login", follow_redirects=False)
    assert resp.status_code == 302
    assert "github.com/login/oauth/authorize" in resp.headers["location"]
    assert "devpulse_oauth_state" in resp.cookies


def test_callback_rejects_invalid_state(client):
    client.cookies.set("devpulse_oauth_state", "fake.signature")
    resp = client.get(
        "/api/v1/auth/github/callback?code=abc&state=wrong",
        follow_redirects=False,
    )
    assert resp.status_code == 302
    assert "error=invalid_state" in resp.headers["location"]


def test_me_and_logout(client, seeded_user):
    headers = {"Authorization": f"Bearer {seeded_user['token']}"}
    resp = client.get("/api/v1/auth/me", headers=headers)
    assert resp.status_code == 200
    data = resp.json()["data"]
    assert data["username"] == "octodev"
    assert "encrypted_access_token" not in data
    assert "access_token" not in data

    logout = client.post("/api/v1/auth/logout", headers=headers)
    assert logout.status_code == 200


def test_dashboard_repositories_languages_activity_and_reports(client, mock_db, seeded_user):
    uid = seeded_user["user_id"]
    now = datetime.now(timezone.utc)

    # Seed repositories
    mock_db.repositories.insert_many(
        [
            {
                "user_id": uid,
                "github_repo_id": 101,
                "name": "devpulse-api",
                "full_name": "octodev/devpulse-api",
                "owner": "octodev",
                "description": "FastAPI analytics backend",
                "language": "Python",
                "languages": {"Python": 5000, "Dockerfile": 300},
                "stargazers_count": 42,
                "forks_count": 7,
                "open_issues_count": 2,
                "default_branch": "main",
                "html_url": "https://github.com/octodev/devpulse-api",
                "visibility": "public",
                "private": False,
                "pushed_at": now,
            },
            {
                "user_id": uid,
                "github_repo_id": 102,
                "name": "devpulse-web",
                "full_name": "octodev/devpulse-web",
                "owner": "octodev",
                "description": "React dashboard UI",
                "language": "JavaScript",
                "languages": {"JavaScript": 4000, "CSS": 500},
                "stargazers_count": 15,
                "forks_count": 3,
                "open_issues_count": 1,
                "default_branch": "main",
                "html_url": "https://github.com/octodev/devpulse-web",
                "visibility": "public",
                "private": False,
                "pushed_at": now - timedelta(days=2),
            },
        ]
    )

    # Seed contributions & activities
    today_str = now.date().isoformat()
    mock_db.contributions.insert_one(
        {"user_id": uid, "date": today_str, "count": 6, "level": 3, "color": "#26a641"}
    )
    mock_db.activities.insert_one(
        {
            "user_id": uid,
            "event_id": "evt-1",
            "event_type": "PushEvent",
            "category": "commit",
            "repo_name": "octodev/devpulse-api",
            "title": "Pushed 3 commits to main",
            "summary": "Initial analytics endpoints",
            "url": "https://github.com/octodev/devpulse-api",
            "metadata": {"commit_count": 3},
            "created_at": now,
        }
    )

    headers = {"Authorization": f"Bearer {seeded_user['token']}"}

    # Dashboard
    dash = client.get("/api/v1/dashboard/summary?range=30d", headers=headers)
    assert dash.status_code == 200
    ov = dash.json()["data"]["overview"]
    assert ov["total_stars"] == 57
    assert ov["total_forks"] == 10
    assert ov["contributions_in_period"] == 6

    # Repositories filter & sort
    repos = client.get("/api/v1/repositories?language=Python&sort=stars", headers=headers)
    assert repos.status_code == 200
    assert len(repos.json()["data"]) == 1
    assert repos.json()["data"][0]["name"] == "devpulse-api"

    # Languages
    langs = client.get("/api/v1/languages", headers=headers)
    assert langs.status_code == 200
    assert langs.json()["data"]["most_used"] == "Python"

    # Activity
    act = client.get("/api/v1/activity?category=commit", headers=headers)
    assert act.status_code == 200
    assert len(act.json()["data"]) == 1

    # Weekly Report & Exports
    rep = client.get("/api/v1/reports/weekly?week_offset=0", headers=headers)
    assert rep.status_code == 200
    assert rep.json()["data"]["metrics"]["most_active_repository"] == "octodev/devpulse-api"

    csv_resp = client.get("/api/v1/reports/weekly/export?format=csv", headers=headers)
    assert csv_resp.status_code == 200
    assert "text/csv" in csv_resp.headers["content-type"]
    assert "DevPulse Weekly Productivity Report" in csv_resp.text

    pdf_resp = client.get("/api/v1/reports/weekly/export?format=pdf", headers=headers)
    assert pdf_resp.status_code == 200
    assert "application/pdf" in pdf_resp.headers["content-type"]
    assert pdf_resp.content.startswith(b"%PDF")


def test_update_preferences_and_disconnect(client, seeded_user):
    headers = {"Authorization": f"Bearer {seeded_user['token']}"}
    patch = client.patch(
        "/api/v1/settings/preferences",
        headers=headers,
        json={"display_name": "Updated Dev", "default_date_range": "90d", "auto_sync_enabled": False},
    )
    assert patch.status_code == 200
    data = patch.json()["data"]
    assert data["display_name"] == "Updated Dev"
    assert data["preferences"]["default_date_range"] == "90d"
    assert data["preferences"]["auto_sync_enabled"] is False

    disc = client.delete("/api/v1/auth/disconnect", headers=headers)
    assert disc.status_code == 200

    # After disconnect, /me should return 401
    after = client.get("/api/v1/auth/me", headers=headers)
    assert after.status_code == 401
