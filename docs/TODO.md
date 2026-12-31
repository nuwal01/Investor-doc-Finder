# Implementation checklist

## Active work on 31 December 2026

Use the [staging and production checklists](IDF-2.1-STATUS.md#staging-acceptance-checklist) for sign-off. The sections below this list are historical snapshots. Earlier checkboxes apply to their original runs.

- [ ] Review staged documentation against the current qualification branch before pushing.
- [ ] Qualify Chromium on an eligible Linux host and finish all five acceptance checks. Resolve the Pillow advisory disposition.
- [ ] Identify qualifying free compute, approve the separate Render API and capture its HTTPS origin. Confirm isolation in the existing Supabase project and test hosted Auth, RLS and inbox delivery.
- [ ] Exercise target monitoring, capacity, shutdown and isolated recovery. Preserve the unresolved Chromium, Krishana Phoschem and Arabic extraction cases.

## Release review — 22 December 2026

Completed local search, delivery, Auth, recovery rehearsal and release-build checks. Obtain a qualifying Linux Docker runner, reviewed Render staging target and source or registry release identity, isolated Supabase credentials and worker authorization, actual backup and rollback artifact, hosted alert destination and measured capacity. The Support reply and controlled inbox approvals are pending. Review Unicode issuer uniqueness and storage of distinct statement bases before claiming support for colliding records. Krishana Phoschem remains unverified.

- [x] 21 December 2026 — Repaired the two remaining broken relative file links in the agent instructions and verification record. The one-process R12 restriction remains active.

## Local Linux investigation — closed / deferred on 21 December 2026

- [ ] When a qualifying Linux Docker runner becomes available, confirm UID 10001, evidence writes, 4 GiB memory, zero additional swap and disabled networking. Complete production smoke, Chromium sandbox attestation, both startup cohorts and full verification including the corrected shell and OCR fixtures. Linux acceptance remains open. [Decision and evidence](evaluations/linux-deployment-plan-2026-11-04.md)

## Chromium reliability — 15 December 2026

- [x] Verify automatic Windows fixture shutdown through repeated runner exits and the complete 50-case UI suite.
- [x] Capture an isolated ten-second broker-entry timeout with a full traceback and Chromium PID. Verify cleanup and run three bounded overlap rounds.
- [ ] Explain the slow worker startup and Chromium handshake with per-process scheduling and I/O evidence. Keep the original Uvicorn timeout and both historical backend failures open.

## Current acceptance — 10 December 2026

Use the [current phase-by-phase report](evaluations/acceptance-followup-2026-12-10.md); previous entries are dated evidence.

- [x] Fix newly reported Filelock advisories with **4.3.0**, changing no other package; two native/soft cache-lock compatibility regressions pass. Python runtime/development and npm audits clear.
- [x] Revalidate **395 backend passes / seven deliberate skips**, **50 mocked browser**, **16 embedded SQL**, **nine built-static/fixture-API scenarios**, **two harness**; Ruff/TypeScript/build/lock/compatibility and real offline capabilities pass.
- [x] Correct stale hosted A1 register/owner step: baseline excludes ledger and row counts; permission possession is not authorization. Ledger stays deferred.
- [x] Complete owner-approved start of existing WSL and read-only runtime/Docker inspection. Linux/CLI present; no daemon socket. Three existing container directories make an unreviewed default-daemon startup unsafe.
- [ ] Review Supabase Support's response when available and obtain verified metadata-only access evidence and separate inspection approval. The owner reported the inquiry sent on 14 December. Hosted accounts, inboxes, emails, privacy checks, writes and cleanup require their own scopes.
- [ ] Establish actual isolated backup restore, reviewed release/rollback identity, intended production domains/configuration and tested cloud monitoring/capacity.
- [ ] Diagnose intermittent Chromium launch/cleanup failure from new failure evidence. This batch passed; original cause remains unknown.

**NOT READY — CRITICAL BLOCKERS REMAIN.** Krishana remains unverified/source_unavailable; unknown historical-secret absence cannot be proved. No publication or hosted operation performed.

## Runtime follow-up — 24 November 2026

- [x] Add fixed-stage offline capability and owned-cleanup diagnostics with unchanged exceptions, cancellation and budgets; [fresh evidence and exact commands](evaluations/runtime-diagnostics-2026-11-24.md).
- [x] Validate diagnostic changes: **77 focused passed; final backend 393 passed, seven deliberate skips; Ruff and offline capability probe passed**. Read-only WSL check confirms Docker socket still absent; no container acceptance.
- [ ] Resolve intermittent Chromium launch/cleanup failure from measured evidence. New full run: **390 passed, one failed, seven skipped**; unchanged individual reproduction passed. Stage location is now known, underlying cause is not. Passing reruns must not close this item.
- [ ] Retain all hosted and infrastructure gates: baseline-only metadata design approved, ledger deferred, permissions unverified and support inquiry unsent; actual Auth/RLS/email, isolated restore, intended-host configuration/monitoring, Linux image/runtime and Render require their own evidence/approvals.

Older checked items and totals below are dated historical evidence, not November 24 reruns.

21 November local evidence update: added an isolated PGlite regression proving that NOINHERIT and revoking direct table SELECT do not subtract PUBLIC table SELECT. The test checks effective table/version/other-column rights before exposure, during exposure and after fixture-only removal; no rows or hosted resources are accessed. `node --test tests/db/policies.test.mjs tests/db/inspection.test.mjs`: **16 passed, zero failed/skipped, 3898.401 ms**. Evidence: `.local/minimum-privilege-proposal-tests-2026-11-21.log`. This supports the proposal warning, not hosted-role certification. Application, migrations and inspection SQL unchanged. **PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED**. Owner approved baseline catalog-only design on 21 November; ledger access is deferred. The owner manages access personally and knows of no existing permissions records. Access-evidence review remains blocked; the provider-support inquiry is prepared but unsent. Resuming the goal does not authorize a connection.

## Current autonomous acceptance — 20 November 2026

Use the [master execution checklist and exact batch evidence](evaluations/autonomous-acceptance-2026-11-19.md); dated entries below are historical where superseded.

- [x] Fresh local security scans, dependency lock/compatibility and Python/npm advisory checks; no current findings. Preserve owner-confirmed rotation and unprovable exact historical-secret absence.
- [x] Correct silent invalid/expired Auth callback guidance without granting recovery authority; full mocked browser **50 passes**.
- [x] Execute read-only metadata scripts locally and include inspection-role column/sequence rights; **15 embedded SQL passes**.
- [x] Revalidate complete backend: final **385 passes, seven skips**, zero failures; Ruff/TypeScript/build pass. Preserve earlier **384-pass / one-timeout** run, not erased by rerun.
- [x] Record owner-confirmed development/testing use and **only synthetic/test data**; no repeated data-classification request needed.
- [ ] Verify existing metadata-only role/profile/target/TLS evidence and obtain hosted inspection resumption permission. No known sanitized permission export supplied; no administrator/service-role fallback.
- [ ] Complete actual hosted schema/Auth/RLS/session/privacy and delivered-email acceptance under separately approved A/B accounts/inboxes, bounded fixture writes, worker scope and cleanup.
- [x] Built frontend/fixture API **nine scenarios**, harness fault tests **two**, 601.75 s fixture load and three real worker cohorts measured.
- [ ] Diagnose intermittent browser entry/startup failures if they recur with new stage evidence; no timeout increase or speculative fix.
- [ ] Make an approved local Docker daemon available: two actual image-build attempts failed; three stubbed Linux shell tests do not close container gates.
- [ ] Execute actual backup/isolated restore, reviewed rollback, Linux/container/image scans and Render gates when authorized infrastructure exists. No production-ready claim from local passes.

17 November 2026 Phase 2 local follow-up: [changes and regression ledger](evaluations/phase2-local-auth-2026-11-17.md). Implemented saved-test fail-closed behavior, bidirectional embedded/API save fixtures, recovery-event/account binding, private-workspace cleanup/tab-local lock and delayed-token rejection protection. Complete backend **383 passed / four live skips**, SQL **12 passed**; local fixture results do not close hosted acceptance. Still required: read-only hosted ledger/permissions/Auth/SMTP comparison; approved dedicated A/B users and inboxes; genuine signup/confirmation/recovery/expired/reused-link evidence; actual token expiry/revocation behavior and API/Data API/RPC isolation; scoped writes, worker interaction and cleanup approval. Do not create hosted fixtures automatically or treat a local lock as server revocation. Keep Phase 1's historical evidence limitations and all Linux/Render/recovery gates open.

16 November 2026 — [Runtime restart gate closed](evaluations/production-acceptance-roadmap-2026-11-12.md#phase-1-final-runtime-verification--16-november-2026): owner identified dedicated development Supabase and authorized normal job writes. Normal API/frontend restarted, current settings detected, first readiness **200 / 0.984 s**, frontend proxy/public configuration and bounded Exa/Groq/Supabase checks pass; logs clean at observation. Do not continue listing restart or target identification as pending. Remain explicit about unverifiable exact historical credential-value absence, owner-only revocation evidence, hosted-auth/privacy/email skips, and later restore/operations/Linux/Render gates. Original checked-in launcher still references an unavailable Python home; this run used the existing adapter without unrelated launcher refactoring. No security limits or verification behavior changed.

16 November 2026 — [Credential final acceptance progress](evaluations/production-acceptance-roadmap-2026-11-12.md#phase-1-credential-acceptance--16-november-2026): owner-confirmed dashboard revocation/replacement is now recorded; bounded Exa/Groq and read-only Supabase checks pass. **Do not keep describing rotation as unconfirmed.** Remaining: owner has not restarted API/frontend; establish intended target/operational authorization before normal startup because the revalidation worker writes durable state. Verify restarted processes actually load current settings and satisfy readiness. Current scans identify no real credentials, but exact absence of unknown old values is not provable from current-value/heuristic scans; retain that limitation. No old credential values are to be supplied in chat. Phase 1 is not fully accepted. R11 remains locally closed; hosted isolated acceptance and Linux/Render gates remain pending.

16 November 2026 — [Dependency remediation completed locally](evaluations/dependency-security-remediation-2026-11-16.md): OpenTelemetry API **1.45.2**, SoupSieve **4.1.1**, only two lock/package changes. New regressions plus existing parsing/security checks pass: **69 focused passes / 1 skip; 378 complete passes / 4 skips**, zero failures. Ruff, lock validation, actual installed-package check and both Python audits pass (**56 runtime / 63 development-inclusive, zero findings/skips**). R11's November 15 findings below are historical and now locally remediated. Remaining: owner-confirmed historical credential revocation/replacement and approved sanitized integration checks; actual Linux/image/hosted/restore/operations acceptance. Krishana remains unverified; no OCR changes.

15 November 2026 — [Phase 1 resumed security ledger and owner checklist](evaluations/production-acceptance-roadmap-2026-11-12.md#phase-1-resumed--15-november-2026): local review/scans, fixture production build and **14 security checks pass**; no identified server secrets in inspected source/frontend assets. **Owner must confirm Exa, Groq and Supabase revocation/replacement by service/date**, including legacy retirement if applicable; replacement values stay private. Then perform authorized sanitized read-only integration checks, with a separate bounded allowance before Exa/Groq requests. **R11 is OPEN again:** current pip-audit flags OpenTelemetry API 1.45.1 and SoupSieve 3.0.3. Prepare targeted patched locks (minimum 1.45.2 / 4.0), inspect SoupSieve selector compatibility, run focused/full regressions and re-audit; no update or exception has been applied. npm queries remain clear. Krishana stays unverified / `source_unavailable`; do not introduce speculative OCR changes. No hosted, restoration, Linux or Render gate is closed.

14 November 2026 — [Batch 4B.1](evaluations/batch4b1-tesseract-installation-2026-11-14.md): approved native installation/configuration and actual English recognition are complete locally. No further installation/admin approval is needed. Preserve the verified package/executable/data inventories and re-vet upgrades. Remaining: bounded full-report recovery and reliable multi-column financial evidence; Krishana remains unverified despite successful individual audit/date OCR. Do not raise timeouts or certify from diagnostic transcripts. Historical deadline causes, credential confirmation, isolated hosted/email acceptance, restore, operational monitoring and Linux/Render gates remain open.

13 November 2026 — [Batch 4B](evaluations/batch4b-safe-ocr-2026-11-13.md): approve and provision a vetted native Tesseract 5.x build plus English `eng.traineddata` before real engine/accuracy acceptance can continue. A native path is implemented and fixture-tested without security-policy changes; no native engine was found or installed. Then test actual English/Unicode recognition, missing/corrupt data and native-process resources, visually compare Krishana's recovered audit pages, and rerun full financial verification. Krishana remains unverified. Historical deadline causes and all external production gates remain open. Do not require a PowerShell trust change when the approved native route can satisfy the dependency.

13 November 2026 — [Batch 4A results and remaining work](evaluations/batch4a-failure-investigation-2026-11-13.md): local investigation/fix/regression checks completed; full backend **345 passed, zero failed, four live skips**. Preserve the historical six failures: none reproduced in four individual cohorts, so their root causes and repeated deadline remain open. No old test/timeout was changed. Obtain owner-approved signed OCR execution under bounded isolation, validate engine and financial recovery separately, and resolve the actual worker execution method (parent Process policy is stripped). Krishana remains unavailable/unverified, with matching official bytes and unreadable extracted audit evidence. External security, hosted, restore, load and Linux/Render gates are unchanged; do not resume dependent hosted work on partial credential-rotation confirmation.

12 November 2026: follow the [seven-phase programme](evaluations/production-acceptance-roadmap-2026-11-12.md) in order. Owner reports partial credential rotation without service/date confirmation. Retain hosted, recovery and Linux gates. Investigate six backend failures (one persists in a fixed diagnostic cohort), Windows Restricted-policy OCR failure and Krishana rejection. Do not count a suspended host's elapsed time as continuous load.

## Batch 4 — 11 November 2026

- [x] Run current Windows backend (330 pass, 4 live skips), additional API/shutdown acceptance (10 pass), browser fixtures (34 pass), PGlite policies (11 pass), production build and built-static/real-API fixture integration (9 checks).
- [x] Recheck retained PDFs without network: eight content passes, Limak safe rejection; preserve unresolved companies and strict verification.
- [x] Run current Python/npm advisory scans and safe exact-value source/assets checks; prepare isolated hosted/email/restore/rollback/credential owner procedures.
- [ ] Close isolated hosted Auth/RLS/migration and real controlled-inbox email acceptance; no safe disposable project identified.
- [ ] Confirm historical credential revocation, approved repository scanner, actual backup/restore and reviewed release/rollback identity.
- [ ] Complete representative target capacity, complete process-tree resource metrics and Linux/Render gates; local fixture measurements cannot close them.

See [full Batch 4 ledger and R01–R14 matrix](evaluations/batch4-non-linux-acceptance-2026-11-11.md) and [operational handoff](OPERATIONS.md#batch-4-release-hosted-acceptance-and-recovery-handoff--11-november-2026). Earlier dated results below remain historical evidence.

## Startup and Linux environment - 10 November 2026

11 November ledger completion: additional diagnostic checks 9/9, original scenarios 3/3 in each of three fixed cohorts, and fixture-configured production frontend build passed. Corrected sandbox-probe table labels; actual Linux execution remains pending.

- [x] Add bounded opt-in stage timings and startup fault tests; run two independent 20-start Windows cohorts (40 passed, no retries), focused tests (60 passed) and backend (328 passed, 4 deliberate skips).
- [x] Prepare manual-only Linux workflow using existing Docker targets, offline mandatory probes, effective limits, sandbox status, metrics and two startup cohorts.
- [ ] Reproduce and explain historical pre-broker stalls; forty passes do not establish a fix.
- [ ] Resolve/validate Playwright's separate Linux process group against IDF session-based hard termination and monitoring.
- [ ] Verify repository identity/visibility and authorize evidence retention before dispatch; draft intentionally has no artifact export.
- [ ] Execute Linux build/runtime/resource/security acceptance; retain Arabic memory, ONNX, exhaustion/load, API/readiness and Render gates.

See [current evidence and changed files](evaluations/deployment-readiness-2026-10-26.md#chromium-startup-diagnostics-and-linux-workflow-preparation---10-november-2026); historical failed cohorts below remain intact.

## Chromium lifecycle follow-up - 5 November 2026

- [x] Correct confirmed HTML-result/Playwright-shutdown race; preserve unique task profiles, owned-tree containment, broker protections and existing limits.
- [x] Cover simultaneous tasks, repeated startup/shutdown, startup cancellation/failure/timeout, stale-profile preservation and graceful-close fallback; run original failures individually and in three fixed repeated cohorts.
- [x] Run complete backend (**314 passed, 4 deliberate skips**), browser/runtime (**46 passed**), frontend browser (**34 passed**), Ruff and production-mode frontend build. Record earlier failures alongside these passes.
- [x] Correct the reproduced Windows cancellation cleanup gap: zero job accounting preceded true process exit. Retain/wait owned process handles before deleting profiles, within existing limits. New **53-pass** focused suite, six forced-cancel regressions, three correlated forced traces and five individual original-case repetitions pass. [Evidence](evaluations/deployment-readiness-2026-10-26.md#cancellation-process-exit-correction---5-november-2026).
- [x] Revalidate the shared Windows process-wait correction: complete backend **321 passed, 4 deliberate live skips**, plus Ruff. Keep the historical failures and separate startup/Linux gaps visible.
- [ ] Investigate the separate pre-broker startup stall and measure broader host-pressure reliability. Preserve the earlier third-cohort cancellation failure as historical evidence; current Windows checks do not validate Linux/Render.
- [ ] Validate Linux browser sandbox, descendant cleanup and resource fit separately; Windows results do not close that gate.

See [confirmed cause, targeted changes and every failed run/retry](evaluations/deployment-readiness-2026-10-26.md#chromium-lifecycle-investigation---5-november-2026).

## Batch 3 preparation - 5 November 2026

- [x] Recheck host and untracked/no-HEAD source identity; record allowlisted build-input and local model/OCR hashes without staging or uploading.
- [x] Document required production browser/English/Arabic capabilities and enabled-model fail-closed startup; correct sticky-routing advice.
- [x] Prepare Linux build/check/inventory/scan commands and a proposed Render dashboard specification in [RENDER.md](RENDER.md#batch-3-runner-handoff---5-november-2026).
- [ ] Supply a controlled Docker-capable Linux runner and selected architecture. No Linux build, validation or image scan has run.
- [ ] Resolve reproduced Windows browser failures: focused run **56 passed / 3 failed / 1 skipped**. Diagnostic retry passes but confirms transient file sharing violations; lock owner and initial startup stall remain unresolved.
- [ ] Execute Linux sandbox, Arabic 768 MiB V8/WASM, parser/ONNX, process/exhaustion, ten-minute finite load and isolated built-frontend gates. Measure capacity before choosing a plan.
- [ ] Resolve Supabase-dependent readiness versus Render restart behavior in an isolated target test; preserve fail-closed requests and required startup probes.

See [Batch 3 evidence, commands and remaining production blockers](evaluations/linux-deployment-plan-2026-11-04.md#batch-3-preparation-and-local-evidence---5-november-2026). Earlier failures and gates below remain historical evidence, not erased by a passing retry.

## Batch 2 local runtime controls - 2 November 2026

Final route review, 4 November: delivery admission now covers canonical, compact, URN and braced UUIDs accepted by the API. Reproduction and final validation are recorded in the linked evaluation.

- [ ] Correlate intermittent Windows Chromium startup failures with resource/launch measurements. Three failures on 4 November passed unchanged on retry; cause remains unknown. Do not raise production deadlines or claim stability from the retry.

- [x] Implement bounded search admission/history/queue deadlines, user/global search allowances, concurrent delivery limits and shared Exa/Groq attempt budgets.
- [x] Isolate PDF/browser/embedding execution with owned process trees, finite resource limits, cancellation cleanup and private temporary directories; preserve verification and page-level evidence.
- [x] Fix Windows launcher assignment race with suspended startup before Job Object assignment; add actual memory/CPU pressure regressions.
- [x] Add production startup/configuration checks, separate liveness/readiness, candidate Linux Docker packaging and reproducible offline capability checks.
- [x] Complete local validation: final backend **306 passed, 4 deliberate live skips, 0 failed** (4 November); dedicated security/fetch/cache **99 passed** (2 November), Ruff and production frontend build passed. Earlier failures and intermittent browser uncertainty remain recorded in the evaluation; this does not close production acceptance.
- [ ] Build/run/scan the actual Linux image and validate non-root Chromium sandbox, OCR/ONNX resource fit, pressure/cancellation cleanup and SIGTERM behavior. Docker/WSL are unavailable here; Windows results cannot close R03/R07.
- [ ] Validate multi-account load, measured peak resource usage, Render plan capacity and external-provider billing limits. Process-local quotas reset at restart and require one worker/instance (R06/R12).
- [ ] Exercise readiness routing/recovery and alerts in an authorized isolated deployment; establish restart/drain and interrupted-task recovery (R09/R10).

See [Batch 2 exact changes, test results and limits](evaluations/deployment-readiness-2026-10-26.md#batch-2-production-runtime-and-resource-controls). Local implementation does not close production acceptance or the remaining credential, email, hosted RLS, backup and supported-cohort gates below. Nothing was pushed or deployed.

## Pre-deployment gates — audited 28 October 2026

See the [deployment-readiness audit](evaluations/deployment-readiness-2026-10-26.md) for evidence, priorities, owners and closure criteria. Batch 1 closures below are dated 29 October; other gates remain open. No push or deployment occurred.

- [ ] **R01 / final evidence scope:** Owner-confirmed rotation, replacement-client checks, normal local restart/current-settings use and readiness now pass (November 16). Exact absence of unknown old values remains unverified; do not assert unconditional historical-copy clearance. Hosted account/email acceptance is separate Phase 2 work. See final runtime ledger for the passed operational gate and preserved limitations.
- [x] **R11 / local remediation — 29 October:** Upgrade certifi to 2026.10.19, Filelock to 4.2.1 and Pillow to 13.0.0, with FastEmbed 0.9.1 for compatibility; enforce security floors, review applicability and pass 56-runtime/63-development Python plus both npm advisory scans. Two offline embedding samples remain exactly equal. Future image scanning remains below.
- [x] **R11 / reopened 15 November, locally remediated 16 November:** OpenTelemetry API 1.45.2 and SoupSieve 4.1.1 installed/locked; targeted/full regressions, Ruff, lock/install checks and fresh runtime/development audits pass. Original November 15 findings remain historical evidence. Linux/image acceptance remains outstanding.
- [x] **R02 / local closure — 29 October:** Replace the obsolete PDF-reuse expectation with byte/provenance/task/fetcher-isolation assertions and restore validated HTML redirect-destination reuse. Both individual tests, 93 focused checks and the complete backend suite (271 passed, four deliberate live skips) pass with URL/redirect/size/cancellation guarantees preserved.
- [ ] **R03/R07 / P1:** Build and validate the Linux API runtime, enabled browser/OCR/model assets, non-root browser isolation, bounded PDF extraction and cancellation/resource cleanup in a Docker-capable environment; scan the actual image/OS/browser dependencies.
- [ ] **R06 / P1:** Local controls implemented in Batch 2 above; verify overload, capacity and provider-cost limits under representative multi-account load.
- [ ] **R09 / P1:** Configuration validation and bounded readiness implemented locally in Batch 2; validate deployment health routing/recovery and establish operational alerts.
- [ ] **R04/R05 / P1:** Configure intended HTTPS origins/API URL, CORS, SPA routing, SMTP and Supabase Auth redirects; finish real delivered confirmation/recovery and public signup with controlled inboxes.
- [ ] **R08 / P1:** Verify the intended hosted migration ledger, indexes, grants/RLS and live two-account isolation in an isolated safe acceptance environment.
- [ ] **R10 / P1:** Establish a reviewed release baseline, backup/isolated-restore and rollback procedure; validate single-process restart/drain and honest interrupted-task recovery.
- [ ] **R13 / acceptance:** Measure the declared supported cohort and fresh/warm/delivery latency with the audit's proposed sample sizes; preserve unsupported-company safe failures and do not claim a general speedup from small samples.
- [ ] **R12/R14 / follow-up:** Keep one API process/instance until durable task routing exists; clean up stale links/coverage entries without rewriting historical evidence. Current cache guardrails/decisions were reconciled in batch 1.

## Critical Turkcell follow-up — 25 October 2026

- [x] Reproduce fresh and empty-catalogue failures; confirm the target PDF was discovered but timed out twice.
- [x] Distinguish interrupted PDF downloads from unrelated content rejection and genuine cancellation.
- [x] Fix single-poll-error false failure with bounded same-task GET recovery and an honest unknown outcome.
- [x] Verify live cache behavior, matching PDF-control hashes and physical navigation; retain measurements without claiming a causal speedup.
- [ ] Correlate the original manual request or promptly capture the next failure using its displayed request ID; owner access controls and task expiry remain in force.
- [ ] Establish reliable access to Turkcell's official PDF or independently discovered qualifying alternatives. Two later successes do not resolve the intermittent source outage.

See [the critical follow-up](evaluations/first-search-2026-10-25.md#critical-turkcell-follow-up--25-october-2026).

## IDF 2.2 first-search reliability — 25 October 2026

- [x] Reproduce exact fresh/retry/cache paths with live local API traces and controlled failure fixtures.
- [x] Fix alternate-query starvation at the five-source-action boundary.
- [x] Preserve verification evidence on source outages; retain changed-byte invalidation and trusted-content quarantine.
- [x] Check exact verified memory before negative reuse; keep availability/technical/incomplete searches retryable.
- [x] Avoid repeat stale-HTML verification, exact-page rendering and permanent denials within bounded task scope.
- [x] Record request-correlated monotonic stage totals and sanitized HTTP attempts without database event persistence.
- [ ] Establish reliable fresh Turkcell/Kosmos discovery and delivery across source/provider variability; successful cached metadata alone does not prove reachability.
- [ ] Recover damaged vector-font financial text in Kosmos's SEC alternative within independently evaluated OCR/extraction bounds; existing image-page selection misses its audit/statement pages.
- [ ] Obtain the original failed Sasol task trace before assigning its manual first-failure sequence a historical cause.
- [ ] Resolve Tecpetrol 2024, Avianca 2024, Limak 2024 TR/en and Aeroméxico 2023 only with genuinely verified annual financial reports.

See [the detailed IDF 2.2 evaluation](evaluations/first-search-2026-10-25.md). Earlier completed checklists retain their dated evidence.

## International discovery — 25 October 2026

- [x] Reproduce all eight user-supplied cases with exact reporting years and Limak TR/en/prefer-consolidated filters; retain original traces.
- [x] Add bounded task-local timings, HTTP outcomes, ranked candidates and actionable rejection reason codes.
- [x] Prefer issuer report sources; support annual filing labels, one early alternate query, and relevant relative navigation.
- [x] Reuse successful HTML only within one task, including validated redirect destinations; keep PDF delivery independent.
- [x] Support size-bounded gzip/deflate and reject malformed, trailing, truncated or oversized compressed input.
- [x] Verify Sasol's complete Annual Financial Statements with coherent basis and unchanged financial requirements.
- [x] Group default progress, freeze completed elapsed time and retain collapsed attempts.
- [x] Repeat Apple fresh measurements and retain the slow intermediate run; document source variability.
- [ ] Resolve Avianca 2024, Limak Çimento 2024 TR/en, Aeroméxico 2023 and Tecpetrol 2023 only after genuine qualifying PDFs are verified.
- [ ] Establish reliable Turkcell protected PDF delivery across repeated source fetches; retain intermittent failures honestly.
- [ ] Aramco remains unresolved; this investigation spent no further calls on it.

See [the detailed investigation](evaluations/international-2026-10-25.md) and [validation evidence](VERIFICATION.md).

## Report features — 23 October 2026

- [x] Content-derived physical-page navigation, basis/spread metadata and accessible fallback.
- [x] Stored evidence panel with versioned navigation; bounded backfill reverified 19 eligible reports, preserving IDs and relationships.
- [x] Optional structured filters, conflict correction, clarification retention and cache enforcement.
- [x] Private feedback, deduplicated durable jobs, bounded trusted revalidation and 24-hour review cooldown.
- [x] User-approved additive Supabase migrations and 11 database boundary tests.
- [x] Four real cached PDFs: all financial destinations and matching Preview/Open/Download bytes; downloaded content rechecked.
- [x] Live filtered fresh/cached Tullow search and two-account feedback privacy.
- [x] 215 backend tests and production TypeScript/Vite build passed.
- [ ] Delivered confirmation/recovery emails and public signup completion with controlled inboxes.
- [ ] Aramco financial completeness remains unresolved.
- [ ] Broaden issuer-country evidence beyond current conservative English declaration patterns.

## Final local acceptance — 20 October 2026

- [x] Run the current production build; TypeScript and Vite passed without application fixes.
- [x] Load built assets through actual Chromium and check the real API proxy; stop only the temporary preview server.
- [x] Exercise one genuine Groq interpretation through the UI; assert company/year/language, one Groq call, no Exa calls, verified cache reuse and matching PDF controls.
- [x] Verify a clear-request control uses zero Groq, Exa and embedding calls.
- [x] Re-run live two-account RLS/privacy tests and confirm temporary history fixtures were cleaned up.
- [x] Verify same-browser A-to-B account switching clears private workspace state; inspect current API history/saves and real UI without new discovery or writes.
- [x] Re-run the real hosted recovery callback, password update and subsequent login on the isolated acceptance account; no email-delivery claim.
- [x] Confirm hosted signup is enabled and confirmation required through read-only Auth settings.
- [ ] Finish public signup and delivered confirmation/recovery email acceptance after controlled inboxes are configured and ready.
- [x] Preserve Aramco as unresolved; spend no additional discovery calls on it during final acceptance.

<!-- language-followup-start -->
## Native-language and retry follow-up — 19 October 2026

- [x] Trace native names from parsing through Exa and source eligibility; inspect publisher identity independently of English/domain spelling.
- [x] Retain explicit published aliases and issuer identifiers; reject conflicting identifiers and unrelated publisher mentions.
- [x] Discover Toyota's Japanese report through the normal pipeline, preserve Japanese, and verify its complete consolidated financial content.
- [x] Diagnose the Arabic reference's damaged text and implement bounded local cover/audit/financial OCR; reject unresolved financial content.
- [x] Implement short-lived unresolved-outcome reuse with explicit fresh bypass, expiry, language/period/scope isolation and zero repeat provider calls.
- [x] Retest all 18 frozen queries through the actual browser: 17 verified fresh results, each with verified cache reuse and matching Preview/Open/Download bytes. Re-read every successful PDF.
- [x] Preserve original baselines and record provider counts, changed outcomes, source failures and limitations in [VERIFICATION.md](VERIFICATION.md).
- [x] Exercise 206 Python tests across the full suite and new targeted checks, 18 UI tests, TypeScript and Ruff; document Windows/Chromium and optional Arabic OCR prerequisites.
- [ ] Resolve remaining cases conservatively: أرامكو السعودية 2023 التقرير السنوي in Arabic.
- [ ] Validate optional Arabic OCR and Chromium isolation under a future Linux/Render runtime before any deployment; no deployment performed.

<!-- language-followup-end -->

- [x] Read request and inspect empty workspace.
- [x] Create initial product, architecture, setup, and phased planning documents.
- [x] Verify official provider docs, model selection, and compatible pinned dependencies.
- [x] Implement bounded agent, typed state, parsing, clarification, and recovery.
- [x] Implement Exa discovery, official-page inspection, secure PDF fetching, and evidence verification.
- [x] Implement Groq and separate metadata embedding clients.
- [x] Implement shared exact/vector catalogue, freshness, and concurrent search coordination.
- [x] Add Supabase migrations, RLS, auth validation, private history, and saved reports.
- [x] Build responsive React search/auth/library workspace with PDF controls.
- [x] Run fixture/tool/agent/API tests and production web build.
- [x] Run browser checks including mobile and PDF interactions.
- [x] Verify supplied RR Kabel PDF contents through live secure fetch/parser tools (separate from discovery).
- [x] Execute migration, vector retrieval, leases, and two-user RLS isolation in embedded PostgreSQL.
- [x] Download selected CPU embedding model and check a real 384-dimensional vector.
- [x] Configure Exa, Groq, and dedicated hosted Supabase in ignored environment files.
- [x] Apply the two reviewed IDF migrations to the empty dedicated project and align local migration versions.
- [x] Enable embeddings, load the real CPU model, and verify the stored 384-dimensional vector.
- [x] Fix localhost startup, add a background launcher, and verify React → Vite proxy → FastAPI in Chromium.
- [x] Verify that the interface and connection notice render with missing browser credentials, without HTTP mocks.
- [x] Discover RR Kabel 2022 through live Exa from an empty hosted catalogue and verify the FY 2021–2022 PDF.
- [x] Verify live Preview, Open, Download and Save; hash the actual preview Blob and downloaded file.
- [x] Verify two-account hosted login/logout, private history/saves, and shared report reuse without another Exa call.
- [x] Verify real Data API RLS against cross-account reads, mutations, spoofing and ownership reassignment.
- [x] Fix Groq single-year instructions and complete a real browser interpretation request.
- [x] Verify semantic suggestions with different wording, explicit company confirmation, and zero Exa calls.
- [x] Verify a real admin-generated hosted recovery token, local callback, password update, and subsequent login.
- [ ] Verify public signup, delivered confirmation email, and delivered recovery email using controlled inboxes.
- [ ] Rotate the exposed Exa, Groq, and Supabase secret keys, update ignored `.env`, and restart the API.
- [x] Run live multi-company browser discovery beyond RR Kabel and record unresolved cases separately from passes.
- [x] Finalize Windows setup, future Render notes, and honest verification report.
- [x] Inspect local Git state and ensure secrets/runtime artifacts are ignored.

## Annual-report accuracy follow-up

- [x] Reproduce the four failures using actual catalogue entries, provider results, source pages, and PDFs before changing behavior.
- [x] Separate requested document type from detected type; require full audited financial reporting and reject standalone sustainability reports/extracts.
- [x] Preserve source-page headings, link labels, rows, years, and provenance; rank individual documents instead of their parent folders.
- [x] Normalize accents/legal suffixes and duplicate company suggestions without blocking fresh discovery; expose a usable clarification reply.
- [x] Complete bounded JavaScript listing discovery with all browser HTTP delegated to the secure fetcher.
- [x] Recover selected damaged English audit text locally while retaining full-document verification requirements.
- [x] Parse fiscal ranges and actual year-end dates; show observed reporting dates in the result card.
- [x] Quarantine old Tullow sustainability entries and revalidate legacy records in place; preserve original report IDs and saved/history relationships.
- [x] Document full Chromium installation on Windows and future Node/browser/Linux/OCR requirements for Render, without deploying.
- [x] Exercise live clarification completion and alternate company spellings through the actual browser.
- [x] Complete final-version fresh/cached browser runs and publish their per-document evidence in VERIFICATION.md.
- [x] Finish additional unseen-company runs and record unresolved source/layout limits honestly.
- [x] Require actual financial-statement headings, revalidate v5 catalogue entries under v6, and verify stale history is never displayed as currently verified.

## General reliability follow-up — 17 October 2026

- [x] Diagnose Siemens queue starvation and reserve bounded alternate searches; rank combined provider/page candidates before truncating navigation.
- [x] Recognize visually ordered financial headings, explicitly continued statements, and substantive Group/Standalone notes without accepting indexes or extracts.
- [x] Allow discovered official PDFs to establish company identity only after full verification when listing pages are inaccessible.
- [x] Distinguish transient source failures from access-denied responses; keep one source retry within existing task limits and report unavailable sources honestly.
- [x] Inspect Microsoft download bytes, identify DOCX, and expose official report pages separately from verified PDF controls.
- [x] Revalidate old catalogue entries under v7 while preserving existing report IDs, saved relationships and history.
- [x] Complete the final sequential fresh/cache browser matrix and document provider counts and remaining Microsoft PDF availability limits.
- [x] Independently reclassify all twelve browser-downloaded PDFs and verify all Preview/Open/Download hashes in fresh and cache-enabled runs.
- [x] Run 160 Python regressions, 18 browser fixture checks, TypeScript and Ruff; leave both local servers running.

## Later work (remaining)

### Complete financial statements and unfamiliar companies — 18 October 2026

- [x] Freeze five previously untested regional cases and record the v7 browser baseline before production changes; independently establish expected reports without seeding discovery.
- [x] Trace Madhya Bharat's failure to source eligibility before any PDF fetch; inspect the stale company HTML response and genuine NSE filing independently.
- [x] Add general abbreviated-domain proposals, canonical filing-authority provenance, stale HTML navigation and enclosed-report cover handling without weakening secure fetch.
- [x] Require actual numeric balance, income and cash-flow statements, substantive notes and an independent issuer/period-matched audit; reject mixed financial scopes and contents-only evidence.
- [x] Label consolidated/standalone results and prefer consolidated within the existing bounded discovery budget.
- [x] Preserve Unicode names and requested language; add finite native terminology/date rules and skip the unsuitable English semantic model for non-English/non-Latin requests.
- [x] Enforce v9 on discovery, cache reuse, UI verification and PDF delivery; revalidate/quarantine old records while preserving report IDs, history and saves.
- [x] Pass 198 Python regressions, 18 UI fixture checks, TypeScript and Ruff; preserve actual PDF negative checks for sustainability reports and extracts.
- [x] Independently inspect Microsoft's discovered SEC report; recover sparse image covers with bounded local OCR and recognize equivalent plural cash-flow headings while preserving all mandatory financial checks.
- [x] Retest original successes through fresh discovery and cached reuse, verify actual delivered PDF hashes, and distinguish current source failures from offline content passes in VERIFICATION.md.
- [ ] Restore live availability for Diageo, Sage and NEXT through accessible legitimate sources; latest fresh/repeat attempts return source_unavailable and must not reuse quarantined evidence.
- [ ] Establish documented native-name aliases for Latin-script issuer domains; Arabic and Japanese live discovery remain unresolved.
- [ ] Support damaged Arabic financial PDF text with independently evaluated extraction/OCR; do not override failed verification.
- [ ] Evaluate a multilingual embedding model and compatible index migration before claiming multilingual semantic support.

- [ ] Curated legal entity registry and identity review for companies whose names differ from their domains.
- [x] Verify Microsoft's legitimately discovered SEC annual-report PDF, including its image cover, actual consolidated statements and fresh/cached browser delivery; company-site DOCX downloads remain correctly rejected.
- [ ] Broader official-PDF coverage beyond the tested layouts and sources; access-denied sources must remain restricted.
- [ ] OCR for image-only PDFs and broader language/date conventions.
- [ ] Durable task state/queue before multiple API workers or restart recovery.
- [ ] Execute remaining live acceptance checks before production readiness is claimed.
- [ ] Render deployment only on a future explicit instruction; GitHub publishing also happens later.
