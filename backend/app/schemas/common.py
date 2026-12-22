from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class UserPreferencesUpdate(BaseModel):
    display_name: Optional[str] = Field(default=None, max_length=100)
    default_date_range: Optional[str] = Field(default=None, pattern="^(7d|30d|90d|365d)$")
    auto_sync_enabled: Optional[bool] = None
    sync_interval_minutes: Optional[int] = Field(default=None, ge=15, le=1440)
    timezone: Optional[str] = Field(default=None, max_length=64)
    compact_charts: Optional[bool] = None


class UserResponse(BaseModel):
    id: str
    github_id: int
    username: str
    display_name: Optional[str] = None
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    blog: Optional[str] = None
    html_url: Optional[str] = None
    public_repos: int = 0
    public_gists: int = 0
    followers: int = 0
    following: int = 0
    github_created_at: Optional[str] = None
    token_status: str = "valid"
    scopes: List[str] = Field(default_factory=list)
    last_synced_at: Optional[str] = None
    preferences: Dict[str, Any] = Field(default_factory=dict)


class ApiResponse(BaseModel):
    success: bool = True
    data: Any = None
    meta: Optional[Dict[str, Any]] = None
    message: Optional[str] = None
