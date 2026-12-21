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
