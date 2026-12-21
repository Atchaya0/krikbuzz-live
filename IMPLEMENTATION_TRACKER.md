# Krikbuzz Live | Implementation tracker

The [acceptance gate](ACCEPTANCE_GATE.md) is the requirement-by-requirement authoritative status matrix.

| ID | Scope | Code / evidence | Status |
|---|---|---|---|
| M1 | Auth and roles | auth.py, config.py; auth/phase2 tests | LOCALLY VERIFIED |
| M2 | Cricket simulator and persistent state | cricket.py/live.py; local PostgreSQL integration | LOCALLY VERIFIED |
| M3 | Replay, reconnect, sustained fan-out | live.py, src.tsx, sustained-local-report-v3.json | LOCALLY VERIFIED |
| M4 | Prediction lock, scoring, ranks | predictions.py, PostgreSQL integration with independent connections | LOCALLY VERIFIED |
| M5 | Authenticated persistent chat and local limiter | engagement.py, fixture tests, PostgreSQL persistence | LOCALLY VERIFIED |
| M5 | Real AI moderation | ai.py and real-provider tests | BLOCKED |
| M6 | Factual answers, commentary jobs, fallback | ai.py, engagement.py, local tests | LOCALLY VERIFIED |
| M6 | Live AI-generated commentary and tool routing | real-provider tests | BLOCKED |
| M7 | Responsive actual browser workflow | Playwright test, four screenshot widths | LOCALLY VERIFIED |
| Deploy | Public HTTPS/WSS and managed PostgreSQL | DEPLOYMENT.md | BLOCKED |
| Optional | Redis, summaries, PWA, voice, push | Pending mandatory acceptance | NOT IMPLEMENTED |

## Remaining work
- Gemini key and account quota are pending. Run real-provider tests and independent browser chat verification, then measure token usage and coverage.
- Developer deferred hosting payments. Once approved, publish the repository, deploy on always-on backend and database, verify WSS/HTTPS and repeat sustained benchmark publicly.
- Python 3.12 production dependency audit must pass. Local Python 3.10 cannot install patched dnspython 2.9.2.
- Verify full accessibility, actual cross-browser moderated chat, error states and final product transitions. V3 timing passed on isolated local host; V2 failed under competing tasks. Both reports are retained.
- Optional features are gated by mandatory live verification. No submission has been made.
