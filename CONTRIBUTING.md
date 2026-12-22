# Contributing to DevPulse

Thank you for your interest in contributing to DevPulse!

## Getting Started

1. Fork the repository and create a feature branch from `main`.
2. Copy `.env.example` to `.env` and configure local credentials.
3. Follow the local setup instructions in [README.md](./README.md).

## Development Workflow

### Backend
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
ruff check app tests
pytest -v
```

### Frontend
```bash
cd frontend
npm install
npm run lint
npm test -- --run
npm run build
```

## Coding Standards

- Never commit secrets, `.env` files, or real GitHub tokens.
- Keep commits small, focused, and descriptive.
- Use real GitHub API contracts when updating integrations; never hardcode fake production metrics.
- Add unit or integration tests for new endpoints, calculations, and UI components.
- Update documentation when changing environment variables or API responses.

## Pull Request Process

1. Ensure all backend and frontend checks pass locally.
2. Describe the problem, approach, and verification steps in the PR description.
3. Avoid unrelated formatting changes or large refactoring inside bug-fix PRs.
