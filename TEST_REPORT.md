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
