# Krikbuzz Live

AI-powered real-time T20 cricket match centre. Development is in progress; the initial backend foundation is implemented and tested.

## Local backend setup

Use Python 3.12 for a fresh environment. From the project root:

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
pip install -r backend/requirements.txt
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_urlsafe(48))"
cd backend
python -m alembic upgrade head
python -m uvicorn app.main:factory --factory
```

SQLite is the default local database. Set DATABASE_URL to an asyncpg PostgreSQL URL for production. Apply migrations before starting the backend. Set ADMIN_EMAIL and ADMIN_PASSWORD (at least 16 characters) before the first startup to bootstrap an administrator. Public registration always produces a fan.

Run tests with `python -m pytest -q tests` from backend.

See [implementation tracker](IMPLEMENTATION_TRACKER.md), [architecture](ARCHITECTURE.md), [API](API.md), and [test report](TEST_REPORT.md).

## Status
Local backend includes authentication, live demo, ordered replay, predictions, chat and grounded AI integration; AI provider credentials are required for live moderation. The React frontend is implemented and TypeScript checks pass. Vite bundling is blocked by local Windows Application Control. Public deployment, PostgreSQL integration, provider testing and browser verification remain pending.

## Frontend
From frontend run npm ci, then npm run dev. Set VITE_API_URL to the backend URL if it differs from http://localhost:8000. See DEPLOYMENT.md for Docker Compose and hosting configuration.


## Phase 2 evidence

See [acceptance gate](ACCEPTANCE_GATE.md) and [audit](AUDIT_REPORT.md) for statuses and blockers. The Windows Rollup native module issue was resolved with the official Node WASM package. Run `npm ci`, `npm run lint`, and `npm run build` under frontend. For isolated browser tests, build then run `python run_browser_tests.py` under backend after installing Playwright and Chrome/Chromium. In this repository's local verification environment add .deps and backend to PYTHONPATH if dependencies were installed there. The PostgreSQL 18 test passed; use a dedicated freshly migrated database and TEST_DATABASE_URL to repeat it.

### Actual browser screenshots
![Desktop screenshot](docs/screenshots/live-1440.png)

[320px](docs/screenshots/live-320.png) · [390px](docs/screenshots/live-390.png) · [768px](docs/screenshots/live-768.png)

Production hosting has not been purchased or deployed. Gemini credentials and live AI verification are pending. See DEPLOYMENT.md for budget, quota and secure configuration. The earlier Phase 1 status statements are superseded by Phase 2 evidence in ACCEPTANCE_GATE.md.
