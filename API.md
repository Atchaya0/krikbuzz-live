# API

| Method | Path | Contract |
|---|---|---|
| GET | /api/health | {"status":"ok"} |
| POST | /api/auth/signup | email, password, name → token and user |
| POST | /api/auth/login | email, password → token and user |
| GET | /api/matches | matches array with demo state |
| GET | /api/matches/demo/balls?since=0 | balls array, ascending seq; a cursor older than retention returns every retained ball |
| WS | /ws?matchId=demo&since=0 | ball events with type=ball and seq; commentary, chat, leaderboard and heartbeat events. Add `resync=1` to get close code 4009 for an expired cursor instead |
| POST | /api/matches/demo/predictions | innings, over, bucket; Bearer required |
| GET | /api/matches/demo/leaderboard | leaderboard array |
| POST | /api/matches/demo/chat | text; Bearer required |
| GET | /api/matches/demo/chat | messages array |
| POST | /api/matches/demo/ask | question → answer, supporting sequence |
| POST | /api/matches/demo/simulate | admin Bearer required; generated delivery |

Signup returns 201; duplicates and locked predictions are 409. Validation and moderation rejection return 422. Missing/invalid credentials return 401, fan admin access 403, rate limits 429 and unavailable moderation 503. All chat text is treated as untrusted.

Prediction buckets are 0–5, 6–10, 11+. Adjacent buckets earn 3 points; equal bucket earns 10 and opposite edge earns 0. A partial final over is scored on its accumulated runs. An upcoming over that never begins has no scoring record.

Phase 2 additions: POST prediction accepts optional cycle to reject stale submissions across match cycles. GET /api/matches/demo/predictions with Bearer authentication returns the user's latest 100 predictions, including cycle, innings, over, bucket, points and pending/scored status. WebSocket replayed ball events include replay=true; a negative/future cursor or unauthorized Origin is rejected.

Phase 3 API: GET /api/ready reports {"status":"ready","seq":N} only when the simulator has a recent committed delivery and database is reachable; stale simulator/database returns 503. GET /api/health stays exactly {"status":"ok"}.

## Phase 4 endpoints

- `GET /api/matches/{match_id}/summaries` returns up to ten completed innings with `cycle`, `innings`, `team`, `lines` and `ai_generated`. Existing public access and match validation apply. A WebSocket `summary` message tells clients to reload the list.
- `GET /api/push/config` returns `{ "public_key": "..." }` (or null when disabled). This is the public VAPID application-server key.
- `POST /api/push/subscribe` requires the bearer token and a browser PushSubscription JSON containing `endpoint` and `keys` (`p256dh` and `auth`). Returns 201 with `{ "subscribed": true }`; unsupported endpoint/key returns 422, unavailable credentials return 503, conflicts/limits return 409.
- `POST /api/push/unsubscribe` requires the bearer token and `{ "endpoint": "..." }`. Deletes only the authenticated user's subscription and returns `{ "subscribed": false }`.
- Push payloads contain `title`, `body` and a delivery-specific `tag`. They represent committed wicket deliveries and expire after two minutes.

## Final-round diagnostics

`GET /api/admin/ai-metrics` requires an administrator bearer token. It returns process-scoped AI request counts, cumulative and maximum latency, successful/failed calls, quota-denied attempts and token totals, together with configured estimated TPM/RPM/RPD. It returns no credentials, prompts or chat text. Ask responses add a `source` label (`ai_tool` or `factual_fallback`) to the required answer and sequence fields; only stored match data is used to construct the answer.
