# Walkthrough preparation

1. **How does a delivery reach clients?** In app/live.py turn() locks match state, computes a delivery, persists it and its AI job, commits, then publishes the payload.
2. **How is replay made consistent?** websocket() adds its queue under the same Hub lock as turn(), captures the last sequence, then replays through that boundary.
3. **What if a client is slow?** Hub publishes into bounded queues. When a queue is full, it removes that subscriber and sends a close sentinel, permitting reconnect.
4. **How is authentication verified?** app/auth.py decodes HS256 using a fixed algorithm, checks issuer, subject and expiration, and loads the user from storage.
5. **Why is the role loaded from storage?** The database contains the authorized role; public requests cannot select it.
6. **How are duplicate predictions prevented?** The table constraint covers user, innings and over. The API locks match state and commits the prediction under the simulator lock.
7. **How is run rate calculated?** app/cricket.py scoreboard uses runs * 6 / legal_balls.
8. **Why does AI not block the feed?** turn() persists a job and publishes without calling the provider. commentary_worker processes pending jobs separately.
9. **What happens during provider failures?** Chat rejects with 503. Commentary uses a labelled factual template. Ask currently uses deterministic facts.
10. **What happens after restart?** MatchState and Delivery retain the scoreboard and sequences. Pending AI jobs are stored in the database.
11. **What is the multi-instance limitation?** PostgreSQL locks state but the Hub and rate limiter are process-local. A single instance is required for complete broadcast until Redis integration is validated.
12. **What remains to prove?** PostgreSQL concurrency, public WSS, cross-instance Redis, load latency over a real network, AI provider behavior and browser end-to-end tests.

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
23. **What is the delivery interval?** A persisted next_delivery deadline is set to 2.7 seconds ahead; the loop checks every 100 ms.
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

