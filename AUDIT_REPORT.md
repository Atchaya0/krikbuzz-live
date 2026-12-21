# Phase 2 source audit
Source, schema migration, tests, frontend, configuration, documentation and initial five commits reviewed.

| Severity | Finding | Evidence / action |
|---|---|---|
| Critical | No public deployment or real AI verification | User deferred hosting; key being configured |
| High | PostgreSQL timezone ignored when deciding simulator deadline | Integration test exposed Asia/Kolkata offset; fixed in live.turn |
| High | PostgreSQL driver native binary blocked | Psycopg pure Python driver with installed libpq and Windows Selector loop verified |
| High | Future WebSocket cursor silently drops subsequent balls | Reject cursor beyond committed boundary |
| High | Replay allocates entire history | Socket replay now queries ordered pages of 128; REST remains full history |
| High | Stale prediction cycle can target next cycle | Optional cycle precondition sent by frontend |
| High | AI Ask can spend uncapped requests per IP | Sliding-window limiter added |
| High | Provider request latency can exceed delivery cadence | Bounded batches with two-attempt retry and factual fallback |
| High | Frontend build blocked on native Rollup | Upstream WASM alternative installed |
| High | No sustained socket evidence | 50 clients, 100 deliveries and randomized reconnects benchmark added |
| Medium | Simulator database exception kills loop | Recover transient SQLAlchemy errors with sanitized type logging |
| Medium | Leaderboard query delays fan-out | Ball published immediately after commit |
| Medium | Ask omitted extras/required rate and highest wicket aliases | Added grounded deterministic handling |
| Medium | Invalid huge signed JWT subject may cause integer overflow | Validate subject range |
| Medium | CORS wildcard possibility | Reject wildcard in runtime settings |
| Medium | Frontend prediction status component-local | Needs durable personal prediction history |
| Medium | AI provider quota, coverage and real moderation unknown | Pending credential verification |
| Medium | 30-day free PostgreSQL lifetime and backend sleep are incompatible | Paid hosting recommendation, deferred |
| Low | Dependency lint/audit tooling absent | Added ESLint and Playwright |
| Low | Simplified cricket rules | Wides/no-balls award one extra, no DLS, free-hit or super-over rules |

JWT fixed algorithm, hashed passwords, database roles, forbidden signup role fields, parameterized SQLAlchemy queries and React text escaping were inspected. Live deployment, actual provider security behavior and browser verification require evidence before acceptance.

## Python requirements audit
pip-audit resolved requirements under the installed Python 3.10 and found four advisory entries in two packages: PYSEC-2026-1845 twice for pytest 8.4.2 (fixed in 9.0.3), and CVE-2026-114605/CVE-2026-128089 for dnspython 2.8.0 (both fixed by 2.9.2). Requirements now select patched pytest and pytest-asyncio and require dnspython 2.9.2+ on Python 3.11+. PyPI confirms dnspython 2.9.2 requires Python 3.11; Python 3.10 cannot install that patch. Production Docker and GitHub Actions use Python 3.12, and CI will rerun pip-audit there. The local 3.10 verification environment retains the DNS package warning and is not the production environment. The application uses Pydantic's syntactic email validation with DNS deliverability checking disabled. Production dependency audit is still required.

Repeat audit after requirement changes found **two remaining advisories**, both on local dnspython 2.8.0 (Python 3.10 compatibility). The pytest advisories were resolved. No public hosting/security clearance is claimed.
