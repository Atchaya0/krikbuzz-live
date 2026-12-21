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

## Phase 3 security verification
Production Python 3.12.16 and dnspython 2.9.2 were installed in a workspace-local environment. pip check and pip-audit of final current requirements pass with zero known advisories; npm audit also zero known advisories. Targeted Git credential signatures scan across 12 commits found zero matches; ignored .env and local DB files remain untracked. The production-version regression includes invalid JWT signature/algorithm/subject, fan role authorization, WebSocket origin/future cursor and SQL-style injection attempts. React uses text interpolation for public chat/name/answers; no dangerous HTML injection identified. Real AI prompt-injection moderation and public network security require actual provider and deployment. No paid service was created.

## Final quality and security review

Fresh pip-audit against production Python requirements and npm audit returned zero known vulnerabilities; pip check found no broken requirements. Real moderation tests reject abuse, threats, hate and injected moderation requests. AI tool selection limits output to verified choices; database reads compute the answer. Quotas have shared Redis reservation and bounded retry. Argon2 parallelism was reduced to two while preserving memory/time settings, and each backend serializes password operations to bound resource pressure. Redis pub/sub provides wake signals and Streams recover lost signals; database replay remains authoritative.

Resolved local defects included missing indexes and repeated queries during long-lived simulation, the WebSocket replay registration window, and environment drift between Alembic and the review backend. Remaining risks: real provider uses closed-set selection rather than newly generated prose, external provider outages trigger labelled fallback, public network latency/uptime remain untested, and browser push registration was denied despite isolated permissions. Docker registry DNS/EOF prevented a full local container smoke. All public security, device notification and deployment checks must be performed after an eligible hosting account becomes available. No guarantee of arbitrary secret absence or complete vulnerability coverage is implied by dependency/signature scans.

The final targeted credential scan inspected all 15 pre-change commits and 98 current working files, finding no candidate signatures or files larger than 5 MiB. This included a byte match against the configured API key without printing it. Final independent review checks returned HTTP 200 for both review logins and frontend, and both actual backend processes observed the same live ball sequence 8780.
