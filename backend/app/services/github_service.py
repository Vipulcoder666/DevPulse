import asyncio
import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

import httpx

from app.core.config import get_settings
from app.core.exceptions import (
    AppException,
    GitHubRateLimitException,
    GitHubTokenInvalidException,
)

logger = logging.getLogger(__name__)

CONTRIBUTIONS_GRAPHQL_QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      totalPullRequestReviewContributions
      totalRepositoryContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            color
            weekday
          }
        }
      }
      commitContributionsByRepository(maxRepositories: 25) {
        repository {
          nameWithOwner
          primaryLanguage {
            name
          }
        }
        contributions(first: 1) {
          totalCount
        }
      }
    }
  }
}
"""


class GitHubService:
    """Reusable GitHub REST & GraphQL API client with retry and rate-limit awareness."""

    def __init__(self, access_token: Optional[str] = None) -> None:
        self.settings = get_settings()
        self._access_token = access_token
        self.rate_limit_remaining: Optional[int] = None
        self.rate_limit_reset: Optional[int] = None

    def _headers(self) -> Dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": f"{self.settings.app_name}/1.0",
        }
        if self._access_token:
            headers["Authorization"] = f"Bearer {self._access_token}"
        return headers

    def _update_rate_limit(self, headers: httpx.Headers) -> None:
        remaining = headers.get("x-ratelimit-remaining")
        reset = headers.get("x-ratelimit-reset")
        if remaining is not None:
            try:
                self.rate_limit_remaining = int(remaining)
            except ValueError:
                pass
        if reset is not None:
            try:
                self.rate_limit_reset = int(reset)
            except ValueError:
                pass

    def _reset_iso(self) -> Optional[str]:
        if self.rate_limit_reset:
            return datetime.fromtimestamp(self.rate_limit_reset, tz=timezone.utc).isoformat()
        return None

    async def _request(
        self,
        method: str,
        url: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        extra_headers: Optional[Dict[str, str]] = None,
    ) -> httpx.Response:
        headers = self._headers()
        if extra_headers:
            headers.update(extra_headers)

        max_retries = max(1, self.settings.github_max_retries)
        last_exc: Optional[Exception] = None

        async with httpx.AsyncClient(timeout=self.settings.github_api_timeout_seconds) as client:
            for attempt in range(max_retries):
                try:
                    response = await client.request(
                        method,
                        url,
                        params=params,
                        json=json_body,
                        headers=headers,
                    )
                    self._update_rate_limit(response.headers)

                    if response.status_code == 401:
                        raise GitHubTokenInvalidException()

                    if response.status_code == 403:
                        remaining = response.headers.get("x-ratelimit-remaining")
                        if remaining == "0" or "rate limit" in response.text.lower():
                            raise GitHubRateLimitException(reset_at=self._reset_iso())
                        raise AppException(
                            message="GitHub denied access to the requested resource.",
                            status_code=403,
                            code="GITHUB_FORBIDDEN",
                        )

                    if response.status_code == 429:
                        raise GitHubRateLimitException(reset_at=self._reset_iso())

                    if response.status_code >= 500:
                        if attempt < max_retries - 1:
                            await asyncio.sleep(0.5 * (2**attempt))
                            continue
                        raise AppException(
                            message="GitHub API is temporarily unavailable.",
                            status_code=502,
                            code="GITHUB_UPSTREAM_ERROR",
                        )

                    return response

                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    last_exc = exc
                    if attempt < max_retries - 1:
                        await asyncio.sleep(0.5 * (2**attempt))
                        continue
                    logger.warning("GitHub request failed after retries: %s", exc)
                    raise AppException(
                        message="Failed to reach GitHub API. Please try again later.",
                        status_code=502,
                        code="GITHUB_NETWORK_ERROR",
                    ) from last_exc

        raise AppException("GitHub API request failed.", status_code=502, code="GITHUB_ERROR")

    async def exchange_code_for_token(self, code: str) -> Dict[str, Any]:
        """Exchange an OAuth authorization code for an access token."""
        url = "https://github.com/login/oauth/access_token"
        payload = {
            "client_id": self.settings.github_client_id,
            "client_secret": self.settings.github_client_secret,
            "code": code,
            "redirect_uri": self.settings.github_oauth_redirect_uri,
        }
        async with httpx.AsyncClient(timeout=self.settings.github_api_timeout_seconds) as client:
            response = await client.post(
                url,
                data=payload,
                headers={"Accept": "application/json", "User-Agent": f"{self.settings.app_name}/1.0"},
            )
        if response.status_code != 200:
            raise AppException(
                message="Failed to exchange GitHub authorization code.",
                status_code=502,
                code="GITHUB_OAUTH_EXCHANGE_FAILED",
            )
        data = response.json()
        if "error" in data or not data.get("access_token"):
            raise AppException(
                message=data.get("error_description") or "GitHub OAuth authorization failed.",
                status_code=400,
                code="GITHUB_OAUTH_ERROR",
            )
        return data

    async def get_authenticated_user(self) -> Dict[str, Any]:
        response = await self._request("GET", f"{self.settings.github_api_base_url}/user")
        response.raise_for_status()
        return response.json()

    async def get_primary_email(self) -> Optional[str]:
        try:
            response = await self._request("GET", f"{self.settings.github_api_base_url}/user/emails")
            if response.status_code != 200:
                return None
            emails = response.json()
            for item in emails:
                if item.get("primary") and item.get("verified"):
                    return item.get("email")
            for item in emails:
                if item.get("verified"):
                    return item.get("email")
            return None
        except AppException:
            return None

    async def get_repositories(self, max_pages: int = 5) -> List[Dict[str, Any]]:
        """Fetch paginated repositories for the authenticated user."""
        repos: List[Dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            response = await self._request(
                "GET",
                f"{self.settings.github_api_base_url}/user/repos",
                params={
                    "per_page": 100,
                    "page": page,
                    "sort": "updated",
                    "direction": "desc",
                    "affiliation": "owner,collaborator",
                },
            )
            if response.status_code != 200:
                break
            batch = response.json()
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < 100:
                break
        return repos

    async def get_repository_languages(self, full_name: str) -> Dict[str, int]:
        try:
            response = await self._request(
                "GET",
                f"{self.settings.github_api_base_url}/repos/{full_name}/languages",
            )
            if response.status_code != 200:
                return {}
            data = response.json()
            return data if isinstance(data, dict) else {}
        except AppException:
            return {}

    async def get_repository_commits(
        self,
        full_name: str,
        *,
        since: Optional[datetime] = None,
        per_page: int = 20,
    ) -> List[Dict[str, Any]]:
        params: Dict[str, Any] = {"per_page": min(per_page, 100)}
        if since:
            params["since"] = since.astimezone(timezone.utc).isoformat()
        try:
            response = await self._request(
                "GET",
                f"{self.settings.github_api_base_url}/repos/{full_name}/commits",
                params=params,
            )
            if response.status_code != 200:
                return []
            data = response.json()
            return data if isinstance(data, list) else []
        except AppException:
            return []

    async def get_repository_detail(self, owner: str, repo: str) -> Dict[str, Any]:
        response = await self._request(
            "GET",
            f"{self.settings.github_api_base_url}/repos/{owner}/{repo}",
        )
        if response.status_code == 404:
            raise AppException("Repository not found on GitHub.", status_code=404, code="NOT_FOUND")
        response.raise_for_status()
        return response.json()

    async def get_public_events(self, username: str, max_pages: int = 3) -> List[Dict[str, Any]]:
        """Fetch recent GitHub public events (GitHub limits to 300 events / 90 days)."""
        events: List[Dict[str, Any]] = []
        for page in range(1, max_pages + 1):
            response = await self._request(
                "GET",
                f"{self.settings.github_api_base_url}/users/{username}/events/public",
                params={"per_page": 100, "page": page},
            )
            if response.status_code != 200:
                break
            batch = response.json()
            if not batch:
                break
            events.extend(batch)
            if len(batch) < 100:
                break
        return events

    async def get_contributions_graphql(
        self,
        username: str,
        *,
        from_dt: Optional[datetime] = None,
        to_dt: Optional[datetime] = None,
    ) -> Optional[Dict[str, Any]]:
        """Fetch contribution calendar & totals via GitHub GraphQL API."""
        now = datetime.now(timezone.utc)
        to_date = to_dt or now
        from_date = from_dt or (to_date - timedelta(days=364))

        response = await self._request(
            "POST",
            self.settings.github_graphql_url,
            json_body={
                "query": CONTRIBUTIONS_GRAPHQL_QUERY,
                "variables": {
                    "login": username,
                    "from": from_date.astimezone(timezone.utc).isoformat(),
                    "to": to_date.astimezone(timezone.utc).isoformat(),
                },
            },
        )
        if response.status_code != 200:
            logger.warning("GraphQL contributions request returned status=%s", response.status_code)
            return None
        payload = response.json()
        if payload.get("errors"):
            logger.warning("GraphQL contributions errors: %s", payload["errors"])
            return None
        user_data = (payload.get("data") or {}).get("user")
        if not user_data:
            return None
        return user_data.get("contributionsCollection")


def normalize_github_event(event: Dict[str, Any]) -> Dict[str, Any]:
    """Normalize a raw GitHub Event payload into a consistent activity document."""
    event_type = event.get("type", "UnknownEvent")
    repo_name = (event.get("repo") or {}).get("name", "")
    payload = event.get("payload") or {}
    repo_url = f"https://github.com/{repo_name}" if repo_name else None

    if event_type == "PushEvent":
        category = "commit"
        commits = payload.get("commits") or []
        count = payload.get("size") or len(commits)
        branch = (payload.get("ref") or "").replace("refs/heads/", "")
        title = f"Pushed {count} commit{'s' if count != 1 else ''} to {branch or 'branch'}"
        first_msg = commits[0].get("message", "").splitlines()[0] if commits else ""
        summary = first_msg or f"Push activity in {repo_name}"
        metadata = {"commit_count": count, "branch": branch, "commits": commits[:5]}
    elif event_type == "PullRequestEvent":
        category = "pull_request"
        pr = payload.get("pull_request") or {}
        action = payload.get("action", "updated")
        title = f"Pull request {action}: #{pr.get('number', '')} {pr.get('title', '')}".strip()
        summary = f"PR {action} in {repo_name}"
        repo_url = pr.get("html_url") or repo_url
        metadata = {"action": action, "number": pr.get("number"), "merged": pr.get("merged", False)}
    elif event_type == "IssuesEvent":
        category = "issue"
        issue = payload.get("issue") or {}
        action = payload.get("action", "updated")
        title = f"Issue {action}: #{issue.get('number', '')} {issue.get('title', '')}".strip()
        summary = f"Issue {action} in {repo_name}"
        repo_url = issue.get("html_url") or repo_url
        metadata = {"action": action, "number": issue.get("number")}
    elif event_type == "CreateEvent":
        category = "repository"
        ref_type = payload.get("ref_type", "repository")
        ref = payload.get("ref") or repo_name
        title = f"Created {ref_type}: {ref}"
        summary = f"New {ref_type} created in {repo_name}"
        metadata = {"ref_type": ref_type, "ref": ref}
    elif event_type == "WatchEvent":
        category = "star"
        title = f"Starred {repo_name}"
        summary = f"Added star to {repo_name}"
        metadata = {"action": payload.get("action", "started")}
    elif event_type == "ForkEvent":
        category = "fork"
        forkee = (payload.get("forkee") or {}).get("full_name", "")
        title = f"Forked {repo_name}"
        summary = f"Forked to {forkee}" if forkee else f"Forked {repo_name}"
        metadata = {"forkee": forkee}
    elif event_type == "PullRequestReviewEvent":
        category = "pull_request"
        pr = payload.get("pull_request") or {}
        title = f"Reviewed PR #{pr.get('number', '')}"
        summary = f"Pull request review submitted in {repo_name}"
        repo_url = pr.get("html_url") or repo_url
        metadata = {"number": pr.get("number")}
    elif event_type == "IssueCommentEvent":
        category = "issue"
        issue = payload.get("issue") or {}
        title = f"Commented on #{issue.get('number', '')}"
        summary = (payload.get("comment") or {}).get("body", "")[:140]
        repo_url = (payload.get("comment") or {}).get("html_url") or repo_url
        metadata = {"number": issue.get("number")}
    else:
        category = "other"
        title = f"{event_type.replace('Event', '')} in {repo_name}"
        summary = f"GitHub event: {event_type}"
        metadata = {"raw_action": payload.get("action")}

    return {
        "event_id": str(event.get("id")),
        "event_type": event_type,
        "category": category,
        "repo_name": repo_name,
        "title": title,
        "summary": summary,
        "url": repo_url,
        "metadata": metadata,
        "created_at": event.get("created_at"),
    }
