# IDF pre-deployment readiness audit

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

## Current decision — 10 December 2026

**NOT READY — CRITICAL BLOCKERS REMAIN.** [Fresh evidence and all attempts](acceptance-followup-2026-12-10.md): **395 backend passed, zero failed, seven skipped, one warning, 182.52 s**; security **40 passed / one hosted skip**; **50 mocked browser / 16 embedded SQL / nine static+fixture API scenarios / two harness passes**; Ruff, TypeScript/build, lock, 63-package compatibility and real offline runtime pass. Initial audit exposed **30 Filelock advisories**; only Filelock upgraded **4.2.1 -> 4.3.0**, with two cache-lock regressions. Patched audits: **56 runtime / 63 development Python dependencies, zero findings/skips; 96+2 npm names, zero advisories**. Historical Chromium launch/cleanup cause remains unknown, despite this batch's passes. Krishana unchanged.

Owner-approved WSL startup/read-only check succeeded; CLI exists but Docker socket is absent, with three existing container directories. No default daemon startup or container/image validation authorized/performed. Verified Supabase inspection access, hosted Auth/RLS/two-account/email acceptance, actual isolated restore/rollback, intended production configuration, cloud monitoring/capacity and Linux/Render remain pending. Unknown historical credential-value absence remains unprovable; rotation/restart owner evidence is retained. No Git staging/commit/push/dispatch, hosted operation, credential/production change or deployment.

## Runtime reliability follow-up — 24 November 2026

[Current runtime evidence and all attempts](runtime-diagnostics-2026-11-24.md). Fresh full backend execution reproduced the browser-entry deadline and cleanup timeout. The stage trace identifies an unfinished Chromium launch after successful Node/Playwright initialization; it does not establish a CPU, memory, OS or contention cause. The unchanged individual reproduction passed. Added sanitized capability-probe and cleanup substage timings without changing deadlines or resource/financial rules. Runtime reliability remains an open blocker even if subsequent diagnostic runs pass.

Final diagnostic code: **393 backend passed, zero failed, seven skipped, one warning, 202.37 s**; focused **77 passed**, Ruff and offline real PDF/browser/OCR/cached-embedding probe passed. Initial **390 passed / one failed / seven skipped** is preserved. Read-only local WSL recheck confirms the Docker socket is still absent; no daemon startup or image/runtime validation occurred.

Earlier security audits/frontend/SQL/load evidence below is dated and must not be read as newly executed on November 24. Hosted metadata/Auth/RLS/email, intended production configuration, actual isolated restore, target monitoring/capacity, Linux image/runtime and Render remain unaccepted. Owner-confirmed rotation is retained; exact unknown historical credential absence remains unprovable. Krishana remains **unverified / source_unavailable**. **NOT READY — CRITICAL BLOCKERS REMAIN.**

## Autonomous local acceptance — 20 November 2026

[Current master checklist, fixes, exact attempts and R01–R14 decision](autonomous-acceptance-2026-11-19.md). Final backend **385 passed / seven skipped / zero failures**, embedded SQL **15**, full mocked browser **50**, built-static/fixture API **nine scenarios**; Ruff, TypeScript/build, lock and compatibility pass. Earlier full run **384 passed / one browser-entry deadline failure / seven skipped** is retained; unchanged reproduction and instrumented follow-up pass, cause unknown. Initial offline probe failure is likewise retained alongside the successful stage-instrumented run. No timeout/resource/financial-rule change.

Fresh security audits remain clear (**56 runtime / 63 development Python dependencies; 96+2 npm names**). Final scan found no current server secrets in **248 source files, 467 logs and six existing/fresh assets**; known candidates reviewed, unknown historical values not provable. Fixed callback guidance, inspection-role rights coverage, frontend harness startup cleanup and container cleanup ownership; measured **601.75 s** Windows fixture load and three actual worker cohorts. Three local Linux shell ownership tests pass; **both actual image-build attempts failed**, first unsupported CLI flag then missing local daemon socket. No image/SBOM/runtime/container/Render gate is closed.

The current project is owner-confirmed development/testing with **only synthetic/test data** (20 November attestation). Existing narrow-role permissions/profile/TLS evidence is still unavailable; no hosted connection/SQL/accounts/email/write/worker operation was performed. Hosted Auth/RLS/delivery, backup/restore, release identity, Linux/container/Render and target monitoring gates remain open. R01's owner-confirmed revocation/restart is retained; exact absence of unknown historical values remains unprovable. No OCR/financial rule or deadline changed; Krishana stays unverified/source_unavailable. **NOT READY — CRITICAL BLOCKERS REMAIN.** No staging, commit, push, dispatch or deployment.

## Final Phase 1 local runtime verification — 16 November 2026

[Process identity, owner authorization, exact outcomes and limits](production-acceptance-roadmap-2026-11-12.md#phase-1-final-runtime-verification--16-november-2026). Owner confirms dedicated development Supabase and permits normal revalidation writes. Verified live process directories/commands before restart; stale PID records were not trusted and an unrelated browser was untouched. Normal Uvicorn/Vite restart at **17:19:13 IST** succeeds using the working Python adapter. Current API **28388**, frontend **11344**, loopback bindings. All five credential settings are present; health/liveness pass, first readiness **200 in 0.984 s** within the unchanged two-second deadline; frontend proxy and current public settings match. One Exa search, one Groq interpretation and read-only Supabase checks pass, no retries. Four new logs show no known credential matches or detected runtime/configuration errors. Background job writes are authorized development behavior, not disabled for acceptance.

**Runtime gate PASSED; unconditional Phase 1 completion is not asserted** because exact historical old-value absence remains unprovable. Owner-confirmed revocation is valid evidence but no independent provider revocation record was inspected. Hosted-auth/privacy/email skip remains Phase 2 work. Earlier 378 backend passes/four skips, 30 security passes/one skip and clear 56/63-package audits were not rerun for this unchanged-code operational step. Preparation failures are retained in the ledger. No security/resource/verification/schema/production change or Git publication occurred. Krishana unchanged. **NOT READY — CRITICAL BLOCKERS REMAIN.**

## Credential acceptance — 16 November 2026

[Current owner evidence, probes, scans and limits](production-acceptance-roadmap-2026-11-12.md#phase-1-credential-acceptance--16-november-2026). Required Exa/Groq/Supabase server revocation/replacement is now **owner-confirmed**; provider-side revocation was not independently inspected. Fresh current-settings clients pass **one Exa search, one Groq interpretation**, and read-only Supabase Auth configuration/zero-row catalogue queries. No retries, hosted writes, login/signup or email acceptance. The Supabase probe took **8.765 s** across its two reads; this is not production's two-second readiness acceptance.

The owner explicitly reports **no API/frontend restart**. Normal startup runs a revalidation worker that can write hosted state, so it was not started against the unidentified target under read-only acceptance. Current-source scan: **234 files / 17 reviewed non-secret candidates**; primary retained logs **406 / 70 SHA-256 candidates**; existing/fresh assets **3 each / zero candidates**. Supplemental **412 logs / 9 build files** show no current-secret or server-key-shaped matches. Old values/fingerprints were not retained, so exact historical-value absence is **not** proven. No Git HEAD/history exists. **Phase 1 final acceptance remains incomplete**, despite owner-confirmed rotation and successful new-client connectivity.

Security regressions **30 passed / one deliberate hosted skip**, zero failures, one existing warning, **3.35 s**; Ruff, lock and actual **63-package** compatibility checks pass. Fresh runtime/development audits **56/63 dependencies, zero vulnerabilities/skips**. Fixture frontend TypeScript/Vite build passes. Latest complete backend remains **378 passed / four deliberate skips**, not rerun here. R11 local remediation remains closed. Hosted Auth/privacy/email, isolated recovery, operational and Linux/Render gates remain outstanding. Krishana unchanged; no production or credential changes, staging, commit, push, dispatch or deployment. **NOT READY — CRITICAL BLOCKERS REMAIN.**

## Dependency remediation — 16 November 2026

[Full evidence and commands](dependency-security-remediation-2026-11-16.md). The November 15 Python findings are now locally remediated: **OpenTelemetry API 1.45.2 / SoupSieve 4.1.1**, only those two package versions changed. Added hostile trace-context, nested HTML and publisher-template regressions. Focused **69 passed, zero failed, one hosted skip, 41.72 s**; complete **378 passed, zero failed, four deliberate live skips, 315.68 s**; one existing warning in each, no retries. Ruff, `uv lock --check`, corrected **63-package** `uv pip check`, and runtime/development audits (**56/63 dependencies, zero findings/skips**) pass. **R11 local remediation CLOSED**; future Linux/image/OS/browser scanning remains pending. Specific vulnerable paths are not demonstrated in current app configuration, but both packages were patched without advisory suppression. Historical failed audits and invalid initial zero-package check remain documented.

**Phase 1 remains BLOCKED — OWNER ACTION REQUIRED; NOT READY — CRITICAL BLOCKERS REMAIN.** Historical credential rotation, sanitized integration acceptance and hosted/Linux/Render/recovery/operations evidence are still outstanding. Krishana, resource limits and financial verification are unchanged. No staging, commit, push, dispatch, deployment or production setting/database/credential change.

## Phase 1 security review resumed — 15 November 2026

Final evidence review **16 November** confirmed the November 15 post-documentation scan has unchanged counts and no identified credentials; dependency lock hashes remain unchanged and the Git index is empty. No new hosted checks or advisory/test runs are claimed for November 16.

**NOT READY — CRITICAL BLOCKERS REMAIN. Phase 1: BLOCKED — OWNER ACTION REQUIRED.** The owner has reported only partial rotation without service-specific status/dates. R01 cannot close until the owner confirms revocation/replacement and approved sanitized integration checks succeed. No credential was rotated, no production secret/settings changed, and no hosted/provider acceptance request was made. Krishana remains **unverified / `source_unavailable`**; OCR behavior, limits and financial requirements are unchanged.

The [current Phase 1 ledger](production-acceptance-roadmap-2026-11-12.md#phase-1-resumed--15-november-2026) records required server/public variable names, original exposure references, source/logging/worker/Git/Docker review, provider dashboard actions and the exact post-rotation procedure. The historical template/inspection-output exposure remains recorded without reproducing values. Modern Supabase secrets and legacy service-role credentials need different retirement actions; current provider guidance requires legacy API-key deactivation and legacy JWT trust retirement where that old family was compromised. Merely creating a replacement is insufficient. No additional credential category is declared exposed without evidence.

Current local checks:

- Detect-secrets **1.5.0**, offline verification disabled: **232 publishable working-tree files, 17 reviewed candidates**, all fixture/mock values, environment references, public hashes, a boolean setting or a documentation key name. No real credential identified. There is **no Git HEAD/history** to scan.
- Existing `web/dist` and a fresh isolated production-pipeline fixture build: **3 files each, 0 heuristic candidates, 0 known server-secret matches**. Three configured private values and common encoded forms were compared in memory across source/assets without outputting values. The fresh build also contains **0 server-only sentinel values**. Six representative Git exclusions pass. Actual hosted artifacts and future intended-domain builds are not covered.
- TypeScript and Vite pass; **1,971 modules**, Vite internal **1.79 s**, subprocess **3.156 s**. Existing `web/dist` was preserved. Two nonfatal config/output-directory warnings are recorded. Docker context review is static only; no Linux image or SBOM scan occurred.
- **14 focused security cases passed, 0 failed, 0 skipped, one existing Starlette/httpx warning, 3.57 s**, no retries, explicit mock services. The complete backend was not rerun: latest unchanged full result remains **375 passed, 0 failed, 4 deliberate skips** on November 14.
- **63 Python pins** match lock/installation with zero requirement conflicts; original patched certifi **2026.10.19**, filelock **4.2.1**, Pillow **13.0.0**, FastEmbed **0.9.1** remain intact. npm manifests/locks/installed packages agree; **52 frontend and 2 database packages** checked, with **44 optional other-platform variants** absent as expected.

**R11 is OPEN again.** Current pip-audit **2.10.1** returns **2 vulnerabilities in 2 packages, 63 audited, 0 skipped, exit 1**: OpenTelemetry API **1.45.1**, [GHSA-mf5v-w3w3-f6cg](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-mf5v-w3w3-f6cg), fixed **1.45.2**; SoupSieve **3.0.3**, [GHSA-mmhr-3c5m-f64f](https://github.com/facelessuser/soupsieve/security/advisories/GHSA-mmhr-3c5m-f64f), fixed **4.0**. Current app tracing configuration and simple CSS selectors do not demonstrate the specific exploit paths, but do not erase vulnerable locked versions. Follow-up requires targeted upgrades, API/HTML/publisher regressions, complete backend validation and a fresh audit. SoupSieve's major-version selector behavior changes require review. No dependency migration or exception was applied. Historical clear scans below remain historical.

npm public bulk-advisory queries: **96 frontend names + 2 database names, zero flagged names**; this is not an npm CLI audit. Raw package-only evidence, sanitized secret findings, commands, warning/failure records and build logs are retained under ignored `.local/security-2026-11-15/`. Earlier tooling encoding/import/source-location failures are preserved in the ledger, not counted as application failures. Diagnostic URL paths may remain sensitive despite query redaction; private task traces must not be published indiscriminately.

Only documentation and ignored local audit evidence/build outputs changed. Nothing staged, committed, pushed, dispatched or deployed. Hosted isolation/Auth/privacy/email, actual restore, operational acceptance and Linux/Render gates remain outstanding. This security review does not advance a dependent phase or authorize deployment.

## Krishana physical page 127 investigation — 14 November 2026

[Stage timings, images, OCR comparisons and commands](batch4b1-tesseract-installation-2026-11-14.md#physical-page-127-follow-up--14-november-2026). Reproduced the full verifier's **source_unavailable** outcome: native English OCR of the sideways statement of changes in equity exceeds its **2.75-second per-page cap**. Page-127 text extraction/rasterization/PNG writing took **0.0010 / 0.0070 / 0.0545 seconds**; OCR consumed **2.7764 seconds wall / 2.6719 CPU**. The complete job used **10.5938 CPU seconds**, peak **173.81 MiB committed**, and cleaned up successfully. Memory, total CPU, outer parser deadline and queue saturation were not the observed limit. No competing IDF workload ran during diagnosis; other host activity was not exhaustively profiled.

A same-pixel-count 90-degree diagnostic correction completed in **1.8208 seconds** under the original per-page budget. It recovered the heading but still misread amounts and dates. The underlying 595×842 scan is low-resolution and sideways despite rotation metadata 0; its damaged hidden text misleadingly reports horizontal directions. No automatic rotation heuristic, page exclusion, numeric correction, increased limit or diagnostic evidence injection was promoted. Completing original unrotated OCR also failed its readability check. **The production timeout/reliable recovery is not resolved; Krishana remains unverified.** This is technical inability to establish financial completeness, not proof that the source lacks statements, audit or notes.

Focused regressions **113 passed, zero failed**, one existing warning, **48.54 s**; complete backend **375 passed, zero failed, four deliberate live skips**, one existing warning, **211.00 s**; Ruff passed. No pytest retries. Application code/settings and financial requirements are unchanged; original failures remain preserved. This finding does not explain historical Batch 4 deadlines or close hosted security/Auth/email, restore, operations, Linux or Render gates. **NOT READY — CRITICAL BLOCKERS REMAIN.** No staging, commit, push, dispatch, deployment, production database or credential changes.

## Batch 4B.1 native installation and recognition — 14 November 2026

[Exact package identities, checks and OCR results](batch4b1-tesseract-installation-2026-11-14.md): owner-approved local Tesseract **5.5.4-1**, English **4.1.0-3**, 49 verified package signatures/hashes; no admin, PATH, PowerShell policy or file-trust change. Actual English OCR and individual Krishana audit/date recovery succeed. A stricter OpenMP thread cap corrects the demonstrated native configuration issue; original deadlines stay unchanged. Financial-table errors and a remaining normal-selection timeout keep Krishana **unverified / source_unavailable**. Focused regressions **113 passed**, Ruff passed; final complete-suite result is in the linked report. R13 reliability/supported-scope work remains open; historical causes are not retrospectively assigned to OpenMP. Hosted credentials/Auth/privacy/email, restore, operations, Linux and Render gates remain outstanding. **NOT READY — CRITICAL BLOCKERS REMAIN.**

## Batch 4B safe native OCR preparation — 13 November 2026

[Batch 4B evidence](batch4b-safe-ocr-2026-11-13.md): native Tesseract dispatch is prepared inside the existing owned parser, without PowerShell policy/trust changes or weaker financial checks. No installed native engine/English data was found; actual recognition, accuracy and Krishana completeness remain blocked pending owner-approved installation. Visual inspection confirms the audit on physical 112 and signed date 11 May 2024 on physical 116; it is not machine-extracted evidence. Focused extraction/lifecycle suite: 208 passed; final contracts: 25 passed; complete backend: **370 passed, zero failed, four live skips**, Ruff passed. Final retained-parser check returns `source_unavailable`. These fixtures do not close English engine, Linux, Render or other production gates. Historical deadline causes remain open. No publication/deployment occurred.

## Batch 4A failure investigation — 13 November 2026

[Detailed evidence, six exact test IDs and outstanding causes](batch4a-failure-investigation-2026-11-13.md). Current alternate-runtime Windows backend: **345 passed, zero failed, four deliberate live skips**, focused **149 passed**, Ruff passed. Each historical failure passed individually before changes, with diagnostics, after changes and in final bounded-runner validation. Original November 12 result (**334 passed, six failed, four skipped**) and later repeated deadline remain historical failures; the owner confirms the empty original log has no separate copy. Successful retries do not establish a root cause or fix. No production/test timeout or original test was changed; the new diagnostic runner now has an outer per-case bound.

One separate confirmed defect was fixed: failed attempted OCR must not cause a financial-completeness rejection when recovery is unavailable. Krishana's retained PDF matches current official media bytes and has a visible audit opinion on page 112, but damaged extracted audit text plus execution-policy blocking prevents automated verification. It remains unverified, now correctly reported unavailable. English OCR did not run. Owner-approved signed execution and actual accuracy/application-path checks remain necessary; no policy or financial standard was weakened.

R13's current full-suite failure symptom did not recur; intermittent reliability and unresolved report scope remain **OPEN**. No other original blocker is closed by this batch. Hosted security/auth/email, backup/restore, continuous operational acceptance, Linux and Render gates remain outstanding. **NOT READY — CRITICAL BLOCKERS REMAIN.** No staging, commit, push, dispatch or deployment occurred.

## Batch 4 — non-Linux acceptance, 11 November 2026

**Public launch remains blocked.** [The Batch 4 report](batch4-non-linux-acceptance-2026-11-11.md) records current Windows tests, built-static/real-API fixture integration, graceful shutdown, advisory scans, retained-PDF checks, load evidence and the consolidated **R01–R14** matrix. Backend: 330 pass/4 deliberate skips plus 10 new acceptance passes; browser fixtures: 34; embedded database: 11; built integration: 9 scenario checks. Hosted Auth/RLS, real email, backup/restore and credential rotation remain unconfirmed; Linux/Render acceptance remains open. Historical failures below are preserved.

**Decision: still NO for public production launch.** Batch 1 closed the local backend regressions and scanned dependency findings. Batch 2 implements local runtime/resource controls and candidate packaging; representative Linux/Render, load, hosted security and operational acceptance remain open. Credential revocation/rotation is still unconfirmed. Passing local tests does not establish production readiness.

The requested filename is retained. Main audit checks ran on **27 October 2026**; supplemental checks and the original report were completed on **28 October 2026**. Earlier live evidence is dated separately. That original audit made no application-code, dependency, environment, schema or production-integration changes. Subsequent local implementation batches are documented below; none pushed, deployed or changed production data.

<!-- Later Chromium investigation is additive; preserve original Batch 2 evidence. -->

## Chromium startup diagnostics and Linux workflow preparation - 10 November 2026

Final ledger update, 11 November (tests executed 10 November): `.venv/Scripts/python.exe -m pytest tests/test_browser_diagnostics.py -q -rs --tb=short` passed **9/9**, 20.49 s, including two diagnostic success/cancellation cases added after full-suite collection (`.local/startup-diagnostics-final-2026-11-10.log`). Three fixed repetitions selecting `tests/test_runtime_controls.py::test_busy_real_browser_timeout_cancel_and_concurrency_cleanup` and `tests/test_rendering_ocr.py::test_dynamic_listing_uses_safe_fetcher_and_blocks_private_requests_and_writes` with `-q -rs --tb=short` passed **3/3 each**, 16.61 / 15.18 / 15.63 s (`.local/startup-original-cohort-{1,2,3}-2026-11-10.log`). No failed attempts or automatic retries; one existing Starlette warning per invocation. `npm.cmd --prefix web run build` passed TypeScript/Vite (1,971 modules, Vite 1.14 s), using process-only public fixtures `VITE_API_URL=https://api.example.test`, `VITE_SUPABASE_URL=https://fixture.supabase.co`, `VITE_SUPABASE_PUBLISHABLE_KEY=sb_publishable_fixture_only` (`.local/startup-frontend-build-2026-11-10.log`). This does not establish hosted frontend acceptance.

The final sandbox-probe correction and ledger write were interrupted on 10 November by an automatic approval-review usage limit, then resumed on 11 November. `scripts/check_linux_sandbox.py` now checks the actual Layer 1 Sandbox, PID/Network namespaces and Seccomp-BPF rows documented in [Chromium's status-page source](https://raw.githubusercontent.com/chromium/chromium/main/chrome/browser/resources/sandbox_internals/sandbox_internals.ts). Unknown or false status fails closed. The earlier draft incorrectly expected a Namespace sandbox Yes label. No Linux execution occurred; packaged-version compatibility remains pending.

**Startup cause remains unresolved; Linux acceptance remains open.** Rechecked launcher, renderer, process ownership, limits, preflight, regression tests and original Batch 2/3 logs. The historical startup failures are `test_busy_real_browser_timeout_cancel_and_concurrency_cleanup[False/True]` reaching `entered.wait()`'s ten-second deadline before a broker request, and the earlier dynamic-listing renderer deadline. Those traces cannot identify the stalled stage. The confirmed Windows asynchronous-termination correction below is retained unchanged. No timeout, sandbox, dependency or network-policy workaround was introduced.

Changed implementation: `scripts/render_official_page.mjs`, `src/tools/renderer.py`, new `src/runtime/browser_diagnostics.py`. Optional diagnostics separate Python worker creation, Node bootstrap, measured Playwright import, executable discovery, Chromium launch, context/broker/page creation, first navigation, context/browser closure, Node exit and Python process cleanup. The import now occurs after the config handshake so its duration is observable. At most 64 events contain generated correlation ID, PID, allowlisted stage/status and finite elapsed/observation milliseconds; never URLs, content, environment values or raw exceptions. Normal callers do not enable diagnostics. Graceful-cancellation diagnostic draining stays within the existing one-second grace budget; hard termination may leave an unfinished stage. Python cleanup timing excludes directory deletion, which is included in total render time. Node bootstrap is process uptime at script entry; discovery is registry lookup, not installation verification or the internal launch handshake.

New `scripts/check_browser_startup_cohort.py` records every finite attempt without retries. Two Windows cohorts each passed **20/20**, zero failures. Each starts fresh Node/Chromium/profile with fixture-brokered HTTP; OS/filesystem caches are not flushed. `.local/startup-cohort-2026-11-10-a.json` and `-b.json` retain individual events. Across 40 attempts:

| Stage | Minimum / median / maximum milliseconds |
|---|---|
| Python worker launch | 25.962 / 49.455 / 968.261 |
| Node bootstrap | 20.701 / 34.365 / 74.372 |
| Playwright import | 260.318 / 433.791 / 756.839 |
| Executable discovery | 0.035 / 0.064 / 0.184 |
| Chromium launch | 224.840 / 319.635 / 1602.029 |
| Context creation | 12.458 / 17.105 / 23.212 |
| Broker setup | 3.082 / 4.609 / 6.094 |
| Page creation | 131.470 / 146.731 / 235.127 |
| First navigation | 29.048 / 38.609 / 328.357 |
| Context closure | 9.252 / 13.792 / 60.249 |
| Browser closure | 206.315 / 293.392 / 2614.152 |
| Node exit wait | 14.930 / 20.322 / 42.970 |
| Python process cleanup | 0.182 / 0.387 / 2.699 |
| Total render | 1664.548 / 2119.718 / 5959.496 |

These timings do not reproduce or explain the historical stall and are not API startup, peak RAM or capacity measurements. No surviving prior process, shared profile/cache or concurrent installation write was demonstrated as a startup cause. The existing gate still holds capacity through cleanup; controlled two-browser tests preserve private profiles and unrelated stale files.

New `tests/test_browser_diagnostics.py` checks sanitization/bounds and injects discovery/launch hangs, context/page failures and unexpected Node exit into a private copy of the real launcher. Production launch/security options remain intact. Initial focused suite: **60 passed, 0 failed/skipped**, one existing warning, 69.73 s (`.local/startup-focused-2026-11-10.log`). Complete backend: **328 passed, 4 deliberate skips, 0 failed**, one warning, 222.48 s (`.local/startup-backend-2026-11-10.log`). Skips are three paid-provider tests and one hosted Auth/RLS test. Additional success/cancellation diagnostic checks were added after that full-suite collection and are recorded separately below. Historical failed cohorts remain unchanged.

Environment recheck: Docker/Podman/GitHub CLI absent; WSL not installed. Git has no HEAD or remote, project files remain untracked; no existing CI workflow was present. Repository identity/visibility, Actions policy and runner entitlement are unknown. `.local/startup-source-2026-11-10.json` records allowlisted changed-source hashes and interpreter versions, not a release commit.

Prepared `.github/workflows/idf-linux-validation.yml`, `scripts/run_linux_validation.sh`, `scripts/check_linux_runtime.py`, `scripts/check_linux_sandbox.py`: manual dispatch only, Ubuntu 24.04, contents-read permission, non-persistent checkout credential, 45-minute job, bounded disposable containers, no deployment/publishing/provider credentials. Existing production/verification Docker targets are unchanged; helpers mount read-only. Runtime network is disabled. UID 10001 and effective cgroup-v2 4 GiB/2 CPU/128 PID limits are asserted. Existing required parser/browser/English/Arabic/enabled-model probes run without bypassing failure. Evidence captures image identity/size, versions, artifact hashes, cgroup memory/peak/events, CPU/throttling, PIDs, aggregate RSS/VmSize/threads and tmpfs usage. A separate probe requires Chromium's own namespace and seccomp-BPF status. Two twenty-start cohorts and backend tests are included. These checks are **prepared, not executed on Linux**; configured caps are not measured capacity.

Installed Playwright `coreBundle.js` uses `detached: process.platform !== "win32"`; IDF monitors the Node session and kills its group. This is an observed Linux ownership mismatch requiring forced-termination investigation, not a demonstrated Windows startup cause. The Linux cohort checks new surviving Chrome/Chromium PIDs/start times and stops admission if found; it never kills unrelated host PIDs. Graceful shutdown passes alone cannot close this gate.

Automatic approval review rejected the first workflow write because it included artifact export to an unidentified repository. The accepted local draft has **no artifact upload**. Evidence stays in the runner's `evidence/` directory and is lost when an ephemeral runner is removed unless an authorized retention destination is added. Verify destination identity/visibility and authorize export before dispatch. Nothing has been uploaded or dispatched.

Commands executed: `node --check scripts/render_official_page.mjs`; `.venv/Scripts/ruff.exe check .`; `.venv/Scripts/python.exe -m scripts.check_browser_startup_cohort --count 20 --output .local/startup-cohort-2026-11-10-a.json` and then `-b.json`; `.venv/Scripts/python.exe -m pytest tests/test_browser_diagnostics.py tests/test_browser_lifecycle.py tests/test_runtime_controls.py tests/test_rendering_ocr.py -q -rs --tb=short --durations=10`; `.venv/Scripts/python.exe -m pytest -q -rs --tb=short --durations=10`. Pytest uses `IDF_BROWSER_RUNTIME_TESTS=1`, `IDF_RUN_LIVE_TESTS=0`, `IDF_RUN_LIVE_AUTH=0`. Git Bash `bash -n scripts/run_linux_validation.sh`, Python compilation and YAML manual-trigger/read-only-permission assertions passed; these do not execute CI or Docker.

Still pending: Linux execution and forced-descendant containment, Arabic V8/WASM at 768 MiB, independent cold/warm ONNX measurements, exhaustion/load/capacity, clean-repeat image inventories, immutable base/model provenance, actual SBOM/image scan, API startup/readiness and Supabase outage acceptance, isolated built-frontend acceptance and Render sandbox/SIGTERM behavior. No Linux measurements exist. No production settings/data, dependencies, process limits or Windows Job Object code changed. Local-only edits; no staging, commit, push or deployment.

## Chromium lifecycle investigation - 5 November 2026
<!-- The process-exit follow-up immediately below supersedes the cancellation-cause uncertainty; older failures remain evidence. -->

### Cancellation process-exit correction - 5 November 2026

**Confirmed cleanup defect corrected:** Windows Job Object `ActiveProcesses == 0` did not mean all owned processes had finished asynchronous termination. In three correlated forced-cancellation attempts, `OwnedProcess.stop()` returned while synchronization handles for several owned Chromium descendants still returned **WAIT_TIMEOUT (258)**. Profile deletion then produced **WinError 32** in the same attempts. Waiting for the Node leader and zero job accounting had allowed deletion too early. This is stronger evidence than the earlier uncorrelated lock observations; no antivirus or shared-profile explanation is required for this reproduced mechanism. The exact holder of each file was not independently mapped.

For example, pre-fix handle trace iteration 0 recorded stop completion at 2.344 s with five owned handles unsignaled; at 2.359 s the profile's `Default/Cache/No_Vary_Search/journal.baj` was locked while those same handles were still unsignaled. Other profile extension databases remained locked during subsequent retries. The job had already reached zero accounting in the existing stop loop. Microsoft documents asynchronous process termination and the need to wait on process handles; job termination applies that termination operation to its processes. See [TerminateProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess), [TerminateJobObject](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-terminatejobobject), and the [nested-job process list](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_process_id_list).

`src/runtime/processes.py` now retains SYNCHRONIZE handles for the bounded job process list **before** requesting termination. `WindowsJob.empty()` requires both zero job accounting and signaled retained process handles. Nonblocking waits run inside the existing five-second stop deadline; handles close with the job. The fixed list bound is 64, matching the existing active-process limit, including nested-job processes. Incomplete enumeration, unexpected access/wait errors and deadline exhaustion fail closed; termination is still attempted if enumeration fails. No resource, graceful-close or filesystem-retry timeout was increased. Process termination still targets only the owned Job Object, never an unrelated PID. Linux behavior is unchanged.

`tests/test_browser_lifecycle.py` adds a deterministic accounting-zero/unsignaled-handle regression, failed-wait and handle-close checks, plus six real forced Chromium cancellations that require profile deletion to succeed without even a transient sharing violation. The deterministic test was first run with the saved old `empty()` method substituted **only in the test process** and failed as expected; no working source was reverted. These checks supplement the earlier startup/concurrency/stale-profile tests.

| New investigation / check | Exact result | Local evidence |
|---|---|---|
| Six ordinary instrumented cancellations, pre-fix | 6 cancelled cleanly; 0 sharing errors; stop 0.234-0.359 s | `cancellation-trace-1793899249186834700/events.json` and per-attempt browser logs |
| Six forced-close-fallback attempts, pre-fix | 6 eventually cleaned; **20 transient sharing errors** across the attempts; stop 1.046-1.094 s | `cancellation-trace-1793899345823724000/events.json` |
| Three forced attempts with owned synchronization handles, pre-fix | All 3 stops returned with unsignaled owned descendants; **7 sharing errors**; eventual cancellation cleanup passed | `cancellation-trace-1793899486661057900/events.json` |
| Deterministic regression against old accounting-only method | **1 failed**, as expected; 1 warning, 1.39 s | `cancellation-old-accounting-regression.log` |
| Focused browser/lifecycle/runtime suite after fix | **53 passed, 0 failed, 0 skipped**, 1 warning, 58.67 s; all six forced-cancel regressions had zero profile sharing errors | `cancellation-exit-focused-1.log` |
| Same three handle-correlated forced attempts, after fix | 3 clean cancellations; **0 sharing errors**, all retained diagnostic handles signaled at stop completion; stop 1.282-1.375 s within the unchanged budget | `cancellation-trace-1793899856406479000/events.json` |
| Original cancellation test, five fixed individual repetitions | **1 passed each**, no failures/skips; 3.15 / 2.92 / 3.14 / 2.54 / 2.69 s, one existing warning per run | `cancellation-exit-repeat-1.log` through `cancellation-exit-repeat-5.log` |
| Whole-repository Ruff | Passed, exit 0 | `cancellation-exit-ruff.log` |
| Full backend after process-exit correction | **321 passed, 0 failed, 4 skipped**, 1 warning, 187.79 s | `cancellation-exit-backend.log` |
| Existing real offline runtime smoke, Windows | Passed, exit 0: synthetic PDF/navigation, malformed rejection, Chromium fixture broker, English OCR, Arabic engine, cached embeddings | `cancellation-exit-runtime-smoke.log` |

All diagnostics are finite real local Chromium with fixture HTTP; forced cases deliberately withhold graceful close to exercise the fallback, keeping existing memory/CPU/deadline controls. The diagnostic never stops unrelated processes. Exact command sequence: `.venv/Scripts/python.exe .local/cancellation_trace.py`, then the same command with `--force`, `--force --handles`, and a post-fix `--force --handles` run. The first two modes run six attempts; handle modes run three. The focused command is `.venv/Scripts/python.exe -m pytest tests/test_browser_lifecycle.py tests/test_runtime_controls.py tests/test_rendering_ocr.py -q -rs --tb=short --durations=10`; individual repetitions use `tests/test_runtime_controls.py::test_busy_real_browser_timeout_cancel_and_concurrency_cleanup[True] -q -rs --tb=short`. All backend test runs set `IDF_BROWSER_RUNTIME_TESTS=1`, `IDF_RUN_LIVE_TESTS=0`, `IDF_RUN_LIVE_AUTH=0`. No automatic retry loop conceals a failed result.

Current modified implementation files are only `src/runtime/processes.py` and `tests/test_browser_lifecycle.py`; the earlier Node/renderer correction is retained. Existing evaluation, verification, TODO and architecture/flow/decision/guardrail docs are updated. Diagnostic scripts and traces remain ignored under `.local/`. No dependency, Docker, production integration/configuration, frontend or database change occurred. The pre-broker startup stall remains a separate unresolved observation. These measured Windows checks fix and validate the reproduced premature-deletion mechanism; they do not establish universal stress reliability or Linux/Render acceptance. All historical failures below remain intact.

Full backend command was `.venv/Scripts/python.exe -m pytest -q -rs --tb=short --durations=10`; Ruff was `.venv/Scripts/ruff.exe check .`. The four skips are the same three opt-in paid-provider tests and one hosted Auth/RLS test. Frontend source/build inputs were unchanged, so the earlier 34-pass frontend browser suite and passing production build were not unnecessarily repeated for this Windows process-wait correction. No test assertions were weakened and no failed run was discarded. Git remains untracked/unstaged; no commit, push or deployment occurred.

The final shared-worker capability command was `.venv/Scripts/python.exe -m scripts.check_production_runtime --embeddings`. It passed on `win32` with `non_root_linux=false`, using real local binaries and cached assets with synthetic input. It checks engine execution and cleanup rather than Arabic financial accuracy or Linux resource fit. This follow-up installed no software, changed no host security setting, and contacted no paid discovery provider or production database.

### Earlier lifecycle investigation and historical results

**Earlier partial correction, reliability gate remained open.** This follow-up fixed a confirmed success/shutdown ordering defect, but post-change cancellation cleanup still failed. It did not establish that Windows browser reliability was resolved, and no Linux browser validation ran. The subsequent process-exit correction above addresses the reproduced cancellation gap.

### Confirmed findings and limits

The exact three Batch 3 failures were:

1. `tests/test_runtime_controls.py::test_busy_real_browser_timeout_cancel_and_concurrency_cleanup[False]`: `entered.wait()` exceeded ten seconds before the first broker request.
2. The same test with `[True]`: `owned_directory` exhausted its bounded cleanup retries and raised `ProviderError('runtime_busy', 'Worker files could not be cleaned up.')` during cancellation.
3. `tests/test_rendering_ocr.py::test_dynamic_listing_uses_safe_fetcher_and_blocks_private_requests_and_writes`: the same cleanup error. The older Batch 2 instance instead reached the overall renderer deadline.

Each call already creates a private `TemporaryDirectory('idf-browser-...')`, and installed Playwright 1.64.0 creates a distinct `playwright_chromiumdev_profile-*` under the worker's own TMPDIR. The shared browser gate is held until cleanup completes. No profile reuse or shared-profile cause was found. Tests now exercise two simultaneously admitted browsers and preserve an unrelated stale profile without reusing or deleting it.

The confirmed application defect was **result emission before browser closure**: Node wrote its HTML result and only then entered `finally { browser.close() }`; Python returned on that message and immediately called `OwnedProcess.stop()`, which killed the job/process tree. Thus a successful request raced Playwright's own shutdown and profile cleanup. The baseline diagnostic recorded Node still running at every stop, including successful rendering, and forced exit code 1. Cancellation also immediately killed the tree without offering Playwright a normal close.

The baseline lock diagnostic identified **WinError 32 sharing violations** inside separate profile directories: `Default/Cache/No_Vary_Search/journal.baj`, `Default/Extension State/000003.log`, `Default/Extension Rules/000003.log`, `Default/Extension State/LOCK` and `Default/Extension Scripts/000003.log`. Windows Restart Manager returned no registered owner by the time each locked file was queried. This establishes the file locations and transient locks, **not** the owner of the surviving lock. Antivirus, delayed kernel I/O and host contention are unconfirmed hypotheses. No process outside the owned tree was stopped or changed.

After the change, one instrumented cohort showed successful rendering exit code 0 after Playwright's logged browser exit/profile cleanup, and every sampled owned process handle returned `WAIT_OBJECT_0` after cleanup. Cancellation closed Chromium in roughly 0.4 seconds in that cohort. That observation does not explain the other, failing cohorts. No surviving prior browser was demonstrated to cause startup stalls. The initial pre-broker stall remains unresolved; the original ten-second fixture deadline and twenty-five-second production deadline are unchanged.

### Targeted implementation

- `scripts/render_official_page.mjs`: explicit context/browser close, shared close promise, parent close-message handling (including a close received during launch), launch inside `try/finally`, and result emission only after successful closure. Remove unconditional `process.exit(0)` that masked errors from the try block. Keep the broker, request limits, blocked service workers/WebSockets and Linux `chromiumSandbox` setting.
- `src/tools/renderer.py`: wait for successful Node exit before returning HTML; on cancellation/failure send the close request, then retain mandatory owned-tree stop/join. All HTTP still goes through the existing SafeFetcher broker.
- `src/runtime/processes.py`: optional graceful-close callback gets at most one second **inside the existing five-second cleanup budget**; hard termination remains the fallback. Keep Linux resource monitoring active during that interval. Parser/model callers retain immediate-stop behavior; CPU/memory/time limits and filesystem cleanup retry limits are unchanged.
- `tests/test_browser_lifecycle.py`: real concurrent isolated profiles across three iterations, normal exit/profile removal before result acceptance, stale-directory preservation, cancellation before the first broker request and during process creation, controlled startup timeout/failure, and forced cleanup of an unresponsive graceful-close callback. Startup fault injection uses a real owned Python worker; it is not a real Chromium startup-fault reproduction. Existing real busy-browser timeout/cancellation and SafeFetcher-broker tests remain unchanged.

Documentation updated: this evaluation, `docs/VERIFICATION.md`, `docs/TODO.md`, `docs/ARCHITECTURE.md`, `docs/FLOW.md`, `docs/DECISIONS.md`, `docs/GUARDRAILS.md`. Ignored `.local/` retains baseline implementation copies, diagnostic scripts and all logs. No dependency, lockfile, Dockerfile, production configuration, schema or frontend-source edit was made.

### Run ledger (no automatic retries)

All backend runs explicitly set `IDF_BROWSER_RUNTIME_TESTS=1`, `IDF_RUN_LIVE_TESTS=0`, `IDF_RUN_LIVE_AUTH=0`. Real Chromium uses fixture HTTP. A single Starlette/httpx deprecation warning appears in collections importing the runtime-control fixtures.

| Run | Result | Local evidence |
|---|---|---|
| Baseline lock-owner diagnostic, before edits | 3 passed, 1 warning, 28.77 s; transient locks observed | `chromium-lock-baseline.log`, `chromium-lock-owners.json` |
| First post-change browser/lifecycle cohort | **9 passed, 3 failed**, 1 warning, 130.64 s | `chromium-fix-focused-1.log` |
| Instrumented post-change cohort | 3 passed, 1 warning, 17.36 s; sampled descendant handles signaled, no lock events in this run | `chromium-lock-after-close.log`, `chromium-lock-owners-after-close.json`, `chromium-playwright-lifecycle.log` |
| Original timeout case individually | 1 passed, 1 warning, 12.04 s | `chromium-fix-individual-0.log` |
| Original cancellation case individually | 1 passed, 1 warning, 2.63 s | `chromium-fix-individual-1.log` |
| Original dynamic-listing case individually | 1 passed, 2.27 s | `chromium-fix-individual-2.log` |
| Repeated original cohort 1 | 3 passed, 1 warning, 14.97 s | `chromium-fix-repeat-1.log` |
| Repeated original cohort 2 | 3 passed, 1 warning, 16.53 s | `chromium-fix-repeat-2.log` |
| Repeated original cohort 3 | **2 passed, 1 failed**, 1 warning, 41.01 s; cancellation profile cleanup failed | `chromium-fix-repeat-3.log` |
| Complete backend browser/lifecycle/runtime collection | **46 passed, 0 failed, 0 skipped**, 1 warning, 42.53 s | `chromium-fix-browser-suite.log` |
| Ruff, whole repository | Passed, exit 0 | `chromium-fix-ruff.log` |
| Complete backend suite | **314 passed, 0 failed, 4 skipped**, 1 warning, 158.80 s | `chromium-fix-backend.log` |
| Complete frontend browser suite | **34 passed, 0 failed, 0 skipped**, 1.5 min; desktop/mobile Chromium, mocked Auth/API, retries disabled | `chromium-fix-web-browser.log` |
| Production-mode frontend build | Passed, exit 0; 1,971 modules, Vite build 1.15 s | `chromium-fix-frontend-build.log` |

First post-change failures were simultaneous-profile iteration `[0]` (cleanup exhausted), original busy timeout `[False]` (post-cleanup process/directory assertion failed), and dynamic-listing cleanup exhausted. The assertion in the timeout case combined process death and directory absence, so its log alone does not prove a surviving process. These failures and the repeated cancellation failure remain valid evidence; later passes cannot erase them. Native diagnostic logs are fixture-only and remain local; production error responses stay generic.

Commands: `.venv/Scripts/python.exe .local/chromium_lock_diagnostic.py` for each explicitly recorded diagnostic; `.venv/Scripts/python.exe -m pytest <node-id> -q -rs --tb=short` for each individual and each fixed repeated cohort. The initial post-change collection was `tests/test_browser_lifecycle.py tests/test_runtime_controls.py::test_busy_real_browser_timeout_cancel_and_concurrency_cleanup tests/test_rendering_ocr.py -q -rs --tb=short --durations=10`. The complete browser/runtime collection substituted the whole `tests/test_runtime_controls.py` file. Full backend command: `.venv/Scripts/python.exe -m pytest -q -rs --tb=short --durations=10`; Ruff: `.venv/Scripts/ruff.exe check .`; JavaScript syntax: `node --check scripts/render_official_page.mjs` (passed). The four full-suite skips are three paid-provider cases and one hosted Auth/RLS case. No staging, commits, pushes, deployments, production-data operations or system-software installation occurred.

Frontend commands were `npm.cmd --prefix web test` and `npm.cmd --prefix web run build`, run sequentially after backend timing tests. Process-local Vite variables explicitly used the local fixture API origin and mocked Supabase configuration; no populated environment file or production setting was edited. This is a production-mode compilation, not built-frontend/hosted integration acceptance. Frontend output includes non-fatal NO_COLOR/FORCE_COLOR warnings. All seven edited Markdown documents passed a balanced-fence check (not a rendering test). The prior 85-file manifest shows exactly the three intended existing implementation files changed, plus the new lifecycle test file outside that prior manifest; Git's index remains empty.

**Completion boundary:** the confirmed success/shutdown race is corrected and the requested checks are recorded. The broader reliability objective remains incomplete because post-change cancellation cleanup still failed in a repeated cohort. Do not infer that the unidentified lock holder, cold startup stalls or Linux behavior are fixed. Further work needs a failing run correlated with OS lock/process and startup-stage evidence; no unmeasured timeout, privilege, sandbox or resource-limit adjustment is justified.

## Batch 2 production runtime and resource controls
<!-- Batch 3 is additive; retain all dated Batch 2 failures/results below. -->

Additional 5 November local results: existing offline runtime smoke passed on Windows; frozen Python development scan reports **63 dependencies, zero skipped/findings**, alongside the 56-dependency runtime scan. Neither is Linux acceptance.

**5 November Batch 3 update:** preparation only; Linux gates remain open because Docker/Podman are absent, WSL is not installed and no controlled Linux runner was identified. New Windows focused checks: **56 passed, 3 failed, 1 skipped**; diagnostic browser retry **3 passed**, with confirmed transient WinError 32 profile-file locks and unresolved startup/cleanup reliability. Runtime Python and both npm scans report zero findings; no image exists to scan. Required capability policy and the proposed Render/Linux handoff are documented without runtime changes. See [full Batch 3 evidence](linux-deployment-plan-2026-11-04.md#batch-3-preparation-and-local-evidence---5-november-2026). These results do not supersede or erase the historical failures below.

Implementation began **30 October 2026**; the Windows ownership fix is dated **2 November**, and the final delivery-route review **4 November 2026**. The repository has no committed baseline: relevant files were compared with saved copies in `.local/batch2-baseline-2026-10-30/`. All changes remain local. Actual environment: Windows, Python 3.12.13, Node 24.16.0, UV 0.11.23; unchanged locks specify PyMuPDF 1.28.2, Playwright 1.64.0 and FastEmbed 0.9.1. No dependencies were added or upgraded in this batch.

### Controls implemented and reasons

| Boundary | Implemented defaults and behavior |
|---|---|
| Production packaging/startup | Candidate Docker runtime installs frozen Python dependencies including embeddings, locked npm browser/OCR dependencies, full Chromium/Linux libraries, English Tesseract, SHA-256-checked Arabic data and the existing model. A non-root user runs under `tini`; the production stage is the default. `.dockerignore` allowlists build inputs. `scripts/start_production.py` forces production validation and one Uvicorn worker, concurrency/backlog 64, keepalive 5 s and graceful shutdown 20 s. No migrations run at startup. |
| Search admission | Four executing tasks plus eight waiting/reserved tasks globally, existing five active tasks/user, 20 admitted searches/user/hour and 120 globally/hour. History creation and queue waiting share a 10 s admission deadline; each history operation has a 5 s bound. Saturation/allowance exhaustion returns 429 plus Retry-After; history timeout/stopping returns 503. Expired queued work terminates without calling the agent. Failed admitted requests still consume allowance. |
| External providers | Shared Exa/Groq allowance: four concurrent attempts, 60/minute and 600/hour. No waiting queue. Failed/cancelled attempts count. Existing per-task limits, retry count, HTTP deadlines and financial verification remain in force. These are attempt limits, not a monetary billing cap. |
| PDF verification | Two concurrent workers, 90 s wall deadline, 768 MiB memory and 60 CPU seconds per tree; no waiting queue. Retained raw extracted text is capped at 8 million characters before existing evidence selection. Existing byte/page/per-page/final-text and identity/financial/provenance checks remain. Workers return bounded JSON evidence and physical-page navigation; they cannot mutate the catalogue. Resource/native-memory failures are availability failures, not trusted content rejection or quarantine. |
| Browser | One concurrent tree, 25 s wall deadline, 1024 MiB and 30 CPU seconds. At most 40 broker requests, four fetches in flight and 8 MiB aggregate resource bytes; rendered HTML remains size-bounded. Existing SafeFetcher DNS/IP/redirect checks govern requests. Linux Chromium sandbox is explicitly enabled. |
| Optional metadata model | One concurrent offline worker, 20 s wall deadline, 1536 MiB and 15 CPU seconds. No model downloads during searches. Build/provisioning is explicit. One-shot loading removes persistent native worker threads but may add latency; no performance improvement is claimed. Two real cached-model samples retained exactly equal finite 384-dimensional vectors. |
| Process/file ownership | Private temporary directory and stripped environment per worker, with no server provider keys or ambient proxies. Windows Job Objects bound descendants; Linux sessions have aggregate RSS/CPU monitoring every 100 ms and parser/model hard RLIMIT_AS/CPU limits. Stop kills descendants even after the leader exits, joins within 5 s and removes private files; Windows lock release gets up to 2 s of retries. Repeated cancellation cannot detach cleanup. Cleanup failure marks the gate unhealthy and readiness fails. Linux monitoring is a backstop, not a substitute for container cgroups. |
| PDF delivery | Two concurrent deliveries; the 40 s deadline and capacity cover authentication, safe fetch, signature/hash verification and response sending. Disconnect cancels and joins serving. Overload/deadline before headers yields a generic 503 with Retry-After; a started response cannot be falsely replaced with a successful PDF. No shared delivery-byte cache or integrity shortcut. |
| Health/readiness | `/api/live` is provider-independent liveness. `/api/health` retains its existing UI compatibility/configured booleans and is explicitly not readiness. `/api/ready` returns only ready/not_ready, HTTP 200/503 and no-store. It checks local startup/cleanup health and bounded Auth settings/catalogue schema access (no user rows), with a 2 s deadline, 15 s cache and one probe at a time. Temporary Exa/Groq/issuer outages and admission saturation do not mark the process dead. Essential configuration and actual offline capabilities must pass before production lifespan starts revalidation. |

The API, discovery and revalidation use the same fetcher resource gates; Exa/Groq share one provider budget. These controls are **process-local** and reset on restart. Multiple workers/instances remain unsupported without shared quota enforcement and durable task routing. An interrupted remote history write can have an ambiguous outcome; this batch does not provide durable task recovery.

### Failures investigated, rather than hidden

The initial Windows Chromium cleanup runs produced **1 failed, 24 passed, 1 skipped** and **1 failed, 49 passed, 1 skipped** because profile locks outlived direct-process termination. Cleanup now waits for the Job Object to become empty and retries only the owned directory for a finite interval. An initial Ruff F811 fixture-import conflict was corrected. The first offline runtime fixture had only 12 pages and correctly failed the existing minimum-page verification; the synthetic fixture was expanded to 27 pages without changing acceptance policy.

Pressure probes on 30/31 October and 2 November timed out; closing stdin, catching MemoryError and changing stdout did not fix them. A finite 256 MiB allocation unexpectedly exited successfully under a nominal 128 MiB limit. This exposed a Windows launcher/assignment race: an interpreter could start before its launcher joined the Job Object. The fix creates workers suspended, assigns limits, then resumes their initial thread. Formal pressure regressions deliberately delay assignment to exercise this gap. Final real probes rejected memory allocation (exit 77, 0.281 s) and terminated CPU work (exit 3221225540, 1.250 s); cleanup completed and a subsequent process inspection found no matching probe descendants. These are Windows results. See Microsoft's [suspended creation contract](https://learn.microsoft.com/en-us/windows/desktop/ProcThread/process-creation-flags) and [Job Object limit semantics](https://learn.microsoft.com/en-us/windows/win32/api/winnt/ns-winnt-jobobject_basic_limit_information).

After that fix, focused tests initially had **1 failed, 54 passed, 1 skipped** (43.42 s). The browser failure reproduced alone (**1 failed**, 13.57 s): its artificial 2 s wall deadline expired before the fixture page was reached. That test now allows 10 s including real contained Chromium startup and always joins its task; production's 25 s limit is unchanged. The final focused run below passed. All failed-run logs remain under `.local/batch2-*`; passing later checks do not erase them.

Final route review on 4 November reproduced a delivery-admission bypass: compact UUIDs, UUID URNs and braced UUIDs are accepted by FastAPI but did not match the middleware's canonical-only pattern. The new real-route test initially produced **3 failed, 1 passed** (4.07 s), with saturated requests incorrectly returning 200. The middleware now matches the complete route ID segment and leaves UUID validation/authentication in the existing route. All accepted spellings must share the same delivery capacity. Evidence: `.local/batch2-delivery-alias-reproduction-2026-11-04.log`; final results below.

The 4 November focused run after that fix produced **56 passed, 3 failed, 1 skipped**, 68.25 s. All four UUID cases passed; the two busy-browser tests never reached their fixture page, and the existing real-browser broker test reached its unchanged 25 s wall limit. No runtime limit was raised. A bounded real-browser diagnostic then passed in **3.438 s**, with the first broker request at **1.969 s**; the three failed tests reran **unchanged: 3 passed**, 19.55 s. Host resources were constrained during inspection, but the underlying cause is **not established**. Keep intermittent Windows Chromium startup as a local reliability uncertainty; a later passing run does not erase these failures. Logs: `batch2-focused-final-2026-11-04.log`, `batch2-browser-diagnostic-2026-11-04.log`, `batch2-browser-recheck-2026-11-04.log` under `.local/`.

The first 4 November complete run produced **305 passed, 1 failed, 4 skipped**, 199.03 s. All browser tests passed in that run. The legal-name-resolution correctness test failed again alone (**1 failed**, 8.82 s). Its diagnostic captured the second real parser verification cancelled at the shared mock-controller fixture's **5 s** deadline (5.032 s observed), after the official page correctly resolved the legal name. An otherwise identical run completed both verifications in 4.610 s. Only this real-worker fixture now uses a finite **15 s** budget; all company, initial rejection, final verification and official-page assertions remain. Production's 120 s agent budget and parser limits are unchanged. Logs: `batch2-backend-complete-2026-11-04.log`, `batch2-name-resolution-reproduction-2026-11-04.log`, and both `batch2-name-resolution-diagnostic*2026-11-04.log` files. Final post-correction checks follow below.

### Validation and exact results

All pytest runs below use `.venv/Scripts/python.exe -m pytest`, with `IDF_RUN_LIVE_TESTS=0`, `IDF_RUN_LIVE_AUTH=0`, `IDF_BROWSER_RUNTIME_TESTS=1`. The complete collection deliberately skips three paid-provider discovery tests and one hosted Auth/RLS write test. Actual local Chromium runs with synthetic/fixture HTTP. No mocked result is counted as production acceptance.

| Check / command suffix | Actual result | Evidence under `.local/` |
|---|---|---|
| `tests/test_runtime_controls.py tests/test_rendering_ocr.py tests/test_models.py tests/test_api.py -q -rs --tb=short` | 4 November: **56 passed, 3 browser failures, 1 skipped**, 68.25 s; failed tests reran unchanged: **3 passed**, 19.55 s. Earlier 2 November: 55 passed, 1 skipped | `batch2-focused-final-2026-11-04.log`; `batch2-browser-recheck-2026-11-04.log` |
| `tests/test_reliability.py tests/test_runtime_controls.py::test_delivery_gate_covers_all_accepted_uuid_spellings -q -rs --tb=short` | **18 passed, 0 skipped, 0 failed**, 15.41 s, 4 November after fixture timing correction | `batch2-reliability-delivery-final-2026-11-04.log` |
| Full collection: `-q -rs --tb=short` | **306 passed, 4 skipped, 0 failed, 0 deselected**, 193.45 s, 4 November after final fixture correction. Earlier passing runs: 302/4 on 2 November and 300/4 on 30 October | `batch2-backend-final-2026-11-04.log`; earlier passing and failed logs retained |
| `tests/test_pdf_retrieval.py tests/test_tools.py tests/test_international.py tests/test_first_search.py tests/test_memory.py -q -rs --tb=short` | **99 passed, 0 skipped, 0 failed**, 76.15 s, 2 November after Windows ownership fix; also included in the complete collection | `batch2-security-fetch-cache-2026-11-02.log` |
| `.venv/Scripts/python.exe -m ruff check src tests scripts` | **Passed**, 4 November after final test edit | `batch2-ruff-final-2026-11-04.log` |
| `npm.cmd --prefix web run build` | **Passed**, 30 October; TypeScript/Vite, 1,971 modules, 1.40 s. On 4 November, none of 18 inspected frontend source/config/package inputs had modification times newer than this build | `batch2-frontend-build-2026-10-30.log`; no frontend edits in Batch 2 |
| `uv lock --check --offline`; `uv pip check` | **Passed**; **63 packages compatible**, 30 October | Unchanged dependency declarations/lock; no fresh image advisory scan |
| `.venv/Scripts/python.exe -m scripts.check_production_runtime --embeddings` | **Passed on win32**, 2 November: synthetic PDF/navigation, malformed rejection, actual Chromium broker, English OCR, Arabic engine and offline embedding | `batch2-windows-runtime-2026-11-02.log` |
| Same command with `--require-linux --embeddings` | **Expected failure on win32**, 30 October. Confirms platform rejection only | `batch2-linux-gate-2026-10-30.log` |
| Actual resource probes and two offline embedding comparisons | **Passed**, 2 November; max vector absolute difference **0.0** | `batch2-resource-final-2026-11-02.log` |
| Linux/Render image, sandbox, cgroups, pressure/load, deployment boot and SIGTERM | **Not run / pending** | No Docker executable; WSL reports not installed (rechecked 4 November) |

One existing Starlette/httpx deprecation warning remains in pytest. New tests cover queue expiry/saturation, cancelled/history admission, sustained/shared quotas, actual process descendants and cleanup, parser cancellation/timeout/evidence equivalence, real browser busy-loop cancellation/timeout, model saturation, Windows startup pressure, delivery disconnect/slow-send/deadline and readiness/configuration semantics. The UI browser suite, hosted database tests, delivered email and live provider acceptance were not rerun. OCR engine execution on a synthetic sample does not establish Arabic financial-table accuracy.

### Linux/Render status and remaining actions

**R03/R07 remain open.** [RENDER.md](../RENDER.md) gives reproducible production/verification image builds and offline runs with explicit cgroup limits. The candidate image has never been built here. Validate version-tag availability, Linux wheels/native libraries, writable owned directories, non-root Chromium sandbox support and startup health on the intended platform. Resolve reviewed immutable base digests and model/OS artifact revisions, then scan the actual image/OS/browser. Python/npm locks alone do not freeze the whole image.

Linux Node/WASM OCR inherits the parser's hard 768 MiB address-space ceiling; V8 reservations may prevent startup. ONNX/thread/runtime fit also needs measurement. These are unresolved deployment risks, not tested failures or permission to remove limits. An earlier proposed unlimited-address-space exception was rejected by automatic approval review and was **not applied**. The current preflight must fail closed if required assets cannot execute. Windows tests cannot establish Linux behavior.

**R06/R09 local implementation is complete; production acceptance remains open.** Run representative multi-account load, measure peak RSS/CPU/tmp storage and provider usage, choose a finite Render capacity envelope, and verify health routing/recovery/alerts. Render's failed readiness checks can eventually restart a service; assess critical Auth/catalogue outages without treating Exa/Groq/issuer outages as death. One API instance is required. Test actual graceful shutdown, interrupted-task UX, restore and rollback; in-memory quotas/tasks are not durable.

Other blockers remain: R01 historical credential revocation/rotation; R04/R05 domains/CORS/SMTP/Auth redirects and controlled-inbox acceptance; R08 hosted migration/RLS/two-account checks; R10 reviewed release baseline, backup/restore/restart; R13 supported issuer/language cohort and measured fresh/warm/delivery acceptance. No production settings/data, credentials, schemas or integrations were changed. Nothing was pushed or deployed.

### Files changed in Batch 2

Verified against the saved local baseline on 4 November: **23 modified + 15 added = 38 files**. The exact machine-readable inventory is `.local/batch2-change-inventory-2026-11-04.json`. A static check of added links in all eight affected documentation files found **9 local links/anchors valid, 0 errors**; this does not validate rendered Mermaid or runtime behavior.

- New packaging: `Dockerfile`, `.dockerignore`.
- New runtime: `src/runtime/__init__.py`, `limits.py`, `processes.py`, `parser.py`, `pdf_worker.py`, `embedding_worker.py`, `preflight.py`, `probe_worker.py`.
- New API/scripts/tests: `src/api/delivery.py`, `src/api/readiness.py`, `scripts/start_production.py`, `scripts/check_production_runtime.py`, `tests/test_runtime_controls.py`.
- Modified implementation/tests: `.env.example`, `src/config/settings.py`, `src/agent/factory.py`, `src/api/main.py`, `src/api/tasks.py`, `src/models/embeddings.py`, `src/models/groq.py`, `src/tools/diagnostics.py`, `src/tools/exa.py`, `src/tools/renderer.py`, `src/tools/verifier.py`, `scripts/check_embeddings.py`, `scripts/render_official_page.mjs`, `tests/test_models.py`, `tests/test_reliability.py`.
- Modified documentation: this evaluation, `docs/TODO.md`, `docs/VERIFICATION.md`, `docs/GUARDRAILS.md`, `docs/DECISIONS.md`, `docs/ARCHITECTURE.md`, `docs/FLOW.md`, `docs/RENDER.md`.

Local logs, probes and baseline copies are ignored evidence artifacts, not deployment inputs. The following Batch 1 and original audit sections retain their dates; Batch 2 supersedes their implementation-gap statements where noted.

## Release blocker batch 1

**Completed 29 October 2026.** This implementation follow-up supersedes the original R02/R11 local findings and test/scan results below; the original audit measurements remain dated evidence. Work stayed local. No secrets, environment files, database data, production integrations, Git remotes or deployments changed. The local virtual environment was synchronized to the updated lock.

### Dependency remediation and applicability

| Package / locked before → after | Dependency path and applicability assessment | Action / compatibility |
|---|---|---|
| certifi **2026.7.22 → 2026.10.19** | HTTPX/Requests → certifi; IDF Auth/catalogue HTTPX clients use this trust bundle. The compromised-CA trust is reachable; exploitation requires an on-path attacker and compromised intermediate key. No IDF compromise was demonstrated. Baseline had two records for the same returned advisory ID. | Enforce `certifi>=2026.10.19` via UV constraint and lock the patched version. Upstream removes affected trust; normal TLS verification remains enabled. [Reviewed advisory](https://github.com/advisories/GHSA-6q48-6c7w-9gw2). |
| Filelock **4.1.1 → 4.2.1** | **Main runtime:** tldextract → Filelock. Optional path: FastEmbed → HuggingFace Hub → Filelock. Tldextract uses native `FileLock`; Hub's `WeakFileLock` can fall back to `SoftFileLock`. Six reported records involve soft-lock/shared-filesystem attacks or unused SQLite read/write-lock APIs. Platform details below. | Compatible security patch and `filelock>=4.2.1` floor. Do not dismiss all findings as optional or Windows-inapplicable; fallback/deployment filesystem conditions are not universally known. [Security release](https://github.com/tox-dev/filelock/releases/tag/4.2.1). |
| Pillow **12.3.0 → 13.0.0** | Optional FastEmbed → Pillow. IDF calls `TextEmbedding`; inspected source does not call PIL image codecs/filters/fonts/Arrow/PDF append/save. PDF parsing/rendering uses PyMuPDF and native/Node OCR, not Pillow's PDF append parser. No attacker-controlled path to the 39 reported Pillow records was established. Imports of image support alone do not execute decoding. | Upgrade rather than retain affected installed code on a reachability assumption; enforce `pillow>=13.0.0`. Most image findings are cross-platform; native WMF/EMF is Windows-specific and bundled OpenJPEG findings depend on the wheel's library. [Pillow 13 security fixes](https://pillow.readthedocs.io/en/stable/releasenotes/13.0.0.html). |
| FastEmbed **0.9.0 → 0.9.1** | 0.9.0 requires Pillow below 13, so directly forcing Pillow 13 would break declared compatibility. | 0.9.1 explicitly permits Pillow below 14. This compatibility patch is the only direct dependency change; no override bypasses upstream requirements. Model remains `BAAI/bge-small-en-v1.5`, 384 dimensions. [Release notes](https://github.com/qdrant/fastembed/releases/tag/v0.9.1). |

Filelock record-by-record platform assessment: **CVE-2026-112906** requires POSIX inode reuse/stale soft-lock behavior; **112914** concerns Linux/macOS symlink races during soft-lock restoration; **112907** concerns Windows soft-lock oplock blocking. These require hostile local/shared filesystem conditions, not merely an IDF search request. **112940** (POSIX SQLite path/side files), **112913** (Windows SQLite side files) and **112937** (POSIX link-directory cleanup) concern `ReadWriteLock`/`AsyncReadWriteLock`, which are not used by the inspected IDF/tldextract/Hub paths. This is a call-path assessment, not a guarantee about arbitrary future features or production filesystem permissions. All six baseline records are cleared by the installed patch according to the rescan.

The 39 Pillow records cover image decoding/encoding, transforms/filtering, fonts, metadata/frame parsing, image-to-PDF operations and a bundled native codec. Their affected installed version was confirmed; app-level exploitability was not. Do not label the baseline **47 records / 46 returned IDs** as 47 exploitable IDF flaws. Full original IDs/aliases and package/platform/reachability assessment are retained in `.local/batch1-advisory-triage-input.json` and `.local/batch1-advisory-triage-2026-10-29.json`. No advisory suppressions or ignores were introduced.

Only these **four package versions** changed in the lock; no packages were added/removed. Security minimums live in `[tool.uv].constraint-dependencies`, not new application imports or forced dependency overrides. `uv pip check` accepted all 63 installed packages. Two actual cached-model text inputs were embedded before/after with socket connections blocked: finite 384-dimensional vectors were **exactly equal**, maximum absolute difference **0.0**. This is compatibility evidence for two samples, not a universal model-quality benchmark. No catalogue/index migration was needed or performed.

### Root causes and implementation

- **Outdated test contract:** `test_html_reuse_is_task_local_bounded_and_never_reuses_pdf` predated intentional completed-PDF reuse. It expected a second PDF network call within one task. Renamed to `test_completed_html_and_pdf_reuse_is_task_and_fetcher_local`; it now verifies equal bytes/full document metadata, identical reused byte object, exact call counts, separate fetchers, reads outside task scope and a new task. Existing aggregate/count/partial-response/verification tests remain; this is not merely lowering an expected count.
- **Application regression:** moving reuse lookup before the redirect loop lost reuse when an alias reached a previously read destination. `SafeFetcher._fetch` now checks at each validated hop. It joins the observed prefix and the complete cached suffix, validates every URL, rejects combined loops and total hops beyond the current limit, preserves encoded/decoded size budgets and returns the complete final URL/content type/provenance. Direct cache hits also obey a lowered redirect limit. Aliases may be remembered with their full chain through the same bounded helper; they consume the existing entry/byte budget.
- **Preserved boundaries:** new network requests still use DNS-pinned public resolution; cached-byte use makes no new connection. No partial or transient-error bytes are cached, no task/fetcher sharing is added, and no time/retry/provider budget or financial acceptance/delivery check changes. Eight additional regression cases cover joined suffixes, lowered/current hop limits, prefix/suffix loops, unsafe new/cached destinations, and encoded versus decoded limits. Existing socket fixtures retain cancellation, transient/permanent retry, coalescing and signature/hash/period behavior.

### Validation and exact commands

Baseline reproduction on 28 October ran `.venv/Scripts/python.exe -m pytest tests/test_international.py::test_html_reuse_is_task_local_bounded_and_never_reuses_pdf tests/test_international.py::test_redirect_to_an_already_read_page_reuses_only_the_validated_destination -q --tb=short` and produced **2 failures**; `.local/batch1-baseline-regressions-2026-10-28.log`. Final checks below ran on 29 October against the synchronized patched environment.

| Command | Result | Artifact / conditions |
|---|---|---|
| `.venv/Scripts/python.exe -m pytest tests/test_international.py::test_completed_html_and_pdf_reuse_is_task_and_fetcher_local -q -rs --tb=short` | **1 passed**, 3.32 s | `batch1-pdf-reuse-individual-2026-10-29.log` |
| `.venv/Scripts/python.exe -m pytest tests/test_international.py::test_redirect_to_an_already_read_page_reuses_only_the_validated_destination -q -rs --tb=short` | **1 passed**, 2.10 s | `batch1-redirect-individual-2026-10-29.log` |
| `.venv/Scripts/python.exe -m pytest tests/test_pdf_retrieval.py tests/test_tools.py tests/test_international.py tests/test_first_search.py -q -rs --tb=short` | **93 passed**, no skips/failures, 67.13 s | `batch1-focused-2026-10-29.log`; fixtures/local sockets |
| `.venv/Scripts/python.exe -m pytest -q -rs --tb=short` | **271 passed, 4 skipped, 0 failed, 0 deselected**, 114.83 s | `batch1-backend-complete-2026-10-29.log`; complete collection, flags below |
| `.venv/Scripts/python.exe -m ruff check src tests scripts` | **Passed** | `batch1-ruff-2026-10-29.log` |
| `npm.cmd --prefix web run build` | **Passed** | `batch1-frontend-build-2026-10-29.log`; TypeScript/Vite, 1,971 modules |
| `uv pip check` | **63 packages compatible** | `batch1-pip-check-2026-10-29.log` |
| `uv lock --check` | **Passed** | `batch1-lock-check-2026-10-29.log`; declarations/lock consistent |
| `.venv/Scripts/python.exe .local/batch1_embedding_smoke.py .local/batch1-embedding-after-2026-10-29.json` | **2 offline samples passed**, exact baseline equality | `batch1-embedding-comparison-2026-10-29.json` |
| Runtime `pip-audit` command below | **56 dependencies, 0 skipped, 0 known advisories**, exit 0 | `batch1-runtime-audit-2026-10-29.json` |
| Development-inclusive `pip-audit` command below | **63 dependencies, 0 skipped, 0 known advisories**, exit 0 | `batch1-dev-audit-2026-10-29.json` |
| `npm.cmd --prefix web audit --package-lock-only --json` | **0 reported vulnerabilities**, exit 0 | `batch1-npm-web-audit-2026-10-29.json` |
| `npm.cmd --prefix tests/db audit --package-lock-only --json` | **0 reported vulnerabilities**, exit 0 | `batch1-npm-db-audit-2026-10-29.json`; no database operation |

All artifacts above are under ignored `.local/`. Full pytest used process-local `IDF_RUN_LIVE_TESTS=0`, `IDF_RUN_LIVE_AUTH=0`, `IDF_BROWSER_RUNTIME_TESTS=1`. Thus all tests were collected; three real-provider cases and one hosted Auth/RLS write test skipped deliberately. The real Windows Chromium broker test ran with fixture HTTP. One existing Starlette/httpx deprecation warning remains. No live source/provider, delivered-email or hosted database acceptance was claimed. The browser UI suite was not repeated because this batch has no frontend changes; the requested production build passed.

Exact dependency commands (no automatic fixes or advisory ignores):

```powershell
uv lock --upgrade-package 'certifi==2026.10.19' --upgrade-package 'filelock==4.2.1' --upgrade-package 'pillow==13.0.0' --upgrade-package 'fastembed==0.9.1'
uv sync --frozen --extra embeddings
uv export --frozen --no-dev --extra embeddings --no-hashes --no-emit-project --output-file .local/batch1-runtime-requirements-2026-10-29.txt
uv tool run pip-audit --no-deps --disable-pip -r .local/batch1-runtime-requirements-2026-10-29.txt -f json -o .local/batch1-runtime-audit-2026-10-29.json
uv export --frozen --extra embeddings --no-hashes --no-emit-project --output-file .local/batch1-dev-requirements-2026-10-29.txt
uv tool run pip-audit --no-deps --disable-pip -r .local/batch1-dev-requirements-2026-10-29.txt -f json -o .local/batch1-dev-audit-2026-10-29.json
```

Exports contain the fully resolved pinned graph; `--no-deps --disable-pip` avoids a second resolution/package installation by the scanner, not dependency omission. The Python scans evaluated Windows markers. Non-fatal audit cache-write and un-hashed-export warnings did not skip packages or prevent exit 0; actual installation used the hashed UV lock. A future Linux image/OS/browser binary still needs its own scan and acceptance. A clean advisory database result is not a security guarantee.

Changed files: `pyproject.toml`, `uv.lock`, `src/models/embeddings.py` (implementation-version metadata only), `src/tools/fetcher.py`, `tests/test_international.py`, `docs/VERIFICATION.md`, `docs/TODO.md`, `docs/DECISIONS.md`, `docs/GUARDRAILS.md`, and this evaluation. Baseline copies/diffs were retained under `.local/` because this checkout has no committed baseline.

**Remaining manual/security gates:** R01 historical credential revocation/rotation is still unconfirmed; dependency updates do not make exposed credentials safe. Owner still needs production domains/secrets/SMTP/Auth settings, controlled-inbox acceptance, current hosted policy/migration checks, backup/restore and deployment approval. R03-R10/R12-R13 remain as scoped below; Linux runtime/isolation/resource controls and task/admission readiness were not implemented in this batch. R14's cache wording is corrected, while unrelated older links/coverage cleanup remains pending. Nothing was pushed or deployed.

## Scope and evidence boundaries

Inspected existing instructions/documentation under `docs/`: `AGENTS.md`, `CODEX_CONTEXT.md`, `ARCHITECTURE.md`, `FLOW.md`, `DECISIONS.md`, `GUARDRAILS.md`, `PRD.md`, `PROJECT_STRUCTURE.md`, `INTEGRATIONS.md`, `VERIFICATION.md`, `TODO.md`, `RENDER.md`, relevant README/operations sections, and first-search/PDF-retrieval evaluations. These documents are under `docs/`, not the repository root. Relevant source, migrations, test configuration and current results take precedence over older completed checklists.

- **Current local evidence:** source inspection, fixture tests, embedded PostgreSQL migrations/RLS, Chromium with mocked services, production frontend compilation, advisory scans.
- **Historical live evidence:** dated source/provider/browser and hosted-account results in existing evaluations. These were not repeated against cloud services for this audit.
- **Unverified:** actual Render settings, current production domains/schema/RLS, key revocation, delivered emails, backups/restoration, production load and Linux runtime. No dashboard access established these properties.

The local frontend/API endpoints were unreachable during the 27 October probe. The configured API was not started: startup can run the hosted revalidation worker. Browser checks used their isolated fixture server. An inactive local service does not establish a production outage or code failure.

## Architecture and release state

React/TypeScript/Vite uses Supabase browser Auth and authenticated FastAPI endpoints. FastAPI validates bearer tokens through Supabase; owner-token clients handle private history/saves/feedback. The agent resolves companies, checks the shared catalogue, calls Exa for discovery and Groq for interpretation when needed, inspects official sources through `SafeFetcher`, and accepts reports through the PDF verifier. Optional CPU embeddings support metadata suggestions. Supabase PostgreSQL/pgvector stores shared verified metadata and private records. Durable database-backed revalidation jobs are distinct from process-local interactive search tasks.

Preview/Open/Download use a verified report ID. Delivery independently refetches safe bytes and compares the stored SHA-256 before responding. Task-local discovery byte reuse does not replace financial verification or delivery integrity.

The documented target is a Render static frontend plus FastAPI service and Supabase. `docs/RENDER.md` contains preparation notes, not a tested deployment artifact. No root Dockerfile, `.dockerignore`, `render.yaml`, Procfile or CI workflow was found. Python dependencies are locked in `uv.lock`; frontend and database-test dependencies have npm lockfiles.

Git has `main` with **no commits, no tracked files and no remotes**. A reviewed release baseline and rollback identity do not yet exist; an empty `git diff` would not validate this untracked application. Git state was not changed.

## Prioritized findings and closure plan

P0 requires security remediation/closure before external release. P1 is a gate for the proposed public service. P2 is scoped-launch follow-up or a scaling gate. P3 is maintenance. Missing validation is not proof of an exploit or cloud misconfiguration.

| ID / priority | Finding and evidence | Required action / ownership | Closure criteria |
|---|---|---|---|
| R01 **Final evidence scope remains OPEN; runtime gate passed** | November 16 owner-confirmed rotation and dedicated development target; normal restart, current settings, bounded integrations and readiness pass. Current scans identify no credentials; unknown historical old-value absence cannot be proved. | Preserve incident metadata and explicitly resolve acceptance scope of historical-value limitations; do not list restart as pending. Hosted user acceptance belongs to Phase 2. | Owner confirmation, replacement-client and restarted-service evidence satisfied. Exact historical-copy absence and independent provider revocation are not asserted. |
| R02 **P1 — closed locally 29 October** | Original audit found an obsolete PDF-reuse expectation and lost HTML redirect-destination reuse. See batch 1 above for root causes and source/tests. | Implemented bounded full-chain reuse and stronger byte/task/fetcher-isolation assertions. | Both individual tests pass; 93 focused and 271 complete-suite passes, four opt-in live skips. |
| R03 **P1** | Combined Linux runtime is unbuilt/unvalidated. Python build alone omits Node, full Chromium, runtime npm dependencies and OCR libraries. `docs/RENDER.md:7,13,24`; `src/tools/renderer.py`, `src/tools/ocr.py`. Docker unavailable here. | **Local preparation + Docker-capable host:** pinned image, build-time browser/model/OCR provisioning, non-root user and verified browser isolation. **Owner:** select Render runtime/plan. | Clean Linux boot, actual-runtime static/dynamic discovery and PDF checks; private-network blocking, child cleanup and resource fit. Optional features may be excluded only with explicit scope and safe failure. |
| R04 **P1** | Delivered confirmation/recovery email and public signup acceptance remain open. Mock flows and earlier admin-generated recovery tokens do not prove delivery. `web/src/AuthDialog.tsx:33,38`, `docs/VERIFICATION.md`. | **Owner + controlled inboxes:** configure SMTP/sender and Auth URLs; execute end-to-end acceptance. | Two controlled inboxes complete signup, confirmation, login/logout and delivered recovery; expired/reused links fail safely; confirmation stays enabled. |
| R05 **P1** | Production API/origin configuration unverified. `web/src/api.ts:15` defaults to same origin; `web/vite.config.ts:10` proxy is development-only; CORS defaults local. | **Local + owner dashboard:** explicit HTTPS API/frontend URLs, public-only Vite variables, exact CORS/Auth redirects, SPA rewrite/security headers. | Built frontend works on intended origin; unauthorized origins get no CORS permission; deep links/recovery load; no server key in assets. |
| R06 **P1 acceptance pending** | Original admission/delivery/provider gaps are implemented locally in Batch 2 above. Limits are process-local and not a monetary billing cap. | **Local:** Windows overload/deadline regressions pass. **Owner/runtime:** representative multi-account load, capacity and provider budget/alert settings. | Burst load yields finite overload responses and measured resources/spend within the selected plan; verification unchanged. |
| R07 **P1 Linux hardening validation** | Original uncancellable parser-thread path is replaced by bounded owned workers and a raw-text cap. Windows launcher race fixed; real local pressure/cleanup tests pass. | **Runtime:** validate Linux session/cgroup enforcement, OCR/ONNX address-space fit, descendant cleanup and filesystem bounds in the actual image. | Documented cleanup bounds and measured resource fit under concurrency; malformed/partial content never certifies or delivers. |
| R08 **P1 acceptance** | Four migrations/RLS pass PGlite, but current hosted ledger/grants/indexes/two-account privacy were not verified. `supabase/migrations/`, `tests/db/policies.test.mjs`. | **Owner access + local harness:** isolated project tests and read-only production schema/security review. No reset of shared data. | All versions/indexes/policies present; anon/other-owner access and ownership forgery denied; privileged RPCs unavailable to browser roles. |
| R09 **P1 deployment acceptance** | Batch 2 adds configuration/offline capability validation, `/api/live` and bounded `/api/ready`; `/api/health` remains compatibility liveness. Deployed alerts/log retention are unknown. | **Owner/runtime:** validate health routing/recovery, critical-dependency outages, alerts and log access/retention. | Missing essentials prevent traffic; readiness responds under load; issuer/provider outages do not cause liveness restart loops. |
| R10 **P1 acceptance** | Backups/restore, restart/drain, rollback and versioned release identity not demonstrated. `docs/RENDER.md`, `src/api/tasks.py`, Git inspection. | **Local:** restart tests, release manifest/runbook. **Owner:** backup coverage/retention/recovery objectives and isolated restore. Version reviewed release before authorized publication. | Recoverable backup, known artifact/rollback, one API process/instance initially; interrupted searches are honest and verified/private records persist. |
| R11 **Local remediation CLOSED — 16 November; image gate pending** | Original patches remain intact; newly flagged OpenTelemetry/SoupSieve replaced with 1.45.2/4.1.1. Full backend 378 passed/four deliberate skips; runtime/development audits 56/63 packages, zero findings/skips. November 15 findings remain historical. | Local lock/environment and compatibility validated. Future Linux image/OS/browser scanning remains part of R03. | Current local remediation verified with regression, lock/install and audit evidence; no credential/cloud/Linux safety claim. |
| R12 **P2; scaling gate** | Interactive task IDs/progress live in one process; database leases do not provide durable task routing. `src/api/tasks.py`, `docs/RENDER.md:32`. | **Initial:** one process/instance, tested restart/unknown-status UX. **Later local work:** durable queue/state before independent workers/instances. | Initial limits documented; future scaling preserves ownership, cancellation and idempotency. |
| R13 **P2 measurement/coverage** | Intermittent Turkcell downloads, slow fresh searches and unresolved issuers persist. Small successful samples do not prove source reliability. [Retrieval](pdf-retrieval-2026-10-26.md), [first-search](first-search-2026-10-25.md). | **Local/live controlled:** representative measurements and safe-failure acceptance; expand coverage only with qualifying reports. | Declared supported cohort meets agreed gates or launch scope narrows; every unsupported/outage case fails transparently without substitutions. |
| R14 **P3 — partially addressed** | Batch 1 reconciles `docs/GUARDRAILS.md` with complete-byte reuse and permanent-denial suppression. Some older context links double `docs/`; dated coverage entries conflict. | Remaining: targeted link/coverage cleanup, preserving dated evidence. | Current cache contract fixed; unrelated documentation cleanup remains. |

R13 does not require every company to work before launch. Rejection of an unsuitable report is correct behavior. P2 coverage should not distract from P0/P1 security, runtime and acceptance gates.

## Security and privacy evidence

| Area | Established locally | Boundary / pending acceptance |
|---|---|---|
| API authentication | Protected routes depend on `current_user`; Supabase `/auth/v1/user` validation, UUID validation and anonymous-account rejection. Owner checks on tasks. `src/api/auth.py:22`. | Hosted expiry/revocation and production session flows still need acceptance. UI logout is not proof of immediate invalidation of every previously issued token. |
| Private data / RLS | Owner-JWT `PersonalStore` plus filters; history/saves owner `USING` and `WITH CHECK`; authenticated shared catalogue read-only; anon/privileged-RPC restrictions tested. First migration `:62-83`; `src/memory/personal.py:16`. | PGlite uses an Auth shim, not full hosted Supabase. Server keys bypass RLS and must remain server-only. No current cloud-policy attestation. |
| Feedback / jobs | Owner privacy, deduplication, caller validation and 20 submissions/day; bounded job leases/attempts and completed-review cooldown. Current 11 SQL tests pass. | Actual hosted worker recovery and deployment roles still require validation. Users cannot publish verification decisions. |
| Browser state | Account-keyed workspace remount, private state reset, session flows and text-only feedback rendering tested. | Mock sessions do not prove SMTP, hosted refresh settings or production CSP. Browser-stored tokens make XSS prevention relevant. |
| SSRF / redirects | URL/public-IP/DNS validation, DNS-pinned connections and every redirect rechecked; private/special networks, credentials, unsafe ports and environment proxies excluded. `src/tools/fetcher.py:44-119,289-335`. | Broker routing is separate from Linux browser sandbox/OS isolation. No network-policy exemption was introduced. |
| Stream / size / compression | 64 KiB streaming, encoded and decoded limits, complete-body checks and bounded gzip/deflate handling. Partial/interrupted/cancelled fixtures pass. | Per-response caps do not bound aggregate concurrency or native-parser allocations (R06/R07). |
| PDF financial acceptance | Issuer/provenance, period, language/basis, annual financial identity, numeric statements, substantive notes and independent audit required; unsuitable/malformed/encrypted/oversized/incomplete cases rejected. | Language/layout coverage is finite; Aramco remains unverified. Notes navigation can land on a notes section index. |
| PDF delivery | Report ID, current verification, PDF signature and stored SHA-256 required; safe filename, `private, no-store`, `nosniff`, sandbox CSP. `src/api/main.py:197-226`. | Independent requests refetch; a catalogue metadata hit does not prove current source availability. |
| Secrets / diagnostics | Three current server-secret values compared in memory against 185 publishable files and three built assets: no matches. Ignored env values never printed. Bounded diagnostics omit bodies/auth headers/provider payloads and redact query values. | Not exhaustive unknown-secret scanning or revocation proof. Arbitrary sensitive URL paths are not guaranteed absent. Cloud logging/retention not inspected. |
| CORS / errors | Explicit origin list and restricted methods/headers; auth required independently. Source outage differs from content rejection; task diagnostics are owner-scoped. | Production origins and end-to-end logging remain untested. CORS does not enforce spend or replace authorization. |

No cross-account exposure was established by this inspection/tests. This is a bounded result, not a security certification. Local `supabase/config.toml` enables signup but disables email confirmation; it must not be copied unquestioningly to production. It does not prove hosted confirmation is disabled: earlier hosted evidence recorded confirmation required.

## Dependency advisory results

Read-only scans on **28 October**, with no lockfile or application-environment changes:

| Scope | Result | Evidence |
|---|---|---|
| Web lockfile, including development dependencies | **0 reported vulnerabilities** | `npm.cmd --prefix web audit --package-lock-only --json`; `.local/readiness-npm-web-audit-2026-10-28.json`. |
| Database-test npm lockfile | **0 reported vulnerabilities** | Same command for `tests/db`; `.local/readiness-npm-db-audit-2026-10-28.json`. |
| Frozen Python runtime including embeddings, Windows marker evaluation | **47 advisory records, 46 unique returned IDs, 3 packages; 56 dependencies, 0 skipped; exit 1** | `uv export --frozen --no-dev --extra embeddings`, then ephemeral `pip-audit --no-deps --disable-pip`; `.local/readiness-python-audit-2026-10-28.json` and summary JSON. |
| Linux image / OS / installed browser binary | **Not scanned** | No production image exists; Docker unavailable. npm Playwright-package scanning is not a browser-binary audit. |

`certifi 2026.7.22` produced two records for one returned ID, `PYSEC-2026-4320`. The reviewed **critical GHSA-6q48-6c7w-9gw2** covers compromised CA intermediates and potential on-path TLS interception. HTTPX's default trust bundle is used by IDF's Auth client (`src/api/services.py:37`, installed `httpx/_config.py:31-40`). Upgrade guidance is **2026.10.19 or later**, followed by rebuilt artifacts and regression checks. No evidence of an IDF compromise was found. [Certifi advisory](https://github.com/advisories/GHSA-6q48-6c7w-9gw2).

The original scan found six records for `filelock 4.1.1` and 39 for `pillow 12.3.0`. Batch 1 corrected the dependency-path assessment: Filelock also enters through main-runtime tldextract, in addition to optional FastEmbed/HuggingFace Hub; Pillow enters through FastEmbed. **47 records must not be called 47 exploitable IDF flaws.** Updated versions, compatibility and platform/reachability assessment are above. [Filelock advisory example](https://github.com/advisories/GHSA-2g95-wg33-c5x2), [Pillow advisory example](https://github.com/advisories/GHSA-4558-3h8r-v8xp).

## Infrastructure and manual configuration

`docs/RENDER.md` specifies frozen Python installation, Uvicorn binding `$PORT`, frontend `npm ci && npm run build`, and `web/dist`. The enabled API capabilities additionally require the documented Node/Chromium/OCR/model assets. Building a separate static frontend does not install those in the API service. Model initialization is lazy; provision/warm required assets before accepting production searches.

Owner actions: confirm server-only Exa/Groq/Supabase secrets, project URL/public key and operational settings in the service secret store. Browser build variables are only `VITE_API_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY`. Configure exact HTTPS origins, Supabase Site URL/redirect allowlist, SPA fallback and security headers. Never copy server secrets into `VITE_*` variables.

Four SQL migration files exist and executed successfully in embedded PostgreSQL:

1. `20261014181841_idf_catalogue_privacy_leases.sql`
2. `20261014182131_semantic_company_suggestions.sql`
3. `20261020093819_report_issues_revalidation.sql`
4. `20261021142430_revalidation_review_cooldown.sql`

Inspect the actual hosted migration ledger, exact/vector/history/job indexes, policies/grants, Auth/security settings and backup/restore configuration. Older documentation referencing two migrations does not prove missing hosted migrations. Apply reviewed changes deliberately after backup and isolated validation, not automatically at each startup. No hosted migration or full local Supabase stack was run here.

Render HTTP health checks can gate traffic and restart unhealthy services, so hard-coded success is not readiness. Distinguish missing essentials from temporary issuer outages. [Render health checks](https://render.com/docs/health-checks).

Supabase's default SMTP service is intended for non-production use and restricts recipients; public signup needs a suitable configured mail service and delivered-email acceptance. Current project SMTP settings are unknown. [Supabase SMTP documentation](https://supabase.com/docs/guides/auth/auth-smtp).

Playwright's default Docker test image alone is not a security boundary for untrusted pages. Verify non-root execution and sandbox configuration in the selected runtime; Windows broker success cannot close that gate. [Playwright Docker guidance](https://playwright.dev/docs/docker).

## Reliability and performance evidence

### Confirmed timeout; underlying cause still unknown

Historical Turkcell task `0daa2ac2-606e-48c4-9fe0-131a1848a24a` found the correct official PDF. Both attempts received **HTTP 200, application/pdf, identity encoding, zero redirects**, then reached the **25-second overall deadline during body retrieval**. It was not a connection-establishment failure. Historical DNS/TCP/TLS breakdown and partial-byte progress were not captured; a stall cannot be distinguished from continuously slow transfer. CDN, ISP, congestion, throttling and packet loss remain hypotheses.

| Historical attempt | Headers after | Total | After headers | Bytes before failure |
|---|---:|---:|---:|---|
| First | 2.390 s | 25.009 s | 22.619 s | Unknown |
| One controller retry | 0.895 s | 25.011 s | 24.116 s | Unknown |

Timeouts consumed **50.020 s**, all issuer HTTP **80.052 s**, and execution including history completion **96.786 s**. This was one explicit controller retry, not polling creating another search. Earlier success received **3,060,586 bytes in 23.966 s**. Nested stages must not be added.

Three post-change direct live probes recorded DNS **2.36-17.73 ms**, connection including DNS/TLS **417.60-431.87 ms**, headers **616.31-644.57 ms**, body **9.082-16.913 s**. All received 3,060,586 bytes, HTTP 200, no redirects. Separate curl n=1 measured DNS 280.602 ms, additional TCP 11.925 ms, additional TLS 1,053.842 ms, first byte 1,537.314 ms, total 10.684 s. Different clients/conditions prevent a client-performance comparison. Aiohttp connection timing includes DNS/TLS; do not sum it with DNS. Sessions/connectors close per hop, so no pool queue is implicated; identity encoding excludes decompression in these samples.

### Historical measured fresh/warm/retry behavior

These are **26 October live measurements**, not new audit benchmarks. Detailed HTTP metadata, byte and timing evidence is in [the retrieval report](pdf-retrieval-2026-10-26.md) and [frozen JSON](pdf-retrieval-2026-10-26.json). Full headers are deliberately excluded.

| Protocol / conditions | n | Results |
|---|---:|---|
| Before: direct URL, same machine/25 s deadline, two fetches/task | 3 scopes / 6 network transfers | First 10.811 / 11.940 / 10.618 s; second 13.662 / 10.608 / 10.113 s. All succeeded. |
| After: same sequential protocol | 3 scopes / 3 network transfers | First 11.516 / 17.569 / 9.706 s; second 0.29 / 0.36 / 0.25 **ms**, reused complete bytes. All succeeded. |
| Empty catalogue; real Auth/providers/HTTP/UI, injected memory catalogue/private stores | 1 | Verified; 54.908 s agent / 56.933 s browser; Exa/Groq/embedding calls 2/0/3; issuer HTTP attempts 6. |
| Identical ordinary retry following success | 1 | Verified cache hit; 0.011 s agent / 1.961 s browser; provider/issuer calls 0. |
| Subsequent warm lookup | 1 | Verified cache hit; 0.003 s agent / 1.399 s browser; provider/issuer calls 0. |
| Explicit fresh sources | 1 | Verified; 44.649 s agent / 46.412 s browser; calls 2/0/1; issuer HTTP attempts 6. |

Only removal of the second identical completed download is demonstrated. First-fetch median changed **10.811 to 11.516 s**: **no first-fetch speedup or improved live failure rate established**. Sequential samples were not randomized. The actual fresh searches had **zero PDF reuse hits**, so those search times cannot be credited to reuse. Warm metadata excludes PDF delivery and, here, hosted database latency. Normal retry followed success; live failed-first recovery was not demonstrated. Controlled transient/interruption fixtures cover recovery.

Empty/fresh search stage pairs: target download **9.936/10.105 s**, 3,060,586 bytes each; HTTP **19.109/19.000 s**; official-page stages **7.671/5.503 s**; provider attempts **4.887/0.993 s**; parse/extract **14.279/14.798 s**; full PDF-content **23.732/21.377 s**. Stages nest. Older hosted warm/fresh results in the first-search report are not pooled into this in-memory sample.

### Current limits and recovery

- Overall/connect/idle-read defaults **25/10/10 s**; overall includes redirect and duplicate-lock wait. PDF/HTML **30/2 MiB**, redirects **5**, pages **1,000**, extracted-text budget **400,000 characters**. Idle read is not total body duration.
- Agent **120 s**, **18 steps**, **10 Exa/Groq provider calls**, **one source retry**; API execution timeout adds ten seconds after admission. Embedding calls are reported separately, not evidence of an all-provider monetary cap. Queue wait currently precedes the deadline.
- Task-local complete HTML/PDF reuse: **8 entries**, default **38 MiB total**, **32 coalescing locks**. No partial/transient-error bytes cached. Same fetcher, safe fragment-free URL and size scope coalesce; queries/aliases/different tasks are not universally coalesced. R02 covers lost HTML destination reuse.
- Selected 408/429/500/502/503/504, interruptions, incomplete transfers and timeouts are retryable within budgets. Permanent denial/missing, certificate and policy errors are not repeatedly retried. Current DNS errors are conservatively non-retryable; distinguish temporary DNS only if evidence justifies a later targeted change.
- Frontend polling/manual recovery uses GET on the same ID, at most three transient polling retries; it does not POST a replacement search. An explicit user search is separate work. Browser abort stops browser requests/polling, not automatically the background search. Deleting owned history invokes backend discard.
- Transport cancellation discards partial bytes/releases locks; a cancelled waiter does not cancel its owner. Task-expiration diagnostics distinguish upstream deadline from source timeout. Raw cancellation alone does not identify shutdown versus caller intent. Parser-thread cleanup remains R07.
- Current diagnostics include stage, elapsed time, headers/first byte, encoded/decoded bytes, idle duration and timeout kind, without full headers/bodies/query values. Delivery still independently fetches and hash-checks every API request. Cache success cannot guarantee source availability.

## Functional release matrix

Local passes below mean the relevant tests passed within the otherwise red backend suite or passing browser/database suites. Historical live evidence is explicitly dated; production acceptance remains separate.

| Flow | Existing evidence | Required release acceptance / status |
|---|---|---|
| Signup / confirmation | Mock desktop/mobile passes; historical hosted settings | **Pending:** delivered controlled-inbox confirmation and login; unconfirmed users denied. |
| Login / logout / recovery | Mock passes; older hosted login/logout and admin-generated recovery token/password change | **Pending:** actual delivered recovery, expired/reused links, refresh/expiry, account switch and new-password login on intended origin. |
| History / saved reports / two accounts | Current PGlite owner/forgery and mocked browser isolation passes; older hosted tests | **Pending hosted recheck:** direct API/Data API cross-owner access/mutation denied, shared catalogue read-only, own records work. |
| Fresh / cache / explicit retry | Fixture coverage; 26 October live table above | **Pending cohort:** correct cache conditions/provider counts; real Auth/DB/UI timings. |
| Company/year/language/basis | Agent/verifier/cache/filter fixtures and browser clarification pass | **Gate:** no silent substitution in discovery, suggestions or cache. |
| Report verification / malformed files | Negative identity/type/provenance/content/size fixtures pass | **Gate:** sustainability-only, extract/index-only, wrong issuer/period, incomplete statements and malformed PDFs never expose verified controls. |
| Preview / Open / Download | API/browser fixtures; 26 October actual Turkcell hashes all equal | **Pending production:** control bytes equal verified hash; changed/partial bytes rejected; source outage reported clearly. |
| Financial page navigation | Fixture passes; actual 352-page Turkcell inspected | Historical physical pages: balance 206, income 208, cash 211, audit 202; notes 212 is index, note 1 follows 213. Recheck production physical/printed distinction and keyboard fallback. |
| Issue feedback / revalidation | SQL privacy/dedup/lease/cooldown and browser text-rendering passes | **Pending hosted worker:** bounded review, private status, recovery after worker failure; no client verification writes. |
| Slow response / read timeout | Controlled aiohttp sockets pass, including partial-byte evidence | Bounded overall/idle/connect outcomes and accurate stage; no partial certification. |
| Connection failure / interrupted body | Refused connection and interrupted declared-length fixtures pass | Safe transient classification and bounded later retry; no partial-cache/delivery. |
| Permanent denial / transient retry | 403/404/410, 429/503 and controller fixtures pass | No repeated permanent retry; transient recovery respects retry/action/provider/task budgets. |
| Duplicate downloads / requests | PDF coalescing and one-POST polling fixtures pass; Batch 1 restores redirect reuse; Batch 2 bounds concurrent delivery | **R02 closed locally. R06 acceptance pending:** representative load and delivery capacity. |
| Cancellation / deadline / restart | Owner/waiter/fetch/task plus Batch 2 queue, native-worker and disconnect regressions pass locally | **Pending R06/R07/R10:** Linux/load and target-runtime restart acceptance; unknown outcome never silently resubmits. |
| Empty / unsupported results | Structured bounded failure fixtures and dated live failures | Honest unresolved/source-unavailable outcome, no fabricated report or relaxed constraints. |
| Empty catalogue | 26 October isolated live run started with zero companies/reports and passed | One sample, not hosted migration/privacy acceptance. Never clear shared data for testing. |
| Production frontend/backend | TypeScript/Vite compile passes | **Pending R03/R05:** built static site + HTTPS API, CORS, callbacks, SPA fallback and headers. |

Named unresolved cases: **Avianca 2024, Limak Çimento 2024 (country TR, requested language en), Aeroméxico 2023, Tecpetrol 2024 (plus an older 2023 case), Aramco Arabic 2023**. Turkcell is a verified document with intermittent retrieval, not an established verification defect. Aramco financial completeness remains insufficient; cover OCR is not financial acceptance. Each unsupported company can remain a coverage limitation if the app fails safely and transparently. English substitution or weakened acceptance is not a remedy.

## Validation actually run

| Check / command | Actual result | Conditions / artifact |
|---|---|---|
| `.venv/Scripts/python.exe -m pytest -m 'not live and not live_auth' -q --tb=short` | **260 passed, 2 failed, 1 skipped, 4 deselected**, 87.37 s | 27 October, fixture/local sockets. Failures R02. One Starlette/httpx deprecation warning. `.local/readiness-backend-2026-10-27.log`. |
| `npm.cmd --prefix tests/db test` | **11 passed**, none failed/skipped | Four migrations in embedded PGlite/pgvector with Auth shim. `.local/readiness-database-2026-10-27.log`. |
| `npm.cmd --prefix web test` | **34 passed**, 2.0 min | Desktop/mobile Chromium, mocked Auth/API. `.local/readiness-browser-2026-10-27.log`. |
| `.venv/Scripts/python.exe -m ruff check src tests scripts` | **Passed** | Python lint. `.local/readiness-lint-2026-10-27.log`. No separate frontend ESLint script; TypeScript checked in build. |
| `npm.cmd --prefix web run build` | **Passed** | TypeScript/Vite, 1,971 modules, JS 487.05 kB / 139.67 kB gzip. Current local env, not production wiring. `.local/readiness-build-2026-10-27.log`. |
| Opt-in `test_dynamic_listing_uses_safe_fetcher_and_blocks_private_requests_and_writes` with `IDF_BROWSER_RUNTIME_TESTS=1` | **1 passed**, 12.88 s | 28 October supplemental test, actual Windows Chromium with fixture HTTP. `.local/readiness-renderer-2026-10-28.log`. |
| Current secret-value comparison | **No matches** | Three current server secrets checked against 185 publishable files/three built assets; aggregate output only. No revocation claim. |
| Advisory checks | **npm clear; Python findings** | Exact results and limitations in dependency section. No automatic fixes. |

The four deselected tests require live discovery or live two-account Auth. The one skipped full-suite test was the optional Chromium runtime check, subsequently run separately; this does not turn the original full suite green or prove Linux behavior. No new hosted Auth/email/provider, Render, Linux OCR, backup restore or load acceptance ran. No business logic/test expectation was changed to force a pass. Full local Supabase/Docker execution was unavailable.

## Proposed initial launch criteria

These are recommendations, not measured SLOs or promises. Begin with a clearly scoped single-process release and confirm targets using the next representative sample.

1. **Correctness/privacy:** zero false verified reports in the frozen positive/negative corpus; zero unauthorized cross-account access; all delivered controls equal verified bytes; exact constraints/page navigation preserved; release checks green.
2. **Supported reliability:** at least 30 fresh searches across at least ten independently chosen supported issuers, across multiple sessions. Proposed target: at least 90% first-attempt verification, 95% after at most one explicit new search following a transient failure. Report every supported failure/outage; never exclude inconvenient cases after observing them. Test unsupported safe failures separately.
3. **Latency:** at least 30 warm metadata lookups with real Auth/DB/UI, proposed p95 at most 5 s. Supported fresh p95 at most 120 s after admission, with finite terminal outcome under the API deadline and separately bounded queue wait. Record median/p95/count/failure rate; do not count failed searches as fast successes. PDF delivery is a separate measurement.
4. **Retrieval:** sample across time windows, including Turkcell, recording connection/header/first-byte/body/total, bytes, status/redirects and failure kind. Use controlled faults for deterministic retry/cancellation. A few successes cannot close intermittent source reliability.
5. **Load/cost:** ten-minute representative run at intended concurrency, including multi-account bursts, delivery, slow/malformed sources and cancellations. Enforce aggregate limits, keep health/readiness within platform deadlines, show no growing orphan work and resources within selected plan. Record actual provider use/spend separately from per-task caps.
6. **Operations:** tested restart/unknown-task handling, sanitized correlation/alerts, isolated restore and known release/rollback artifact; advisory exceptions explicitly owned.

Record task IDs, environment/version, empty/fresh/warm state, company-resolution reuse, retry number, provider counts and parent/child stage times. Keep live/mock and in-memory/hosted evidence separate. For before/after comparisons hold runtime/cohort/protocol constant; separate first-download speed from eliminated duplicate work.

## Recommended order of work

1. **Owner closes R01. R11 local dependency remediation and R02 are completed in batch 1 above.** Keep eventual image scanning separate; next implementation work starts with runtime/resource controls below.
2. Prepare reproducible Linux runtime and isolation/resource checks **R03/R07**; implement admission/delivery/cost controls and production readiness **R06/R09**. Run focused tests before the full release gate.
3. Establish release identity/restart/rollback **R10**. Owner supplies domains, runtime plan, SMTP/Auth/secrets and backup choices. Complete isolated production-like email/privacy/configuration acceptance **R04/R05/R08/R10**.
4. Run representative reliability/load measurements, narrow unsupported scope transparently where needed, and review checklist. Only then obtain a separate explicit instruction to publish/deploy.

## Deployment and post-deployment checklist

Before authorizing deployment:

- [ ] Exposed-key revocation confirmed; replacement secrets work privately and are absent from source/assets.
- [ ] Certifi patched; other applicable advisories resolved/justified; eventual Linux image/browser scanned.
- [ ] Full regression suite green; SSRF, financial acceptance, size, cancellation and integrity preserved.
- [ ] Linux image/feature assets/non-root browser isolation, parser cleanup and resource/admission bounds validated.
- [ ] Essential configuration/readiness validated; exact HTTPS origins/API URL/Auth redirects/SPA routing/headers tested.
- [ ] Delivered signup/confirmation/recovery and two-account privacy accepted on intended configuration.
- [ ] Hosted migrations/indexes/grants/RLS reviewed; backup and isolated restore demonstrated.
- [ ] Single API process/instance, tested restart/unknown-task UX, reviewed release artifact and rollback ready.
- [ ] Provider budgets, logs/access/retention, alerts and operational ownership configured.
- [ ] Supported-cohort correctness/reliability/load criteria reviewed with honest exclusions.
- [ ] Owner separately authorizes later publishing/deployment; none occurred in this audit.

After a separately authorized deployment, before public traffic:

- [ ] Readiness succeeds; invalid/absent auth denied; intended origin works and unintended origins receive no CORS permission.
- [ ] Two users complete real auth/email flows and see only their history/saves/issues; switching clears prior private state.
- [ ] One fresh and one warm search preserve company/year/language/basis and expected provider counts.
- [ ] Preview/Open/Download equal verified hash; physical financial pages/fallback work; changed/partial bytes fail closed.
- [ ] Issue feedback yields private deduplicated status and one bounded review.
- [ ] Controlled transient failure, denial, cancellation and restart give honest outcomes without duplicate automatic POSTs.
- [ ] Sanitized request IDs/stages reach logs/alerts; rollback remains available if a gate fails.

After a scoped launch, broader issuer/language coverage, Aramco OCR research, multilingual embeddings, further performance tuning and cross-task delivery optimization can wait. Durable interactive queue/state can wait **only while remaining on one process/instance with accepted restart limitations**. Basic security, resource limits, email/privacy acceptance and recovery cannot be replaced by those later features.
