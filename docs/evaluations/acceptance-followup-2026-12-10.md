# Production acceptance follow-up — 10 December 2026

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

Status: **LOCAL SECURITY FIX AND AVAILABLE VALIDATION COMPLETE; NOT READY — CRITICAL BLOCKERS REMAIN.** This supersedes older test/audit totals only where fresh results are explicitly recorded. [Roadmap](production-acceptance-roadmap-2026-11-12.md), [master requirement/R01–R14 inventory](autonomous-acceptance-2026-11-19.md) and [November runtime failures](runtime-diagnostics-2026-11-24.md) remain part of the evidence. This is not a claim that every remaining local reliability issue or hosted requirement is resolved.

## Scope and safeguards

The owner requested completion of remaining work. Existing separate approval boundaries remain in force. No hosted connection, SQL, accounts, email, fixture writes, revalidation workers, credentials, production settings or publication. All application tests use local synthetic stores, mocked provider/Auth responses or retained approved documents. Live provider/Auth flags are zero. No speculative OCR or Chromium fix, changed deadline, resource-limit reduction or financial-rule relaxation. Krishana remains **unverified / source_unavailable**.

Read current project instructions, context, checklist, roadmap, previous runtime report, dependency manifests/lock/source, hosted acceptance procedure, owner workflow, backup/rollback runbook and deployment files. Existing local work and historical logs preserved. The original Python adapter no longer points to an installed desktop runtime. Created `venv --without-pip` adapters using existing **Python 3.12.16**; the execution adapter uses a .pth reference to existing packages, and a separate compatibility/install adapter has a junction to the actual project site-packages. No global Python/PATH/security setting change. The empty compatibility-adapter site-packages directory was renamed, not recursively deleted.

Evidence: `E = .local/acceptance-2026-12-10`, `P = E/python/Scripts/python.exe`, `U = .local/security-remediation-2026-11-16/tools/bin/uv.exe`. Private helper `E/run_checks.py` records exact expanded commands, exit code and elapsed time in `E/<check>-command.json`; refuses to overwrite an existing log. It sets blank provider/Supabase credentials and zero live flags, existing Chromium assets, synthetic Vite settings and disables frontend env-file loading. Normal API services are not started; integration uses a dedicated fixture FastAPI process and refuses occupied ports. A 900-second runner ceiling adds a test-harness bound, not a production deadline change.

## Phase 1 — new dependency finding and targeted remediation

Fresh strict runtime pip-audit returned **30 advisory entries in Filelock 4.2.1**, exit 1 (`runtime-audit.json`, `runtime-audit.log`). November's clear audit must not be treated as current. All reported fixed versions are 4.3.0. Preserve the original JSON with every advisory ID/alias and description; no suppression used.

Filelock is transitive through `fastembed 0.9.1 -> huggingface-hub 1.33.0 -> filelock>=3.10.0`; FastEmbed accepts Hugging Face Hub `>=0.20,<2.0`. The project already had a Filelock security floor. IDF does not directly use the SQLite reader/writer, strict soft-lock or async Filelock APIs implicated in many advisories. Hugging Face Hub imports native `FileLock` and its `SoftFileLock` fallback through `WeakFileLock` for model-cache/download coordination. IDF's normal embedding worker forces local-files-only and bounds the owned worker, so fetched HTML/PDF contents do not select a lock path and remote model download is not a normal search operation. This narrows reachability; it is not a claim that all local lock attacks are impossible or that upstream findings should be suppressed. No evidence links these advisories to the separate Node/Chromium launch stall.

Primary maintainer references reviewed: [4.3.0 release](https://github.com/tox-dev/filelock/releases/tag/4.3.0), [native Windows lock/oplock timeout advisory](https://github.com/tox-dev/filelock/security/advisories/GHSA-57mc-wxv7-332q), [soft-lock stale recovery advisory](https://github.com/tox-dev/filelock/security/advisories/GHSA-69rv-9gxw-r2jh). Both advisory pages identify 4.3.0 as patched. Some descriptions identify the release used to confirm the issue; that is not the same as the advisory's affected-version range.

Changes:

- `pyproject.toml`: raise existing transitive floor to `filelock>=4.3.0`.
- `uv.lock`: resolve **4.2.1 -> 4.3.0**. Comparison of full package records confirms **only Filelock changed**, with no unrelated package added/upgraded.
- Install only the 4.3.0 wheel using its **uv.lock SHA-256**, `--no-deps --require-hashes`, into the existing local package environment.
- `tests/test_dependency_security.py`: two real-process compatibility cases exercise Hugging Face Hub's real `WeakFileLock`, normal native lock and injected unsupported-filesystem soft-lock fallback. A second process must time out while held and acquire after an interrupted body releases it. These are exclusion/release regressions, not reproduction of all upstream attacks.

Commands and outcomes:

- `U lock --upgrade-package filelock==4.3.0 --python P --no-python-downloads --cache-dir E/uv-cache`: exit 0, 64 entries, single version change. Original pyproject/lock preserved in E.
- Initial `U pip install --python E/check-python/Scripts/python.exe --no-deps --require-hashes -r E/filelock-patch.txt --cache-dir E/uv-cache`: **exit 2**, strict hash mode rejected unrelated project range constraint `certifi>=2026.10.19`; no installation occurred.
- Same command with `--no-config`: **exit 0**, one package removed/installed. This uses the exact already-resolved hash-pinned requirement without auto-injecting unrelated range constraints; it does not remove the project's security constraints.
- `U lock --check --offline --python P --cache-dir E/uv-cache`: pass, **64 lock entries**. `U pip check --offline --python E/check-python/Scripts/python.exe --cache-dir E/uv-cache`: **63 installed packages compatible**. The check inspects the actual package directory, not an empty adapter environment.
- `U export --frozen --extra embeddings [--no-dev] --no-hashes --output-file E/{runtime,dev}-patched.txt --offline --cache-dir E/uv-cache`; `P -m pip_audit --no-deps --disable-pip --strict --progress-spinner off --timeout 20 --cache-dir E/{audit-cache,dev-audit-cache} -r E/{runtime,dev}-patched.txt -f json -o E/{runtime,dev}-patched-audit.json`, with only audit tools added to PYTHONPATH: **56 runtime / 63 development dependencies, zero findings**, both exit 0. Complete locked exports supplied; standard no-deps/hash recommendation warnings retained.
- `node E/npm-audit.mjs`: registry bulk advisory check, **96 web + two embedded-SQL package names, zero flagged names**. Only public package names/versions sent, no application configuration.
- `P E/run_checks.py security`: expanded command `P -X utf8 -m pytest tests/test_dependency_security.py tests/test_api.py tests/test_pdf_retrieval.py -q -rs --tb=long --durations=10 --basetemp=E/security-temp`: **40 passed, zero failed, one deliberate hosted-Auth skip, one existing Starlette/httpx warning, 60.98 s**.

Owner-confirmed rotation and November 16 integration/restart evidence remain valid historical evidence. Unknown historical credential values cannot be exhaustively checked; no request for old secrets or repeated rotation confirmation is appropriate.

`P E/audit_local.py scan`: offline detect-secrets `--all-files --no-verify` and in-memory current-private-value comparisons covered **252 repository files / 17 candidates, 501 retained logs / 73 candidates, three existing frontend files / zero candidates, three fresh frontend files / zero candidates**. Zero configured-private-value matches across all groups; no private build sentinel in fresh assets, six Git exclusions pass, no private Vite configuration detected. Candidate review (`candidate-review.json`): **72 hash-context, three generated diagnostic-correlation-context, nine reviewed synthetic test fixtures, four environment references, one configuration boolean, one variable-name documentation**; no unexplained candidate remains. No candidate values/fingerprints were saved in the review report. This is text/current-value coverage, not proof of unknown historical copies or image contents. The .dockerignore allowlist still excludes local configuration, logs, caches and evidence.

A one-line local candidate-classification command initially failed with a quoting SyntaxError before analysis; replaced it with a reviewable private Python file. Also retained harmless exploratory read failures for a shell wildcard passed literally to rg and an absent guessed test filename; they were not executed application tests. No permission/security change or suppressed test followed these tooling errors. A final current-value comparison below covers later documentation/log changes separately.

Final `P E/check_changed_evidence.py`: **243 repository text files, 28 batch log/XML files, three existing + three fresh security-build + three integration-build frontend files; zero configured-private-value matches**. Checks exact, URL-encoded, JSON-escaped and base64 forms in memory, with no credential values/fingerprints output. This supplement is not another general entropy scan. Git index verified empty. Counts/results: `E/current-secret-comparison.json`.

## Phase 2 — local privacy acceptance and access documentation

- `node --test tests/db/policies.test.mjs tests/db/inspection.test.mjs`: **16 passed, zero failed/skipped, 7617.0546 ms** (`sql.log`). Local PGlite only; not hosted-role or RLS certification.
- `node web/node_modules/playwright/cli.js test --config web/playwright.config.ts --output E/browser-results`: **50 desktop/mobile passed, zero failed/skipped/retries, 2.7 minutes** (runner **165.859 s**). Actual frontend/SDK with mocked Auth and API responses. Existing color-environment warnings retained.
- Corrected stale A1 approval-register text in `phase2-hosted-acceptance-procedure-2026-11-17.md`: baseline catalog inspection excludes ledger and queue/lease row counts; optional version-only ledger access is separately listed as **DEFERRED**. Updated owner workflow: existing database permission alone never authorizes execution. These reconcile the older table/step with the owner's baseline-only decision; no SQL or hosted setting changed.

Hosted inspection remains blocked: verified narrow-role/profile/effective permissions/TLS evidence unavailable; support inquiry remains unsent. Owner-confirmed development/testing and synthetic-only data classification is retained. Two accounts, controlled inboxes, delivered emails, genuine session/revocation and direct Data API/privacy tests remain unexecuted and require the existing separately scoped approvals. No local pass closes them.

## Phase 3 — fresh built frontend/API acceptance

- `P E/audit_local.py build`: fixture-configured TypeScript **1.172 s** and production Vite pipeline **3.656 s** pass; new security build in E/frontend-build preserves existing dist.
- Separate integration build: `node web/node_modules/vite/bin/vite.js build web --config web/vite.acceptance.config.ts --outDir E/integration-dist`, with fixture API port 8015 and fixture Supabase configuration: pass, runner **2.078 s**.
- `node scripts/check_batch4_frontend.mjs` with explicit adapter/build/output paths: **nine scenarios passed**, runner **27.718 s**, zero page/unexpected-console errors. Real loopback API and built static assets; Auth, discovery, data and PDF are controlled fixtures. Preview/Open/Download hashes match, and the harness also checks nonempty PDF content. Two expected 404 console errors are recorded separately.
- `node --test tests/acceptance_harness.test.mjs`: **two passed, zero failed/skipped, 690.8146 ms**; occupied API port refused without contacting it, browser-startup failure releases fixture listeners.

Intended production domains/HTTPS/security-header/CORS/redirect configuration remain unaccepted. No live frontend settings or production service changed.

## Phase 4 — recovery gate

Reviewed the existing backup/restore/rollback runbook. No actual backup, export, isolated destination, measured RPO/RTO or known-good reviewed release identity was supplied. Preparing another generic runbook cannot close the gate. Actual restore and rollback remain **BLOCKED**; no database or backup operation performed. Git index remains untouched; no release tag/commit/artifact publication.

## Phase 5 — runtime and operations

`P E/run_checks.py backend` expands to `P -X utf8 -m pytest tests -q -rs --tb=long --durations=10 --basetemp=E/backend-temp -o faulthandler_timeout=120 --junitxml=E/backend.xml`: **395 passed, zero failed, seven skipped, one warning, 182.52 s**. Seven skips: one hosted two-account Auth test, three paid-provider discovery cases and three POSIX-only shell cases. Full traceback-enabled log and JUnit retained; no retries. Existing Starlette/httpx deprecation is the sole backend warning. `P -m ruff check src tests scripts`: **All checks passed**.

`P E/runtime_probe.py`: **passed**, runner **27.250 s**, real local PDF/navigation, malformed PDF rejection, fixture-brokered Chromium, native English OCR, Arabic engine and cached offline embedding. Stage milliseconds: asset **15**, valid PDF **1,157**, malformed **718**, browser **1,547**, OCR worker plus cleanup **17,000**, embedding **6,047**; platform rounded to zero. Explicitly blank provider/Supabase settings; only local OCR/cache paths are read privately from configuration. This verifies execution and cache compatibility, not numerical OCR accuracy, financial completeness, hosted behavior or Linux resources.

Existing ten-minute Windows fixture load and worker measurements remain dated November 20 evidence, not new capacity results. No reason from the lock patch justifies changing operational limits or repeating load runs solely to accumulate passes. Cloud monitoring/alerts/capacity remain unverified.

The November Chromium launch/cleanup failure remains open. Later passing tests cannot establish its original cause. Current diagnostics retain stage boundaries and fail-closed cleanup behavior; no speculative browser workaround was applied.

## Phase 6 — approved read-only Linux investigation

Initial read-only availability check found the installed default WSL2 distribution stopped. The owner explicitly approved starting **only that existing distribution** for a bounded read-only runtime/Docker check, with no daemon startup/settings/images/hosted operations. Started the approved instance and left it running as disclosed rather than risk terminating another application's work.

Results (`linux-approved-inspection.json`): Linux **x86-64**, default inspection identity UID **0**, Docker CLI **28.5.1**, **Docker Unix socket absent**. Root here is the shell's inspection identity, not successful non-root application validation. Follow-up read-only feasibility found existing dockerd/containerd binaries, a daemon configuration file and **three existing container directories**; configuration/record contents were not exported. Root filesystem free space reported **996,987,048 KiB** at observation, not a storage guarantee. No Docker daemon or container was started.

Starting the default daemon might activate unrelated existing workloads. Do not treat approval for WSL inspection as approval to start that daemon. Required next action: a separately reviewed disposable container runner or an owner-provided working isolated daemon, with explicit image-download/build/disk/network/cleanup scope. Linux images, non-root execution, sandbox/containment, OCR/ONNX, resource limits, graceful shutdown, SBOM/image scan and Render remain **NOT EXECUTED**. Existing GitHub workflow remains manual, contents:read, no secrets/deployment/publication; nothing dispatched.

## Final decision and handoff

**NOT READY — CRITICAL BLOCKERS REMAIN.** Remaining gates: minimum-privilege Supabase access; hosted schema/Auth/RLS/privacy and delivered emails; intended-host frontend/security configuration; actual isolated restore and reviewed rollback identity; intermittent Chromium reliability, cloud monitoring and target capacity; Linux/container/Render validation. No stage is passed from planning or mock evidence. Unsupported reports remain outside verified scope, including Krishana and Arabic Aramco without required financial evidence.

Next owner action in roadmap order remains the prepared Supabase support feasibility inquiry, without authorizing SQL or permission changes. The stopped WSL prerequisite was resolved only to the extent explicitly approved above. Future hosted tests still need their individual account/inbox/write/cleanup approvals. No staging, commit, push, workflow dispatch, production deployment, credential change or hosted operation occurred.

Files changed: `pyproject.toml`, `uv.lock`, `tests/test_dependency_security.py`; `docs/VERIFICATION.md`, `docs/TODO.md`, `docs/DECISIONS.md`; this report; `docs/evaluations/production-acceptance-roadmap-2026-11-12.md`, `deployment-readiness-2026-10-26.md`, `autonomous-acceptance-2026-11-19.md`, `phase2-auth-rls-email-plan-2026-11-16.md`, `phase2-hosted-acceptance-procedure-2026-11-17.md`, `phase2-owner-readonly-workflow-2026-11-17.md`. Private helpers, adapter, reviewed lock-hash requirement, before-state copies, build outputs and logs are beneath E. No frontend source, migration, application security/financial logic or production configuration changed.
