# DevPulse REST API Reference

Base URL: `http://localhost:8000/api/v1`

All protected endpoints require either the HTTP-only `devpulse_session` cookie or an `Authorization: Bearer <jwt>` header.

## Health

- `GET /health` — Service and MongoDB connectivity check.

## Authentication

- `GET /api/v1/auth/config` — Returns whether GitHub OAuth is configured and requested scopes.
- `GET /api/v1/auth/github/login` — Redirects to GitHub OAuth authorize screen with signed `state` cookie.
- `GET /api/v1/auth/github/callback` — Validates `state`, exchanges code, encrypts token in MongoDB, starts initial sync, sets session cookie.
- `GET /api/v1/auth/me` *(auth)* — Returns current user profile & token status (never returns tokens).
- `POST /api/v1/auth/logout` — Clears session cookies.
- `DELETE /api/v1/auth/disconnect` *(auth)* — Deletes encrypted GitHub token and all synced records for the user.

## Analytics

- `GET /api/v1/dashboard/summary?range=7d|30d|90d|365d` *(auth)* — KPI overview, daily/weekly/monthly series, top languages, most active repositories, and data attribution notes.
- `GET /api/v1/contributions?range=365d&start_date=YYYY-MM-DD&end_date=YYYY-MM-DD` *(auth)* — GraphQL contribution calendar, streaks, weekday averages, monthly trends, and GitHub-reported totals.

## Repositories & Languages

- `GET /api/v1/repositories?search=&language=&sort=updated|stars|forks|name&page=1&per_page=20` *(auth)* — Paginated repository list with search, filter, and sort.
- `GET /api/v1/repositories/{owner}/{repo}` *(auth)* — Repository metadata, language bytes, recent commits (live GitHub API), and tracked events.
- `GET /api/v1/languages` *(auth)* — Aggregated language byte statistics, percentages, repository counts, and stars per language.

## Activity & Reports

- `GET /api/v1/activity?category=&repo=&days=90&page=1&per_page=25` *(auth)* — Paginated activity timeline with category and top-repo breakdowns.
- `GET /api/v1/reports/weekly?week_offset=0` *(auth)* — Weekly productivity report compared against previous week.
- `GET /api/v1/reports/weekly/export?format=csv|pdf&week_offset=0` *(auth)* — Downloads the weekly report as CSV or PDF.

## Sync & Settings

- `POST /api/v1/sync/trigger` *(auth)* — Triggers a manual GitHub sync (guarded against concurrent runs per user).
- `GET /api/v1/sync/status` *(auth)* — Latest sync job status and recent sync history.
- `PATCH /api/v1/settings/preferences` *(auth)* — Updates display name, default date range, auto-sync toggle, and interval.

## Error Format

```json
{
  "success": false,
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable error description",
    "details": null
  }
}
```
