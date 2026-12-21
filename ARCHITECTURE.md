# Architecture

```mermaid
flowchart LR
    Fan[React match centre] -->|HTTPS| API[FastAPI]
    Fan <-->|WSS| WS[WebSocket hub]
    API --> DB[(PostgreSQL)]
    Engine[Simulator] -->|Transaction| DB
    Engine -->|Committed ball| WS
    Engine -->|Event| Redis[(Redis)]
    Redis --> WS
    Job[Commentary worker] --> DB
    Job --> LLM[Gemini or Groq]
    API --> LLM
    Job --> WS
```

## Data model

```mermaid
erDiagram
    USER ||--o{ PREDICTION : submits
    USER ||--o{ CHAT_MESSAGE : sends
    MATCH ||--o{ MATCH_CYCLE : hosts
    MATCH ||--|| MATCH_STATE : tracks
    MATCH_CYCLE ||--o{ INNINGS : contains
    INNINGS ||--o{ DELIVERY : records
    INNINGS ||--o{ PREDICTION : targets
    INNINGS ||--o{ INNINGS_SUMMARY : describes
    MATCH ||--o{ PLAYER : registers
    PREDICTION ||--o| PREDICTION_SCORE : earns
    DELIVERY ||--o| COMMENTARY : receives
    DELIVERY ||--o| AI_JOB : schedules
    MATCH ||--o{ CHAT_MESSAGE : hosts
```

PostgreSQL holds the durable source of truth. A match row lock guards score changes and prediction admission. Deliveries have a unique match sequence across cycles. Each prediction targets an innings row (which belongs to one cycle) and an over. Scores are unique per prediction. AI jobs and commentary reference existing delivery rows.

## Replay design

```mermaid
sequenceDiagram
    participant C as Client
    participant H as Hub
    participant D as Database
    C->>H: matchId, since
    H->>H: Register bounded live queue
    H->>D: Read committed maximum sequence
    H->>D: Query since < seq <= boundary
    D-->>H: Ordered durable deliveries
    H-->>C: Replay
    H->>H: Drain queue, discard duplicates
    H-->>C: Live events in order
```

This is the target design. Redis carries transient notifications while PostgreSQL supports durable recovery. If replay backlog exceeds queue capacity, close the connection and let the fan reconnect. At 100,000 fans, socket memory, connection fan-out and reconnect database traffic must be measured first.

## Folder structure
- backend/app: FastAPI configuration, database, contracts and domain services.
- backend/alembic: schema evolution.
- backend/tests: API and domain tests.
- frontend: planned React TypeScript web client.
- deployment: planned hosting configuration.

## Auth
A password is stored as an Argon2id hash with a random salt. Login verifies the hash and issues an HS256 token containing subject and expiry. JWT signatures detect tampering; the server validates expiration and loads the account role from the database. Missing, expired or invalid credentials return 401. An authenticated fan attempting an admin-only action receives 403.

## Cricket rule scope
The demo uses eleven fictional players per team and five designated bowlers. Each innings lasts 120 legal deliveries or until ten wickets or the chase reaches the target. Wides and no-balls score one extra; the demo does not model byes, leg-byes, no-ball bat runs, free hits, dismissals with crossed batters, rain, DLS or super overs. All rate calculations use legal balls. A partial final over is scored on actual accumulated runs. Predictions for an over that never starts remain unscored.

The current implementation is single-instance. The database row lock protects state writes on PostgreSQL, but Hub and SlidingLimit are local. Redis fan-out/replay coordination and Redis rate limits are future work. A worker supervisor now retries unexpected errors with sanitized error-class logging; deployment must still be tested.

## Phase 2 architectural corrections
- PostgreSQL timezone-aware deadlines are compared as timestamps; naive SQLite timestamps are treated as UTC.
- The socket boundary rejects future cursors; replay runs in ordered pages of 128 and sets replay=true. The Hub serializes each live event once for the matching queues. The durable API remains unchanged.
- Both workers honor a shutdown event to finish in-flight transactions. A supervisor logs only exception class and retries unexpected failures.
- Commentary worker batches up to four pending jobs, with an approximate nine-second wait limit. It validates the sequence and the exact selected verified line. Retryable network/provider errors get one delayed retry; failures remain labelled factual fallback. Provider usage metadata is logged.
- Predictions optionally include a cycle precondition, and the authenticated personal history endpoint provides persisted scores and pending status.
- Browser loads a bounded initial recent history from the match list's latest seq, then replays and subscribes. Offline listeners trigger reconnect after network recovery.

This remains a single-instance architecture. Separate instance PostgreSQL transaction correctness has been tested, but cross-instance live delivery and shared rate limiting are deferred optional work. Full multi-instance deployment is not verified.


## Phase 3 architecture changes
The simulator now waits for its calculated persisted deadline (2.5s nominal) rather than polling the database every 0.1s. Committed ball fan-out occurs before the leaderboard aggregation, which runs outside the local simulation lock. The production readiness endpoint checks sequence freshness. AI request budget reserves interactive capacity and starts a 60s cooldown after 429; worker batching and retry remain separate from scoring. The PWA service worker caches only static same-origin shell assets; public scoreboard/sequence/recent balls are cached in localStorage and labelled stale when disconnected. Authentication session data remains in sessionStorage. Browser voice input is optional and retains normal textual Q&A.
