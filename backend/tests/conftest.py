import os
import sys
from pathlib import Path

import mongomock
import pytest
from fastapi.testclient import TestClient

os.environ["APP_ENV"] = "test"
os.environ["SYNC_ENABLED"] = "false"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret-key-at-least-32-characters"
os.environ["TOKEN_ENCRYPTION_KEY"] = "test-token-encryption-key-for-fernet-tests"
os.environ["GITHUB_CLIENT_ID"] = "test-client-id"
os.environ["GITHUB_CLIENT_SECRET"] = "test-client-secret"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.security import create_session_token, encrypt_token
from app.database.mongodb import get_db, mongo_manager
from app.main import app
from app.middleware.rate_limit import rate_limiter
from app.utils.helpers import utc_now


@pytest.fixture
def mock_db():
    client = mongomock.MongoClient()
    db = client["devpulse_test"]
    mongo_manager.set_database(db, client)
    yield db
    client.close()


@pytest.fixture
def client(mock_db):
    rate_limiter.clear()
    app.dependency_overrides[get_db] = lambda: mock_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


@pytest.fixture
def seeded_user(mock_db):
    now = utc_now()
    user_doc = {
        "github_id": 12345,
        "username": "octodev",
        "display_name": "Octo Dev",
        "email": "octo@example.com",
        "avatar_url": "https://avatars.githubusercontent.com/u/12345",
        "bio": "Building developer tools",
        "html_url": "https://github.com/octodev",
        "public_repos": 2,
        "followers": 10,
        "following": 5,
        "last_synced_at": now,
        "preferences": {
            "default_date_range": "30d",
            "auto_sync_enabled": True,
            "sync_interval_minutes": 30,
            "timezone": "UTC",
            "compact_charts": False,
        },
        "created_at": now,
        "updated_at": now,
    }
    uid = mock_db.users.insert_one(user_doc).inserted_id
    user_id = str(uid)
    mock_db.github_accounts.insert_one(
        {
            "user_id": user_id,
            "github_id": 12345,
            "encrypted_access_token": encrypt_token("gho_fake_test_token_123"),
            "scopes": ["read:user", "user:email", "public_repo"],
            "token_status": "valid",
            "created_at": now,
            "updated_at": now,
        }
    )
    token = create_session_token(user_id=user_id, username="octodev")
    return {"user_id": user_id, "username": "octodev", "token": token}
