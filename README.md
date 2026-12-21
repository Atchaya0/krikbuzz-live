# Krikbuzz Live

AI-powered real-time T20 cricket match centre built for India AI Open 2026. The live demo persists deliveries and match state, serves ordered WebSocket replay, supports authenticated fan predictions and chat, and implements grounded AI features.

**Phase 2 status:** local backend, PostgreSQL and browser checks passed. The public deployment and real Gemini verification remain blocked by the developer's hosting decision and the pending AI key. See [acceptance gate](ACCEPTANCE_GATE.md).

## Local setup
Use Python 3.12 and Node 22 for fresh environments. From the project root:

```powershell
python -m venv .venv
.venv/Scripts/Activate.ps1
pip install -r backend/requirements.txt
$env:JWT_SECRET = python -c "import secrets; print(secrets.token_urlsafe(48))"
cd backend
python -m alembic upgrade head
python -m uvicorn app.main:factory --factory
```

Open a separate terminal in frontend:

```powershell
npm ci
npm run dev
```

Visit http://localhost:5173. Default backend port is 8000. SQLite is the default local database; production requires PostgreSQL. Set DATABASE_URL to the actual PostgreSQL connection URL and apply migrations. Environment variables take precedence over the ignored project-root .env. Set ADMIN_EMAIL and ADMIN_PASSWORD (at least 16 characters) before first startup to create an administrator. Public signup always creates a fan.

The official Rollup WebAssembly build is used through the dependency override; Windows Application Control stays enabled. The original native build was blocked. Python 3.12 is the required production environment because patched dnspython requires Python 3.11 or later. The earlier local backend test runs used Windows Python 3.10.

## Test commands

Within backend, run `python -m pytest -q tests`. Fresh PostgreSQL tests require a dedicated empty database and TEST_DATABASE_URL (see DEPLOYMENT.md). Run `python tests/load_sustained.py` with PYTHONPATH pointing to backend for the 50-client TCP benchmark. To invoke actual Gemini/Groq requests, configure AI_PROVIDER, AI_MODEL and AI_API_KEY and set RUN_LIVE_AI=1. Those tests use account quota.

Within frontend, run `npm run lint` and `npm run build`. Install Chrome or Playwright Chromium, then run `python run_browser_tests.py` from backend to launch isolated test servers and execute browser verification. The screenshot outputs are actual app captures.

## Actual desktop and mobile captures

![Desktop screenshot](docs/screenshots/live-1440.png)

[320px](docs/screenshots/live-320.png) · [390px](docs/screenshots/live-390.png) · [768px](docs/screenshots/live-768.png)

## Verified performance

Latest isolated localhost sustained TCP benchmark delivered 5,000/5,000 events across 50 clients with no missed, duplicate or out-of-order events, 17/17 successful reconnects, maximum live latency 149.637 ms and max delivery interval 2.842 s. Earlier V2 timing failure is retained and documented. All public deployment verification remains pending.

## Documentation

- [Implementation status](ACCEPTANCE_GATE.md)
- [Architecture](ARCHITECTURE.md)
- [API](API.md)
- [Security and implementation audit](AUDIT_REPORT.md)
- [Test results](TEST_REPORT.md)
- [Deployment and costs](DEPLOYMENT.md)
- [Walkthrough](WALKTHROUGH_PREPARATION.md)
- [AI usage](AI_USAGE.md)

Single-instance architecture is the verified target. Redis cross-instance fan-out, AI innings summaries and bonus functionality remain future work pending mandatory verification. No competition submission or paid hosting purchase occurred.
