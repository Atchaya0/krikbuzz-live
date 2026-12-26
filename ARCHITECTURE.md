# Architecture

```mermaid
flowchart LR
    Fan[React PWA] <-->|HTTPS and WSS| Proxy[Caddy]
    Proxy --> API1[FastAPI instance 1]
    Proxy --> API2[FastAPI instance 2]
    API1 --> DB[(PostgreSQL)]
    API2 --> DB
    API1 <-->|Pub/sub and stream| Redis[(Redis)]
    API2 <-->|Pub/sub and stream| Redis
    Workers[Commentary, summary and push workers] --> DB
    Workers --> AI[Gemini Decisions API]
    Workers --> Push[Browser push service]
    Push --> Fan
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
    USER ||--o{ PUSH_SUBSCRIPTION : opts_in
    DELIVERY ||--o| PUSH_EVENT : queues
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

This is the implemented replay design. Redis carries transient notifications while PostgreSQL supports durable recovery. If replay backlog exceeds queue capacity, close the connection and let the fan reconnect. At 100,000 fans, socket memory, connection fan-out and reconnect database traffic must be measured first.

## Trade-offs

| Choice | Why | Cost |
| --- | --- | --- |
| One web service serves the API, WebSocket and built frontend | One public address and free hosting | A deploy or restart drops every socket; clients reconnect and replay |
| PostgreSQL is the source of truth, Redis only notifies | A lost message is recovered from the database | Reconnect storms become database reads |
| In-process fan-out on the live link | No Redis needed for one instance | It cannot scale past one instance until Redis is enabled |
| Only the current and two previous match cycles are kept | The demo loops forever and the free database is 500 MB | Older balls are gone; an older cursor gets what is retained |
| AI picks or writes lines, then a rule list checks facts | Stays within free quotas and limits invented statistics | Some balls use fallback lines, and rules cannot prove every sentence |
| Free hosting | No budget | The service can sleep when idle and monthly bandwidth is limited |

## Folder structure
- backend/app: FastAPI configuration, database, contracts and domain services.
- backend/alembic: schema evolution.
- backend/tests: API and domain tests.
- frontend: React TypeScript web client, service worker, responsive design and Playwright tests.
- deploy: Compose, Caddy, startup and verification commands.

## Auth
A password is stored as an Argon2id hash with a random salt. Login verifies the hash and issues an HS256 token containing subject and expiry. JWT signatures detect tampering; the server validates expiration and loads the account role from the database. Missing, expired or invalid credentials return 401. An authenticated fan attempting an admin-only action receives 403.

## Cricket rule scope
The demo uses eleven fictional players per team and five designated bowlers. Each innings lasts 120 legal deliveries or until ten wickets or the chase reaches the target. Wides and no-balls score one extra; the demo does not model byes, leg-byes, no-ball bat runs, free hits, dismissals with crossed batters, rain, DLS or super overs. All rate calculations use legal balls. A partial final over is scored on actual accumulated runs. Predictions for an over that never starts remain unscored.

In Phase 1 the implementation was single-instance. The database row lock protects state writes on PostgreSQL, but Hub and SlidingLimit are local. Redis fan-out/replay coordination and Redis rate limits are future work. A worker supervisor now retries unexpected errors with sanitized error-class logging; deployment must still be tested.

## Phase 2 architectural corrections
- PostgreSQL timezone-aware deadlines are compared as timestamps; naive SQLite timestamps are treated as UTC.
- The socket boundary rejects future cursors; replay runs in ordered pages of 128 and sets replay=true. The Hub serializes each live event once for the matching queues. The durable API remains unchanged.
- Both workers honor a shutdown event to finish in-flight transactions. A supervisor logs only exception class and retries unexpected failures.
- Commentary worker batches up to four pending jobs, with an approximate nine-second wait limit. It validates the sequence and the exact selected verified line. Retryable network/provider errors get one delayed retry; failures remain labelled factual fallback. Provider usage metadata is logged.
- Predictions optionally include a cycle precondition, and the authenticated personal history endpoint provides persisted scores and pending status.
- Browser loads a bounded initial recent history from the match list's latest seq, then replays and subscribes. Offline listeners trigger reconnect after network recovery.

At the end of Phase 2 this was a single-instance architecture. Separate instance PostgreSQL transaction correctness has been tested, but cross-instance live delivery and shared rate limiting are deferred optional work. Full multi-instance deployment is not verified.


## Phase 3 architecture changes
The simulator now waits for its calculated persisted deadline (2.3s nominal) rather than polling the database every 0.1s. Committed ball fan-out occurs before the leaderboard aggregation, which runs outside the local simulation lock. The production readiness endpoint checks sequence freshness. AI request budget reserves interactive capacity and starts a 60s cooldown after 429; worker batching and retry remain separate from scoring. The PWA service worker caches only static same-origin shell assets; public scoreboard/sequence/recent balls are cached in localStorage and labelled stale when disconnected. Authentication session data remains in sessionStorage. Browser voice input is optional and retains normal textual Q&A.

## Phase 4 architecture

When `REDIS_URL` is configured, each API instance reads the same bounded Redis Stream using its own cursor. Redis broadcasts committed ball, commentary, chat, leaderboard and summary messages across independent local hubs. Each socket retains the ordered PostgreSQL replay boundary and checks the durable sequence on heartbeat; a gap or disconnected Redis listener forces reconnect. Redis loss can delay transient updates; the durable REST history and reconnect refresh are recovery paths. Shared Redis Lua scripts use atomic sliding windows for auth/chat/ask and account-wide AI RPM/RPD budgets. PostgreSQL row locks still coordinate deliveries, predictions and worker job claiming. Workers use `FOR UPDATE SKIP LOCKED` to avoid processing the same commentary, summary or push job simultaneously. Redis is internal and append-only persistence is enabled in the Compose templates.

Innings highlights derive verified facts from the final stored delivery scoreboard. The model chooses three distinct known facts; invalid selection or unavailable provider produces a factual fallback. The existing summary table stores the lines and source label and the public API returns the ten most recent completed innings.

Committed wicket deliveries enqueue push events when VAPID configuration is present. Authenticated subscribers opt in through the browser Push API and the service worker displays the encrypted VAPID-signed event after the push service delivers it. The backend rejects unsupported push service hosts, limits each account to five subscriptions, drops expired endpoints and discards events older than two minutes. Push delivery is best-effort and may be repeated on process interruption. The notification tag identifies the delivery. No third-party paid notification platform is required.


## Final-round architecture

Redis now publishes a notification on `krikbuzz:live:v1` atomically with a bounded Stream append. Each instance subscribes and reads from its own stream cursor. A missed signal is recovered by periodic Stream reads, and socket clients use PostgreSQL for durable replay after a gap. Registering the queue before reading the durable boundary prevents a cross-instance publication race. Shared rate limits, request reservations and estimated input-token windows use atomic Lua scripts. Completed demo cycles are pruned when a fourth cycle starts. The active cycle and two completed cycles remain; MatchState.seq never resets. REST returns HTTP 410 and WebSocket closes with code 4009 for a cursor older than retained history. The browser then starts at the newest 80 balls. Replay is gap-free within retained history. Bounded retention limits database growth but cannot guarantee every historical ball forever.

Gemini Decisions 2 has a bounded classification/routing API. One request can choose factual commentary candidates for multiple balls; it also chooses the read-only Ask statistic, evaluates moderation and selects two additional verified innings highlights alongside the final score. Its output contains calibrated choices/probabilities and zero generated prose tokens. Existing generative Gemini or Groq paths remain available; API errors produce clearly labelled deterministic commentary/summary fallback and fail-closed chat. Question routing cache holds only hashed keys and selected tools for ten minutes; match data is queried afresh. Process-level diagnostics expose attempt counts, success/failure, quota denials, token usage and timing only to administrators.

Completed delivery flags are stored in the same transaction as each ball and indexed for summaries. Older deliveries are backfilled by migration. Prediction settlement uses an indexed innings/over lookup and a join to skip existing scored predictions. The per-backend Argon2 work semaphore limits password hashing contention. The service worker avoids caching API navigations and remembers recently displayed wicket tags. The single-VM image can serve built frontend assets and proxy the existing API/WSS paths under one public hostname; separate static hosting still works through an explicit frontend API URL. Public deployment and 100,000-client testing are outstanding.

The demo retains at most three match cycles, 1,000 chat messages and 100,000 registered accounts. Registration returns 503 at the account cap. These are logical record bounds; PostgreSQL table and index space, managed Supabase overhead and write-ahead storage can still vary, so this is not a hard physical 500 MB guarantee. Monitor database size in Supabase and stop admitting new accounts before approaching the plan limit.
