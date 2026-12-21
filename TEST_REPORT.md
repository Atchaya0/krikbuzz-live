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
