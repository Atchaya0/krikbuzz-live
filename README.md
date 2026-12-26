# Krikbuzz Live

AI-powered real-time T20 cricket match centre built for India AI Open 2026. The live demo persists deliveries and match state, serves ordered WebSocket replay, supports authenticated fan predictions and chat, and implements grounded AI features.

**Live demo:** https://krikbuzz-t20-atchaya.onrender.com (Render and Supabase free plans, Singapore; a single backend instance without Redis; the first visit after an idle period can take about a minute).

**Status:** PostgreSQL-backed simulation, ordered WebSocket replay, predictions, moderated chat, grounded AI commentary and Ask, innings highlights, PWA and voice features are implemented and deployed. Redis two-instance delivery was verified locally and is not enabled on the public link. Official marks and wicket push on a real device remain unverified. Additional expenditure is INR 0. See [competition traceability](COMPETITION_TRACEABILITY.md) and [test report](TEST_REPORT.md).

## Match insights and written commentary

The match centre shows a chase win estimate (or projected score), partnership, the current over, runs per over against the first innings, and a banner for fours, sixes and wickets.

Set `COMMENTARY_MODEL` (for example a Gemini Flash-Lite model with free quota in your project) to have commentary written while fans are connected. Every line is fact-checked against the delivery; rejected lines and quota or provider failures fall back to verified lines. Run `python try_writer.py` from `backend` to try one real request.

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

The official Rollup WebAssembly build is used through the dependency override; Windows Application Control stays enabled. The original native build was blocked. Python 3.12 is the required production environment because patched dnspython requires Python 3.11 or later. The earlier Phase 2 local runs used Windows Python 3.10; Phase 3 installed and verified Python 3.12.16.

## Test commands

Within backend, run `python -m pytest -q tests`. Fresh PostgreSQL tests require a dedicated empty database and TEST_DATABASE_URL (see DEPLOYMENT.md). Run `python tests/load_sustained.py` with PYTHONPATH pointing to backend for the 50-client TCP benchmark. To invoke actual Gemini/Groq requests, configure AI_PROVIDER, AI_MODEL and AI_API_KEY and set RUN_LIVE_AI=1. Those tests use account quota.

Within frontend, run `npm run lint` and `npm run build`. Install Chrome or Playwright Chromium, then run `python run_browser_tests.py` from backend to launch isolated test servers and execute browser verification. The screenshot outputs are actual app captures.

## Actual desktop and mobile captures

![Desktop screenshot](docs/screenshots/live-1440.png)

[320px](docs/screenshots/live-320.png) · [390px](docs/screenshots/live-390.png) · [768px](docs/screenshots/live-768.png)

## Verified performance

Phase 3 mixed PostgreSQL workload delivered 5,000/5,000 events across 50 clients with no missed, duplicate or out-of-order events and 17/17 reconnects. Maximum live latency was 485.849 ms and maximum delivery interval 2.654 s; the synthetic AI provider fixture and 1,223 concurrent API calls are explicitly documented. Earlier isolated V3 and failed V2 reports are retained; these figures are from local runs; see [TEST_REPORT.md](TEST_REPORT.md) for the public deployment checks.

## Feature status

| Item | Status |
| --- | --- |
| M1 Accounts and roles | Done, covered by tests |
| M2 Live feed and data model | Done, running on the live link |
| M3 Realtime and reconnect replay | Done. 50 viewers checked on the live link with no missed balls; server-to-viewer delay on the public link not measured |
| M4 Predictions and leaderboard | Done, covered by tests |
| M5 Chat, rate limit, moderation | Done, covered by tests |
| M6 AI commentary and Ask | Done, with a rule-based fact check and labelled fallback lines |
| M7 Engineering | Tests, CI, documents |
| G1 Redis across two instances | Built and tested locally; the live link runs one instance without Redis |
| G2 Innings summary | Done |
| Bonus: wicket push, offline PWA, voice Ask | Built; push and offline not yet checked on a real phone; voice depends on the browser |

## Test logins

Fan accounts are open: sign up on the live link with any email and a password of at least 8 characters. The admin account (needed for `/simulate`) is configured through environment variables and is not published here.

## Documentation

- [Implementation status](ACCEPTANCE_GATE.md)
- [Architecture](ARCHITECTURE.md)
- [API](API.md)
- [Security and implementation audit](AUDIT_REPORT.md)
- [Test results](TEST_REPORT.md)
- [Deployment and costs](DEPLOYMENT.md)
- [Walkthrough](WALKTHROUGH_PREPARATION.md)
- [AI usage](AI_USAGE.md)

Redis cross-instance delivery, AI innings highlights and bonus implementations have since been added. See the Phase 4 and final-round evidence for their current verification status. No competition submission or paid hosting purchase occurred.

## Phase 3
The project now has a nominal 2.3-second delivery schedule, deadline-based simulator, mixed PostgreSQL workload benchmark, quota-aware AI batching, production Python 3.12 audit and PWA offline scorecard. [ZERO_COST_DEPLOYMENT.md](ZERO_COST_DEPLOYMENT.md) supersedes the earlier paid-hosting decision; strict additional budget is INR 0. The local PWA demonstrates reload/recovery using cached public data, with voice controls available where the browser supports them. Real Gemini Decisions was verified in the final round. Cloud account setup is deferred.

Use `backend/inspect_gemini.py` after configuring the ignored AI_API_KEY to list provider model availability. For mixed PostgreSQL load, install backend requirements, use a fresh migrated TEST_DATABASE_URL and run `python tests/load_mixed.py` from backend. Set MIXED_FIXTURE_AI=1 strictly for a synthetic benchmark; omit to invoke the real configured provider. This tool can consume API quota.


## Phase 4 local development

The optional `REDIS_URL` enables Redis pub/sub with Streams recovery across backend processes, shared auth/chat/ask limits and a shared AI request budget. PostgreSQL remains the durable source for sequence replay, scoreboards, chat, predictions and highlights. Both Compose files now include an internal Redis service with append-only persistence. For local Windows development, a dedicated Redis container can be started without publishing it to the LAN:

```powershell
docker run -d --name krikbuzz-live-review-redis -p 127.0.0.1:56379:6379 -v krikbuzz-live-review-redis:/data redis:7-alpine redis-server --appendonly yes
$env:REDIS_URL='redis://127.0.0.1:56379/0'
```

Set the same `DATABASE_URL`, `REDIS_URL`, JWT secret and origins in each backend instance. Apply `alembic upgrade head` first. The frontend can continue to use port 8000 while an additional independent backend uses port 8001. Redis is optional for single-instance development. Keep it internal to the application network in public deployments.

### Gemini (strict zero-cost)

1. Sign in at [Google AI Studio API keys](https://aistudio.google.com/api-keys). Choose a project with Free Tier access; keep Cloud Billing disabled.
2. Create an API key and save it only in root `.env` as `AI_API_KEY`. Keep the key private. Confirm the selected model has nonzero free-tier request quotas in the [rate limits dashboard](https://aistudio.google.com/rate-limit).
3. Set `AI_MODEL` to the confirmed model ID and set `AI_MAX_RPM` and `AI_MAX_RPD` no higher than the actual available limits. The default background gate reserves approximately 25% of capacity for interactive requests.
4. From `backend`, run `python inspect_gemini.py` to list supported models. After confirming Free Tier access, run `python inspect_gemini.py --generate` for one structured request. Both calls avoid printing credentials. The generation check is required before claiming real generation access.
5. With enough free quota remaining, enable `RUN_LIVE_AI=1` and run `python -m pytest -q tests/test_real_ai.py`. The real browser chat test is also gated. Restart backend processes with the verified configuration. Monitor actual Google project limits and usage independently of application counters.

If Free Tier access is unavailable or the model reports zero quota, keep the app in factual-fallback mode. The benchmark fixtures do not establish real provider coverage.

### Innings highlights and wicket alerts

Completed innings highlights appear in Scorecard. The background worker selects grounded facts from the final persisted scoreboard, validates the model's selection, saves the highlights and broadcasts an update. Factual fallback remains visible if a provider is unavailable. The newest ten innings are returned by `/api/matches/demo/summaries`.

Web Push needs stable VAPID keys. Run `python backend/setup_vapid.py --subject mailto:your-contact@example.com` from the root once (or add `--deployment` for `deploy/.env`). Use your actual contact for public deployment. Restart the backend, sign in, and click **Enable alerts** on the Wicket alerts card. Grant browser notification permission; alerts are sent when a wicket is committed. **Disable alerts** removes the browser subscription. Localhost or HTTPS is required for service workers. Browser and OS notification support also apply. VAPID credentials stay in ignored environment files.

### Phase 4 verification

`TEST_DATABASE_URL` must point to a freshly migrated dedicated PostgreSQL database. `TEST_REDIS_URL` must point to an isolated Redis test database, separate from the running application's Redis database. Run `python -m pytest -q tests -rs` from `backend`. The live provider tests remain opt-in. See TEST_REPORT.md for recorded evidence.


## Final-round competition preparation

The personalized brief's submission deadline is 27 December 2026 at 11:59 PM IST. [COMPETITION_TRACEABILITY.md](COMPETITION_TRACEABILITY.md) covers all seven mandatory items, two goals, three bonus features and the official point weights. Local evidence cannot award official live marks. [deploy/LOCAL_AND_VM_GUIDE.md](deploy/LOCAL_AND_VM_GUIDE.md) includes configuration, backup and recovery. The source tree uses React/Vite, FastAPI, SQLAlchemy/Alembic, PostgreSQL, Redis and Gemini Decisions or optional generative Gemini/Groq.

For the verified Google AI Studio Free Tier, use `AI_PROVIDER=gemini_decision`, `AI_MODEL=gemini-decision-2`, `AI_MAX_RPM=120`, `AI_MAX_RPD=8000`, `AI_MAX_TPM=40000`; check each account's own dashboard before using these values. Decision 2 selects grounded lines/facts and does not generate text tokens. The model's actual 10,000 RPD allowance can cover batched decisions; the confirmed generative Helium model has only 20 RPD. All fallback lines are labelled. Measure actual coverage and do not assume every delivery receives generated prose.

With two freshly migrated PostgreSQL/Redis test databases set `MIXED_DISTRIBUTED=1`, `TEST_DATABASE_URL`, `TEST_REDIS_URL`, `PYTHONPATH` to backend and `MIXED_REPORT_REVISION` to a unique report name. Set `MIXED_FIXTURE_AI=1` for a synthetic provider run; omit only when a confirmed remaining free quota permits real provider requests. Run `python tests/load_mixed.py` from backend. This opens 50 real WebSockets across two independent applications, expects 5,000 deliveries, and sends auth, match, prediction, leaderboard, chat and Ask requests. Actual raw JSON results remain in the repository, including failed latency attempts.

Read the [final completion report](FINAL_COMPLETION_REPORT.md) for the 36 passing backend tests, 7 passing browser/frontend tests, actual two-instance real-provider throughput, security evidence, remaining limitations and deployment checklist.

For Groq primary with Gemini fallback, set AI_PROVIDER=groq, AI_API_KEY and AI_MODEL for Groq, plus GEMINI_API_KEY and GEMINI_MODEL. The second provider is tried when the first request or schema validation fails. Keys belong only in environment variables.

Storage policy: three demo cycles, 1,000 recent chat messages and 100,000 accounts. A cursor older than the retained history gets every retained ball. The web app connects with `resync=1`, so it is told to reload the scorecard instead (close code 4009). PostgreSQL storage must be monitored because physical database size includes indexes and managed-service overhead.
