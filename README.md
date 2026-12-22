# DevPulse — Developer Productivity & GitHub Analytics Platform

DevPulse is a full-stack developer analytics platform that connects to GitHub via OAuth 2.0 to aggregate, analyze, and visualize real repository, contribution, language, and activity metrics in a clean, dark-first dashboard.

> **Data Integrity Commitment:** DevPulse displays **real GitHub API data** only. It never fabricates production metrics, stars, commits, or coding hours. GitHub-reported totals are clearly distinguished from DevPulse-calculated metrics (streaks, averages, weekday totals).

---

## Features

- **GitHub OAuth 2.0 Authentication** — Secure OAuth login with HMAC-signed CSRF `state` verification, Fernet-encrypted token storage at rest in MongoDB, and HTTP-only session cookies.
- **Developer Dashboard** — Overview of public repositories, stars, forks, open issues, contributions, commits, PRs, issues, streaks, weekly/monthly activity charts, top languages, and most active repositories.
- **Contribution Analytics** — GitHub GraphQL contribution heatmap calendar, current and longest streak calculation, most productive day, monthly trends, weekday breakdowns, and custom date-range filters.
- **Repository Explorer & Detail Page** — Search, filter by language, sort by stars/forks/updated/name, pagination, language byte breakdowns, recent commits, and tracked activity per repository.
- **Activity Timeline** — Filterable timeline of pushes, pull requests, issues, repository creations, stars, and forks sourced from GitHub Public Events.
- **Language Analytics** — Byte-level distribution and repository counts across programming languages using the GitHub Repository Languages API.
- **Weekly Productivity Reports** — Week-over-week comparison with previous week, active repository summary, and **CSV / PDF export**.
- **Background Synchronization** — Periodic sync powered by APScheduler with per-user concurrency guards, manual refresh trigger, sync history tracking, and rate-limit awareness.
- **Settings** — Profile preferences, sync interval controls, authorized OAuth scopes overview, and full account disconnect (wipes encrypted token and synced data).

---

## Tech Stack

| Layer | Technologies |
| --- | --- |
| **Frontend** | React 18, Vite 6, Tailwind CSS 3, React Router 6, Axios, Recharts, Lucide React |
| **Backend** | Python 3.12, FastAPI, Pydantic v2, PyMongo, httpx, PyJWT, cryptography (Fernet), APScheduler, ReportLab |
| **Database** | MongoDB 7 |
| **External APIs** | GitHub OAuth 2.0, GitHub REST API v3, GitHub GraphQL API v4 |
| **Testing** | Pytest, pytest-asyncio, mongomock, Vitest, React Testing Library, ESLint, Ruff |
| **DevOps** | Docker, Docker Compose, Nginx, GitHub Actions CI |

---

## Architecture

```mermaid
flowchart LR
    Browser["React + Vite Frontend"] -->|HTTP-only Cookie / REST| API["FastAPI Backend"]
    API --> Mongo[("MongoDB")]
    API --> Scheduler["APScheduler"]
    Scheduler --> GH["GitHub REST & GraphQL APIs"]
    API --> GH
```

---

## Project Structure

```text
DevPulse/
├── .github/workflows/ci.yml        # GitHub Actions CI (lint, test, build, docker)
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py             # Auth dependency & cookie/bearer extraction
│   │   │   └── routes/             # auth, analytics, repositories, activity_reports, sync_settings
│   │   ├── core/                   # config, security (Fernet/JWT/HMAC), logging, exceptions
│   │   ├── database/mongodb.py     # MongoDB manager & unique/query indexes
│   │   ├── middleware/rate_limit.py# Sliding-window rate limiter + security headers
│   │   ├── scheduler/              # APScheduler periodic sync
│   │   ├── schemas/                # Pydantic request/response models
│   │   ├── services/               # github_service, contribution_service, analytics_service, sync_service, report_export
│   │   ├── utils/helpers.py        # Serializers, date helpers, CSV sanitization
│   │   └── main.py                 # FastAPI app factory & lifespan
│   ├── tests/                      # Pytest unit & integration tests (mongomock)
│   ├── Dockerfile                  # Multi-stage Python 3.12 image
│   ├── pyproject.toml              # Ruff & pytest configuration
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── charts/             # ContributionHeatmap
│   │   │   ├── common/             # ErrorBoundary, Skeletons, EmptyState, ErrorBanner, StatCard
│   │   │   └── layout/             # AppShell (Sidebar/Header), ProtectedRoute
│   │   ├── context/                # AuthContext, ToastContext
│   │   ├── pages/                  # Landing, Login, Dashboard, Contributions, Repositories, RepoDetail, Activity, Languages, Reports, Settings, 404
│   │   ├── services/api.js         # Centralized Axios client
│   │   ├── test/                   # Vitest + RTL tests
│   │   └── utils/format.js         # Formatting & language color helpers
│   ├── Dockerfile                  # Multi-stage Node 22 + Nginx image
│   ├── nginx.conf
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.js
├── docs/API.md                     # REST API reference
├── docker-compose.yml
├── .env.example
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

## Screenshots

> Add screenshots after running the app locally with your connected GitHub account:
> - `docs/screenshots/dashboard.png`
> - `docs/screenshots/contributions.png`
> - `docs/screenshots/repositories.png`
> - `docs/screenshots/reports.png`

---

## Prerequisites

- **Docker & Docker Compose** (recommended for running the full stack)
- Or for local development:
  - Python 3.12+
  - Node.js 20+ (22 recommended)
  - MongoDB 7.0+ running locally or a MongoDB Atlas URI
- A **GitHub OAuth App**

---

## GitHub OAuth Application Setup

1. Go to **GitHub → Settings → Developer settings → OAuth Apps → New OAuth App**.
2. Configure:
   - **Application name:** `DevPulse Local`
   - **Homepage URL:** `http://localhost:5173`
   - **Authorization callback URL:** `http://localhost:8000/api/v1/auth/github/callback`
3. Copy the **Client ID** and generate a **Client Secret**.
4. Add them to your `.env` file as `GITHUB_CLIENT_ID` and `GITHUB_CLIENT_SECRET`.

> Minimal scopes requested by default: `read:user user:email public_repo`.

---

## Environment Variables

Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

Generate strong secrets for `JWT_SECRET_KEY` and `TOKEN_ENCRYPTION_KEY`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

| Variable | Required | Description |
| --- | --- | --- |
| `JWT_SECRET_KEY` | Yes | Secret for signing session JWTs and HMAC OAuth state cookies |
| `TOKEN_ENCRYPTION_KEY` | Yes | Fernet key (or passphrase derived via SHA-256) to encrypt GitHub tokens at rest |
| `MONGODB_URI` | Yes | MongoDB connection string |
| `MONGODB_DB_NAME` | No | Database name (default: `devpulse`) |
| `GITHUB_CLIENT_ID` | Yes* | GitHub OAuth App Client ID |
| `GITHUB_CLIENT_SECRET` | Yes* | GitHub OAuth App Client Secret |
| `GITHUB_OAUTH_REDIRECT_URI` | Yes | Must match the callback URL registered in GitHub |
| `COOKIE_SECURE` | Prod | Set `true` behind HTTPS in production |
| `SYNC_INTERVAL_MINUTES` | No | Background sync interval (default: `30`) |
| `VITE_API_BASE_URL` | Yes | Backend API base URL baked into the frontend bundle |

---

## Quick Start with Docker Compose

```bash
cp .env.example .env
# Edit .env with your secrets and GitHub OAuth credentials
docker compose up --build
```

- Frontend: http://localhost:5173
- Backend API: http://localhost:8000
- OpenAPI / Swagger Docs: http://localhost:8000/docs
- Health check: http://localhost:8000/health

---

## Local Development Setup

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

---

## Testing & Linting

### Backend

```bash
cd backend
ruff check app tests
pytest -v
```

### Frontend

```bash
cd frontend
npm run lint
npm test -- --run
npm run build
```

---

## API Documentation

See [docs/API.md](./docs/API.md) for full endpoint documentation, or visit `/docs` on a running backend instance for interactive Swagger UI.

---

## Security Features

- OAuth 2.0 CSRF `state` signed with HMAC-SHA256 and verified in constant time.
- GitHub OAuth access tokens encrypted at rest using Fernet (`cryptography`).
- Tokens and secrets are never returned to the frontend or written to structured JSON logs.
- HTTP-only, `SameSite=Lax`, configurable `Secure` cookies for sessions.
- Strict CORS origin allowlist and security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`).
- Sliding-window rate limiting on `/api/v1/auth/github/*` and `POST /api/v1/sync/trigger`.
- CSV formula-injection sanitization in report exports.
- User-level MongoDB query isolation (`user_id` scoped on every read/write).

---

## Known Limitations

1. **GitHub Public Events API:** GitHub only retains up to **300 events from the last 90 days**. Activity timelines and weekly event-based commit/PR/issue counts reflect this window.
2. **Coding Hours:** DevPulse intentionally does **not** claim to measure actual coding hours, as Git commits and GitHub events do not reliably represent time spent coding.
3. **Language Byte Breakdown:** Sync fetches byte-level language statistics for the **30 most recently active repositories** per sync to preserve GitHub API rate limits.
4. **In-Memory Rate Limiter:** The default sliding-window rate limiter is in-memory per backend worker. For multi-replica horizontal scaling, replace with Redis.
5. **Private Repositories:** Default scope is `public_repo` (least privilege). Private repo analytics require explicitly widening `GITHUB_OAUTH_SCOPES` to include `repo`.

---

## License

Licensed under the [MIT License](./LICENSE).
