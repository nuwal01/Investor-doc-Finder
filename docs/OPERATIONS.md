# Operations, troubleshooting and recovery

For the current decision use [IDF 2.1 status](IDF-2.1-STATUS.md) and [Render staging](RENDER.md). The dated notes describe earlier environments. For hosted metadata access use the [December handoff](evaluations/supabase-hosted-inspection-handoff-2026-12-14.md).

## Triage on a separate staging service

- If startup fails, check the image digest, `PORT`, production configuration, packaged assets and last `runtime_preflight` stage. Keep traffic off an instance that fails sandbox or worker cleanup checks.
- If `/api/live` succeeds while `/api/ready` fails, correlate `readiness_changed` with Auth/catalogue availability, readiness cache and worker health. Investigate repeated restarts before resuming admission.
- On delivery mismatch, preserve the request identifier and authorized digest evidence. Reverify the source before reuse. On privacy failures stop access, restrict logs and escalate to the owner. Never copy bearer tokens, private queries or callback links into incident reports.
- Before acceptance, agree an alert destination, retention policy, response owner and thresholds for 429/5xx, failed jobs, restarts, CPU, memory, PIDs and temporary storage. Test delivery and recovery with approved staging traffic. Keep the prior compatible image digest, static build and private configuration version available for rollback.

## Release review — 22 December 2026

Production emits http_failure with a fixed route template, status and duration, readiness_changed on transitions, and runtime_preflight stage timings. Raw access logging is disabled. Monitor readiness alongside liveness and correlate 429/503 responses with admission and worker pressure. Verify alert delivery, platform log retention, recovery after dependency outages and startup on the intended host. POST bodies have a 32 KiB limit and ten-second read deadline. The local database recovery test verifies synthetic snapshot integrity, policy isolation and rollback into a fresh embedded database. The provider backup, isolated restore destination, previous release, RPO and RTO still require independent evidence.

20 November 2026 — [Fresh local operations evidence](evaluations/autonomous-acceptance-2026-11-19.md): Windows fixture ASGI load ran continuously for 601.75 s, with 288 samples, bounded overloads and peak harness RSS 104,460,288 bytes. Three separate real parser/browser cohorts cleaned owned processes/directories. Job committed-memory/CPU counters are separate from leader RSS and may miss final exit accounting. These are not Render capacity or cloud-alert evidence. One browser-entry deadline and one initial runtime probe failure remain unexplained despite successful instrumented reruns. Backup existence/restoration, reviewed release identity, target monitoring and Linux container execution remain blocked.

19 November 2026: the current project is owner-confirmed for development/testing; on 20 November the owner also confirmed only synthetic/test data is present. This does not authorize hosted operations. Follow the [current metadata-only workflow](evaluations/phase2-owner-readonly-workflow-2026-11-17.md) and [master acceptance ledger](evaluations/autonomous-acceptance-2026-11-19.md). No new hosted connection/SQL/account/email/write/worker/cleanup action is authorized by this runbook. Native Windows Tesseract is installed and tested; do not bypass PowerShell policy. Backup/restore and production rollback remain unexecuted gates.

12 November 2026: use the [central sequential roadmap](evaluations/production-acceptance-roadmap-2026-11-12.md) for current commands, owner rotation status and failures. Existing isolated-hosted, email, backup and rollback procedures below are preparation until executed. This host's original Python launcher is broken and Windows PowerShell policy is Restricted; do not silently bypass it for OCR. Preserve failed runs and load gaps; current cloud alerts and backups remain unconfirmed.

## Batch 4 release, hosted acceptance and recovery handoff — 11 November 2026

Execution evidence and the R01–R14 decision are in [Batch 4](evaluations/batch4-non-linux-acceptance-2026-11-11.md). These procedures are **not evidence that hosted tests or restoration passed**. Keep one API process and one instance. Never use the populated IDF project as a disposable acceptance database.

### Establish an isolated acceptance destination

The four versions listed below form the October baseline. The December FK index migration is pending a separate release decision. For an isolated restore, compare with the migrations approved for that backup's release. The owner deferred ledger access. [Current findings and release conditions](evaluations/supabase-findings-assessment-2026-12-12.md)

1. The current project's development/testing purpose is owner-confirmed. Record its actual data classification, approved fixture boundary and authorized operators; do not assume existing data is synthetic/disposable. If the required acceptance operations cannot be isolated from existing users/jobs, separately authorize another isolated destination. Keep credentials private. Existing `.env` or account files do not authorize test writes.
2. Record intended frontend/API HTTPS origins, exact CORS origins, two controlled inboxes, permitted test-account creation/deletion and a finite test window. No paid search runs until an explicit maximum request/credit allowance is recorded.
3. Ledger access is deferred. Compare the target schema only after authorized metadata collection. Check the separately proposed December index (`20261212094036`) alongside the October baseline versions `20261014181841`, `20261014182131`, `20261020093819`, `20261021142430`. Compare tables, columns, foreign keys, indexes, RLS, grants and function privileges with the corresponding files in `supabase/migrations/`; do not infer completeness from a successful zero-row readiness query.
4. After explicit resumption approval and verified metadata-only access, use the current `scripts/inspect_phase2_catalog_readonly.sql` through an existing reviewed connection. The separate `scripts/inspect_phase2_migrations_readonly.sql` requires explicit resumption of ledger access. Do not use the ordinary dashboard SQL Editor under `postgres`, service-role or broad administrator/data-reader authority. The historical query examples below are incomplete and are not the current execution procedure. Compare definitions, not counts; a ledger discrepancy requires reviewed planning, never automatic replay.

```sql
select version from supabase_migrations.schema_migrations order by version;
select tablename, rowsecurity from pg_tables
 where schemaname = 'public' and tablename like 'idf_%' order by tablename;
select tablename, indexname, indexdef from pg_indexes
 where schemaname = 'public' and tablename like 'idf_%' order by tablename, indexname;
select tablename, policyname, roles, cmd, qual, with_check from pg_policies
 where schemaname = 'public' and tablename like 'idf_%' order by tablename, policyname;
select table_name, grantee, privilege_type from information_schema.role_table_grants
 where table_schema = 'public' and table_name like 'idf_%' order by table_name, grantee;
select n.nspname, p.proname, p.prosecdef, p.proconfig, p.proacl, pg_get_functiondef(p.oid)
 from pg_proc p join pg_namespace n on n.oid = p.pronamespace
 where (n.nspname = 'public' and p.proname like 'idf_%')
 or n.nspname = 'idf_private' order by n.nspname, p.proname;
select nspname, nspacl from pg_namespace where nspname in ('public', 'idf_private');
select table_name, column_name, data_type, is_nullable, column_default
 from information_schema.columns where table_schema = 'public' and table_name like 'idf_%'
 order by table_name, ordinal_position;
select conrelid::regclass, conname, pg_get_constraintdef(oid)
 from pg_constraint where connamespace = 'public'::regnamespace
 and conrelid::regclass::text like 'idf_%' order by conrelid, conname;
```

5. Supply `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `IDF_TEST_USER_A_EMAIL`, `IDF_TEST_USER_A_PASSWORD`, `IDF_TEST_USER_B_EMAIL`, `IDF_TEST_USER_B_PASSWORD` privately to a dedicated shell. Ensure the URL is the reviewed isolated destination before setting `IDF_RUN_LIVE_AUTH=1`. Run `.venv/Scripts/python.exe -m pytest tests/test_api.py -m live_auth -q -rs --tb=short`, retain sanitized results, then unset the opt-in. The existing test creates and removes its own history/save rows; inspect its current scope first. A passing test does not replace ledger inspection or email acceptance.
6. Through both API and Data API, record A's own history/saves, B's denied read/update/delete, owner-forgery rejection, anonymous denial, authenticated shared catalogue reads, denied catalogue/verification writes and denied privileged RPC execution. Ensure a representative verified fixture report exists **only in the isolated project** so saved-report checks cannot silently omit that branch. Confirm account switching removes A's UI data before showing B's data.

### Controlled-inbox Auth and email acceptance

For public signup and recovery, configure custom SMTP in Supabase Dashboard under Authentication → Emails → SMTP Settings before production approval. The [built-in sender](https://supabase.com/docs/guides/auth/auth-smtp) is for team addresses, is best effort and is tightly rate limited. Check Authentication → Rate Limits and URL Configuration. A successful request or mail event does not establish inbox delivery. After a 429, wait for the provider limit to reset. The UI guards repeat email submissions for one minute in the current page, which does not predict when the provider will accept another request.

No genuine delivery was performed in Batch 4. Before executing this checklist, owner must configure the isolated project, SMTP and controlled inboxes. Keep email confirmation enabled. Review email provider enablement, signup policy, confirmation requirement, token/link expiry, rate limits, password policy and session/refresh settings; record effective values privately without credentials.

Review Auth URL Configuration: Site URL must be the approved frontend origin; permit the exact signup return origin and `/?auth=recovery` callback used by `web/src/AuthDialog.tsx`. Avoid broad production redirect wildcards. Confirm templates use the intended confirmation/recovery link and redirect. Supabase documents [redirect behavior](https://supabase.com/docs/guides/auth/redirect-urls) and [email templates](https://supabase.com/docs/guides/auth/auth-email-templates).

Configure the chosen SMTP host, port/TLS mode, username/password, sender address and sender display name privately. Verify the sender/domain in that provider and publish its exact required SPF/DKIM records; review DMARC alignment and policy. Do not invent DNS values. Check provider suppression/bounce/rate-limit logs. Supabase's default sender is restricted; review [custom SMTP requirements](https://supabase.com/docs/guides/auth/auth-smtp) before treating API acceptance as delivery.

For each of two controlled inboxes:

1. Sign up through the built site. Before confirmation, attempt login/protected operations and require rejection under the confirmation-required policy.
2. Record actual message arrival time, sender and sanitized destination origin (never the tokenized URL). Open the delivered confirmation link, confirm correct HTTPS frontend origin, then log in and out.
3. Trigger Forgot password through the UI; verify actual recovery-message arrival and `/?auth=recovery`, update the password, sign out and log in using the new password. Verify the old password fails.
4. Reopen consumed confirmation/recovery links and require safe rejection. Request separate links and allow the configured expiry to pass; test rejection without shortening production expiry. Check wrong/unauthorized redirect input cannot send a session to an unapproved origin.
5. Exercise refresh, expired access token, revoked session and invalid token; protected API requests must remain independently authenticated. Record browser state reset during A→B switching. Never log passwords, bearer tokens, refresh tokens or complete email links.

### Backup and isolated restoration

Current mechanism, frequency, retention, RPO, RTO, backup owner and restore authority are **unknown**. Owner must inspect the project's actual backup/PITR entitlement, successful-backup timestamps, retention and coverage; an available platform feature is not proof that this project has a usable backup. See [Supabase backup documentation](https://supabase.com/docs/guides/platform/backups). Record desired RPO/RTO and measure achieved values separately. Account for Auth, external storage objects and configuration according to the actual backup type.

Before any restore, record backup identifier/timestamp/hash (where export exists), compatible PostgreSQL/extensions, authorized restore operator and a **different, empty, isolated destination**. Verify the destination identity in the dashboard before executing the selected provider-supported restore/import procedure. Do not supply a production connection string to an unreviewed command. Export/import commands depend on the actual backup format; there is no authorized backup here from which to choose one safely.

Restore procedure once those prerequisites exist:

1. Disable acceptance traffic/jobs to the isolated destination; retain its identity and pre-restore state. Time the recovery from the first action until acceptance succeeds.
2. Restore the authorized backup using its documented format-specific procedure. Keep logs private/sanitized; do not run schema migrations automatically afterward.
3. Use the authorized inspection route to compare the restored schema with the versions approved for that backup, including relationships, index state, RLS and grants. Keep deferred ledger access separate. Resolve any version mismatch explicitly before booting the app.
4. Compare pre-recorded representative counts/identifiers/checksums for companies, verified reports and their verification evidence; history and saved ownership; feedback and revalidation jobs/leases. Verify referential integrity and do not expose query text in the report.
5. Run two-account denial/ownership checks and privileged-role checks. Boot one compatible API instance, check live/ready/health, inspect interrupted tasks and confirm existing catalogue/history/saves survive. Measure data loss against the backup timestamp and agreed RPO.
6. Record measured RTO, discrepancies, operator and result. Keep production unchanged. Dispose of the isolated restored copy only under its agreed retention/cleanup authorization.

### Release and rollback checklist

- Record reviewed source identity. Record the approved staging revision and compare it with the [tested input](IDF-2.1-STATUS.md#release-identity). The earlier `.local/batch4-inventory.json` describes a historical snapshot. Obtain explicit authorization before staging, committing, tagging or publishing.
- Record `uv.lock`, both npm lockfiles, build asset/image hashes, runtime versions and build configuration names. Store server credentials separately. Build the actual intended HTTPS configuration and verify deep links, CORS, Auth callbacks, security headers and PDF actions on that origin.
- Identify and retain a previous known-good application artifact plus compatible configuration version; none has been established here. Review database compatibility of both versions before release. Database migration rollback is not implied by an application rollback.
- For an authorized restart, stop new admissions, allow bounded delivery shutdown and cancel/join active owned workers. Do not silently resubmit interrupted searches. After restart, old task IDs can return 404; consult owner history and explicitly retry only at user request.
- Start exactly one approved service instance with the selected artifact/configuration. On Windows local development, use `scripts/start-local.ps1`; production startup is Linux-gated and must use the separately validated runtime. Do not weaken that gate to label a Windows fixture server production.
- Verify `/api/live` 200, `/api/ready` 200 after its dependency probe/cache interval and sanitized `/api/health`; test protected access, history/saves and a verified PDF hash. Verify logs and readiness during dependency recovery. Render routing/restart acceptance remains separate.
- If application checks fail, stop admission and restore the known-good compatible artifact/configuration, then repeat checks. If database recovery is necessary, use the separately rehearsed restoration plan and authorized destination; never overwrite the populated database merely to test rollback.

### Historical credential owner action

The owner confirmed revocation/replacement of historically exposed Exa, Groq and Supabase credentials; replacement integrations and normal local restart passed on 16 November. Do not request repeat rotation without new evidence. Retain the historical exposure record without credential values. Revocation is owner-confirmed, not independently inspected; exact absence of unknown historical copies is unprovable. Fresh dependency/source/assets scans are separate evidence and do not prove revocation. Codex did not rotate keys or change secret stores. See the current roadmap for R01's remaining evidence limitation.

PDF transport: see [26 October retrieval findings](evaluations/pdf-retrieval-2026-10-26.md). Overall fetch timeout remains 25 seconds including duplicate-read wait and redirects; connect and idle-read defaults are separately 10 seconds. Failed `http_attempt` events retain phase, timeout kind, metadata and encoded/decoded partial bytes. Connection timing includes DNS/TLS; header/first-byte timings are cumulative. `task_deadline` identifies upstream agent expiration. Completed PDF bytes may be reused within a bounded search scope; independent delivery still fetches and hash-checks.

Turkcell follow-up: collapsed Search details now displays the request ID. Capture the failing task promptly through the existing owner-authenticated `/api/tasks/{id}` endpoint; details expire and are process-local. Aggregate logs cannot identify an unknown manual query. The isolated-account harness accepts `IDF_CAPTURE_TASK_IDS` for owner-accessible Turkcell tasks; set `IDF_QUERY_INDICES=none` for capture only. A 404 must not be bypassed or assumed to prove expiry. Submission IDs are checkpointed before polling; harness transport errors suppress authenticated request headers.

For a genuinely empty catalogue, set `PYTHONPATH=.` and run `.venv/Scripts/python.exe scripts/check_isolated_discovery.py "Turkcell 2023 annual report" --prefix <unique-lowercase-prefix>`. This performs four bounded live-provider searches against process-local `MemoryCatalogue` (empty, identical retry, subsequent lookup, fresh bypass). It is not an authenticated API or hosted-database test and writes no hosted records. Do not run it simultaneously with the API matrix when comparing latency. Interpret each cache path from the saved counts rather than assuming a retry is warm.

Transient polling errors trigger at most three additional GETs with 1/2/3-second delays. Exhaustion displays an unknown outcome and a manual same-task check. Neither path submits duplicate discovery. PDF download timeouts remain source failures, including when unrelated downloaded PDFs also fail content verification. No new source timeout or provider budget was introduced.

Keep the application local. Normal startup enables database-writing revalidation, so verify the destination and obtain the required worker/write authorization first; this mission does not authorize normal startup. Use a verified working Python interpreter to invoke `-m uvicorn src.api.app:app --host 127.0.0.1 --port 8000` and invoke Vite directly through Node from `web` (`node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort`). Native commands do not require a PowerShell execution-policy bypass. Confirm ports are free and identify owned processes before any restart; do not reuse stale PID files blindly. The original `.venv` launcher referenced an unavailable Python home in December, so verify the interpreter before starting. Do not print runtime environment files, account fixtures or authorization headers.

## Correlating a search

`POST /api/search` returns a task ID and `X-IDF-Request-ID` with that same ID. Polling is owner authenticated. The local API error log contains JSON `search_submission` and `search_finished` events keyed by `request_id`. They contain status, provider counts and stage count/duration aggregates, without query text, URLs, document contents, account identifiers, tokens or raw exceptions. They are local structured logs, not new database records. Private history continues to store only its existing query/status/report relationship.

Owner-scoped task details retain at most 500 timing events. Stage aggregates continue counting after that detail buffer fills. `diagnostics_complete` becomes true after execution cleanup and the history update; a terminal result can be delivered before those final diagnostics are ready. `elapsed_ms` uses a monotonic clock and freezes when the result becomes terminal. `execution_total` includes final cleanup/history; the browser harness separately records submission, result receipt and diagnostics-ready time.

Stages include request validation/authentication, history start/finish, task queue and query-lock waits, company lookup, catalogue/revalidation/publication, database requests, provider attempts, ranking/deduplication, official-page inspection, HTTP attempts, response decoding, PDF parsing/extraction, financial/audit checks, embeddings, backoff and total execution. Stages nest and sometimes overlap: never add all their durations as an end-to-end total. Every issuer HTTP attempt records only sanitized hostname/status/MIME/byte count/redirect count/error category. Provider/Auth/database HTTP observation uses the same payload-free policy. Detail query values are redacted. Provider snippets are used transiently for discovery and are no longer retained in candidate diagnostics.

The default UI groups progress; its collapsed Search details disclosure is for debugging. It does not display internal stack traces or generated model reasoning.

## Reproducing first-search differences

`node scripts/check_first_search.mjs <unique-evidence-prefix>` uses the existing isolated local acceptance account and real local API/providers, without HTTP mocks or catalogue deletion. It runs nine fixed cases sequentially, with four modes: report-cache bypass, identical normal retry, subsequent normal lookup and explicit fresh repeat. `IDF_QUERY_INDICES=0,1` restricts cases; `IDF_MODES=fresh_first,fresh_repeat` restricts modes. Keep prefixes unique. Each task retains configured provider, action, timeout, resource and retry bounds. The entire default matrix has 36 tasks; unavailable sources can make it slow and provider-consuming.

Report-cache bypass retains known company identity. It is not an empty issuer database. Normal repeats of unresolved requests do not represent verified warm-cache hits. Do not delete shared reports, private histories or saves to manufacture a cold benchmark. Empty-catalogue, deterministic failure/recovery and filter-isolation scenarios are covered separately in fixtures.

`python scripts/summarize_first_search.py` summarizes saved IDF 2.2 task files without providers. The canonical before matrix combines `idf22-before` cases 0–3 and `idf22-before-rest` cases 4–8; `idf22-after` is the initial fix matrix. Preserve later final scheduling/revalidation measurements separately. The ledger deduplicates captured task IDs, includes additional interrupted/restarted runs, and is not provider billing reconciliation. See [the IDF 2.2 evaluation](evaluations/first-search-2026-10-25.md).

## Interpreting failures

Check exact interpreted filters, selected company/domains, query order, ranked candidates, action outcomes and HTTP attempts. A timeout does not prove the report is invalid. A different provider result set does not prove verification is nondeterministic. A cached success establishes current stored verification; actual PDF delivery still independently fetches and checks its hash. A fresh failure followed by a catalogue success must be reported with those different paths.

Recent unresolved reuse is short lived and constraint keyed. It does not reuse availability failures, incomplete/deadline runs, technical failures or searches containing unavailable source actions. Before reusing a fully checked negative outcome, an exact catalogue lookup can reveal a newly verified report from another task. Explicit fresh bypass always remains available. New tasks retry their own sources; request-local denial suppression never becomes a permanent failure cache.

Temporary delivery and stale-revalidation outages do not erase verification evidence. They also cannot deliver PDF bytes or certify stale reports. Changed/non-PDF delivery bytes still invalidate freshness; trusted content failures still quarantine. Do not manually clear another user's data or label a landing page/incomplete report as verified.
