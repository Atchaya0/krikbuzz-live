# India AI Open 2026 — Krikbuzz Live requirements and traceability

Source of truth: the personalized Round 2 brief supplied by the developer on 21 December 2026, Full Stack Developer / Build. The brief states that submission closes Sunday 27 December 2026 at 11:59 PM IST, that the public repository must be created after 21 December 00:00, and that the working public link must remain online until 31 January 2027. Mandatory marks require working behavior on the public link. Evaluation is 50% product and 50% technical walkthrough. The public general rules page may display a different deadline; use the personalized deadline and confirm it in the submission portal before submission.

## Requirement matrix

| ID | Points | Contract and acceptance | Implementation | Evidence / current gate |
|---|---:|---|---|---|
| M1 | 10 | Signup/login return token and user; fan and admin server-side roles; simulate requires admin | `backend/app/auth.py`, `config.py`, `live.py` | Auth, security, JWT, SQL injection, PostgreSQL tests; live verification pending |
| M2 | 12 | Demo match runs continuously at least one ball every 3 seconds; every delivery persisted and sequential; legal balls, runs, wickets, overs and run rate correct | `cricket.py`, `live.py`, `models.py`, migrations | Cricket tests and PostgreSQL transaction/restart integration; distributed benchmark cadence; public uptime pending |
| M3 | 20 | `/ws?matchId=demo&since=<seq>` events type ball and increasing integer seq; replay every missed ball before live; 50 clients receive every live ball under 1 second; GET `/balls?since=` durable history | `live.py`, `distributed.py`, `frontend/src.tsx` | Phase 4 400/400 distributed smoke; Phase 5 full 5000-delivery retest; public benchmark mandatory |
| M4 | 15 | One prediction per fan/innings/over locked as soon as target over starts; buckets 0-5, 6-10, 11+; 10/3/0 points; automatic rankings | `predictions.py`, `models.py`, `live.py` | `test_predictions.py`, `test_postgres.py`, browser workflows; all point buckets and concurrent writes tested locally |
| M5 | 10 | Authenticated real-time chat; at most five attempts per ten seconds; abuse rejected with 422 by actual AI moderation | `engagement.py`, `distributed.py`, `ai.py`, `decisions.py` | Real provider tests cover normal, abusive, threat, hateful and prompt-injection messages; browser/cross-instance and public verification pending |
| M6 | 18 | One line of AI commentary for every ball, grounded only in ball data, independent of live feed; Ask answers from stored stats and refuses unrelated queries | `ai.py`, `decisions.py`, `engagement.py`, `summaries.py` | Eight real Gemini Decisions provider tests passed. Decision 2 chooses from verified lines and emits zero generated prose tokens; this is AI-assisted commentary rather than proof of open-ended generative prose. Strict every-ball AI coverage across provider interruptions and public link remains unverified. |
| M7 | 15 | Mobile-first, loading/empty/error states, keyboard and screen-reader basics, contract/unit tests, docs and genuine Git commits | `frontend/src.tsx`, `style.css`, `tests/live.spec.ts`, documentation | Responsive desktop/mobile, browser workflows and fixtures; final accessibility and public checks pending |
| G1 | Goal | Redis pub/sub distributes live messages across two instances | `distributed.py`, `live.py` | Actual Redis; Pub/Sub signals retained Stream messages, PostgreSQL replays gaps. Distributed benchmark pending final report. |
| G2 | Goal | AI selects three grounded highlights after an innings ends | `summaries.py`, `decisions.py`, `models.py` | Fixture persistence, real provider highlight selection, completed-innings API and scorecard. Public pending. |
| PWA | Bonus | Offline scorecard with stale state and catch-up | `frontend/public/sw.js`, `manifest.webmanifest`, `src.tsx` | Actual browser offline, reload, reconnect and cache checks. Public link pending. |
| Voice | Bonus | Voice Ask with grounded responses | `frontend/src.tsx`, Web Speech API | Developer personally verified voice input on local browser; fixture regression; browser-specific permission/support applies. |
| Wicket push | Bonus | Real wicket notifications, including when tab closed where supported | `push.py`, VAPID config, `sw.js` | Encryption and browser fixture; actual device delivery needs developer's notification permission and confirmation. |

## Contract boundaries

The personalized brief lists exact paths: `GET /api/health` returns `{"status":"ok"}`; `POST /api/auth/signup` and `/login`; `GET /api/matches`; `GET /api/matches/:id/balls?since=<seq>`; `/ws?matchId=<id>&since=<seq>`; prediction submission at `/api/matches/:id/predictions`; leaderboard at `/api/matches/:id/leaderboard`; chat at `/api/matches/:id/chat`; Ask at `/api/matches/:id/ask`; admin simulation at `/api/matches/:id/simulate`. Additive fields and additional endpoints preserve the original required shapes. Public scoreboards and WebSocket ball streams require no bearer token per the provided contract; protected writes enforce server-side role/account checks.

## Score interpretation

Mandatory maximum 100 (10+12+20+15+10+18+15). G1 and G2 are explicitly good-to-have goals; they have no separate points specified in the supplied rubric. Bonus maximum +30; the brief does not allocate points individually per bonus feature. No public link has been deployed, so no mandatory or bonus marks can currently be claimed as officially earned. Local evidence is a preparation estimate only. The walkthrough is separately weighted 50% and cannot be scored before the actual walkthrough.

> Update, 26 December 2026: the app is now deployed at https://krikbuzz-t20-atchaya.onrender.com (Render and Supabase). Statements below that public deployment is pending or blocked describe the earlier state. See the latest section of [TEST_REPORT.md](TEST_REPORT.md).

## Final verification update

The final real-provider distributed run succeeded with 5,000/5,000 events, 34/34 reconnects, 64.968ms maximum and 2.552s maximum delivery interval. All 100 target balls had persisted AI-assisted commentary. Backend tests total 36 passed across gated and real suites, and all 7 browser/frontend tests passed including real two-browser chat. Actual Web Push registration returned permission denied in an isolated Chrome context. Public requirements and full Compose runtime remain unverified, with the latter blocked by registry download failures. See the final report and raw evidence.
