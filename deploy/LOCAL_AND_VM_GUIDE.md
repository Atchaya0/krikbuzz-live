# Final deployment and recovery guide

This setup runs the existing React build, FastAPI, PostgreSQL, Redis and Caddy on one Linux VM. All account setup, resource creation and actual public deployment are deferred until authorized. Use a confirmed free plan without a payment method and verify the expiration and available credits first.

## Configuration and startup

1. Copy `deploy/.env.example` to ignored `deploy/.env`. Generate independent random URL-safe PostgreSQL and JWT secrets (at least 32 characters for JWT). Set a unique administrator email and a strong password if administrator bootstrapping is required. Never reuse the local review credentials. Set `PUBLIC_HOST` to the DNS hostname, `FRONTEND_API_URL` to `https://<hostname>`, and `CORS_ORIGINS` to that same HTTPS origin. Configure AI only for a confirmed free project; use the actual dashboard RPM, RPD and TPM values. Generate VAPID keys with `python backend/setup_vapid.py --deployment --subject mailto:<actual-contact>`.
2. Install Docker Engine and Compose on the authorized server. Restrict inbound SSH to the developer and allow HTTP/HTTPS (80, 443). PostgreSQL and Redis stay internal to the Compose network. Set the DNS A record to the public IP before issuing certificates. `sh deploy/start.sh` builds and starts persistent services; `sh deploy/check.sh <hostname>` verifies readiness.
3. Check `docker compose --env-file deploy/.env -f deploy/compose.vm.yml ps` and the protected diagnostics endpoint `/api/admin/ai-metrics`. Caddy serves the static React build and proxies API and WebSocket paths to FastAPI. All services have restart policies, bounded JSON logs, and named volumes. The backend execs Uvicorn after Alembic migration for graceful shutdown.
4. Verify HTTPS trust, WSS, health, readiness, all mandatory workflows, bonus permissions, and the official public 50-client benchmark. Review available credit and disk/bandwidth daily. Deploy an isolated, clean competition database and never publish test accounts or local secrets.

## Backup and recovery

From the deployment directory, periodically export PostgreSQL using `docker compose --env-file .env -f compose.vm.yml exec -T postgres pg_dump -U krikbuzz -d krikbuzz -Fc > krikbuzz-YYYY-MM-DD.dump`. Save the dump securely off the VM if feasible; it contains private user records and credential hashes. Document timestamp and verify the archive (`pg_restore --list`). Do not put dumps in Git. To test restoration, use a distinct empty database and `pg_restore --no-owner --no-privileges` against it; inspect committed sequence counts and predictions before switching any real data source. Redis persistence uses append-only storage and a bounded stream; PostgreSQL replay is authoritative. Never run `docker compose down -v` against a live project. On a crash restart services and recheck readiness and WebSocket replay from last sequence. If credit or disk is approaching exhaustion, back up before resources become unavailable. No unverified retention/deletion of persistent ball history is authorized.

## Troubleshooting

- Readiness 503: check PostgreSQL and Redis health, migration revision and backend logs. A running frontend alone does not verify the simulator.
- Reconnecting clients: check HTTPS/WSS origin configuration, Redis connectivity and PostgreSQL sequence; gap detection reconnects with last received sequence.
- AI 429 or 503: inspect model quota and protected process metrics. Commentary/summary fallbacks are labelled; moderation rejects when unavailable. Keep paid billing disabled. Use decisions for bounded fact selection; do not claim generated prose or unlimited coverage.
- Failed push: verify HTTPS, service-worker registration, browser notification permission and the configured public VAPID key. Expired push endpoints are removed on HTTP 404/410. Browser/service support varies.
- Disk growth: assess PostgreSQL table and index size, Redis memory/AOF, Docker logs and image usage. Keep persistent ball history available; use storage within the verified free allotment.
