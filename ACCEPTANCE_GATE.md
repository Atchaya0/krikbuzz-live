# Phase 3 acceptance gate

This gate distinguishes actual local evidence from live public verification. All ten initial commits are preserved. No paid service or competition submission has been created.

| Requirement | Status | Source and evidence | Remaining limitation / live verification |
|---|---|---|---|
| M1 JWT, signup/login, fan/admin authorization, rate limiting | LOCALLY VERIFIED | auth.py, config.py; auth, phase2, security tests; Python 3.12 regression | Public HTTPS/auth security unverified |
| M2 persistent T20 simulator and cadence | LOCALLY VERIFIED | cricket.py, live.py, test_postgres.py; mixed PostgreSQL report, max interval 2.654s | Public continuous deployment pending; simplified cricket laws |
| M3 ordered replay/reconnect and bounded queues | LOCALLY VERIFIED | live.py, src.tsx, sustained-local-report-phase3-mixed.json; 5,000/5,000, 17/17 reconnects | Public WSS load pending |
| M3 sub-second mixed latency | LOCALLY VERIFIED | 485.849ms max, 210.346ms p95; synthetic AI mixed run | Real Gemini concurrent mixed run and public network unverified |
| M4 predictions / locking / scoring / ranks | LOCALLY VERIFIED | predictions.py, test_postgres.py; Python 3.12 + asyncpg, all buckets and concurrent locking | Public scoring and leaderboard pending |
| M5 persistent chat, auth, sliding limits | LOCALLY VERIFIED | engagement.py; DB fixture tests and 130 accepted writes in mixed run | Real moderation and independent browser chat pending |
| M5 real AI moderation | BLOCKED | ai.py, test_real_ai.py, browser gated test | Free Tier Gemini key/account quota not configured |
| M6 grounded commentary persistence and fallback | LOCALLY VERIFIED | ai.py, test_ai_quota.py; synthetic timeout/429/schema tests; per-seq fallback broadcast | Real AI coverage pending |
| M6 actual AI commentary, moderation and grounded tool selection | BLOCKED | inspect_gemini.py, test_real_ai.py; quota reserve and batch controls | User key absent. No real model response, measured token usage or free-project quota yet. Default quota cannot support full daily coverage. |
| M7 responsive frontend, product states | LOCALLY VERIFIED | src.tsx/style.css; actual Chrome workflow on desktop/mobile, fallback and offline cache | Complete screen-reader audit and public browser workflow pending |
| PostgreSQL migrations and durability | LOCALLY VERIFIED | Alembic and PostgreSQL integration on Python 3.12 / asyncpg | Hosted database unverified |
| Dependency security | LOCALLY VERIFIED | Python 3.12 pip-audit and npm audit both zero known vulnerabilities, targeted Git signature scan | Full hosted environment security unverified |
| Deployment readiness | IMPLEMENTED BUT UNTESTED | deploy/compose.vm.yml, Caddyfile, start.sh, check.sh, /api/ready, ZERO_COST_DEPLOYMENT.md; Compose syntax validated | No available free VM/account or DNS hostname; actual Caddy TLS and public URL pending |
| Public GitHub repo and live HTTPS/WSS | BLOCKED | Existing local ten commits plus Phase 3 commits | User configuring cloud account; no remote URL |
| G1 Redis cross-instance scaling | NOT IMPLEMENTED | Existing single-instance Hub and limiter | Explicitly gated until mandatory local real-AI verification passes |
| G2 AI innings highlights | NOT IMPLEMENTED | InningsSummary table schema only | Explicitly gated until mandatory local real-AI verification passes |
| Bonus PWA install/offline | LOCALLY VERIFIED | manifest, app icons, sw.js, local score cache and actual Chrome offline navigation/reconnect | Browser installation on real mobile device and hosted HTTPS pending |
| Bonus Voice Ask | IMPLEMENTED BUT UNTESTED | src.tsx; browser API fixture exercised dictation-to-text and text fallback | Actual microphone permissions/STT/TTS and public browser verification pending |
| Bonus Wicket Web Push | NOT IMPLEMENTED | No real push subscription or VAPID flow | Remaining optional work |

**No requirements are LIVE VERIFIED.** Budget is ₹0. The exact external blockers are a confirmed free-tier Gemini key/model quota and eligible free VM account plus hostname. No claim of submission-ready status is made.

## Phase 4 update

| Area | Status | Local evidence / remaining work |
|---|---|---|
| Real Gemini | BLOCKED | Existing REST structured integration, quota controls and added optional one-call generation check. Awaiting a confirmed Free Tier key/model and quota. |
| G1 Redis distributed scaling | LOCALLY VERIFIED | Actual Redis Streams, shared request limits, two independent Uvicorn instances, common PostgreSQL. Eight identical consecutive live events across TCP WebSockets; sustained multi-instance and public load remain pending. |
| G2 innings highlights | LOCALLY VERIFIED | Persisted complete-innings summaries, validated model selection with fixture, labelled factual fallback, public REST endpoint and Scorecard panel. Real AI selection pending. |
| Wicket Web Push | IMPLEMENTED / PARTIALLY VERIFIED | VAPID key generation, authenticated subscription storage, durable event queue, encrypted request fixture, service worker and alert toggle. Actual browser permission and push-service delivery pending. |
| UI | LOCALLY VERIFIED | Existing production browser workflow passed, improved scorecard, question suggestions, account identity and alert controls. |
| Public deployment | BLOCKED | Azure for Students activation and spending-limit confirmation pending. |
| Competition submission | AWAITING DEVELOPER APPROVAL | No submission performed. |

Additional expenditure remains INR 0. The above changes supersede the individual Phase 3 statuses for G1, G2 and Web Push; actual external-provider and public hosting verification still remain open.

The short two-instance TCP load run verified 400/400 deliveries for 50 clients with ten reconnects, max live latency 55.24ms. The browser notification fixture added a third passing browser workflow. Actual delivery to a device and sustained public testing remain pending.

## Final gate (local only)

| Requirement | Classification | Current evidence |
|---|---|---|
| M1 Auth and roles | VERIFIED | PostgreSQL regression, browser signup/login, server role checks |
| M2 Simulated sequenced feed | VERIFIED | PostgreSQL tests, 100-delivery load interval 2.552s, six-hour contiguous soak; interrupted cadence described in TEST_REPORT |
| M3 Replay and live latency | VERIFIED | Actual two-instance Redis/PostgreSQL TCP 5,000/5,000 under 65ms maximum, 34/34 reconnects |
| M4 Predictions | VERIFIED | PostgreSQL races, frontend workflow, scoring and leaderboard tests |
| M5 Chat | VERIFIED | Real Gemini moderation cases, rate limits, browser cross-session chat |
| M6 Grounded AI | IMPLEMENTED BUT UNVERIFIED | 100/100 AI-assisted factual selections and real Ask tests; strict prose generation interpretation and sustained provider availability remain unverified |
| M7 Product quality | VERIFIED | 7 browser/frontend tests, six viewport sizes, production build, accessibility basics; comprehensive assistive technology audit pending |
| G1 Redis pub/sub scaling | VERIFIED | Shared PostgreSQL, Redis atomic Pub/Sub+Stream transport and two instances under load |
| G2 Three innings highlights | VERIFIED | Persisted summary fixture and live model highlight selection |
| Bonus PWA | VERIFIED | Browser offline cache and replay |
| Bonus voice | VERIFIED | Developer personally tested local dictation, automated voice fixture |
| Bonus push | IMPLEMENTED BUT UNVERIFIED | Encryption/worker fixtures pass; actual Chrome registration denied |
| Docker production stack | IMPLEMENTED BUT UNVERIFIED | Compose validation passed; two registry CDN download failures blocked full build |
| All public requirements | BLOCKED | Free hosting with stable URL and deployment verification need developer account and authorization |
| Competition submission | BLOCKED | Requires explicit final developer approval |

Everything above is scoped to local operation. No official live competition points have been assigned. See [FINAL_COMPLETION_REPORT.md](FINAL_COMPLETION_REPORT.md) and [COMPETITION_TRACEABILITY.md](COMPETITION_TRACEABILITY.md).
