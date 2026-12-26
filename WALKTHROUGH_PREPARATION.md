# Walkthrough preparation

1. **How does a delivery reach clients?** In app/live.py turn() locks match state, computes a delivery, persists it and its AI job, commits, then publishes the payload.
2. **How is replay made consistent?** websocket() adds its queue first, then reads the last sequence and oldest retained ball in one query, replays through that boundary and drains the queue. A ball committed before the read is replayed, a later one arrives on the queue, and duplicates are skipped by sequence. It takes no hub lock, so many viewers connect in parallel without delaying the simulator.
3. **What if a client is slow?** Hub publishes into bounded queues. When a queue is full, it removes that subscriber and sends a close sentinel, permitting reconnect.
4. **How is authentication verified?** app/auth.py decodes HS256 using a fixed algorithm, checks issuer, subject and expiration, and loads the user from storage.
5. **Why is the role loaded from storage?** The database contains the authorized role; public requests cannot select it.
6. **How are duplicate predictions prevented?** The table constraint covers user, innings and over. The API locks match state and commits the prediction under the simulator lock.
7. **How is run rate calculated?** app/cricket.py scoreboard uses runs * 6 / legal_balls.
8. **Why does AI not block the feed?** turn() persists a job and publishes without calling the provider. commentary_worker processes pending jobs separately.
9. **What happens during provider failures?** Chat rejects with 503. Commentary uses a labelled factual template. Ask currently uses deterministic facts.
10. **What happens after restart?** MatchState and Delivery retain the scoreboard and sequences. Pending AI jobs are stored in the database.
11. **How do multiple instances work?** With REDIS_URL set, committed events fan out through Redis pub/sub and a bounded Stream, rate limits are shared, and PostgreSQL remains the durable record. Without Redis the Hub and limiters are per process. The provided single-container Dockerfile runs without Redis.
12. **What remains to prove?** Public HTTPS/WSS, latency and uptime over a real network, the commentary writer against the real model, and device push delivery.

13. **What does a legal ball mean here?** cricket.deliver increments legal_balls unless outcome is Wd or Nb.
14. **What does a no-ball score?** The simplified model awards one extra and does not count a legal delivery.
15. **How do wides work?** They add one extra to the batting score and bowler's conceded runs, with no batter ball counted.
16. **How is strike rotated?** Odd batter runs swap striker and non-striker; a completed legal over swaps them again.
17. **Who bowls each over?** The five designated bowlers rotate using (over - 1) modulo five.
18. **How are wickets tracked?** deliver increments batting wickets and bowler wickets, marks the batter out and selects the next batter.
19. **What ends an innings?** Ten wickets, 120 legal balls, or reaching the target in the chase.
20. **How is the target calculated?** live.turn sets the second innings target to first innings score plus one.
21. **How are ties represented?** With equal scores at the end of innings two, cricket.deliver sets the result to Match tied.
22. **How does the simulator run without fans?** main.py creates its task in the app lifespan independent of socket count.
23. **What is the delivery interval?** turn() stores next_delivery 2.3 seconds ahead, leaving room for database time within the 3-second rule (DELIVERY_INTERVAL); simulator() sleeps until that deadline instead of polling.
24. **Why persist next_delivery?** It allows a restarted instance to honor the last stored delivery cadence.
25. **What makes ball identity durable?** Delivery has a unique match_id and seq constraint; MatchState holds the next sequence base.
26. **What happens when a new cycle starts?** turn inserts a new MatchCycle and Innings while retaining MatchState.seq.
27. **What does a scoreboard snapshot contain?** Current innings score, legal balls, extras, batter/bowler stats, strike, target and recent outcomes.
28. **What does the REST replay endpoint do?** replay selects all Delivery records newer than since, ordered by seq, joining saved commentary.
29. **Why is replay from PostgreSQL preferable to Redis?** Durable history survives consumer disconnects; pub/sub is transient.
30. **How does the client identify a duplicate?** src.tsx discards incoming ball sequences no greater than last.current.
31. **How does it handle a gap?** It closes the socket and reconnects with its latest successfully processed sequence.
32. **How does reconnection back off?** The delay doubles with retry count up to 15 seconds plus random jitter.
33. **How is a stale connection detected?** A 22-second client timer resets on incoming messages; the server sends heartbeats after idle periods.
34. **Why check WebSocket origin?** Browser connections from unexpected sites are rejected when their Origin is outside Settings.origins.
35. **How are cross-origin APIs restricted?** main.py CORSMiddleware allows configured origins, GET/POST and Authorization/Content-Type.
36. **What is the JWT lifetime?** issue_token sets expiry eight hours after issue time.
37. **How are JWT secrets configured?** config.Settings.from_env rejects missing, short or example secrets.
38. **What is the password hashing algorithm?** argon2.PasswordHasher uses Argon2id and random salts.
39. **Why verify a dummy hash on unknown email?** It reduces obvious timing differences between absent users and wrong passwords.
40. **How is login abuse limited?** SlidingLimit maintains time-ordered event deques by request IP, allowing 10 attempts per minute.
41. **What is admin bootstrap?** bootstrap_admin creates an environment-configured admin on startup if one does not already exist.
42. **How does registration reject role injection?** Login model forbids extra fields and Signup always assigns role fan.
43. **What is the difference between 401 and 403?** 401 means valid authentication is absent, 403 means valid authentication lacks the required role.
44. **When can predictions be accepted?** submit derives the next target from legal balls and over_started; first attempted delivery locks that over.
45. **Why do illegal deliveries lock an over?** deliver sets over_started true regardless of legal status.
46. **How are points calculated?** points_for compares bucket positions; identical, adjacent and distance two score 10, 3 and 0.
47. **What happens when the final over is partial?** score_predictions settles existing predictions at innings completion using the accumulated over total.
48. **How is repeated scoring prevented?** PredictionScore uses prediction_id as its primary key and score_predictions checks for an existing record.
49. **How is leaderboard accuracy derived?** ranks aggregates count of scored predictions and the count with ten points.
50. **What is the chat limit?** SlidingLimit is keyed by user ID and accepts five attempts per ten seconds.
51. **Why is chat moderation fail-closed?** engagement.chat returns 503 for provider failure before persisting a message.
52. **What happens to a rejected message?** The endpoint returns 422 and no public ChatMessage is added.
53. **How are chat messages restored?** The GET chat endpoint returns the most recent 100 messages ordered by ID; the frontend merges by ID.
54. **How is prompt injection constrained?** structured sends untrusted text as serialized data, validates Pydantic output and exposes no arbitrary SQL or execution.
55. **What is the commentary grounding strategy?** AI selects one of three verified fact-only lines. Unexpected text fails exact candidate validation and falls back.
56. **How are numerical answers generated?** engagement.answer_question derives numbers from persisted scoreboard data using ordinary Python calculations.
57. **What if the question cannot be answered?** A fixed response explains that available match data cannot answer it.
58. **How are provider credentials kept off the frontend?** Only backend structured() reads AI_API_KEY from environment variables.
59. **What does the 50-client test establish?** tests/load_tcp.py opens 50 TCP WebSockets against Uvicorn and asserts every sequence and measured latency.
60. **What was the actual result?** 150 live events, zero missed, maximum 70.119 ms on the measured localhost run. Three reconnect events replayed in order.
61. **Why are public measurements still needed?** Local TCP excludes hosting proxy, WAN, production database and deployment queueing.
62. **How does the UI render untrusted fan text?** React JSX interpolates text as text nodes. It does not use dangerouslySetInnerHTML.
63. **What happens when the Windows frontend builder is blocked?** The official Rollup WebAssembly package builds on this Windows environment, with a successful TypeScript check and real Playwright screenshots.
64. **How is schema evolution managed?** Alembic revision 24960e433a55 creates the initial relational schema, independent of the application runtime.
65. **What breaks first at scale?** Each connection consumes socket and queue memory while repeated reconnects amplify replay database reads. Redis fan-out and shared rate limits are required for future multi-instance operation.

## Guided 20-minute walkthrough
1. **Minutes 0–4: auth.** Read config.Settings.from_env (environment and specific origins), models.User (unique email and role constraint), auth.Signup (extra forbidden), signup and login (Argon2 in background thread); trace issue_token and decode_token (HS256/issuer/expiry and bounded subject), current_user (Bearer and database lookup), admin_user (403) and live.simulate (admin dependency).
2. **Minutes 4–9: scoring and persistence.** Read cricket.deliver, scoreboard and live.turn. Follow row lock, timezone-aware due time, innings/cycle transition and sequence commit. The PostgreSQL test found a real timezone bug and verified concurrent independent sessions.
3. **Minutes 9–13: WebSockets.** Read Hub.publish, websocket and replay. Hub serializes a broadcast once, bounds queue capacity, closes slow subscribers, registers while holding simulator lock, rejects future cursor and reads ordered pages. Browser last sequence is applied only in order, gap triggers reconnect, and network listeners update status on offline/online. Explain sustained-test outcomes honestly: both 5,000-event runs had zero drops, V2 missed latency/cadence while concurrent workloads ran.
4. **Minutes 13–16: predictions.** Read predictions.submit, score_predictions and ranks. Explain why row lock is required across independent app instances, why cycle precondition is optional for API compatibility, and why a unique DB constraint catches concurrent duplicates. Illegal first deliveries lock an over.
5. **Minutes 16–19: AI.** Read ai.structured and commentary_worker together with engagement.ask/chat. Batches hold up to four jobs; each result must match the correct sequence's verified candidate. Strict moderation schema rejects malformed responses; fail closed on provider outage. Ask's model selects allowlisted tool names and numerical facts come from persisted state.
6. **Minute 20: evidence.** Open TEST_REPORT.md, sustained reports and AUDIT_REPORT.md. Explain what is locally verified and why actual AI and public hosting still require credentials and approval.

Corrections to earlier Q&A: socket replay is now paged, replayed events carry a replay flag; server rejects future cursors. The simulator's due timestamp retains its timezone instead of relabeling it. Provider comments can be batched and retry once on transient failure, and the workers are supervised. Application Control blocked the native Rollup package; its official WebAssembly distribution builds successfully. The database integration now measures actual PostgreSQL 18.4 instead of assuming portability.

V3 isolated sustained benchmark passed both the one-second live threshold and three-second cadence threshold (max live 149.637ms, max interval 2.842s). Preserve V2 as evidence of the sensitivity to concurrent host workloads.


## Phase 3 code-reading roadmap

| Module | File/function | Student explanation and exercise |
|---|---|---|
| Startup | app/main.py:create_app, lifespan, supervise | Build the async DB engine and session factory. Migrate before start, seed demo, bootstrap admin, start supervised simulator and AI worker, then gracefully stop on shutdown. Trace one startup error and recovery. |
| Auth | app/auth.py:signup, login, issue_token, decode_token, current_user, admin_user | Argon2 hashes passwords and JWT contains a signed/expiring user identifier. The DB determines role; test a tampered token and fan simulation request. |
| Schema | app/models.py:MatchState, Delivery, Prediction, PredictionScore, AIJob | Identify unique constraints and foreign keys. One persistent sequence spans cycles. Find the Alembic migration creating each. |
| Cricket | app/cricket.py:deliver, scoreboard | Walk through six legal balls including a wide, a no-ball, a wicket and strike change. Calculate CRR from legal balls. |
| Schedule | app/live.py:turn, simulator | Compare timezone-aware persisted deadline, acquire row lock, calculate event, commit and publish. Scheduler now sleeps until next 2.3s deadline instead of repeatedly querying every 0.1s. |
| WebSocket hub | app/live.py:Hub.publish, websocket | Serialize each ball once. Bounded queues prevent a slow client from blocking simulator. Origin and future cursor validated. |
| Replay | app/live.py:replay, websocket | Register queue without the hub lock, read the boundary, send paged committed events through it, then drain the live queue, skipping duplicates. Browser reconnects with last processed seq. |
| Predictions | app/predictions.py:submit | Derive eligible over, lock MatchState in DB, reject duplicates and invalid timing. An illegal first ball locks its over; cycle precondition avoids stale submissions. |
| Leaderboard | app/predictions.py:score_predictions, ranks | Determine bucket; correct 10, adjacent 3, distant 0. Unique score per prediction makes scoring idempotent. Aggregate ranks after commit. |
| AI commentary | app/ai.py:commentary_worker, structured, render_commentary, QuotaGate | Persist job with delivery, batch separately; exact candidate per sequence validated. Quota reserves interactive calls and provider errors produce labelled factual fallback. |
| Grounded Q&A | app/engagement.py:ask, answer_question; app/ai.py:QuestionTool | Model may select allowlisted tool, numerical answer comes from stored facts; unknown queries refused. |
| Moderation | app/engagement.py:chat; app/ai.py:moderate | Authenticate, rate limit, request strict bool moderation; reject or persist and broadcast. Fail closed if unavailable. |
| Redis scaling | app/live.py:Hub; app/auth.py:SlidingLimit | Current implementation uses in-process fan-out and local rate limits; explain how a future Redis pub/sub and shared quota pipeline would cooperate with PostgreSQL history. G1 is not implemented or verified. |
| Deployment | deploy/compose.vm.yml, Caddyfile, start.sh, check.sh | PostgreSQL persistent volume, FastAPI and Caddy private Compose network, automatic HTTPS/WSS, Vercel frontend, explicit no-spend account prerequisites. |
| Failure handling | app/main.py:supervise, ready; app/live.py:simulator; app/ai.py:QuotaGate | Worker restarts with sanitized type logging, transactional DB state survives restart, health/readiness endpoint surfaces stale simulator, reconnect replays missing events. |

## Mock walkthrough A — correctness (20 minutes)

- 0–3: Start at lifespan. Which operations must complete before readiness? What is the difference between health and ready?
- 3–6: Show token generation and verification. Why is the user's role looked up after JWT validation? Why reject a huge subject even if signed? Follow-up: how would a revocation policy work?
- 6–10: Trace a wide then six legal balls through deliver and scoreboard. Show transaction boundary, persisted due time and SQL constraint ensuring unique sequence.
- 10–15: Draw the replay/live race. When a socket joins, why is the replay boundary read under the same lock as queue registration? Follow-up: what if it sends a future cursor or misses an event?
- 15–18: Demonstrate illegal ball prediction locking and concurrent submissions. Explain PostgreSQL row-lock behavior and unique constraint even across app instances.
- 18–20: Show actual PostgreSQL test and mixed benchmark evidence. Acknowledge synthetic AI fixture, pending real provider and hosted measurements.

## Mock walkthrough B — AI and product (20 minutes)

- 0–5: Explain AIJob persistence and why the delivery broadcast precedes model calls. Show batching and exact per-sequence validation. Follow-up: how is the player identity protected from hallucination?
- 5–9: Describe free-tier request math at 2.3s cadence. At 100 RPD with 25% interactive reserve, how many eight-ball batches are available? Why does consumer AI Pro not imply API capacity?
- 9–12: Walk through structured model responses, strict moderation bool, provider timeout/429/cooldown and fallback. Follow-up: what happens if moderation fails or the model returns an unrecognized tool?
- 12–16: Demonstrate user-visible prediction timing, leaderboard, assistant and live score states. Explain what is cached locally and why only public score data is cached.
- 16–20: Compare deterministic answers with LLM selection and show actual tests. Be explicit that real Gemini and voice/microphone permission tests are separate from fixture tests.

## Mock walkthrough C — deployment and scaling (20 minutes)

- 0–4: Explain the zero-cost Azure student/Oracle alternatives and why free Render sleep/expiry breaks the specification. Describe Caddy TLS and Vercel environment URL.
- 4–8: Trace the database volume, restart recovery, readiness endpoint and same-origin/allowed-origin route boundaries. Follow-up: how do you rotate a secret without exposing it?
- 8–12: Explain one-time JSON serialization, bounded queue behavior and the measured 5,000-event mixed workload. Identify CPU/memory scope includes both server and load clients.
- 12–16: Describe where 100,000 fans would strain sockets, egress and database replay. Explain Redis pub/sub's transient nature and PostgreSQL's durable role. G1 remains gated; do not claim cross-instance fan-out.
- 16–20: Walk through acceptance gate and actual audit evidence. Explain remaining external account and AI quota constraints without presenting speculative capacity as verified.


## Final-round source and technical walkthrough addendum
The personalized brief supplied on 21 December 2026 gives the 27 December 11:59 PM IST deadline and the exact 100-point mandatory rubric. See COMPETITION_TRACEABILITY.md. It requires Redis pub/sub as a goal, one-second public 50-client delivery with reconnect replay, and AI commentary per delivery. Public verification is intentionally deferred until after local completion.

### Two-minute demo
0:00-0:20 open the match centre and point out the live connection, current score, overs, runs and wicket sequence. 0:20-0:45 sign in and submit a prediction for the next over; show pending/settled prediction history. 0:45-1:10 show the scoreboard, innings highlights and leaderboard, then chat with a second browser. 1:10-1:35 ask the current run rate and reveal the answer source, or dictate the same question. 1:35-2:00 show the offline cached score, reconnect and explain why PostgreSQL replay returns missing deliveries. Show a wicket alert only after actual device verification.

### Code exercises
- Change the simulated delivery outcome in a test fixture and predict how legal-ball count, score and extras change. Run `pytest tests/test_cricket.py` and explain the difference between a wide and a dot ball.
- Trace the sequence from `turn()` through PostgreSQL commit, Redis atomic stream append/pub-sub signal, hub clients and the browser. Demonstrate a reconnect starting at an earlier sequence and explain why replay starts from the database boundary.
- Trace a submitted bucket through `score_predictions` and the unique prediction/score constraints. Explain why a completed partial over settles correctly and why an unstarted over is left unscored.
- Show the `QuestionTool` and Decisions API candidate options; change a test fixture's returned choice and explain why only known facts are displayed. Explain the distinction between model-selected text and generated prose.
- Show `/api/admin/ai-metrics` via admin bearer token. Explain process scope, safe counts/timing and why the quota gate uses atomic Redis reservations.
- Demonstrate the service worker shell and public scoreboard cache; explain why API responses and auth data must not be cached by the service worker.

### Additional technical questions
66. Why use both Redis pub/sub and Streams? Pub/sub wakes each backend; Streams retain bounded transient event notifications, while PostgreSQL stores the complete replay.
67. Why register the socket before reading the database boundary? A second backend can commit during the boundary read. Existing queued events at or below the boundary are ignored after replay.
68. How are concurrent password requests bounded? Argon2 remains memory-hard; each backend admits one password hashing operation at a time to reduce CPU/RAM contention with live delivery.
69. Why index completed deliveries? Summary lookup otherwise repeatedly scans every historical delivery's JSON. The final delivery flag is persisted on commit and indexed; the migration backfills earlier data.
70. Why cache question tool selection only? A question's intent usually stays the same, but live scores change constantly. The actual answer always reads the latest stored data.
71. What happens if Redis is interrupted? Shared rate limiting fails closed and connections are closed when the listener/send fails; the simulator can persist deliveries in PostgreSQL and clients reconnect/replay once Redis recovers.
72. Does Redis contain all balls? No; its bounded stream is a transport aid. The permanent history is the deliveries table. Retaining all ball sequences is required.
73. What if PostgreSQL is temporarily down? Committed rows remain durable, readiness fails, the simulator retries and resumes after recovery. The service cannot promise an uninterrupted 2.5-second cadence during a database failure.
74. How is AI latency isolated? Commentary and summary workers acquire only their job/innings rows; simulation uses the separate match-state transaction and publishes immediately after it commits.
75. How much AI quota is actually available? The developer's Free Tier dashboard showed Decision 2 with 200 RPM, 50k TPM and 10k RPD; Helium text generation showed 5 RPM, 250k TPM and 20 RPD. Decision 2 does not generate prose tokens. Application caps reserve interactive capacity and meter estimated token usage.
76. **What is the remaining AI limitation?** Fresh prose is limited by the free daily quota, so it is written only while fans are connected. Other balls use model-selected or fallback lines, labelled as such. The fact check is a rule list and cannot prove every sentence true.
77. How do you validate moderation? The decision API returns a probability; only a sufficiently safe result is accepted. Unknown/invalid or failed provider responses cannot publish user text.
78. How are push events made idempotent? The wicket's committed delivery ID is unique in the queue, the notification tag is sequence-specific, the service worker remembers recent displayed tags, and expired/invalid endpoints are removed. A crash between delivery and acknowledgment can still require a retry or cause a missed best-effort alert.
79. Why serve frontend and API at one HTTPS origin? It simplifies deployment, cookies/credentials policy and WSS routes. Caddy can serve static assets and preserve the existing API paths; the browser service worker caches only the shell.
80. What is the first bottleneck at 100,000 fans? Per-connection memory, network egress, replay queries and public infrastructure become major costs. We tested dozens of clients locally, not 100,000. Future work includes horizontally scaled ingress, sharded fan-out, backpressure, caching and actual load measurement.

## Commentary writer and match insights

81. **How is commentary generated?** commentary_worker batches pending balls. If fans are connected, writer.write_lines sends only the delivery facts to the writing model. Each returned line passes grounded(); failures go to the existing verified-line path.
82. **How do you stop invented commentary?** grounded() requires the batter or bowler by name and rejects other players, unknown numbers, a wrong outcome word, and details the simulator never records (shot types, field positions, dismissal modes).
83. **Can that check be fooled?** Yes. It is a list of rules, not a proof. A claim phrased in words it does not list could pass. The alternative, fixed templates, is safe but repetitive.
84. **Why only write while someone watches?** A ball every 2.5 seconds is about 34,000 a day, far beyond the free request quota. COMMENTARY_MAX_RPM and COMMENTARY_MAX_RPD cap spending per backend process.
85. **How is the win chance worked out?** chaseWinChance in match-utils.ts compares expected runs (about 1.46 a ball, limited by wickets left) with runs needed, and puts the margin through a logistic curve. It is an estimate matched to this simulator, not a trained model.
86. **Where does the over chart come from?** cricket.deliver keeps overs_log and partnership in the match snapshot; live.turn carries the first innings into the second. They are extra scoreboard fields, so the original API shape is unchanged.
