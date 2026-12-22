from functools import lru_cache
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_env: str = "development"
    app_name: str = "DevPulse"
    debug: bool = False
    log_level: str = "INFO"
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Security
    jwt_secret_key: str = Field(
        default="dev-only-insecure-secret-change-in-production-32chars",
        min_length=16,
    )
    token_encryption_key: str = Field(
        default="dev-only-encryption-key-change-in-production",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    session_expire_hours: int = 168
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    cookie_domain: str = ""
    session_cookie_name: str = "devpulse_session"
    oauth_state_cookie_name: str = "devpulse_oauth_state"

    # MongoDB
    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "devpulse"

    # GitHub OAuth
    github_client_id: str = ""
    github_client_secret: str = ""
    github_oauth_redirect_uri: str = "http://localhost:8000/api/v1/auth/github/callback"
    github_oauth_scopes: str = "read:user user:email public_repo"
    github_api_base_url: str = "https://api.github.com"
    github_graphql_url: str = "https://api.github.com/graphql"
    github_api_timeout_seconds: float = 20.0
    github_max_retries: int = 3

    # Background Sync
    sync_enabled: bool = True
    sync_interval_minutes: int = 30

    # Rate Limiting
    rate_limit_auth_per_minute: int = 20
    rate_limit_sync_per_minute: int = 6

    @property
    def cors_origins_list(self) -> List[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        if self.frontend_url and self.frontend_url not in origins:
            origins.append(self.frontend_url)
        return origins

    @property
    def github_oauth_configured(self) -> bool:
        return bool(self.github_client_id.strip() and self.github_client_secret.strip())

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
