# Krikbuzz Live | Implementation tracker

## Requirement analysis
The durable delivery sequence and transactional match state are the critical path. Fan actions depend on authentication; predictions depend on the same database lock as the simulator. WebSocket recovery depends on immutable delivery history. AI tasks must run outside the scoring transaction.

| ID | Scope | Code | Verification |
|---|---|---|---|
| M1 | Auth, roles, abuse limits, admin bootstrap | backend/app/auth.py | 5 tests passed; local SQLite |
| M2 | Continuous simulator, persisted cricket state | backend/app/models.py (schema) | Pending |
| M3 | Replay + buffered live events | Planned | Pending |
| M4 | Prediction lock, scoring and ranks | backend/app/models.py (schema) | Pending |
| M5 | Authenticated moderated chat | backend/app/models.py (schema) | Pending |
| M6 | Commentary jobs, factual Q&A | backend/app/models.py (schema) | Pending |
| M7 | Responsive React match centre | Planned | Pending |
| G1/G2 | Redis scaling, summaries | Planned | Pending |
| Deploy | HTTPS/WSS, PostgreSQL, AI credentials | Planned | Pending |

## Roadmap
1. Foundation: configuration, relational schema, migrations, health, auth and contract tests.
2. Cricket: deterministic scoring rules, persistent simulation, replay and load testing.
3. Engagement: transactional predictions, leaderboard and chat.
4. AI: durable commentary jobs, structured moderation and grounded Q&A.
5. Product: responsive React UI, accessibility and end-to-end tests.
6. Deployment: public services, real provider checks, load test and security review.
7. Final walkthrough, evidence and submission preparation.

## Risks
- A simulator process can stop or overlap another process. The database row lock and persisted due time must enforce cadence across workers.
- Replay/live races and slow clients can cause missing events. Subscribe before snapshot and use bounded queues; reconnect from durable sequence.
- Provider latency and quota can delay commentary. Keep the delivery path independent; fail closed on moderation.
- Free hosting may sleep; deployment and uptime through January require verified account access and billing constraints.
- Local environment is Python 3.10; the production container will use Python 3.12. Third-party installation requires network access.
- The project is isolated inside an existing unrelated workspace; create its own repository when publishing.

