# Test report

Local environment: Python 3.10.11, SQLite, FastAPI 0.111, SQLAlchemy 2.0.31 and Node 18.20.8. Production target: Python 3.12 and PostgreSQL.

## Automated backend
- Initial authentication suite: 5 passed in 16.45s.
- Cricket and replay suite: 9 passed in 7.19s.
- With prediction bucket tests: 10 passed in 7.98s.
- With chat/AI fixtures and grounding tests: 12 passed in 15.54s.
- Initial Alembic migration generated and applied to SQLite.

## WebSocket benchmark
50 clients, three live deliveries each, plus reconnect replay. Actual localhost Uvicorn TCP result (tcp-load-report.json):

| Measurement | Result |
|---|---:|
| Live deliveries received | 150 |
| Missed events | 0 |
| Reconnect deliveries in order | 3 |
| p50 | 56.502 ms |
| p95 | 69.345 ms |
| p99 | 70.119 ms |
| max | 70.119 ms |

First in-process ASGI threaded benchmark (load-report.json) received all 150 events but failed latency threshold with p50 269.831 ms, p95 1282.125 ms, p99 1286.644 ms and max 1292.174 ms. The TCP test is closer to the actual network path but measures localhost only. No public deployment latency has been measured.

## Frontend
TypeScript checking passed. Vite bundling failed because Windows Application Control blocked rollup.win32-x64-msvc.node. npm initial audit reported 0 vulnerabilities. Docker client is installed but the Linux engine is unavailable. Browser tests and screenshots remain pending.

## Limits
Provider response and moderation tests use fixtures or deterministic fallback. No live AI coverage measurement, PostgreSQL concurrency test, browser end-to-end test or deployed verification has been completed.

Final revised local suite after AI tool routing and joined replay query: 12 passed in 12.04s.

## Phase 2 verification (21 Dec 2026)

- PostgreSQL 18.4 local dedicated database: migration applied using Psycopg and installed libpq. Initial test exposed timezone bug; after fix, 1 passed in 5.22s. Independent app instances checked duplicate-generation prevention, concurrent duplicate predictions, illegal-delivery lock, score uniqueness, user/chat persistence, sequence constraint, innings and cycle transition, and restart replay.
- Backend suite after graceful worker shutdown: 17 passed, 8 skipped in 22.03s. Skips are one separate PostgreSQL test and seven real-provider tests. Earlier worker cancellation caused aiosqlite thread warnings; shutdown was changed to wait for active operations and the final run had no warnings.
- TypeScript, ESLint, Vite production build passed. Official Rollup WASM package installed explicitly. Initial dependency audit flagged minimatch high severity; compatible update fixed it, and the subsequent audit returned 0 vulnerabilities. Node 18 received toolchain engine warnings; CI uses Node 22.
- Playwright actual Chrome workflow: 1 passed, 12.3s total. 320/390/768/1440 widths had no horizontal overflow; signup, login, prediction submission, scorecard navigation, grounded Q&A and offline reconnect passed. Page-error array empty. Captures in docs/screenshots. Real AI chat and moderated cross-browser chat remain unverified.
- Initial sustained benchmark, 50 clients × 100 deliveries: 5,000 received, no duplicates/out-of-order/missed; 17/17 randomly disconnected clients reconnected. Live p50 42.998 ms, p95 107.709 ms, p99 236.675 ms, max 940.37 ms, max interval 2.919 seconds. V1 classified replay by event age after reconnect, which can exclude slow live events. See sustained-local-report.json.
- V2 with explicit server replay flag: 5,000 received, no duplicates/out-of-order/missed; 17/17 reconnected; 49 replay events, p50 98.913 ms, p95 622.533 ms, p99 987.964 ms, max 3223.286 ms, max interval 3.578 seconds. The threshold failed under concurrent local builds/tests. See sustained-local-report-v2.json. Do not claim sustained latency or cadence from V1 alone.
- Added queue-bounded regression test, future cursor rejection, single serialization for live broadcast and graceful shutdown. Isolated V3 test pending.

No public deployment or provider results exist. The user approved choosing Gemini but deferred paying for hosting; credentials are pending.

### V3 isolated sustained WebSocket run
After one-time serialization per Hub broadcast, SQLite WAL and graceful worker shutdown, an isolated Uvicorn TCP run passed all thresholds: 50 clients, 100 deliveries each, 5000/5000 received, zero missed/duplicate/out-of-order events, 17/17 successful reconnects, 47 server-marked replay events. Live p50 88.840ms, p95 114.473ms, p99 128.577ms, max 149.637ms. Max delivery interval 2.841545s, total duration 277.156s. Raw evidence: sustained-local-report-v3.json. Earlier V2 failure is retained.

Source-history credential signature scan across the seven commits present at scan time returned zero candidate signatures (Gemini/Groq/GitHub token and private-key patterns). No tracked .env, local database or PostgreSQL password file. This is a targeted signature check, not a guarantee that arbitrary secrets are absent.

Final PostgreSQL integration after adding a race between the first illegal delivery and a second fan's prediction, plus an idempotent scoring re-run: **1 passed in 12.64s**. Final Chrome workflow after recent-history initialization, prediction history and leaderboard UI: **1 passed in 14.1s** with the four actual screenshots refreshed. A real-provider two-browser chat test was added and is gated by RUN_LIVE_AI=1.

Python dependency audit ran using pip-audit under local Python 3.10: four advisory entries, two affected packages. Requirements were patched to pytest >=9.0.3 and dnspython >=2.9.2 on Python 3.11+. The latter version is unavailable to Python 3.10. Added mandatory Python 3.12 audit to CI. Local DNS advisories remain until a supported production Python environment is used; see AUDIT_REPORT.md.

Patched test tools were installed separately (pytest 9.2.0 and pytest-asyncio 1.5.0), and the suite passed 17 tests with 8 gated skips in 22.14s. Configured the async fixture loop scope explicitly afterward.

Repeat Python requirements audit on 3.10 confirmed pytest advisory resolved, with only two dnspython advisories remaining (CVE-2026-114605 and CVE-2026-128089). Python 3.12 CI is configured to install the patched version and repeat the audit; local production-grade security verification remains pending.

## Phase 3 (21 Dec 2026)

- Native workspace-local Python 3.12.16 environment installed. dnspython 2.9.2, pytest 9.2.0, FastAPI 0.168.3, SQLAlchemy 2.1.10 and asyncpg 0.32.0 installed. pip check passed. Production-version pip-audit returned **zero known vulnerabilities**. A sandboxed first test encountered a Windows _sqlite3 Application Control denial; subsequent normal OS test passed without changing security policy.
- Python 3.12 suite: **23 passed, 8 skipped in 30.34s** (gated PostgreSQL and 7 real-provider tests). Two warnings: Starlette TestClient httpx deprecation, and deliberately invalid algorithm test using a short HS384 signing key. No failed tests.
- Dedicated PostgreSQL 18.4 with Python 3.12/asyncpg: **1 passed in 28.61s**, including correct, adjacent and distant bucket scores, duplicate concurrent submissions and illegal first-delivery race. A Windows WMI fatal-exception diagnostic was emitted during import, but pytest continued and completed successfully. The dedicated database server was stopped afterward.
- Source regression tests validate quota reservation/reset, synthetic timeout/429/malformed schema behavior, factual fallback persistence and Hub broadcast, credential/role checks and SQL-style injection inputs. No real Gemini response exists because AI_API_KEY remains empty.
- npm audit on current lockfile returned **zero known vulnerabilities**. Targeted Git credential signature scan is repeated before finalizing this phase.
- Vite production browser workflow passed with the new PWA offline reload after resolving cached module asset matching (Vary: Origin). Earlier browser failures retained in this report: offline HTML was served but module/style assets failed due cache Vary mismatch; fixed by ignoring Vary for same-origin static shell cache. The four viewport checks and offline recovery passed. Real two-browser moderated chat remains gated.
- Voice recognition controls implemented with text fallback, optional browser speech synthesis; real microphone/network speech service still needs manual verification.

### PostgreSQL mixed workload (synthetic AI provider fixture)
Raw evidence: sustained-local-report-phase3-mixed.json. 50 concurrent TCP WebSocket clients each received 100 deliveries; all 5,000 events, zero duplicates, lost or out-of-order events, 17/17 reconnects, 56 replayed events. **Live p50 81.655 ms, p95 210.346 ms, p99 407.655 ms, maximum 485.849 ms; maximum delivery interval 2.654376s; duration 251.875s.**

Actual authenticated workload: 769 match reads, 258 leaderboard reads, 130 accepted chat writes, 66 predictions, 60 settled prediction scores. 1,223 total API requests, p50 48.337ms, p95 212.130ms, max 776.793ms. 2,935 instrumented SQL queries, p50 5.833ms, p95 28.094ms, max 402.453ms. Server and benchmark clients were in the same Python process; measured CPU p50 20.0%, p95 42.6%, max 156.8% (multi-core), RSS p50 96.61MiB, p95 105.45MiB, max 107.70MiB. At observation cutoff there were 98 persisted commentary lines marked by the synthetic provider; subsequent pending jobs were not counted after the observation cutoff. An initial recoverable AttributeError occurred during benchmark instrumentation attachment; the instrumentation now ignores queries that began before attachment. No data loss was observed. Other local test/build activity occurred during this mixed run. This benchmark is not a real Gemini or public-network test.

### Scheduler change
Target 2.5s; persisted due time computed per ball; scheduler waits to deadline instead of polling MatchState every 100ms. Posts still use database row locks and publication happens after durable commit. Leaderboard aggregation occurs after releasing the simulation critical section. Actual maximum cadence improved to 2.654s under the measured synthetic mixed workload. Production quota implications and hosting limits are in ZERO_COST_DEPLOYMENT.md.

Final PostgreSQL regression including the exact committed leaderboard payload compared with the GET leaderboard response: **1 passed in 19.53s** on Python 3.12.16 + asyncpg. The final requirements audit (including psutil benchmark dependency) again reported zero known vulnerabilities. VM Compose syntax was validated using docker compose config without provisioning infrastructure. Targeted secret signature scan across 12 commits returned zero candidates.

Final Chrome workflow after moving the prediction panel above long commentary on mobile and improving five-tab navigation: **2 passed, 1 skipped in 15.6s**. Responsive 320/390/768/1440, signup/login, prediction, grounded Q&A, offline navigation to cached scoreboard, stale state, reconnection and fixture voice/text fallback passed. Real moderated two-browser chat remains skipped. Windows reported one socket-reset callback on test connection closure; browser assertions passed. Screenshots refreshed from this actual run. Service worker shell now stores a new HTML shell only after its static assets are available and prunes stale cached hashes.

## Phase 4 local evidence (21 Dec 2026)

The developer personally verified voice input, authentication, predictions and the live leaderboard. Phase 4 was explicitly authorized. The repository root and original fourteen commits were confirmed before work. The existing local review database was migrated without deleting test or review data. Redis 7 Alpine is running in a dedicated localhost-bound container; two independent Uvicorn instances use the same PostgreSQL and Redis services. Both readiness APIs reported sequence 511. Two real TCP WebSockets connected to ports 8000 and 8001 received exactly the same eight consecutive committed sequences (522 through 529). The Redis integration test also checks atomic rate limiting across separate clients. This is local distributed proof; sustained distributed load and public deployment still need verification.

Backend regression with freshly migrated PostgreSQL and an isolated actual Redis database: **27 passed, 7 skipped**, with two existing deprecation/security-test warnings. The remaining skips are the seven gated real-Gemini tests. A subsequent targeted Web Push regression verified endpoint validation and actual VAPID signing/encryption with a mocked HTTP transport (**2 passed**). No external push service was contacted by that test. Actual browser workflow on the two-instance local application: **2 passed, 1 skipped** in 14.1s; responsive layouts, offline shell reload, reconnection, auth, prediction, question answering and fixture voice/text controls passed. The moderated independent-browser chat test still requires Gemini. TypeScript, Vite production bundle, ESLint and Python dependency consistency passed. VAPID credentials were generated locally in ignored configuration. Manual browser permission and actual push-service delivery remain pending. Four completed innings summaries were observed from the live review database; the summary regression verified model-selected fixture facts and database persistence. Real Gemini key and free-tier quota are still required for provider-backed evidence.

Follow-up Phase 4 browser regression with the added wicket alert fixture: **3 passed, 1 skipped** in 19.9s. This verifies subscription controls and service-worker notification dispatch with mocked browser/provider APIs. A separate actual distributed TCP check used **50 clients** (25 per backend), eight deliveries each and ten reconnects: 400/400 expected events, no gaps, duplicates or out-of-order deliveries, 400 live latency samples, p95 46.17ms, max 55.24ms, elapsed 18.97s. The reconnects occurred between deliveries; the existing PostgreSQL and earlier Phase 3 sustained runs cover durable replay. This is a short local benchmark. Longer multi-instance mixed load and public-network verification are pending.

Final full backend rerun after the push encryption regression was added: **28 passed, 7 skipped**, 36.05s, using a second fresh migrated PostgreSQL database and isolated Redis test database. Both Compose configurations passed syntax validation. All skips continue to require the actual Gemini provider.

## Final local acceptance evidence

- Python 3.12 regression against a migrated dedicated PostgreSQL database and actual local Redis: **28 passed, 8 explicitly gated live-provider cases skipped, 2 warnings** in 32.00s. Separate live-provider run enabled the eight cases: **8 passed in 10.59s**. All 36 backend tests therefore passed across the two invocations. Warnings concern Starlette TestClient compatibility and a deliberately invalid JWT test key.
- Final Chrome/Playwright run with RUN_LIVE_AI=1: **7 passed in 16.4s** (four browser workflows and three pure frontend tests). Includes actual cross-browser moderated chat, six viewport sizes, no horizontal overflow, prediction, offline scorecard and reconnect, auth, grounded answers, voice fixture and wicket push fixture. Initial run failed because Alembic used SQLite while the review app used PostgreSQL. Alembic now reads the root ignored environment consistently, the review database migration reached `ef392c4d1bed`, and the rerun passed.
- TypeScript/Vite production build and ESLint passed. Fresh Python dependency audit and npm audit reported zero known vulnerabilities; pip check passed.
- Final real-provider PostgreSQL/Redis mixed-load evidence: [raw report](sustained-local-report-final-real-distributed-verified.json). 50 clients over two Uvicorn app instances, 5,000/5,000 deliveries, 0 missing, duplicate or out-of-order events, 34/34 reconnects, 109 replay events. Live p50 17.56 ms, p95 33.39 ms, p99 48.07 ms, max 64.97 ms, max ball interval 2.552s. 1,206 concurrent API operations, all expected statuses, no transport errors. All 100 target deliveries persisted AI-assisted commentary, no fallbacks or pending. Real Decision API emitted zero prose output tokens. 143/143 real model calls succeeded. Earlier reports retain the failed 1.145s fixture latency run and a subsequent transport error despite passing WebSocket latency.
- Local review database soak observed 8,559 contiguous deliveries over approximately six hours. No sequence gaps; p99 interval 2.655s, 19 gaps longer than 3s (includes interruptions), max 90.226s. It does not establish uninterrupted production uptime.
- Real Web Push registration attempted in isolated Chrome with notification permission reported granted; browser returned `Registration failed - permission denied`. VAPID/encryption and browser fixture pass, actual closed-tab/device delivery remains blocked.
- Docker production Compose configuration validates. Actual local build attempted twice; Docker Hub CDN registry downloads failed (DNS resolution then EOF), so full Caddy TLS/container smoke remains unverified. Local native PostgreSQL, Redis, FastAPI and built frontend are running and verified independently.
- Public HTTPS/WSS, deployment and public 50-client benchmark remain pending. Spending ₹0.

## After the match insights, commentary writer and Ask changes (25 December 2026)

- Backend with real PostgreSQL 16 and Redis: 62 passed, 8 live-provider cases skipped (Python 3.13, Linux).
- Browser and frontend: 7 passed, 1 live-provider chat case skipped.
- Two-instance load test, 50 WebSocket clients, synthetic AI fixture: 5,000/5,000 events, none missed, duplicated or out of order, 34/34 reconnects, p95 12.7 ms, maximum 76.2 ms, maximum ball interval 2.505 s. Raw result: sustained-local-report-final-insights-local.json.
- GitHub Actions run #8 (commit a2c4d3e) passed, including the Docker image build and start check.
- Commentary writer, one real request to gemini-3.5-flash-lite (26 December): 8/8 lines passed the fact check. Sustained coverage not measured.
- Not verified: public network latency and uptime.

## Public deployment check, 26 December 2026

Commit 3747912 on https://krikbuzz-t20-atchaya.onrender.com (Render free instance and Supabase free PostgreSQL, both in Singapore, no Redis). Measured from one desktop browser:

- 50 WebSocket viewers: all 50 connected, the last after about 10.2 s; browsers open connections to one host one at a time.
- 25-second window: no missed or out-of-order balls on any connection; the 7 balls received live by all 50 arrived within 28 ms of each other.
- Interval between ball timestamps: average 2.309 s, maximum 2.310 s in that window.
- Median round trip: 84 ms for /api/health, 117 ms for /api/matches.

Not measured: server-to-viewer latency (the test machine clock was not synchronised with the server), a multi-hour run, AI quota behaviour over a long run, and wicket push on a real device. With the database first in Mumbai, only 42 of 50 viewers connected within 25 s; parallel connection setup and moving the database to Singapore fixed this.
