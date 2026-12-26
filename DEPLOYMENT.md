# Deployment
Local Docker Compose requires POSTGRES_PASSWORD and JWT_SECRET in an ignored .env file. Generate random credentials and set CORS_ORIGINS to the actual frontend origin. Run docker compose up --build. Apply migrations through the backend container startup. The frontend uses VITE_API_URL (HTTPS in production).

A public deployment requires an always-on container service with WebSocket support, persistent PostgreSQL and an account for a static Vite frontend. Set backend environment variables on the hosting dashboard; set VITE_API_URL in Vercel and choose frontend as the root directory. Use a single backend process until distributed pub/sub and shared limiters have been tested. Configure Gemini or Groq with provider, model and key. Verify health, HTTPS/WSS, authentication, live updates, AI moderation and reconnect in an incognito browser.

Hosting account selection, uptime guarantees, cost, quota and public testing remain pending. Do not use a sleeping service for the final competition deployment.

> Update, 26 December 2026: the app is now deployed at https://krikbuzz-t20-atchaya.onrender.com (Render and Supabase). Statements below that public deployment is pending or blocked describe the earlier state. See the latest section of [TEST_REPORT.md](TEST_REPORT.md).

## Phase 2 hosting selection (21 Dec 2026)

Vercel Hobby is a suitable personal-project frontend subject to its usage terms: https://vercel.com/docs/plans/hobby . Choose Vite root frontend and set VITE_API_URL to the HTTPS backend. Render paid Web Service ($7/month) supports WebSockets and avoids free service sleep. Managed PostgreSQL starts at $6/month plus $0.30/GB/month storage. A 5 GB initial DB yields $14.50/month before bandwidth, usage and tax. See https://render.com/hosting/postgresql and https://render.com/pricing . Free Render web services idle after 15 minutes and free PostgreSQL expires in 30 days (https://render.com/docs/free); neither meets the uptime target unassisted. The developer has explicitly deferred paid hosting, so public deployment remains BLOCKED.

Database growth estimate: 2.7-second cadence is approximately 32,000 balls/day, 960,000/30 days. A roughly 3 KB JSON snapshot per delivery alone is about 2.88 GB/30 days before tables, indexes, comments and backups. Allow for storage growth, and measure actual row sizes on production PostgreSQL. One continuously connected fan receiving a 3 KB payload per ball consumes about 2.88 GB/month before protocol and other events; 50 fans are roughly 144 GB/month. Render bandwidth pricing must be included for sustained traffic. Local test load is not evidence of hosting capacity.

### AI costs and quota estimate

At 3 seconds per ball: 20 deliveries/minute, 28,800/day. At 2.7 seconds: 22.2/minute, 32,000/day. Commentary batches of four reduce steady-state requests to approximately 5.6/minute, 8,000/day (7,200/day at three seconds), before retries and interactive calls. The worker waits at most roughly nine seconds to fill a batch; commentary persists against each original sequence. Missing/invalid AI output is labelled fallback. Retryable network and 429/5xx errors receive one delayed retry.

Gemini 2.5 Flash-Lite listed standard token rates are $0.10 per million input tokens and $0.40 per million output tokens, including thinking tokens, according to https://aistudio.google.com/docs/pricing . The following is an illustrative budget, not provider measurements: at 150 input and 60 output tokens per delivery, 960,000 balls/month use 144M input + 57.6M output ≈ $37.44/month; 41 days at 32,000/day ≈ $51.17. Actual batch packing, response tokens, retries and chat/Ask usage change this number. The worker now logs provider token counts without prompt data; verify pricing for the actual chosen model, count tokens from actual calls, and choose a quota and spending cap before continuous operation. Google quota is project/model-specific; check https://aistudio.google.com/docs/rate-limits and the account limit page. Groq's published free tier is too small for this request volume (https://console.groq.com/docs/rate-limits). No AI service has been purchased.

### Configure Gemini safely
Create a new ignored project root .env containing:
```
AI_PROVIDER=gemini
AI_MODEL=gemini-2.5-flash-lite
AI_API_KEY=YOUR_KEY
```
Choose the exact model currently shown in AI Studio and verify quota. Add a random JWT_SECRET before normal backend startup; environment variables override .env. Never commit or paste the actual key in chat. To test provider requests locally, set RUN_LIVE_AI=1 and run python -m pytest -q tests/test_real_ai.py from backend. Real tests consume quota.

### Local PostgreSQL verification
PostgreSQL 18.4 installed on this Windows host was initialized into a dedicated ignored .local/pgdata and bound only to 127.0.0.1:55432, with SCRAM authentication. Use a separate freshly created test database and set DATABASE_URL and TEST_DATABASE_URL to its connection URL, then apply migrations and run tests/test_postgres.py. With asyncpg blocked by local Application Control, use the official Psycopg pure-Python driver with installed libpq: set PSYCOPG_IMPL=python, put the PostgreSQL bin folder on PATH, and use postgresql+psycopg://. On Windows select asyncio.WindowsSelectorEventLoopPolicy before running Alembic/pytest. Example:
```powershell
$env:PSYCOPG_IMPL='python'
python -c "import asyncio; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); from alembic.config import main; main(['upgrade','head'])"
python -c "import asyncio,pytest; asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy()); raise SystemExit(pytest.main(['-q','tests/test_postgres.py']))"
```
The test requires an empty dedicated database; it exercises two independent app instances and checks restart persistence. PostgreSQL local verification passed. Hosted asyncpg must still be verified in Linux.

### Publishing
Create a new empty GitHub repository named krikbuzz-live and make it public when ready. Set the remote on this existing nested repository only, push the existing commits, and inspect GitHub Actions before connecting Vercel and Render. Use only secret environment settings on hosting dashboards. No repository remote has been configured yet.

## Phase 3 zero-cost decision
The developer has a strict ₹0 additional budget; the earlier paid-hosting recommendation is superseded. See [ZERO_COST_DEPLOYMENT.md](ZERO_COST_DEPLOYMENT.md) for current verified published allowances, eligibility, risks, quota calculations and exact VM instructions. Azure for Students is the preferred candidate if eligible and credit limits stay enabled. Oracle Always Free is the alternative, subject to resource allocation and idle-reclaim rules. Neither account is yet available to this project, so public deployment is not verified.
