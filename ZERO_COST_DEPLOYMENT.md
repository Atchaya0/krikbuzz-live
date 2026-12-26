# Zero-cost deployment plan (Phase 3)

Budget: ₹0 additional spend. Do not attach a payment method, remove spending limits, upgrade to paid plans, purchase credits, domains, or infrastructure. All options depend on actual account eligibility, availability and remaining credits.

## Free options checked 21 December 2026

| Option | Current published allowance | Suitability / limitation |
|---|---|---|
| Azure for Students | $100 credit valid 12 months, no card at signup; eligible verified full-time degree students aged 18+. Selected free VMs 750 hours/month each for first 12 months; managed PostgreSQL B1MS 750 hours/month, 32 GB database and 32 GB backup. | Preferred if account qualifies and subscription spending limit remains on. A 24/7 31-day month is 744 hours. Public IP, disk, bandwidth and regional quota still need checking. Credit exhaustion disables resources. |
| Oracle Always Free | Current June 2026 terms: 1,500 Ampere OCPU-hours and 9,000 GB-hours monthly, equivalent to 2 OCPUs/12 GB; 200 GB block storage, 10 TB outbound monthly, home-region allocation. | Strong single-VM alternative if a free shape is available. Idle reclaim after seven days and regional capacity mean uptime isn't guaranteed. Most signups require card verification; no paid upgrade is authorized. |
| GitHub Student Developer Pack | Azure $100 credit offer; selected free domain offers from participating registrars; GitHub Pro while eligible. | Useful route to Azure eligibility and potentially a free public domain. Verify offer, renewal date and auto-renew before activating. Student pack itself is not an always-on VM. |
| Google Cloud Free Tier | One e2-micro in selected US regions; 30 GB standard persistent disk and 1 GB monthly outbound. 90-day promotional trial subject to signup and billing conditions. | 1 GB egress and small VM make it unsuitable for sustained full-scoreboard traffic; do not activate paid billing. |
| Render Free | Web services sleep after 15 minutes of no inbound traffic; free Postgres expires after 30 days. | Fails autonomous always-running simulator and target date if launched now. |
| Vercel Hobby | Personal/non-commercial static delivery, 100 GB fast data transfer, 1M CDN requests per month, pause on exceeding allowance. | Use only for frontend; backend and simulator belong on an always-running VM. |
| Cloudflare Quick Tunnel | Temporary random hostname, stops when connector stops; intended for development. | May verify a temporary public preview on an authorized host; stable production hostname requires a named tunnel and domain. Do not use a temporary tunnel as final live verification. |

Official pages: https://azure.microsoft.com/en-us/free/students ; https://azure.microsoft.com/en-us/pricing/offers/ms-azr-0170p/ ; https://learn.microsoft.com/en-us/azure/billing/billing-spending-limit ; https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm ; https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier.htm ; https://education.github.com/pack ; https://docs.cloud.google.com/free/docs/free-cloud-features ; https://render.com/docs/free ; https://vercel.com/docs/plans/hobby ; https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/ .

## Preferred Azure student plan

1. Activate https://azure.microsoft.com/free/students using the student's institutional email, verify spending limit is retained, and check actual available credit / free service expiry. Do not create billable Marketplace resources.
2. In Azure portal, choose an eligible Ubuntu Linux VM (prefer B2pts v2 or B2ats v2 if available), no paid extras, sufficiently sized OS disk. Review the estimate and remaining credit before creation. If free allocation is insufficient, stop.
3. Assign DNS label on VM's public IP (a region-specific cloudapp.azure.com name), confirm costs/credits for IP and egress. Use SSH key authentication. Allow SSH from developer's IP and public TCP 80/443 only. Avoid publicly exposing PostgreSQL.
4. Clone the existing public GitHub repository when the developer has published it. Install Docker Engine and Compose from their official distribution packages.
5. From repository's deploy/ folder, copy .env.example to .env. Generate URL-safe random JWT_SECRET and POSTGRES_PASSWORD using Python secrets.token_urlsafe; set PUBLIC_HOST, exact frontend CORS_ORIGINS, and AI credentials only for a confirmed Free Tier project. File permissions should be owner read/write only.
6. Run sh start.sh. Caddy will request HTTPS certificates for the resolvable public hostname and proxy HTTP/WebSocket traffic to FastAPI. The PostgreSQL named volume persists across container replacement. The container restart policies handle normal host reboot/crash. Readiness also checks that the simulator's persisted deadline is current.
7. Create Vercel Hobby project using this repository with frontend root, set VITE_API_URL=https://VM_DNS_NAME and deploy. Set CORS_ORIGINS to the exact production Vercel origin. Recreate backend after changing secrets.
8. Run sh check.sh VM_DNS_NAME, verify public HTTPS, WSS, independent signup/login, replay and sustained public benchmark. Observe credit, free usage, database disk and bandwidth until Jan 31. If spending limit/quotas are reached, services stop. Do not upgrade.

The same deploy/ stack fits Oracle A1 Ubuntu if eligible capacity and a free resolvable DNS name are available. Caddy configuration is cloud-neutral; Vercel frontend uses a single public API URL. Use a student-provided free domain or legitimate existing DNS name. A named Cloudflare tunnel is an alternative where the developer already controls a free domain. No cloud account or public endpoint is presently configured, so these files are prepared but unverified on a VM.

## Capacity estimate

The new nominal 2.5s simulator interval yields 34,560 balls/day, 1,036,800/30 days, roughly 1,451,520 over 42 full days from Dec 21 through Jan 31. With an illustrative 3 KiB serialized scoreboard, raw delivery snapshots alone take about 4.15 GiB over 42 days (excluding indexes, commentary, AI jobs and backups). One continuously connected fan receives about 3 GiB/month before compression; 50 continuous fans roughly 148 GiB/month. Actual mixed benchmark duration demonstrated short-window capacity only. Measure storage and egress on the actual free VM; plan for growth within its account quota.

## AI free-tier feasibility

Google AI Pro consumer plan does not include unlimited programmatic Gemini API quota. Free developer access depends on account, project and model; do not link a billing account. Use the Free Tier project model and limits in https://aistudio.google.com/rate-limit . The recommended initial candidate is gemini-2.5-flash-lite only if its account Free Tier quota and model availability are confirmed. Use backend/inspect_gemini.py to list accessible generateContent models without printing credentials. See https://aistudio.google.com/docs/rate-limits and https://aistudio.google.com/docs/pricing . Listing a model is not proof that the project can generate.

At 3s/delivery, 20 deliveries/minute and 28,800/day; at current 2.5s target, 24/minute and 34,560/day. With eight-delivery batches, ideal steady-state commentary needs 3 RPM and 4,320 RPD, plus chat/Q&A, retries and any partially full batch. With 64-delivery batches, ideal need is 0.375 RPM and 540 RPD; batching allows up to about 160s commentary latency. For a 25% interactive reserve, RPD quota must be at least 720 for 64-line full batches. Real output limits and latency may make large batches unreliable.

Illustrative token model, not measured: 150 input and 60 output tokens/delivery yields 5.184M input and 2.074M output/day or 217.728M input and 87.091M output across 42 days. Actual provider metadata is logged by app.ai.structured; empty key means these have not been measured.

Defaults: 10 RPM, 100 RPD, 8 balls per batch, 18s maximum batch fill wait; 25% request capacity reserved for interactive moderation/Q&A. Under a 100 RPD cap, even ideal batches cover 600 lines/day (1.74% of nominal deliveries). Quota-gated balls receive visibly labelled factual fallbacks. Local request counters are per process and reset on restart, so provider Free Tier billing status and provider project quota remain the actual hard limits. Maintain single instance until distributed quotas are implemented. A 429 starts a 60s cooldown; transient provider errors get at most one delayed retry. No full AI coverage claim is made.

CPU-only open models on a small VM may avoid API request quota but incur memory, CPU and latency tradeoffs. A small quantized text model is a possible future provider, but no inference throughput/safety benchmark exists and moderation still needs validation. Do not assume it can generate grounded lines every 2.5s on a free VM.

> Update, 26 December 2026: the app is now deployed at https://krikbuzz-t20-atchaya.onrender.com (Render and Supabase). Statements below that public deployment is pending or blocked describe the earlier state. See the latest section of [TEST_REPORT.md](TEST_REPORT.md).

## Final account and model update

The developer confirmed that Azure for Students activation failed and Oracle requires a credit card they do not possess. Neither is presently actionable. There is no confirmed eligible free always-on provider with a stable URL through January 31. The least disruptive alternative is the existing VM-compatible Compose stack on a genuinely available free/student VM, or an authorized independently always-on machine with reliable internet and a stable free hostname. A sleeping local laptop or temporary tunnel cannot satisfy the live-link requirement. Account signup and public hosting remain deferred.

The developer confirmed their Google AI Studio project is Free Tier with billing disabled. Gemini Helium was listed at 5 RPM/20 RPD but live generation returned HTTP 503; the available Gemini Decision 2 project limit was 200 RPM/50K TPM/10K RPD. The configured application caps are 120 RPM, 40K estimated TPM and 8,000 RPD, sharing counters in Redis. At full eight-ball batches the estimated 4,320 daily commentary calls fit below the commentary partition of the cap, subject to actual quota, retries and batch occupancy. The model selects from factual grounded variants and produces zero fresh prose output tokens. In the final real mixed benchmark 143/143 calls succeeded and 100/100 target deliveries were AI-assisted. Daily uninterrupted coverage has not been established. See AI_USAGE.md and the final raw report.

Updated Compose serves the compiled frontend, API and WebSocket from one Caddy HTTPS origin. Vercel is optional. Local Compose validation passed; registry DNS and EOF failures prevented building the full stack after two attempts. For the next Linux host, use deploy/LOCAL_AND_VM_GUIDE.md and run the public health and load verification after successful build. Do not create paid services.
