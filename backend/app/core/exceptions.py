from typing import Any, Optional


class AppException(Exception):
    """Base structured application error."""

    def __init__(
        self,
        message: str,
        status_code: int = 400,
        code: str = "APP_ERROR",
        details: Optional[Any] = None,
    ):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.details = details


class UnauthorizedException(AppException):
    def __init__(self, message: str = "Authentication required.", code: str = "UNAUTHORIZED"):
        super().__init__(message=message, status_code=401, code=code)


class GitHubTokenInvalidException(AppException):
    def __init__(
        self,
        message: str = "Your GitHub authorization has expired or been revoked. Please reconnect your GitHub account.",
    ):
        super().__init__(message=message, status_code=401, code="GITHUB_TOKEN_INVALID")


class GitHubRateLimitException(AppException):
    def __init__(self, reset_at: Optional[str] = None):
        details = {"reset_at": reset_at} if reset_at else None
        super().__init__(
            message="GitHub API rate limit exceeded. Please wait before retrying.",
            status_code=429,
            code="GITHUB_RATE_LIMITED",
            details=details,
        )


class GitHubOAuthNotConfiguredException(AppException):
    def __init__(self):
        super().__init__(
            message="GitHub OAuth is not configured on the server. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET.",
            status_code=503,
            code="GITHUB_OAUTH_NOT_CONFIGURED",
        )


class NotFoundException(AppException):
    def __init__(self, message: str = "Resource not found."):
        super().__init__(message=message, status_code=404, code="NOT_FOUND")


class SyncInProgressException(AppException):
    def __init__(self):
        super().__init__(
            message="A data sync is already running for your account.",
            status_code=409,
            code="SYNC_IN_PROGRESS",
        )
