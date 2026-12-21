# Krikbuzz Live | Implementation tracker

| ID | Requirement | Code | Local evidence | Deployment |
|---|---|---|---|---|
| M1 | Auth, roles, limits, bootstrap | backend/app/auth.py | five auth tests | Pending |
| M2 | Persistent simulation, T20 rules | backend/app/cricket.py, live.py | cricket, restart and live tests | PostgreSQL pending |
| M3 | Ordered replay, WebSocket delivery | backend/app/live.py, frontend/src.tsx | 50 TCP clients, 150 events, 0 missed; reconnect test | Public network pending |
| M4 | Prediction locking, scoring, leaderboard | backend/app/predictions.py | bucket mapping and duplicate test; concurrency pending | Pending |
| M5 | Chat, auth, rate limit, AI moderation | backend/app/engagement.py, ai.py | fixture-based chat test; live provider pending | Pending |
| M6 | Grounded commentary and Q&A | backend/app/ai.py, engagement.py | factual answer and rendering tests; actual provider pending | Pending |
| M7 | Responsive React match centre | frontend/src.tsx, style.css | TypeScript passes; Vite native module blocked by Windows Application Control; browser testing pending | Pending |
| G1 | Multi-instance Redis | Not implemented | Pending | Pending |
| G2 | Innings summaries | Schema only | Pending | Pending |
| Bonus | PWA, voice, push | Not implemented | Pending | Pending |

## Roadmap and remaining risks

- Foundation and local relational migrations implemented. Python 3.12 container and PostgreSQL migration verification remain.
- Simulator uses a process-local hub lock and PostgreSQL row locks; shared fan-out and rate limiting require Redis before scaling beyond one backend process.
- The load test used localhost TCP; deployed public load test remains.
- Match history replay retrieves all requested rows, which can grow large. Pagination within WebSocket replay should be assessed for lengthy simulations.
- AI uses allowlisted routing and deterministic verified commentary candidates. Provider compatibility and coverage remain untested without credentials.
- UI currently has live updates, commentary, predictions, scorecard, fan chat and Q&A. Browser accessibility, offline persistence, prediction countdown, comprehensive prediction states and innings summaries need work.
- Hosting, cost, uptime, credentials, public repository and final competition verification remain.

## Phase 2 tracker
The [acceptance gate](ACCEPTANCE_GATE.md) is the authoritative status matrix. The Phase 1 pending fields above are historical. PostgreSQL 18 integration, frontend production build and Chrome browser workflow are locally verified. Real AI key, sustained latency threshold under workload, public hosting and optional features remain pending.
