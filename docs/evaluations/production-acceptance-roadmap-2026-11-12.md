# IDF production acceptance programme — 12 November 2026

31 December update. The [release status](../IDF-2.1-STATUS.md) records the current candidate, matched Linux OCR results and confirmed namespace denial. Local WSL investigation is deferred. Hosted acceptance remains open.


> 28 December 2026 update. The [current acceptance checklists](../IDF-2.1-STATUS.md#staging-acceptance-checklist) govern staging and production. The Windows candidate passed the [23 December local checks](../VERIFICATION.md#candidate-evidence) with one open Pillow advisory. Linux, hosted access, actual restore, monitoring and production approval remain open. The dated phases below preserve the original decisions.

## Release review — 22 December 2026

**Deployment blocked.** Local engineering and preparation completed for the tested scope. Phases 1 and 3 have refreshed dependency and local integration evidence. Phase 2 hosted metadata, Auth, RLS and delivered email are blocked. Phase 4 has an isolated synthetic database restore and rollback rehearsal. A real provider backup and application rollback remain blocked. Phase 5 has Windows runtime and local diagnostics evidence, with cloud monitoring and sizing outstanding. Phase 6 Linux acceptance failed on the previous runner and local investigation is deferred. Render requires an authenticated staging target. Phase 7 production acceptance is blocked. See [current results](../VERIFICATION.md) and [release candidate](../RENDER.md).

21 December 2026 — R14 documentation follow-up corrected the module-inventory and runtime-setup links missed by the November cleanup. A Windows scan of inline relative Markdown file references under `docs/` found two missing targets before repair and zero afterward. The TODO now reflects the owner's recorded Supabase Support inquiry. Hosted inspection, Linux acceptance and production approval remain open.

**21 December 2026 — Local Linux investigation closed / deferred. Phase 6 remains open and production deployment is unapproved.** The owner ended WSL troubleshooting and declined another VM. Resume acceptance when a suitable Linux Docker runner supports Chromium's non-root sandbox under the existing restrictions. Reconfirm resource and network enforcement there and pass all five runtime checks with the corrected fixtures. [Owner decision, results and reopening criteria](linux-deployment-plan-2026-11-04.md)

## Chromium reliability — updated 15 December 2026

Follow-up testing caught an isolated ten-second broker-entry timeout. The original 15-second Uvicorn failure with cleanup overrun did not recur. Nine controlled overlap tests passed. The cause of slow startup and the two historical backend failures remains open. The Windows fixture-server shutdown fix remains locally validated.

Windows browser acceptance now exits automatically after all 50 cases. The isolated backend suite passed 397 cases with seven skips. The intermittent renderer launch and cleanup failure remains unexplained, and two failures under overlapping load lack tracebacks. Keep the renderer reliability and Linux container gates open. [Investigation and validation matrix](chromium-reliability-investigation-2026-12-14.md)

## Supabase advisor review — updated 14 December 2026

The owner reports the Supabase Support inquiry was sent and a reply is pending. Minimum-privilege access remains unverified. The local handoff now checks for table and column read grants outside the IDF prefix, including roles the inspector could assume. All 20 embedded inspection/policy tests passed. Decide between a verified narrow login, a sanitized export or continued deferral when Support replies. [Hosted inspection handoff](supabase-hosted-inspection-handoff-2026-12-14.md)

**Phase 2 remains open.** The Security Advisor warning `auth_leaked_password_protection` is **Deferred — Free plan limitation**. The owner confirmed that development project `mvgadwejgnqxzalsnefm` is on Free and chose not to upgrade to Pro solely for this feature during development/testing. Hosted leaked-password protection is unavailable. Local signup and recovery tests exercise rejection and retry using mocked Auth responses. Database regressions cover default-deny access to jobs and leases and the intended worker privileges. All ten baseline secondary indexes have identified query or FK uses.

- [ ] **Before production approval**, the owner must reconsider the intended production project's plan and leaked-password protection, and record the decision. Carry the warning as open until hosted evidence supports closure.

Migration `20261212094036` is prepared locally for the report FK on feedback. Its application requires a separate owner release decision after schema and write-lock review. The four October versions remain the pre-change baseline. Hosted effective grants, ledger, two-account isolation and inbox acceptance still require their existing evidence and approvals. [Finding dispositions, validation and owner actions](supabase-findings-assessment-2026-12-12.md)

## Current follow-up — 10 December 2026

[Exact fresh phase evidence, security fix, failures and approval gates](acceptance-followup-2026-12-10.md). Phase 1: newly reported Filelock advisories remediated **4.2.1 -> 4.3.0** only; runtime/dev/npm audits clear, lock and actual installation compatible; owner rotation history retained. Phase 2 local: **16 embedded SQL / 50 mocked browser passes**, baseline approval wording corrected; hosted access/Auth/RLS/emails still blocked. Phase 3 local: **nine built-static/fixture API scenarios / two harness passes**, TypeScript/build pass; intended-host acceptance pending. Phase 4: no authorized backup/restore destination/release identity. Phase 5: **395 backend passes / seven skips**, Ruff and real offline capability probe pass; historical browser intermittency/cloud monitoring/capacity unresolved. Phase 6: owner approved existing WSL start and read-only check only; Linux/CLI present, daemon socket absent, three existing container directories. No daemon start, container build or Render test. Phase 7: **NOT READY**. No external acceptance criteria closed by mocks or plans; no hosted operations or publication.

## Local runtime follow-up — 24 November 2026

[Fresh runtime diagnostics, exact commands and all attempts](runtime-diagnostics-2026-11-24.md). A complete backend run reproduced the browser-entry timeout: Chromium launch did not finish and cleanup subsequently exceeded its existing budget. The unchanged individual case passed; the cause remains unresolved. Added fixed-stage capability-probe and cleanup timings, retaining all limits, cancellation and fail-closed behavior. No phase or external gate is closed by this instrumentation.

Final local checks: **393 backend passed, zero failed, seven skipped; 77 focused passed; Ruff and offline capability probe passed**. Preserve the initial **390 passed / one failed / seven skipped** run. Existing local WSL is running but Docker socket remains absent on read-only recheck; no image/runtime acceptance.

Roadmap order remains unchanged: Phase 1 historical owner rotation/runtime evidence and unknown-old-value limitations; Phase 2 local implementation prepared but hosted metadata/Auth/RLS/email acceptance blocked; Phase 3 local fixture integration historically passed but intended-host acceptance pending; Phase 4 actual restore/rollback blocked; Phase 5 local measured tests separate from unresolved intermittency and cloud monitoring/capacity; Phase 6 actual image/runtime/Render acceptance blocked; Phase 7 **NOT READY**. Baseline catalog design only is approved, ledger deferred, hosted role unverified and support inquiry unsent. No hosted operation, normally configured service startup, provider request or publication authorized/performed by this continuation; local fixture API tests are separate.

## Owner custodian clarification — 21 November 2026

The owner manages database access personally and knows of no existing access records. Custodian identity is resolved; role-permission evidence is **UNAVAILABLE**, not verified safe or verified absent. Do not request an export path again or assume the owner can produce one. Baseline catalog-only design remains approved, ledger deferred; all hosted access and permission changes remain unauthorized.

Next proposed action is an owner-reviewed provider-support feasibility inquiry, not SQL or provisioning. Ask whether an existing provider-supported, restricted metadata export/access route can meet the documented baseline without administrator/service-role credentials, broad row access or shared PUBLIC privilege changes. No message has been sent. If none is available, keep direct inspection blocked and request a concrete alternative for separate review. Any support-request submission, provider collection, account/role creation or grant change must be scoped separately; a feasibility answer is not permission evidence.

## Owner design decision — 21 November 2026

**Baseline catalog metadata only approved for custodian feasibility review; migration-ledger access deferred.** This is design approval only. No Supabase connection, SQL execution, account/role creation, grants, settings changes or record access is authorized. Proposal status remains **PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED** pending review of the concrete access evidence and any later operational request.

The baseline must not add USAGE on `supabase_migrations` or SELECT on `schema_migrations.version`; do not run the migration inspection script. Its optional design remains documented for a separate future decision. No existing hosted role is verified.

Next handoff: a custodian should assess the baseline from already-available sanitized access records, including PUBLIC/inherited rights, ownership, target equality and TLS profile. Return feasible / infeasible / insufficient evidence with reasons; do not create a role or collect new hosted SQL evidence under this approval. The owner is the custodian; no existing access records are known (21 November clarification). If evidence is unavailable, record that limitation and prepare a separately reviewed action proposal; no administrator/service-role shortcut. This entry supersedes earlier statements that the design selection itself was pending.

21 November local evidence update: added an isolated PGlite regression proving that NOINHERIT and revoking direct table SELECT do not subtract PUBLIC table SELECT. The test checks effective table/version/other-column rights before exposure, during exposure and after fixture-only removal; no rows or hosted resources are accessed. `node --test tests/db/policies.test.mjs tests/db/inspection.test.mjs`: **16 passed, zero failed/skipped, 3898.401 ms**. Evidence: `.local/minimum-privilege-proposal-tests-2026-11-21.log`. This supports the proposal warning, not hosted-role certification. Application, migrations and inspection SQL unchanged. **PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED**. The baseline design is now approved; access-evidence review remains pending; resuming the goal does not authorize a connection.

20 November access proposal: **PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED**. See the [minimum-privilege profile](supabase-minimum-privilege-access-proposal-2026-11-20.md) and [evidence/approval checklist](supabase-inspection-evidence-checklist-2026-11-20.md). Baseline catalog inspection excludes optional ledger access and all queue/lease row counts. No existing role is verified; PUBLIC/inherited permissions can prevent a dedicated role meeting the strict profile. Local SQL tests: **15 passed, zero failures/skips**. No hosted operation or permission change. This proposal supersedes broader generic inspection examples; current synthetic-only data confirmation remains valid.

## Autonomous local acceptance and owner data confirmation — 20 November 2026

[Current master checklist and exact batch evidence](autonomous-acceptance-2026-11-19.md). Owner confirms the current intended development/testing project contains **only synthetic/test data**. No row inspection occurred; this does not approve hosted accounts/email/writes/cleanup. Owner knows of no existing sanitized permissions export; do not infer that a suitable role exists or that none could exist. Stage 1 remains access-blocked pending verified narrow-role/profile/target/TLS evidence and explicit resumption permission. Earlier unknown-data entries are superseded by this owner attestation.

Final local outcomes: backend **385 passed / zero failed / seven skipped**, embedded SQL **15 passes**, mocked desktop/mobile browser **50 passes**, built-static/real fixture API **nine scenarios**, harness fault tests **two**, bounded Windows worker/load evidence and final security checks pass. Earlier full suite **384 passes / one browser-entry timeout / seven skips**, initial capability probe failure and all failed test/build attempts are preserved. Original browser timing cause remains unknown; no limit changed. No entire hosted/production phase is newly closed.

Phase 1 local scans/audits/compatibility pass with owner-confirmed historical revocation and unprovable exact historical-secret absence. Phase 2 local Auth/privacy corrections are complete; hosted acceptance stays blocked. Phase 3 local integration passes; intended-host configuration remains unaccepted. Phase 4 backup/restore is blocked. Phase 5 includes a **601.75 s** continuous fixture load and three real worker cohorts; cloud monitoring/capacity and intermittent reliability remain open. Phase 6: three actual Linux shell tests pass with stub Docker; real image builds fail first on unsupported CLI progress, then missing local daemon socket. No image/runtime/Render acceptance. Phase 7 current recommendation: **NOT READY — CRITICAL BLOCKERS REMAIN**. See the master for exact commands, failures, file list, R01–R14 classifications and owner approval boundaries. Nothing staged, committed, pushed, dispatched or deployed.

## Phase 2 environment clarification — 19 November 2026

**Owner-confirmed purpose: development/testing**, with a separate production setup planned after acceptance. The matched dashboard's `main — PRODUCTION` branch label does not override that purpose. The 18 November local-only comparison matched backend and both frontend Vite modes privately to the supplied screenshot reference. **Presence of real user/customer data is UNKNOWN and requires explicit owner confirmation.** No accounts or records are assumed synthetic/disposable.

**Stage 1 remains PARTIAL / ACCESS BLOCKED.** Current instructions prohibit new connections and SQL. Existing metadata-only role suitability and connection-profile target/TLS evidence remain missing; neither `postgres` nor an unverified `supabase_read_only_user` is an approved route. No service-role/admin fallback, role creation or grants. The [updated assessment](phase2-stage1-readonly-inspection-2026-11-17.md#owner-environment-clarification--19-november-2026) and [role evidence gate](phase2-owner-readonly-workflow-2026-11-17.md#existing-role-evidence-gate--19-november-2026) specify the remaining evidence and explicit resumption approval. Dashboard-managed Auth/email/redirect metadata remains incomplete. Documentation only; no hosted operations or acceptance passes. Phase 1 owner-confirmed revocation, unprovable exact historical-secret absence and hosted-auth skip remain visible. IDF is not declared production-ready.

## Stage 1 owner-assisted alternative — 17 November 2026

[Owner checklist and read-only SQL artifacts](phase2-owner-readonly-workflow-2026-11-17.md) prepared without hosted connections, SQL execution, privilege changes or other hosted operations. The workflow separates dashboard-managed settings from catalog metadata, specifies minimal existing role permissions, and requires private target verification and sanitized exports. **Stage 1 remains partial/access-blocked; no hosted acceptance pass or production-readiness declaration.** Phase 1 evidence limitations remain.

## Phase 2 Stage 1 read-only inspection — 17 November 2026

[Stage 1 gap report and sanitized evidence](phase2-stage1-readonly-inspection-2026-11-17.md). Owner authorized read-only inspection only. Auth public settings observed successfully: signup/email enabled, auto-confirm disabled and anonymous signup disabled. OpenAPI metadata returned 401 with the publishable key; no privileged fallback attempted. **Stage 1 is PARTIAL / ACCESS BLOCKED**, not complete: hosted ledger/schema/grants/RLS/RPC inventory and full Auth/email/redirect configuration could not be inspected with available access. Every unavailable item/reason is recorded. No hosted acceptance requirement marked passed; no writes, account/email activity, worker/service startup, settings change or cleanup. Existing Phase 1 historical credential-evidence limitations remain; no production-readiness declaration.

## Phase 2 hosted procedure prepared — 17 November 2026

Local Phase 2 work is owner-accepted for its approved scope. [Hosted acceptance procedure](phase2-hosted-acceptance-procedure-2026-11-17.md) contains the operation/read-write/reversibility/approval register, two-account/inbox steps, four-migration and effective-privilege comparisons, real Auth/email/privacy cases, bounded fixture manifest and scoped cleanup. **Not executed; no hosted acceptance passes added.** No hosted connection, accounts, mail, database writes, worker startup or settings change occurred in preparation. Separate approvals cover read-only inspection, Auth/email activity, fixtures/negative writes, worker operations and deletion; settings/schema/security changes are not bundled into testing approval. Phase 1 historical-value/revocation-evidence limitations and all later production gates remain open.

## Phase 2 local implementation — 17 November 2026

Final local results: **383 backend passed / four deliberate live skips / zero failures; 23 focused passed / one live test deselected; 12 embedded SQL passed; 46 desktop/mobile mocked browser passed; Ruff, TypeScript and production-pipeline fixture build passed.** Earlier interrupted/failed attempts are retained in the linked report. No hosted acceptance row is marked passed.

[Local Auth/privacy changes, commands, failures and acceptance limits](phase2-local-auth-2026-11-17.md). Owner-authorized local work removes the silent saved-test omission, binds password recovery to the recovered session, clears private workspace on authentication failure/logout and protects a new account from delayed old-token rejection. Embedded fixture checks cover bidirectional saves, all-table anonymous denial and privileged RPC denial. SDK refresh-token rejection is tested separately before and after access-token expiry. No migration/RLS/Auth/SMTP/redirect change or hosted operation occurred. **Hosted Phase 2 acceptance remains pending**, with the earlier Phase 1 evidence limitations preserved; no production-readiness declaration.

## Phase 2 inspection and plan — 16 November 2026

[Complete requirement matrix, source findings, dependencies and approval boundaries](phase2-auth-rls-email-plan-2026-11-16.md). **Planning only; no new acceptance passes.** All four migrations and current API/Auth/RLS/frontend/email definitions and harnesses inspected. No hosted requests, tests, writes, account creation, email delivery, service restarts or implementation changes in this exercise.

The owner-confirmed development target and normal-job authorization remain valid; no new acceptance-account, fixture-write, email, settings or cleanup authorization is inferred. Current hosted schema and full Auth/SMTP configuration remain unverified. Local confirmation is disabled; the live privacy test conditionally omits saved-report checks on an empty catalogue. Session invalidation, recovery-link/account context and incomplete role/RPC coverage require focused testing before any claim of closure. Existing SQL/UI controls are implementation evidence, not hosted acceptance.

Phase 1's runtime gate passed historically, but exact old-credential absence remains unprovable and revocation remains owner-confirmed rather than independently inspected. Hosted-auth skips remain visible. Only planning documentation changed. IDF is not declared production-ready.

## Phase 1 final runtime verification — 16 November 2026

**LOCAL RUNTIME GATE PASSED.** The owner positively identified the currently configured hosted Supabase project as a **dedicated non-production development project** and authorized normal revalidation job writes before any restart. This supersedes the unidentified-target/restart blocker below. `ENVIRONMENT=development`, `MODE=configured`; all five required settings are present, no ambient overrides were found, browser/backend Supabase settings agree, and the frontend uses the relative API proxy. No values or private endpoints were displayed.

**Phase 1 is not declared unconditionally complete:** the earlier request for exact absence of old credential values remains unprovable without historical references, which were deliberately not retained. Owner-confirmed revocation and successful replacement checks remain valid evidence; no new rotation is requested. The hosted-auth skip remains visible as Phase 2 work, not a failed credential-connectivity test. IDF is not declared production-ready.

### Process identity and normal restart

The actual old API listener was **PID 18932**, frontend **PID 4156**. Command-shape checks and read-only process working-directory inspection confirmed Uvicorn in this checkout and Vite in its `web` directory. Existing PID files were stale: the old web PID had been reused by a browser. That unrelated browser was not stopped. Sandbox CIM inspection initially failed; authorized read-only inspection outside the sandbox identified the real processes.

The checked-in `scripts/start-local.ps1` uses the original `.venv/Scripts/python.exe`, whose recorded interpreter is unavailable (version check exit 1). The existing **Python 3.12.14** adapter works with the same installed project packages. No script trust/execution policy, global PATH or original environment was changed. Normal API/frontend entry points were launched through native commands with hidden windows:

```text
.local/batch4a-python/Scripts/python.exe -m uvicorn src.api.app:app --host 127.0.0.1 --port 8000
node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort
```

API working directory: project root; frontend working directory: `web`. Logs are separate private files under `.local/phase1-runtime-2026-11-16/`. Initial `Stop-Process` failed internally with a null-reference error, leaving both listeners alive. Identities were rechecked, and `taskkill.exe /PID 18932` and `/PID 4156`, **without `/F` or `/T`**, successfully sent termination signals. Both ports were free before replacement launch. This records a successful operational restart, not a separately instrumented graceful-drain test.

New listeners started at approximately **17:19:13 IST**: API **PID 28388** (launcher/parent **21492**) on **127.0.0.1:8000**; frontend **PID 11344** on **127.0.0.1:5173**. Entrypoints and process start times were rechecked; `.local/api.pid` and `.local/web.pid` now record actual listeners. Services remain running for the owner. Normal startup behavior is intact: the revalidation worker was neither suppressed nor modified. Its development job writes were authorized; zero database writes are claimed only for the explicit connectivity probes, not the running service.

### Passed checks

| Check | Actual evidence |
| --- | --- |
| API startup | Startup-complete log event; normal Uvicorn entrypoint listening on loopback. |
| Running API configuration | `/api/health` **200**, configured mode, Exa/Groq true and combined Supabase true. The combined flag requires URL, publishable key and server secret, so all five required settings are present. Fresh launch uses the inspected current local configuration. No private values exposed or new diagnostic endpoint added. |
| Liveness | `/api/live` **200 / alive**. |
| Readiness | `/api/ready` **200 / ready in 0.984 s**, first observed check; existing **two-second deadline** unchanged. Actual running service performs read-only Auth/catalogue dependency probes. |
| Frontend | `/` **200**, IDF HTML; served `web/src/api.ts` (relative to the repository) compared in memory with current public Supabase settings: both match. No rendered source/values logged. |
| Frontend → restarted API | Vite `/api/health` proxy **200**, configured mode and all credential categories true. This is real local HTTP integration, not a mocked browser result. |
| Exa | This runtime acceptance used **one search / one result**, HTTP 200, **2.047 s**, no contents requested, no retries. |
| Groq | **One interpretation**, existing application client/schema validation succeeds, **0.953 s**, existing **1,200 completion-token cap**, no retries. |
| Supabase explicit connectivity/configuration | Read-only Auth settings **200**, email auto-confirm false; server catalogue `limit=0` succeeds. Combined **0.969 s**, no probe writes. |
| New service logs | Four logs checked in memory: **zero known-secret matches, zero ERROR/traceback lines, zero configuration-error markers, zero revalidation-unavailable messages** at the observed snapshot. No bodies, URLs or secret values printed. |

Provider checks ran as fresh bounded standalone application clients using the same current settings, separately from the live API endpoints; no authenticated search was submitted. Exa's HTTP probe omits `contents` to honor the allowance; the normal application search client requests contents. These are not claims of a complete report search through the restarted API. This is one new Exa/Groq call each for the requested runtime verification, separate from the earlier successful credential-acceptance calls. Attempt-marker files prevent accidentally replaying either cohort. No failed provider attempts or paid retries occurred.

### Failed, skipped and unavailable checks

- **Failed preparation attempts:** sandbox CIM access, original Python launcher version check, and initial PowerShell process termination. Successful scoped alternatives are documented above; none is hidden as a successful initial attempt.
- **Failed runtime/integration checks:** none observed.
- **Skipped:** hosted user login/signup, two-account RLS/privacy and real email delivery. No dedicated test accounts/inboxes were provided. Earlier security suite's one hosted-auth skip and complete backend's four deliberate live skips remain skips.
- **Could not establish:** exact absence of every old credential in all historical copies; independent provider-side revocation; production/Linux/Render behavior; complete browser login/search workflow. Owner revocation confirmation is recorded, not replaced by a claim of independent inspection.

No application, test, dependency, security-rule, timeout, resource-limit, verification or schema change was made. No need to rerun unchanged unit/full suites: prior evidence remains **30 security passes / one hosted skip**, **378 complete backend passes / four deliberate skips**, Ruff and lock/63-package compatibility checks passing, and **56 runtime / 63 development audit packages with zero vulnerabilities/skips** from earlier November 16 runs. Those counts are historical supporting evidence, not newly executed tests in this runtime step.

### Evidence and remaining scope

Ignored evidence root: `.local/phase1-runtime-2026-11-16/`. `configuration.json`, process inventory/current-directory/restart/final-listener records, `runtime-results.json`, `integration-results.json`, one-attempt markers and four service logs preserve sanitized outcomes. Local helper commands: `P -X utf8 E/process_identity.py`, `P -X utf8 E/check_runtime.py`, and, with process-local `PYTHONPATH` set to the project root, `P -X utf8 E/probe.py`; `P` is the adapter above and `E` is this evidence root. The inspection helper reads process current-directory metadata only, not environment values.

The restart/current-settings/readiness blocker is closed. Historical credential-value evidence limitations remain explicit; do not mark exact-old-value removal as passed or request old secrets in chat. Phase 2 still requires genuine hosted account/privacy/email acceptance despite confirmation that this target is development. The remaining operational/recovery/Linux/Render gates are unchanged. Krishana remains unverified / `source_unavailable`.

Updated only this roadmap, VERIFICATION, TODO and deployment evaluation plus ignored local evidence/PID/log files. No staging, commit, push, dispatch or deployment; no production database/configuration or schema change. **NOT READY — CRITICAL BLOCKERS REMAIN.**

## Phase 1 credential acceptance — 16 November 2026

**PARTIAL — SERVICE RESTART AND HISTORICAL-VALUE COVERAGE REMAIN OPEN.** The owner now confirms required dashboard revocation/replacement and private local environment updates. This is owner evidence for **Exa, Groq and Supabase server credentials**, superseding earlier unconfirmed-rotation status. No provider-side revocation API/dashboard was independently inspected, and a replacement working does not independently prove old-key revocation. No separate claim is made that a public key was rotated. The owner explicitly answered **no** when asked whether API/frontend restarted after replacement.

### Completed acceptance

Fresh application `Settings()` detects all five required names: `EXA_API_KEY`, `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`. Values were not printed, copied to artifacts or fingerprinted; no ambient override of those names was present. Fresh validation processes loaded the current local settings. This proves client configuration loading, not the settings of an already running server.

The owner's current instruction authorizes the previously proposed bounded allowance. Ignored single-use probe `.local/phase1-acceptance-2026-11-16/probe.py` reserves an attempt marker before each integration, disables diagnostic logging, emits only allowlisted status/count/boolean/duration fields, uses TLS, disables environment proxy inheritance and redirects, and has no retries. Results:

| Check | Actual result |
| --- | --- |
| Exa | **Passed**, HTTP 200, exactly **1 search / 1 result**, **1.969 s**. No content retrieval requested and no returned URL/body logged. |
| Groq | **Passed**, exactly **1 interpretation**, existing `GroqClient` schema validation succeeds, expected year/language match, **0.844 s**. Existing **1,200 completion-token cap**, existing configured model; no output text logged. |
| Supabase Auth configuration | **Passed**, read-only `GET /auth/v1/settings`, HTTP 200; signup enabled and email auto-confirm disabled. No login/signup/email/session token generated. |
| Supabase server access | **Passed**, read-only `GET /rest/v1/idf_reports?select=id&limit=0` through existing `SupabaseREST`; empty result, no user rows requested. Combined Supabase probe **8.765 s**, **zero writes**. |

Exa's application client always requests text contents, so the acceptance probe deliberately sends the one-result HTTP search directly, omitting `contents` to preserve the authorized allowance. This checks authentication/search, not the complete discovery/crawl workflow. Groq uses the existing application interpretation client. Supabase uses a 10-second client timeout within the probe's 25-second outer bound; this is **not** a pass of production's two-second readiness deadline, which remains unchanged. No `/api/ready` acceptance or full application startup was claimed.

### Scans and their limits

Installed detect-secrets **1.5.0**, `--all-files --no-verify`, enumerated the current Git working tree (including untracked publishable files). **234 files / 17 candidates**: same fixture/mock strings, env references, public hashes, boolean setting and documentation key name reviewed previously. No identified real credential. There are **zero tracked files / no HEAD**, so no committed-history scan is possible.

Existing `web/dist` and a newly built isolated production-pipeline fixture frontend: **3 files each / 0 candidates**. Exact current-secret checks, including URL/JSON/base64 forms, found **zero matches** in source, both asset sets and the primary log set. Server-only build sentinels were absent. Six representative Git exclusions pass and no private values were found in public Vite settings. Docker context protection remains the previously reviewed allowlist; no Docker/image execution is implied.

Primary retained-log scan: **406 logs / 70 candidates**, all SHA-256 fields in historical report evidence (18), vetted package-signature evidence (50) and lock metadata (2). No identified credential. The subsequent supplemental inventory includes newly created logs: **412 logs and 9 build artifacts** across `web/dist` and both audit build directories, **zero current-secret matches and zero modern-server-key/legacy-service-role-shaped candidates**. Dependency/runtime/cache directories were excluded from this application-log/build inventory; unreadable/untracked historical external copies are not certified. The change from 406 to 412 reflects evidence created while scanning, not discarded files.

**Old-value absence is not proven.** Previous reviews deliberately retained no old values or fingerprints, so comparison uses current configured values plus heuristic/category checks. Those checks cannot establish absence of every unknown historical Exa value or transformed credential. Do not request old keys in chat or reconstruct them in reports. Preserve incident metadata and reviewed hash evidence. Owner dashboard revocation confirmation reduces ongoing credential risk but does not establish that every old copy has been removed.

### Service restart gate

The owner confirms no restart. A port-listener query provided no usable positive restart evidence; old `.pid` files alone are not proof of current process identity or loaded configuration. Normal `create_app()` lifespan starts `RevalidationWorker`, which immediately claims durable jobs and can update job/catalogue state. Starting that service against an unidentified hosted environment would exceed this read-only acceptance procedure. **No API/frontend was started, stopped or restarted.** Fresh standalone client validation is separately recorded above.

Remaining action: identify the intended database/environment and arrange the normal service restart under an appropriate operational authorization (or have the owner restart it), then verify process start identity/time, current configuration loading, API/frontend connectivity and the unchanged readiness behavior. Do not silently disable background workers, change production settings or count a modified test server as the normal service. Full hosted authentication, two-account privacy and email acceptance still require an explicitly isolated project and controlled accounts in Phase 2.

### Validation commands and results

Evidence root `E = .local/phase1-acceptance-2026-11-16`; Python `P = .local/batch4a-python/Scripts/python.exe`. Only the integration probe uses current credentials. Its invocation used process-local `PYTHONPATH` pointing at the project root, with no secret command arguments.

```text
P -X utf8 E/probe.py
P -X utf8 E/audit_local.py build
P -X utf8 E/audit_local.py scan
P -X utf8 E/extra_scan.py
P -X utf8 -m pytest tests/test_models.py tests/test_api.py tests/test_memory.py tests/test_dependency_security.py -q -rs --tb=short
P -m ruff check .
.local/security-remediation-2026-11-16/tools/bin/uv.exe lock --check --offline --python P --cache-dir .local/security-remediation-2026-11-16/uv-cache
.local/security-remediation-2026-11-16/tools/bin/uv.exe pip check --python .local/security-remediation-2026-11-16/check-python/Scripts/python.exe --cache-dir .local/security-remediation-2026-11-16/uv-cache
```

Security regressions: **30 passed, 0 failed, 1 deliberate hosted-auth skip**, one existing Starlette/httpx warning, **3.35 s**; no retries. General live flags were set to zero. Ruff passes; uv lock check passes; actual installed-package check: **63 compatible packages**. Fresh pip-audit **2.10.1** runtime/development queries: **56/63 dependencies, 0 vulnerabilities, 0 skipped, exit 0**, with audit versions matched to installed metadata and the current lock. Commands use `--no-deps --disable-pip --strict --progress-spinner off --timeout 20 --cache-dir E/audit-cache`, `-r .local/security-remediation-2026-11-16/{runtime,dev}.txt`, `-f json -o E/{runtime,dev}-audit.json` and process-local `PYTHONPATH=.local/readiness-tools`. The existing unhashed-export warning remains; the lock is hashed and pins matched. No lock/package update occurred.

Fresh fixture frontend: TypeScript **exit 0 / 1.188 s**, Vite **exit 0 / 1.921 s** subprocess times. Build uses existing `vite.acceptance.config.ts` with env-file loading disabled, minimal process environment, fixture public values and non-secret private sentinels; existing `web/dist` is preserved. This does not validate an intended hosted domain or prove an existing frontend process reloaded settings. The complete backend was not repeated for this validation-only task; latest remains **378 passed / 4 deliberate skips** from the earlier November 16 remediation. Initial source lookup under the tools directory was corrected to `src/models/groq.py`; no failed integration attempt or paid retry occurred.

Only this roadmap, VERIFICATION, TODO and deployment-readiness evaluation plus ignored local evidence/build outputs changed. R11 local remediation stays closed; **R01/Phase 1 final acceptance remains open on restart and historical-value verification limitations**, with owner-confirmed revocation and successful new-client integration evidence now recorded. Krishana remains unverified / `source_unavailable`. Nothing staged, committed, pushed, dispatched or deployed. No production setting/schema/data, credential, security-policy or verification-rule change. **NOT READY — CRITICAL BLOCKERS REMAIN.**

## Phase 1 dependency remediation — 16 November 2026

[Exact dependency paths, reachability, commands and results](dependency-security-remediation-2026-11-16.md). OpenTelemetry API **1.45.2** and SoupSieve **4.1.1** replace the two flagged versions; constraints prevent return below the advisory security floors. No other package version changed. **R11 local remediation CLOSED**: focused **69 passed / 1 hosted skip**, complete **378 passed / 4 live skips**, zero failures; Ruff, lock check and corrected **63-package** install check pass. Runtime/development audits **56/63 packages, zero vulnerabilities/skips**, exit 0. Initial tooling problems and historical findings remain recorded. npm/frontend unchanged. **Phase 1 remains BLOCKED — OWNER ACTION REQUIRED** for historical credential revocation/replacement and sanitized integration acceptance. Linux/image and other hosted gates remain pending. Krishana remains unverified / `source_unavailable`; no speculative OCR changes. Nothing staged, committed, pushed, dispatched or deployed.

## Phase 1 resumed — 15 November 2026

Final evidence review **16 November 2026**: the post-documentation scan completed on November 15 with the same **232 files / 17 reviewed candidates**, both three-file asset scans clear and no configured-secret matches. All three dependency lock hashes still match the audit inventory. The Git index remains empty. This continuation did not rerun advisory queries, tests or hosted checks; the results below retain their November 15 dates.

**BLOCKED — OWNER ACTION REQUIRED.** Local inspection, secret scans, dependency review and the rotation/validation procedure below are complete. The owner previously reported partial rotation without naming services or dates; no subsequent service-specific revocation/replacement confirmation has been received. R01 remains blocked, and **R11 is OPEN again** because the current Python advisory scan reports two findings. No hosted integration check was made. Earlier dated scan results remain historical evidence, not today's security clearance.

Krishana remains **unverified / `source_unavailable`**. Page 127's sideways low-resolution equity statement, per-page deadline and inaccurate rotated figures are unchanged. No OCR, financial verification, application configuration, dependency lock or installed project package was changed in this review. Latest complete backend evidence remains **375 passed, zero failed, four deliberate skips** from the November 14 investigation; that complete suite was not rerun for this documentation/security review.

### Configuration and exposure inventory

Inspected `src/config/settings.py`, `src/api/{readiness,auth,main,services}.py`, provider clients, Supabase REST/catalogue separation, diagnostic/logging code, worker environment construction, `.env.example`, `web/src/api.ts`, both Vite configs, Git/Docker exclusions, Dockerfile and locked/installed dependencies.

| Required server setting | Purpose / sensitivity |
| --- | --- |
| `EXA_API_KEY` | Private discovery credential; historically exposed category. |
| `GROQ_API_KEY` | Private interpretation credential; historically exposed category. Required by production validation even though some clear development requests do not call Groq. |
| `SUPABASE_SECRET_KEY` | Private privileged catalogue credential; historically exposed category. Determine the old key's modern-secret versus legacy-service-role family privately. |
| `SUPABASE_URL` | Correct backend project endpoint; configuration, not a password. Do not print the configured private endpoint in evidence. |
| `SUPABASE_PUBLISHABLE_KEY` | Public project key used with user bearer tokens; must match the intended project. |
| `MODE`, `ENVIRONMENT`, `CORS_ORIGINS` | Production values: configured mode, production environment and explicit approved HTTPS frontend origins. |

The launcher reads platform `PORT`; it is not a credential. Optional model/cache, resource, timeout and native OCR settings retain their existing defaults/owner configuration; the complete supported names come from uppercase `Settings` fields and the sanitized `.env.example`. IDF does not require a database password, Supabase management token, SMTP password or JWT signing secret in application settings. `IDF_RUN_LIVE*` and dedicated-account variables are opt-in test controls, not production requirements.

Browser configuration is limited to `VITE_API_URL`, `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`. Vite retains its default public prefix without broad environment injection. Operators can still cause an exposure by assigning a private value to a public variable; source inspection cannot prevent that. The current browser env files were checked in memory for known private values, modern secret-key shape and legacy service-role role claims: **zero findings**, with no values printed.

Historical evidence remains in `docs/README.md`'s configuration warning and the deployment audit's original R01 entry: credentials were present in the example template and exposed in inspection output, then moved into ignored files. That record identifies **Exa, Groq and Supabase server credentials**. It does not establish that the current configured values are the old ones, prove revocation, or establish exposure of database/SMTP/management/test-user credentials. Preserve the dates, categories and references; do not reproduce old values, screenshots containing keys, credential fingerprints or tokenized links. There is no Git HEAD in this working copy, so no committed-history scan is claimed.

### Current secret handling and scans

Credentials are excluded from `Settings` repr; application logs emit bounded statuses/IDs/counts, and provider failures do not echo response bodies. User requests use a publishable key plus bearer token; privileged catalogue operations use the server credential. Worker environments exclude server secrets and proxy variables. Settings fields remain strings: a full `model_dump()` would expose them, but no current full-settings log/dump path was found. Auth-token objects likewise must not be logged. Diagnostic URL sanitization removes userinfo/fragments and query values, but retains host/path/query names; owner-scoped traces are **not** universally safe to publish.

`.gitignore` excludes environment/local/generated artifacts; all six representative exclusion checks passed. `.dockerignore` denies everything by default and allows only enumerated source/scripts/manifests/test inputs; Dockerfile uses explicit copies and no secret build arguments/environment assignments. This is static build-context review, not an executed Docker/image scan. Ignored local evidence and old external inspection output were not declared clean by the publishable-file scan.

Evidence lives in ignored `.local/security-2026-11-15/`. `audit_local.py` enumerates `git ls-files --cached --others --exclude-standard -z`, runs installed **detect-secrets 1.5.0** in batches with `--all-files --no-verify`, and retains only paths/line numbers/types, never candidate values or secret fingerprints.

| Check | Exact result |
| --- | --- |
| Working-tree scan before documentation edits | **232 files, 17 candidates**, reviewed as 9 fixture/mock strings, 4 environment references, 2 public content/model hashes, 1 boolean configuration and 1 documentation key name; no real credential identified. |
| Existing `web/dist` | **3 files, 0 scanner candidates, 0 configured-secret matches**. |
| Fresh fixture-configured production build | **3 files, 0 scanner candidates, 0 configured-secret matches, 0 server-only sentinel matches**. |
| Exact known-value check | **3 distinct configured server-secret values**, including URL/JSON/base64 representations, compared in memory against the 232 working-tree files and both asset sets; **0 matches**. Unknown/removed historical credentials are outside this exact-value guarantee. |
| Git/browser configuration | **6/6 ignore checks**, zero private-value-in-public-setting findings; **no HEAD/history**. |

All 17 candidates were reviewed without printing their values. Scanners are heuristic; zero identified real credentials is not proof that every unknown secret is absent. Only the inspected local artifacts are covered, not a future build or hosted deployment.

The fresh build uses a minimal process environment, three public fixture values, server-only non-secret sentinels and existing `web/vite.acceptance.config.ts` (`envDir: false`); it does not load populated env files. TypeScript exited 0 in **1.703 s**; Vite exited 0 in **3.156 s** wall time, reporting **1,971 modules / 1.79 s** internally. Output is `.local/security-2026-11-15/frontend-build`, preserving existing `web/dist`. Two nonfatal warnings remain: extensionless config import for a future native config loader, and an outDir outside Vite's `web` root that was not emptied. This is a security-audit fixture build, not intended-domain acceptance.

### Dependencies — current findings, not historical clearance

All **63** Windows Python export pins match current `uv.lock` and installed metadata, with **zero dependency requirement conflicts**. Batch 1 versions remain installed/locked: **certifi 2026.10.19, filelock 4.2.1, Pillow 13.0.0 and FastEmbed 0.9.1**. Node **24.22.1** satisfies the frontend engine requirement. Web manifest/lock agree; **52 installed packages match**, and **44 absent optional packages** target other platforms/architectures. Database fixtures: **2 installed packages match**.

Current **pip-audit 2.10.1: 63 audited, 0 skipped, 2 vulnerabilities in 2 packages, exit 1**:

- `opentelemetry-api 1.45.1`: CVE-2026-126360 / [GHSA-mf5v-w3w3-f6cg](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-mf5v-w3w3-f6cg), fixed **1.45.2**. FastAPI brings it into runtime and can extract trace headers when tracing is configured. IDF has no configured tracing provider or non-HTTP carrier; the advisory concerns oversized input preserving embedded newlines. This limits demonstrated reachability, not the package finding.
- `soupsieve 3.0.3`: CVE-2026-126190 / [GHSA-mmhr-3c5m-f64f](https://github.com/facelessuser/soupsieve/security/advisories/GHSA-mmhr-3c5m-f64f), fixed **4.0**. BeautifulSoup brings it into runtime. IDF's current fixed tag/attribute selectors do not use the affected descendant-combinator pattern. Version 4 changes template/iframe selection behavior; metadata compatibility alone is insufficient to adopt it without focused HTML/publisher and complete backend regressions.

Both proposed minimum versions fit parent requirements and Python 3.12, but were **not installed or locked** during this review. R11 is **OPEN**, requiring a tested targeted dependency update and fresh audit; no exception or exploitable-IDF claim is fabricated. npm public bulk-advisory queries returned **0 flagged names among 96 frontend names and 2 database names**. npm/uv are absent from PATH: this was a bounded public package/version query, not npm CLI audit, Linux resolution or image/SBOM scanning. No credentials were transmitted.

### Owner rotation checklist — execute privately

1. **Exa:** open [Exa Dashboard → API Keys](https://dashboard.exa.ai/api-keys) in the correct organization. Identify the historically exposed key privately, revoke/delete it using dashboard key management, create a separately named replacement, and update server `EXA_API_KEY` in each authorized consumer. If revocation is unavailable to the signed-in role, the organization owner must perform it; a replacement alone is not revocation. Review usage for unexpected requests. The API Keys destination was verified; authenticated account state was not accessed.
2. **Groq:** open [Groq Console → API Keys](https://console.groq.com/keys), select the correct project, revoke the exposed key, use **Create API Key**, and privately replace server `GROQ_API_KEY`. Review usage and key-management records. Groq explicitly requires immediate revocation of a suspected compromised key; owners/developers manage project keys. [Provider procedure](https://console.groq.com/docs/production-readiness/security-onboarding).
3. **Supabase modern server secret:** selected project's **Settings → API Keys**: create a replacement secret, privately update `SUPABASE_SECRET_KEY` in affected server consumers, then delete the compromised key and confirm it is retired. If actively abused, revoke immediately. Do not put the server credential in a browser or `VITE_*` setting. [Compromised-key procedure](https://supabase.com/docs/guides/security/rotate-leaked-api-keys).
4. **Supabase legacy service-role credential:** migrate server consumers to a modern secret and legacy browser/backend anon consumers to a publishable key, then deactivate **both legacy API keys**. Current provider guidance also requires revoking the legacy JWT secret so components that still trust it cannot accept the leaked token. Creating modern keys alone is insufficient. [Compromised-key procedure](https://supabase.com/docs/guides/security/rotate-leaked-api-keys).
5. **Legacy JWT trust retirement, if applicable:** use the project's JWT Signing Keys page to migrate, rotate to the standby asymmetric key, then revoke the previously used legacy secret. Inventory other verifiers/integrations first; immediate revocation can invalidate old sessions. Follow the provider's token-expiry/cache timing guidance unless active compromise requires immediate retirement. Do not disable verification or weaken RLS. IDF validates user tokens remotely; other consumers have not been inspected. [Signing-key migration and revocation](https://supabase.com/docs/guides/auth/signing-keys).
6. **Supabase public key:** browser publication alone is expected and does not establish compromise. Replace legacy anon during the retirement above, or replace a public key when the provider/owner requires it; keep server `SUPABASE_PUBLISHABLE_KEY` and browser `VITE_SUPABASE_PUBLISHABLE_KEY` consistent with the intended project. Public keys rely on Auth/RLS; they do not make server secrets public-safe. [Key types and dashboard location](https://supabase.com/docs/guides/getting-started/api-keys).
7. Review whether the historical incident also included a database password, SMTP password, management token, signing secret/private key or dedicated-account password. Rotate such categories only if exposure is established, through the issuing service. Existing project evidence does not establish additional exposures. Keep original incident metadata privately; do not paste credential-bearing artifacts into chat.
8. Restart affected API processes after private replacement. Browser-key changes require the appropriate rebuild/restart by the owner; no build publication or production-secret change is authorized for Codex here. Confirm separately for **Exa, Groq, Supabase server credential and applicable legacy/public-key retirement**: old credential revoked, replacement configured privately, affected consumers restarted, completion date/time and any unresolved action. **Status/date only—no keys, passwords, key fragments, private URLs or screenshots.**

### Post-rotation validation — prepared, not executed

The following sequence starts only after the owner's complete revocation/replacement confirmation and positive identification/authorization of the target. Populated env variables do not identify an isolated test environment.

1. Repeat offline configuration-name/private-versus-public checks and source/assets scans. Do not dump settings, environment, full HTTP objects or exception bodies. Record credential categories present/absent and pass/fail only. Any actual deployment build must be scanned again with its intended public configuration.
2. With the approved target explicitly selected, use existing bounded readiness probes: `GET /auth/v1/settings` with the publishable key and `GET /rest/v1/idf_reports?select=id&limit=0` with the server credential. Keep normal TLS, `trust_env=False`, redirects disabled and the **existing 2-second readiness deadline**; no retry loop, writes, RPC, user-row bodies or schema changes. Record only operation name, status, duration and pass/fail. `/api/live` alone cannot prove integration access; `/api/ready` returning ready exercises these two dependencies after local runtime prerequisites. Do not print request headers or the configured base URL.
3. A user-auth check requires a dedicated authorized account/session in a positively identified isolated project. Make one bounded `GET /auth/v1/user` through the existing auth client, compare the expected test identity in memory, and emit only success/failure. Do not create users, send mail, generate tokens, log identities or infer RLS/privacy acceptance from it. Hosted two-account/email acceptance remains Phase 2 work.
4. Exa/Groq integration calls remain **blocked on a separate explicit paid-provider allowance**. Proposed acceptance budget: at most **one Exa search** (one result, no content retrieval) and **one Groq interpretation** (existing configured model, response-schema validation), **zero retries**, one in flight, existing timeouts/token bounds, no report crawl. Record status/count/duration only, not query, result URLs, response body or keys. Failure exhausts the approved attempt; investigate before another call. An API-key presence/version check is not end-to-end validation.
5. Compare dashboard revocation records supplied as owner status/date with sanitized integration outcomes. A new key working does not prove the old one was revoked. No acceptance account is to be treated as isolated until the owner establishes it. **Phase 1 remains blocked until both the owner gate and outstanding applicable security findings are resolved.**

### Commands, results and changed files

Exact scanner/build commands (the ignored helper records native subcommands, sanitized scan metadata and output logs):

```powershell
& .local/batch4a-python/Scripts/python.exe -X utf8 .local/security-2026-11-15/audit_local.py build
& .local/batch4a-python/Scripts/python.exe -X utf8 .local/security-2026-11-15/audit_local.py scan
```

The build runs `node web/node_modules/typescript/bin/tsc -b web` and `node web/node_modules/vite/bin/vite.js build web --config web/vite.acceptance.config.ts --outDir <absolute workspace>/.local/security-2026-11-15/frontend-build`, with the isolated fixture environment described above. Neither command changes global environment or execution policy.

Focused security command (11 functions expand to **14 cases**):

```powershell
& .local/batch4a-python/Scripts/python.exe -X utf8 -m pytest tests/test_models.py::test_secret_settings_not_in_repr tests/test_models.py::test_missing_credentials_are_configuration_errors tests/test_api.py::test_no_auth_bypass_health_and_missing_config tests/test_api.py::test_auth_validates_at_supabase_and_rejects_anonymous tests/test_memory.py::test_shared_rpc_secret_key_not_treated_as_jwt_and_lease_released tests/test_runtime_controls.py::test_worker_environment_omits_server_secrets_and_proxies tests/test_runtime_controls.py::test_http_liveness_and_readiness_are_distinct_and_sanitized tests/test_runtime_controls.py::test_production_configuration_fails_without_echoing_values tests/test_browser_diagnostics.py::test_diagnostics_whitelist_and_bound tests/test_international.py::test_diagnostics_are_isolated_and_cancelled_calls_are_finalized tests/test_tools.py::test_exa_translates_rate_limit_without_leaking_provider_body -q --tb=short
```

Result: **14 passed, 0 failed, 0 skipped, 1 existing Starlette/httpx deprecation warning, 3.57 s**. One run, no pytest retries. Approved outside-sandbox execution allowed local asyncio sockets; all selected network interactions used explicit mocks. It did not call hosted Supabase or paid providers.

Dependency commands:

```powershell
& .local/batch4a-python/Scripts/python.exe -X utf8 .local/security-2026-11-15/dependencies/check_locks.py
$env:PYTHONPATH=(Resolve-Path .local/readiness-tools).Path
& .local/batch4a-python/Scripts/python.exe -m pip_audit --no-deps --disable-pip --strict --progress-spinner off --timeout 20 --cache-dir .local/security-2026-11-15/dependencies/pypi-cache -r .local/batch1-dev-requirements-2026-10-29.txt -f json -o .local/security-2026-11-15/dependencies/python-advisories.json
node .local/security-2026-11-15/dependencies/npm_audit.mjs
```

`PYTHONPATH` above applies only to the audit tool process/session, not project configuration. Dependency tool setup attempts are retained: an initial metadata read failed with cp1252 decoding; `-X utf8` corrected it. An initial in-process-path pip-audit help attempt could not find pip in its child process; process-local PYTHONPATH corrected it. An initial source lookup used the adapter's empty site-packages instead of the actual `.venv` installation. A read attempt for a nonexistent shared conftest module was corrected by inspecting the actual fixture in `tests/test_api.py`. These are inspection/tool invocation failures, not suppressed application test failures. The advisory exit 1 is a real outstanding finding.

Updated only this roadmap, `docs/evaluations/deployment-readiness-2026-10-26.md`, `docs/VERIFICATION.md` and `docs/TODO.md`; ignored audit scripts/reports/logs/build outputs live under `.local/security-2026-11-15/`. TypeScript refreshed ignored incremental-build metadata. No architecture/guardrail change was needed. Existing user work, incident evidence, locks and OCR status were preserved. No staging, commit, push, Actions dispatch, deployment, production configuration/database or credential change. No dependent phase was executed during this resumption.

## Batch 4B.1 addendum — 14 November 2026

[Vetted local installation and real OCR evidence](batch4b1-tesseract-installation-2026-11-14.md): Tesseract 5.5.4-1 and English 4.1.0-3 installed with owner authorization and verified package signatures/hashes. Native execution, clean recognition, six individual retained-page recoveries and actual child cancellation/cleanup succeeded. Added explicit local paths and a demonstrated stricter OpenMP thread cap, preserving deadlines. Krishana's full verification remains `source_unavailable`: normal extraction times out and table recognition is imperfect. Focused suite 113 passed; Ruff passed; complete result in the linked report. No hosted or Linux/Render gate closes, no historical deadline cause is claimed, and credential rotation remains only partially owner-confirmed. **NOT READY — CRITICAL BLOCKERS REMAIN.**

## Batch 4B addendum — 13 November 2026

[Batch 4B](batch4b-safe-ocr-2026-11-13.md) implements fixture-tested native Tesseract dispatch inside the existing isolated parser, retaining financial checks and resource limits. Native executable/English traineddata are unavailable here; the owner prohibits installation without approval. Therefore no real OCR/accuracy pass or Krishana verification is claimed. Physical audit pages 112 and 116 provide visual opinion/date evidence only. Failure handling now explicitly covers missing, partial, malformed and unresolved recovery. Focused suite: 208 passed; final contracts: 25 passed; complete backend: **370 passed, zero failed, four live skips**, Ruff passed. Final retained-parser check remains `source_unavailable`; exact artifacts are in the Batch 4B report. No historical deadline cause or external production gate is closed. **NOT READY — CRITICAL BLOCKERS REMAIN.**

## Batch 4A addendum — 13 November 2026

The owner requested investigation before further programme work. [Full Batch 4A record](batch4a-failure-investigation-2026-11-13.md): all six historical failures passed unchanged in four separate individual cohorts (including final bounded-runner validation); focused **149 passed**, complete backend **345 passed, zero failed, four live skips**, one existing warning, Ruff passed. These supersede the current run result, not the historical failure record below. The empty original log cannot be recovered; the owner authorized use of retained summaries. No historical deadline fix is claimed, and the name-resolution `COULD_NOT_VERIFY` outcome is not assumed to share a timeout cause.

Confirmed code defect corrected: unavailable attempted OCR followed by missing financial evidence now returns availability rather than a false content rejection. Krishana's official-media bytes match the retained PDF; the audit is visible on physical page 112 but its text layer is damaged. Current Windows PowerShell Restricted policy blocks the unsigned helper; PowerShell 7 also blocks its Internet-marked unsigned file. Actual OCR and report acceptance remain blocked. No policy, resource limit, existing fixture or financial rule changed. The production frontend was unaffected, so its build was not rerun. No phase gate, owner credential confirmation, hosted acceptance or Linux/Render acceptance is closed by this addendum. **NOT READY — CRITICAL BLOCKERS REMAIN.**

**NOT READY — CRITICAL BLOCKERS REMAIN.** All seven phases were reviewed in sequence, with the early embedded-database check deviation recorded below. Phase 7's assessment is complete; Phases 1–6 are partial/blocked, not certified complete. Dependent hosted operations remain prohibited until credential rotation and isolated destination are confirmed. Local evidence never closes hosted or Linux gates. This decision is not deployment authorization.

## Inspection and evidence boundary

Reviewed project requirements, architecture, flows, guardrails, decisions, verification, TODO, Render and operations documentation and both deployment audits. November 11 Batch 4 supersedes the supplied November 10 counts: historical 330 backend passes plus 10 separately run new cases, 34 browser fixtures, 11 embedded policy tests and nine built integration checks. Historical 40/40 startup cohorts do not explain earlier stalls.

Current Git status: all project source is untracked; no staging, commit, push or deployment. Existing files and local artifacts are preserved. Current `.venv` launcher fails because its recorded Python 3.12.13 home no longer exists. Bundled Python 3.12.14 can import the existing installed packages via PYTHONPATH; results using this adapter are alternate-runtime evidence, not reproduction of the old environment. npm and uv are absent from PATH. No Linux/Docker/WSL installation is authorized.

## Phase 1 — credential security

Historical November 12 baseline; use the resumed Phase 1 review above for current status, advisory findings and owner instructions.

IN PROGRESS; owner reports partial rotation, service details/date pending. Security closure requires all exposed credentials revoked/replaced and sanitized integration validation. Reviewed auth.py, readiness.py, diagnostics.py, browser_diagnostics.py, frontend api.ts, Vite config, templates, ignores and dependency constraints. Protected API validates tokens remotely; browser receives public configuration only. Vite default prefix remains VITE_; do not assign a server key to any VITE_ variable. Docker context is an allowlist excluding environment files, local data and Git. Diagnostics omit headers/bodies and redact URL query values; do not publish owner-scoped traces or private local evidence.

Local review complete; phase status **BLOCKED — OWNER ACTION REQUIRED**. Detect-secrets 1.5.0 scanned the untracked working tree (`--all-files --no-verify`, ignoring environment files, dependency/generated directories and private `.local`), finding 22 candidates. Reviewed locations were fixture strings, env references, public hashes/cache metadata and documentation key names; no real credential identified. Built-asset scan found zero candidates, including after rebuild. Exact comparison against three configured server-secret values found zero matches in 185 source/manifest files and three assets at final source-check snapshot; values were never printed. This is not a claim that all unknown secrets or Git history were scanned; there is no HEAD/history. Default scanner heuristics may miss credentials.

Advisories: pip-audit 2.10.1 audited 63 pinned development/runtime dependencies from the existing Batch 4 export, zero known findings. Both npm lockfiles were submitted as package-name/version maps to npm's public bulk advisory endpoint: 96 frontend package names and two database package names, zero flagged names. This is a direct advisory query, not an npm CLI audit or image scan. Python security floors and lock versions match installed versions. First sandbox advisory attempts failed DNS; approved outside-sandbox requests succeeded. Scanner tooling was installed only into ignored `.local/readiness-tools`. Initial scanner import overlapped installation and failed; after installation completed the scan ran successfully. No project dependency lock was changed.

Installed versions confirmed through alternate Python: certifi 2026.10.19, filelock 4.2.1, Pillow 13.0.0, FastEmbed 0.9.1. Security floors remain in pyproject.toml. General scanners were absent. First local tool installation failed DNS resolution; approved escalation downloads detect-secrets and pip-audit into ignored `.local/readiness-tools`, without changing project locks.

### Owner rotation checklist

1. Exa dashboard API Keys: identify exposed key privately, revoke it, create replacement, update server EXA_API_KEY only. Record service/date/revocation status without values.
2. Groq console API Keys: revoke exposed key, generate replacement and update server GROQ_API_KEY privately.
3. Supabase selected project Settings/API Keys: identify whether exposed credential is a new secret key or legacy service_role JWT. Create replacement server credential and revoke the exposed credential using the corresponding project key-management procedure. Creating new keys alone does not disable legacy keys; explicitly retire the compromised legacy keys after migrating affected clients. If the JWT signing secret itself leaked, follow the signing-key migration/revocation procedure too. Update SUPABASE_SECRET_KEY privately; never a VITE_ variable. See [Supabase compromised-key procedure](https://supabase.com/docs/guides/security/rotate-leaked-api-keys) and [API key semantics](https://supabase.com/docs/guides/getting-started/api-keys), checked 12 November. Groq documents owner revocation in its [security onboarding](https://console.groq.com/docs/production-readiness/security-onboarding).
4. Supabase publishable/anon key is intended for browser use; exposure alone is not proof replacement is required. Replace if revoked, misconfigured, associated with a compromised legacy signing secret or required by the owner. Keep backend publishable and frontend public values consistent.
5. Review historical exposure inventory for database passwords, SMTP credentials, provider tokens and test-account credentials. Existing evidence specifically identifies Exa, Groq and Supabase server credentials; no additional exposure is asserted without evidence.
6. Restart affected services after private replacement. Confirm old keys revoked in dashboards; never paste old/new keys or tokenized links. After owner confirmation, run sanitized non-writing Auth/catalogue probes and separately approved bounded provider checks. Record only status/date/counts. No provider allowance has been granted here.

## Phase 2 — hosted authentication/privacy/email

Historical November 12 baseline below. Rotation is now owner-confirmed and the target positively identified as development; the November 16 plan above supersedes those missing-prerequisite statements. Disposable acceptance scope, controlled accounts/inboxes and explicit hosted-test approval remain outstanding; no Phase 2 closure is claimed.

Original status: BLOCKED — rotation and positively identified disposable project missing. All four migration definitions inspected: vector(384), exact/HNSW indexes, owner RLS, privileged catalogue/lease/job RPCs and authenticated bounded issue submission. Existing [OPERATIONS runbook](../OPERATIONS.md#batch-4-release-hosted-acceptance-and-recovery-handoff--11-november-2026) contains exact schema/ledger comparison SQL and controlled-inbox steps; these remain required against actual hosted state.

Local results: `node --test tests/db/policies.test.mjs`: 11 passed, zero failed/skipped, 6.68 seconds. This ran during initial inspection before the Phase 1 report (a sequencing deviation); no hosted dependency gate was crossed. Alternate Python `-m pytest tests/test_api.py tests/test_evidence_features.py -q -m 'not live_auth and not live' --tb=short`: 18 passed, one deselected, one existing Starlette/httpx warning, 9.50 seconds, outside sandbox. These prove fixture behavior and embedded policies only. UI account changes reset private state; actual refresh, expiry, revoked sessions and delivered links remain untested here.

Owner setup: positively identify a disposable Supabase project and its allowed data/actions; provide credentials through a private store, never chat. Confirm four ledger IDs `20261014181841`, `20261014182131`, `20261020093819`, `20261021142430` against definitions, not counts alone. Supply two controlled inboxes, SMTP sender/DNS configuration, intended HTTPS origins and exact recovery callback. Keep confirmation enabled. Test signup/confirmation/login/logout/refresh/expiry/revocation/recovery/update/new-password login plus expired/reused links. Run A/B and anonymous/forged-owner checks through both API and Data API, including feedback and privileged RPC denial. Record received messages and sanitized outcomes. None of these hosted checks has run in this programme.

## Phase 3 — frontend/API/configuration

PARTIAL — production build and nine corrected local integration scenarios pass; hosted target acceptance blocked. `./scripts/readiness_local.ps1 build` runs TypeScript and actual Vite config with env-file loading disabled: 1,971 modules, build 7.34 seconds. This produces an explicit loopback fixture build, not a publishable production configuration. Nonfatal Vite warning: extensionless config import will not work with a proposed future native config loader.

Confirmed acceptance-harness defect: the historical response predicate could select OPTIONS, and stored hashes were SHA-256 of zero bytes. A GET-only predicate plus PDF signature assertion failed: Playwright `response.body()` returned zero bytes even though headers declared 1,597 bytes and independent loopback HTTP returned 1,597 bytes. Thus preflight matching was not the complete cause. Corrected capture clones each actual browser fetch response, hashes its ArrayBuffer in the browser, requires `%PDF-` and nonzero size, compares an independent API read, then compares all three actions. Final `./scripts/readiness_local.ps1 frontend`: nine scenarios passed, exit 0. Historical empty-hash artifacts remain preserved and do not establish byte integrity. Earlier TestClient content assertions remain separate evidence.

Additional `-m pytest tests/test_batch4_acceptance.py -q --tb=short`: eight passes, two failures (delivery and browser active-shutdown timeouts), one warning. Reported elapsed 15,351.19 seconds is anomalous relative to tool observations; retain it as reported, not trustworthy latency. No limit was raised. Lifecycle investigation belongs to Phase 5; do not count these failures as closed by the successful UI run.

Proposed target configuration (not applied): one non-root Docker API process/instance using image CMD and platform PORT; separate Vite static site with root `web`, build `npm ci && npm run build`, publish `dist`, `/*` rewrite to `/index.html`. `VITE_API_URL` must be the chosen HTTPS API origin **without `/api`**; `api.ts` appends `/api`. Set only that value and VITE_SUPABASE_URL/VITE_SUPABASE_PUBLISHABLE_KEY in the browser build. Server MODE=configured, ENVIRONMENT=production, explicit HTTPS CORS_ORIGINS, privately supplied required provider/Supabase keys; provision all mandatory runtime capabilities before startup. Configure Supabase Site URL to the approved frontend origin and allow that origin plus `/?auth=recovery`.

API CORS allows GET/POST/PUT/DELETE and Authorization/Content-Type, without credentialed cookies. PDF responses use application/pdf, safe inline/attachment filenames, private/no-store, nosniff and CSP sandbox. Proposed site headers: nosniff, Referrer-Policy no-referrer, CSP default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self' [approved API origin] [approved Supabase origin]; img-src 'self' data:; font-src 'self'; frame-src 'self' blob:; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'. Bracketed origins are unresolved inputs, not literal deployable values. Review actual fonts/styles/PDF blob navigation and Auth against this policy in the intended browser before applying. HTTPS/HSTS and frame policy require target-host testing; no whole-site policy was applied or certified.

## Phase 4 — backup/restoration/rollback

BLOCKED — no usable backup or isolated restoration destination established. Mechanism, frequency, retention, actual last successful backup, achieved RPO/RTO and restore operator permissions remain unknown. No account access was inferred from populated variables.

The [OPERATIONS restore/rollback procedure](../OPERATIONS.md#backup-and-isolated-restoration) remains the execution runbook. Owner must record backup ID/time/format/coverage and intended RPO/RTO, authorize a different empty destination, stop its acceptance jobs, restore with the format-specific supported tool, compare all four migrations/indexes/FKs/RLS/grants/RPCs, then verify catalogue and private history/saves/feedback/job relationships and two-account denial. Measure elapsed recovery and data loss. Auth/configuration/storage coverage must be checked for the selected backup type. No restore command can safely be finalized before the backup format/destination is known.

Rollback needs a reviewed source snapshot, uv/npm lock hashes, built assets/image identity, compatible configuration version and a previous known-good artifact. Current hashes identify an untracked working copy only. No known-good release was supplied. Check schema compatibility before selecting application rollback; do not auto-reverse migrations. Restart one instance, verify live/ready and protected operations, compare delivered PDF hash; do not automatically resubmit interrupted searches. Actual backup, restore, rollback and production restart tests remain unperformed.

## Phase 5 — load/monitoring/operations

PARTIAL / OPEN — finite fixture load and local measurements completed, failures and broader operational acceptance remain. Ten-minute ASGI load uses two fixed users, original quotas and mocked sources/providers; no identity rotation to evade limits. It measures harness RSS/peak RSS/CPU, mixed request latency, rejections and cleanup; it does not measure full descendant-tree CPU/RSS, separate queue percentiles or OCR-heavy sustained throughput. Concurrent suite/browser work shares the host, so timing is not an isolated capacity benchmark. Separate retained-PDF/browser cohorts measure leaders and temporary bytes only. Remaining representative combined workload is explicitly open.

Monitoring design, not configured cloud alerts: retain bounded structured search_submission/search_finished and task correlation IDs, aggregate stage/error/provider counts, distinguish source failures from content rejection, track admission/queue expiry and delivery saturation. Sample host/container CPU/RSS/PID/tmp usage and worker cleanup failures. Alert on failed cleanup or readiness, process death/OOM, sustained saturation and increasing source/delivery errors; choose thresholds after target measurements. Configure provider spend caps/alerts in owner dashboards before paid live tests. Never log headers, query text, credentials, PDF bodies or email links. Incident response: stop admission, retain sanitized correlated evidence, determine dependency versus local health, cancel/join owned work, recover one instance using reviewed artifact/configuration, verify readiness/protected access and let users explicitly retry. Actual cloud alert routing, billing alerts, retention and on-call ownership remain missing.

### Current local results and failures

- Complete backend (`./scripts/readiness_local.ps1 backend`, live opt-ins zero, real local browser enabled): **334 passed, 6 failed, 4 skipped, 1 warning**; pytest reported 2,000.94 seconds. Three skips are paid discovery and one hosted Auth/RLS. Earlier sandbox attempts were interrupted without a final count; a diagnostic traceback located a stall in Python socketpair/asyncio setup. Outside-sandbox execution was explicitly approved.
- Failures: `test_accuracy.py::test_previously_verified_sustainability_cache_is_quarantined_and_search_continues`; `test_international.py::test_documentless_official_page_gets_one_early_alternate_query`; `test_reliability.py::test_direct_official_pdf_can_establish_company_after_full_verification`; `test_reliability.py::test_initial_pdf_name_mismatch_can_retry_after_official_legal_name_resolution`; `test_tools.py::test_pdf_content_period_ignores_upload_path`; `test_unfamiliar.py::test_exchange_filing_verified_without_turning_exchange_into_issuer_domain`. Failures were deadline/verification outcomes, not false verified results. One fixed diagnostic cohort containing these exact six nodes: **5 passed, 1 failed, 1 warning, 36.84 seconds**; direct official PDF case still reached its deadline. No deadline/resource limit was increased; failures remain open rather than erased by retries.
- The ten-case additional API suite initially had **8 passed, 2 failed** (active delivery/browser shutdown). The subsequent full collection includes those cases and did not list them among its six failures. This passing retry does not establish stable shutdown or explain the original failures.
- `./scripts/readiness_local.ps1 browser`: **34 passed, zero retries, 3.1 minutes**, Auth/API HTTP fixtures. Browser installed in ignored `.local/readiness-browsers` after sandbox DNS failure and explicit download approval; Windows only.
- `./scripts/readiness_local.ps1 workers`: three cohorts passed at **18.391 / 20.297 / 19.906 seconds**; **213 samples**, peak summed leader RSS **221,421,568 bytes**, peak owned temporary bytes **32,466,118**. Each ended with zero remaining owned leaders/directories. Full descendant memory is not measured.
- `./scripts/readiness_local.ps1 runtime`: failed RuntimeError. Bounded follow-up diagnostic reached the 150-second preflight timeout. Isolated synthetic OCR worker returned **exit 1, limited=false**, locating the English-recovery failure at probe_worker.py line 33. English en-GB/en-US recognizers exist, but effective Windows PowerShell execution policy is **Restricted**. The OCR helper invokes a local `.ps1`; policy is an unresolved runtime prerequisite. No execution policy was changed/bypassed. Owner must choose an approved script-execution configuration; actual OCR acceptance must then be rerun. Arabic/model smoke acceptance is not established by this failed aggregate run.
- `./scripts/readiness_local.ps1 documents`: **7 content passes, 2 content rejections** among nine retained files. Tullow 2024, Hermes 2022, Hikma 2022, Apple FY2022–2023, Sasol FY2023–2024, Turkcell 2023 and Kosmos 2022 passed. Limak remains rejected. Krishana FY2023–2024 now rejects despite historical success; investigate damaged-text/OCR dependency before claiming restored support. No source freshness/provenance refresh occurred.
- First load completed with **1,950.484 seconds reported**, **168 samples ending at 388.81 seconds**, CPU **20.8125 seconds**, 40 search 202 / 2,648 search 429 / 336 PDF 200 / 336 PDF 503, median mixed latency 0.079 seconds, max 0.593 seconds and cleanup reported 0.0. Large unobserved final gap means **INCONCLUSIVE**, not ten-minute sustained acceptance. Original JSON preserved as `.local/readiness-2026-11-12/load-first-gap.json`.
- Corrected load-evidence gate requires at least 600 seconds, 200 samples and no sample gap over 15 seconds. It exits nonzero on insufficient coverage. Two meaningful tests (`-m pytest tests/test_load_evidence.py -q`) passed in 2.64 seconds: suspend-gap rejection and continuous coverage. These new tests were added after the complete backend run; do not relabel it a combined passing run.
- **Final guarded load PASS:** 600.938 seconds, 287 samples, maximum gap 2.422 seconds, CPU 22.625 seconds, peak harness RSS **102,973,440 bytes**, max retained tasks 40. Requests: 40 search 202, 4,552 search 429, 574 PDF 200, 574 PDF 503. Mixed request latency median 0.047 seconds/max 0.360 seconds; cleanup measured 0.0 at clock precision, not literally zero work. All successful fixture deliveries checked their stored hash; liveness/readiness stayed successful. `.local/readiness-2026-11-12/load-final.json` preserves result. No production or Render capacity claim follows.

### Reproduction and local files

`scripts/readiness_local.ps1` is a local adapter, not a production launcher. It uses `.local/readiness-python/Scripts/python.exe`, an isolated Python 3.12.14 venv whose `idf-existing.pth` points to the existing `.venv/Lib/site-packages`. Original `.venv` remains untouched. Node is bundled 24.22.1. Commands are `./scripts/readiness_local.ps1 inventory|build|frontend|backend|browser|workers|runtime|documents|load|ruff`; each is a separate invocation. Network/loopback tests require the approved unsandboxed runner on this host. Browser command bypasses missing npm through an explicit test-only `IDF_TEST_WEB_COMMAND`; defaults elsewhere remain unchanged.

Scanner command: bundled Python with PYTHONPATH=.local/readiness-tools, `-m detect_secrets scan --all-files --no-verify --exclude-files '(^|[\\/])(\.local|\.venv|\.git|node_modules|dist|test-results|playwright-report|__pycache__)([\\/]|$)|(^|[\\/])\.env($|\.(?!example))' .`; asset scan: same command without exclusion, path `web/dist`. Save results privately. Python audit: `-m pip_audit --no-deps --disable-pip -r .local/batch4-dev-requirements.txt -f json -o .local/readiness-2026-11-12/python-audit.json`. npm advisory query: `node scripts/readiness_npm_audit.mjs`. This helper reads lockfiles only, never application config.

Changed source/test helpers: `scripts/readiness_local.ps1`, `scripts/readiness_npm_audit.mjs`, `scripts/check_batch4_frontend.mjs`, `scripts/check_batch4_load.py`, `web/playwright.config.ts`, `tests/test_load_evidence.py`. Phase 6 additionally changes Dockerfile and .dockerignore for verification-only helper inclusion. No `src/`, migration, dependency lock or populated environment file changed. Existing Batch 4 local evidence was copied into `.local/readiness-2026-11-12` before helpers overwrote their standard output names. New diagnostic files/tooling/venv/browser stay ignored. Ruff and both changed JavaScript syntax checks passed. Updated documents: this roadmap, VERIFICATION.md, TODO.md, GUARDRAILS.md, DECISIONS.md, RENDER.md, OPERATIONS.md. No staging/commit/push/dispatch/deployment occurred.

## Phase 6 — Linux/Render

BLOCKED — actual Linux and Render acceptance remain unexecuted. Reviewed `.github/workflows/idf-linux-validation.yml`, `scripts/run_linux_validation.sh`, `check_linux_runtime.py`, `check_linux_sandbox.py`, startup cohort helper, Dockerfile and allowlist. YAML structural check passes: workflow_dispatch only, contents: read only, no secrets expressions. Checkout is SHA-pinned with persist-credentials false. No deploy, registry login/push, image publication or credentialed API step exists. No remote and no HEAD are configured in this checkout.

Confirmed packaging omission corrected: tests import three `scripts.*` helpers missing from the original image context/copy. Added batch4_fixture_api.py, check_batch4_load.py and check_browser_startup_cohort.py to the explicit context allowlist and **verification stage only**. AST import inventory confirms all three test helper imports have matching allowlist/COPY entries; production runtime stage excludes these fixtures. This is static validation, not a Docker build.

Runtime commands use network none, 4 GiB memory/swap, two CPUs, 128 PIDs and 512 MiB tmpfs, without privileges or sandbox bypass. Helpers record cgroup and process metrics and bound each container run to 15 minutes; workflow is bounded at 45 minutes. The workflow does not include every acceptance gate: image/SBOM scan, representative combined load, credentialed isolated API readiness/outage checks and Render-specific validation remain additional work. No claim of effective bounds until actual execution.

Evidence currently remains only on the ephemeral runner filesystem; no artifact upload is configured. **Do not dispatch this draft as durable acceptance before retention is resolved.** Proposed owner sequence, not executed:

1. Identify exact GitHub organization/repository, visibility, allowed viewers, runner architecture/entitlement and finite Actions allowance. Review source/locks and secret scan. Exclude `.env`, `.local`, caches and credentials from any future commit.
2. Approve a bounded evidence-retention destination and retention period (proposed seven days), including logs/metrics/source/build identities but no environment dumps or account artifacts. Review a SHA-pinned upload action or approved private runner retention before adding export. Restrict export to sanitized `evidence/` files; preserve failure artifacts. Current draft intentionally exports nothing.
3. Explicitly authorize staging/commit/push of the reviewed file set; then separately authorize one manual validation dispatch for the reviewed SHA. Neither authorization exists in this programme. In GitHub Actions select “IDF manual Linux validation”, the reviewed ref and “Run workflow” only after these gates. Do not enable deployment triggers.
4. Retain first failures and actual source/image identities. Require both Docker builds, non-root/sandbox attestation, detached Chromium containment/cancellation, PDF parsing, English/Arabic execution at the 768 MiB parser bound, offline ONNX, effective CPU/memory/PID/tmp limits, exhaustion/concurrency, SBOM/image scan, API readiness and graceful shutdown. Do not infer any result from Windows or from configured caps.
5. After Linux acceptance, authorize a separate isolated Render validation with exact origins/plan and approved secrets. Measure sandbox restrictions, health routing/restarts during Supabase outage, drain behavior and representative capacity. No public launch before target evidence and the other phase gates close.

## Phase 7 — release decision

**Assessment complete: NOT READY — CRITICAL BLOCKERS REMAIN.** No authorization to publish or deploy follows from this recommendation.

| ID | Classification | Evidence / remaining work |
|---|---|---|
| R01 | BLOCKED | Partial owner rotation report only; service/date/revocation confirmation and replacement validation missing. Local scans cannot close this. |
| R02 | CLOSED | Original fetch/cache regressions remain in the passing portion of the current suite; no new fetch/cache change. Six other backend failures stay open under runtime/coverage gates. |
| R03 | BLOCKED | Candidate image context corrected statically; no Linux build, sandbox/image scan or target-runtime evidence. |
| R04 | BLOCKED | Actual delivered signup/recovery emails and hosted session lifecycle untested. |
| R05 | OPEN | Built frontend/nine corrected scenarios pass; exact hosted HTTPS/CORS/Auth/header configuration untested. |
| R06 | OPEN | Ten-minute fixture load and three worker cohorts measured; combined OCR/browser/socket load, full tree metrics and target sizing absent. |
| R07 | OPEN | Windows suites expose deadline/intermittent shutdown/OCR issues; Linux containment/exhaustion remain blocked. |
| R08 | BLOCKED | Eleven embedded policy tests pass; current isolated hosted ledger/grants/RLS and two-account Data API evidence missing. |
| R09 | BLOCKED | Local health behavior exercised; cloud alerts, actual dependency outage/recovery and Render routing/restart evidence absent. |
| R10 | BLOCKED | No confirmed usable backup, actual isolated restore, known-good release or rollback rehearsal. |
| R11 | OPEN | 63 installed Python packages match lock; current Python/npm advisories clear. Actual Linux OS/browser/image scan missing. |
| R12 | DEFERRED | One API process/instance only. Durable interactive state and shared quotas required before scaling; restarts lose active task IDs. |
| R13 | OPEN | Seven retained content passes, Limak rejection and new Krishana rejection; six full-suite failures. Fresh live cohort not authorized. Supported scope must exclude unresolved reports. |
| R14 | CLOSED | Central phase ledger and affected docs updated; unrelated historical link/wording cleanup deferred without blocking release. |

No blocker is classified NOT APPLICABLE merely because execution is unavailable.

Evidence boundaries: **Windows actual execution:** alternate Python imports/native workers, Chromium and static UI, fixture HTTP routes, bounded load. **Mocked:** hosted Auth/provider/source/store dependencies in local tests, synthetic verification metadata. **Embedded:** real migration/policy execution in PGlite with simulated Auth claims. **Hosted isolated:** none in this programme. **Linux:** none. **Render:** none. **Owner-confirmed:** partial rotation only, no services/date specified; no full security closure.

Company coverage: Avianca 2024, Aeromexico 2023 and Tecpetrol 2023/2024 remain unverified; no live reevaluation was authorized. Limak Cimento 2024 remains safely rejected. Aramco Arabic 2023 remains unverified: no new financial-table/notes/auditor evidence exists, and an engine smoke test would not establish report completeness. Krishana's new retained rejection is additional open work. Do not substitute another year/language or weaken verification to expand coverage.

Next owner actions, in order: confirm complete credential revocation/replacement by service/date; positively identify isolated Supabase project and controlled SMTP/inboxes; select intended HTTPS origins; supply backup/restore authorization and previous release reference; choose approved local OCR script-execution policy and monitoring ownership; authorize an actual Linux runner/evidence destination and later isolated Render checks. Independent code work still needed: explain/fix reproduced deadline failure, establish stable lifecycle and combined capacity. Only after these evidence gates close should the readiness decision be repeated.
# Current deployment handoff

The [29 December 2026 consolidated handoff](final-staging-handoff-2026-12-29.md) records the current release checksum, local validation, Linux workflow, Vercel/Render settings and remaining owner approvals. Linux qualification and production acceptance remain open.
