# API

| Method | Path | Contract |
|---|---|---|
| GET | /api/health | {"status":"ok"} |
| POST | /api/auth/signup | email, password, name → token and user |
| POST | /api/auth/login | email, password → token and user |
| GET | /api/matches | matches array with demo state |
| GET | /api/matches/demo/balls?since=0 | balls array, ascending seq |
| WS | /ws?matchId=demo&since=0 | ball events with type=ball and seq; commentary, chat, leaderboard and heartbeat events |
| POST | /api/matches/demo/predictions | innings, over, bucket; Bearer required |
| GET | /api/matches/demo/leaderboard | leaderboard array |
| POST | /api/matches/demo/chat | text; Bearer required |
| GET | /api/matches/demo/chat | messages array |
| POST | /api/matches/demo/ask | question → answer, supporting sequence |
| POST | /api/matches/demo/simulate | admin Bearer required; generated delivery |

Signup returns 201; duplicates and locked predictions are 409. Validation and moderation rejection return 422. Missing/invalid credentials return 401, fan admin access 403, rate limits 429 and unavailable moderation 503. All chat text is treated as untrusted.

Prediction buckets are 0–5, 6–10, 11+. Adjacent buckets earn 3 points; equal bucket earns 10 and opposite edge earns 0. A partial final over is scored on its accumulated runs. An upcoming over that never begins has no scoring record.
