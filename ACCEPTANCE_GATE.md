# Phase 2 acceptance gate

Statuses refer to evidence already obtained, not predictions about deployment. No requirement has LIVE VERIFIED status because the user requested local verification and deferred paid infrastructure.

| Requirement | Status | Source and evidence | Remaining limitation |
|---|---|---|---|
| M1 JWT, signup/login, fan/admin authorization, rate limits | LOCALLY VERIFIED | auth.py, config.py; test_auth.py, test_phase2.py, postgres test | Public HTTPS and deployment security verification pending |
| M2 persistence, legal balls, extras, T20, cycles | LOCALLY VERIFIED | cricket.py, live.py, models.py; cricket/phase2/postgres tests | V3 met cadence locally; V2 missed during competing workloads. Official full cricket laws outside demo scope. |
| M3 ordered live and replay, reconnect | LOCALLY VERIFIED | live.py, src.tsx; sustained reports with 5,000/5,000 and 17/17 reconnects | V3 meets local timing; public load not run |
| M3 sub-second sustained performance | LOCALLY VERIFIED | sustained-local-report-v3.json; 149.637 ms max live latency and 2.842s maximum cadence interval | V2 missed during competing workloads; repeat publicly |
| M4 predictions / scoring / leaderboard | LOCALLY VERIFIED | predictions.py, live.py; PostgreSQL duplicate race, score, restart and illegal ball lock | PostgreSQL first illegal delivery race covered in latest integration; public leaderboard browser test pending |
| M5 persistent authenticated rate-limited chat | LOCALLY VERIFIED | engagement.py; fixture-based test and PostgreSQL persistence | Real moderation and two independent browser sessions require AI key |
| M5 real AI moderation | BLOCKED | ai.py; test_real_ai.py gated | Gemini credentials and quota |
| M6 commentary persistence/grounding/fallback | LOCALLY VERIFIED | ai.py; local fixtures, display and job persistence | Full batch worker/provider behavior needs real credentials |
| M6 actual AI commentary and Ask tool selection | BLOCKED | ai.py, engagement.py; test_real_ai.py | Real provider and coverage measurement |
| M7 front-end responsiveness, auth and navigation | LOCALLY VERIFIED | src.tsx, style.css; Playwright browser test 320/390/768/1440 | Comprehensive accessibility and public browser verification pending |
| M7 complete product states | IMPLEMENTED BUT UNTESTED | frontend src; prediction personal history and error states | Chat and AI unavailable/error flows need full browser testing |
| PostgreSQL migration and durability | LOCALLY VERIFIED | initial Alembic; test_postgres.py against PostgreSQL 18.4 | Hosted Linux asyncpg verification pending |
| Deployment and public repo | BLOCKED | DEPLOYMENT.md; Dockerfile and CI prepared | User deferred hosting; no remote URL or live URL |
| G1 Redis cross-instance delivery | NOT IMPLEMENTED | Local Hub and rate limiter | Optional gated by mandatory LIVE VERIFIED |
| G2 AI innings summaries | NOT IMPLEMENTED | Schema only | Optional gated by mandatory LIVE VERIFIED |
| Bonus PWA, voice, push | NOT IMPLEMENTED | None | Optional gated by mandatory LIVE VERIFIED |

**Final gate: not submission-ready.** See AUDIT_REPORT.md, TEST_REPORT.md and DEPLOYMENT.md for findings, raw evidence and next actions.

