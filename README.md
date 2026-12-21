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
Phase 1 includes relational schema, Alembic migration, health and authentication. The live engine, engagement, AI, frontend and deployment are under development.
