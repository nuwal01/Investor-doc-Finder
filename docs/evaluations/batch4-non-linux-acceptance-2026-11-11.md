# Batch 4 — non-Linux production acceptance

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

Date: 11 November 2026, Asia/Calcutta. **Public launch remains blocked.** Windows passes do not establish Linux/Render compatibility, hosted privacy, email delivery, credential revocation or recoverability.

Statuses: **PASS** = executed with evidence; **FAIL** = executed and failed; **BLOCKED** = missing prerequisite; **NOT RUN** = intentionally not attempted; **DEFERRED** = explicitly postponed. A local PASS closes only its stated boundary.

## Baseline and safe execution boundary

Read the nine requested documents, relevant source/tests, `docs/AGENTS.md` and `docs/CODEX_CONTEXT.md`. Source supersedes dated documentation. Existing production acceptance script uses Vite preview and a relative `/api` request; it cannot establish proxy-independent integration. Existing browser tests mock Auth and API. Reused those suites and added a separate real-API static-build path rather than relabeling mocks.

Initial and final `git status --short` show untracked `.dockerignore`, `.env.example`, `.github/`, `.gitignore`, `.python-version`, `Dockerfile`, `docs/`, `pyproject.toml`, `scripts/`, `src/`, `supabase/`, `tests/`, `uv.lock`, `web/`. There is no HEAD (`git rev-parse --verify HEAD` reports `Needed a single revision`). No tracked modification list exists to substitute for this untracked inventory. Existing files were preserved; no staging, commit, tag, push, Actions dispatch, deployment, production writes, schema/configuration changes or credential rotation occurred.

Sandbox command creation failed twice with `helper_unknown_error: setup refresh had errors`. Read/test commands then used the approved external runner. Git required a **command-local** `-c safe.directory='D:/soft/Ai agents/Investor Doc Finder'`; no global Git setting changed. Missing root `AGENTS.md` was recorded; the supplied user instructions and `docs/AGENTS.md` apply.

Versions verified: Python **3.12.13**, Node **24.16.0**, npm **11.13.0**, uv **0.11.23**, FastAPI **0.143.0**, Uvicorn **0.54.0**, pytest **9.1.1**, Ruff **0.17.0**, PyMuPDF **1.28.2**. Installed frontend: React/React DOM **19.3.0**, TypeScript **7.0.2**, Vite **8.3.4**, Playwright **1.64.0**, Supabase JS **2.117.3**, Tesseract.js **7.0.0**. `uv lock --check` and `uv pip check` pass; 63 installed Python packages compatible. Installed npm lock-entry versions match the root locks (52 installed web entries, 2 database entries; optional platform omissions are not version mismatches). No dependency upgrade was made.

`.local/batch4-inventory.json` records source/lock/build SHA-256, runtime versions and variable-name presence only. It is a **working-copy snapshot taken during Batch 4**, not a pre-edit snapshot or reviewed release identity. Generated assets are a dedicated local acceptance build, not deployable production configuration.

Existing loopback services on 8000/5173 were observed and left alone. New integration uses 8015/4175 and cleans up its own servers. Backend `.env` contains provider/Supabase variables; frontend `.env` has public Supabase variables and an empty API URL. No isolated disposable Supabase project declaration, controlled inbox authorization, backup destination or finite paid-provider allowance was established. Historical dedicated application-project/accounts evidence is not authorization to use the populated project for destructive acceptance. **Hosted writes and paid discovery were disabled.**

Previous passing records: backend 328/4 skipped, browser/runtime 60, diagnostic 9, two 20-start Chromium cohorts and production build, dated 10 November. Historical pre-broker stalls remain unexplained. This batch's results below supersede counts only, not the historical failure evidence.

## Exact executions and results

Commands run from repository root in PowerShell; `*>` logs are retained under `.local/`. Python suite environment: `IDF_RUN_LIVE_TESTS=0`, `IDF_RUN_LIVE_AUTH=0`, `IDF_BROWSER_RUNTIME_TESTS=1`; paid-provider key variables were blank for that invocation. No live opt-in was enabled.

| Status | Command / check | Exact result and evidence |
|---|---|---|
| PASS | `.venv/Scripts/python.exe -m pytest -q -rs --tb=short --durations=10` | **330 passed, 4 skipped, 1 warning, 252.30 s**; `batch4-backend.log` |
| PASS | `.venv/Scripts/python.exe -m pytest tests/test_batch4_acceptance.py -q -rs --tb=short` | Initial five cases: **5 passed, 1 warning, 1.30 s**. Expanded file: **10 passed, 1 warning, 6.33 s**. Final fixture-feedback confirmation: **10 passed, 1 warning, 6.91 s**; `batch4-additional.log`, `batch4-additional-final.log`, `batch4-additional-confirmation.log`. Do not add repeated cases again. |
| PASS | `npm.cmd --prefix web test` | **34 passed**, desktop/mobile, 1.8 min, no retries; `batch4-browser.log`. Auth/API HTTP mocked, Vite development server. |
| PASS | `npm.cmd --prefix tests/db test` | **11 passed, 0 failed/skipped**, 3904.9684 ms; `batch4-db.log`. Real four SQL migrations in embedded PGlite, simulated Auth claims. |
| PASS | `npm.cmd --prefix web run build -- --config vite.acceptance.config.ts` | TypeScript and Vite production build pass, **1,971 modules**, Vite **1.97 s**; `batch4-build.log`. Same base Vite config, environment-file loading disabled. |
| PASS | `node scripts/check_batch4_frontend.mjs` | Final **9 scenario checks passed**, zero page exceptions or unexpected console errors; `batch4-built-frontend-console.log`, `batch4-built-frontend.json`. Expected 404 console messages from cancelled-task polls are retained as counts. Earlier 5-, 7- and 9-check runs retained separately; not additional independent tests. |
| PASS | `.venv/Scripts/python.exe -m scripts.check_production_runtime --embeddings` | Synthetic PDF/navigation, malformed rejection, real Chromium broker, English OCR, Arabic engine and offline embeddings pass on **win32**, `non_root_linux=false`; `batch4-runtime.log`. |
| PASS | `.venv/Scripts/python.exe -m scripts.check_batch4_documents` | **9 retained PDFs checked: 8 content passes, 1 expected content rejection**; `batch4-documents.json`, resumed log. No network/provenance refresh. |
| PASS | `.venv/Scripts/ruff.exe check src tests scripts`; `node --check scripts/check_batch4_frontend.mjs` | No findings/syntax errors. |
| PASS | `uv lock --check`; `uv pip check`; `npm.cmd --prefix web ls --depth=0` | Frozen graph resolves, Python environment compatible, direct frontend versions as above. |
| PASS | `.venv/Scripts/python.exe -m scripts.check_batch4_inventory` | Three nonempty configured server-secret values compared in memory: **zero matches in 3 assets and 183 source/test/script/manifest files** at final snapshot. No values printed. Installed npm version comparison passes. Not an unknown-secret scanner. |

The complete suite ran before the new acceptance file existed: **330 existing backend passes + 10 new passes = 340 distinct backend cases**, not a claimed single 340-case full-suite run. Browser/runtime/OCR checks inside the backend suite overlap its total. The separate 34 browser tests, 9 built-integration scenario checks and 11 database tests are different counts.

Build environment, process only:

```powershell
$env:VITE_API_URL='http://127.0.0.1:8015'
$env:VITE_SUPABASE_URL='https://idf-fixture.supabase.co'
$env:VITE_SUPABASE_PUBLISHABLE_KEY='sb_publishable_browser_fixture'
npm.cmd --prefix web run build -- --config vite.acceptance.config.ts
```

`vite.acceptance.config.ts` imports the actual base config and disables `.env` loading. The static Node server has no API proxy. The fixture app injects controlled discovery, source bytes, in-memory personal/catalogue stores and an exact-token Auth transport into the **real FastAPI app**; production routes/dependencies are not replaced by browser API mocks. This is meaningful local integration, **not hosted Auth/RLS or financial verification**. The synthetic PDF's verification metadata is explicitly a fixture.

## Failures, skips and interrupted runs

- **FAIL, corrected harness:** first load attempt failed before sustained measurement: `ctypes.ArgumentError` / `OverflowError: int too long to convert`. Corrected the Windows memory-query HANDLE signature; no application/resource limit changed. Preserve `batch4-load.log`.
- **NOT COMPLETED:** initial corrected load and initial document process lost their execution sessions and produced no completion JSON. No surviving matching process was found. Preserve empty `batch4-load-final.log` / `batch4-documents.log`; elapsed work is unknown and not counted. Restarted as hidden finite processes with progress checkpoints and separate resumed logs.
- A summary helper initially read PowerShell's UTF-16 npm JSON as UTF-8 and failed decoding. Reading with UTF-16 yielded the actual audit results; the scans themselves did not fail.
- Backend skips: **3** `tests/test_live_discovery.py` paid searches (RR Kabel 2022, Microsoft 2024, Apple 2024); **1** `tests/test_api.py::test_live_supabase_two_account_rls`. Missing safe isolated-project authorization/accounts and explicit paid allowance; these are **BLOCKED**, not passed.
- Existing Starlette/httpx TestClient deprecation warning remains. No application assertion failure occurred in the complete backend, added acceptance, browser or database collections.

## Frontend, security and lifecycle acceptance boundaries

| Task | Local result | Remaining gate |
|---|---|---|
| Startup/API URL/deep link | PASS: static `/recovery` loads and calls explicit API origin `/api/health`; no development proxy | BLOCKED: intended production HTTPS domains/build configuration and hosting rewrite |
| Auth/loading/empty/error states | PASS: existing 34 UI fixtures; real-API fixture login and B's empty history | BLOCKED: real signup/confirmation/login/refresh/revocation/password flows |
| Search/progress/completion/history/saves | PASS: real API submission/polling, saved/history UI and private state reset | Discovery/store dependencies are fixtures; hosted persistence not certified |
| Details/PDF/navigation | PASS: built UI evidence panel, physical page 2, Preview/Open/Download equal SHA-256 | PDF rendering on deployed security policy/origins remains pending |
| Source failure/cancel/retry | PASS: unavailable source yields no fabricated report; API history deletion cancels slow task; UI reports unknown and manual polling sends no new search | UI has no dedicated cancel control; API cancellation is the exercised path |
| Invalid/unknown/restarted tasks | PASS: 422 invalid UUID, 404 unknown/restarted, no automatic resubmission; existing expiry tests included | Abrupt host failure and hosted history reconciliation not certified |
| CORS/auth | PASS: permitted preflight; unauthorized origin preflight 400/no allow-origin; anonymous/invalid token 401 independently | Intended HTTPS origin not selected; CORS is not authentication |
| PDF integrity/security | PASS: same hashes; changed/incomplete bytes and source failure return 502 JSON; `application/pdf`, safe disposition, `private, no-store`; source outage preserves verification | Existing PDF CSP is `sandbox`, `nosniff` set. Whole-site CSP/referrer/frame/HTTPS headers need hosting configuration and browser validation |
| API startup/shutdown | PASS: real loopback Uvicorn idle/search/delivery/controlled-parser/real-browser graceful shutdown, owned leaders and private directories removed | Uses `server.should_exit` on Windows; not POSIX SIGTERM or Render drain proof |
| Restart persistence | PASS: new TaskManager forgets active IDs, interrupted history becomes failed, fixture saved/catalogue state retained | In-memory store reused in this test; **not a process-external database durability test** |
| Readiness/liveness | PASS: full-suite bounded/cached/single-flight dependency timeout/recovery, cleanup failure, sanitized health, provider-independent liveness | Supabase is mocked; hosted outage/recovery, alerts and Render routing/restart remain blocked |

Production API URL contract is an origin **without `/api`**; `api.ts` appends `/api`. Supplying a base ending in `/api` would duplicate the segment. The populated local frontend has no explicit API URL and relies on its local topology; do not publish that build unchanged. This batch changes no production configuration. No complete deployed CSP/referrer/frame policy was available to certify, and PDF-response CSP alone does not provide one.

## Windows load and resource evidence

The finite load command is `.venv/Scripts/python.exe -m scripts.check_batch4_load`. It uses real ASGI routes in one process with two fixed fixture users, bursts of 16 search submissions plus four PDF deliveries every two seconds, unchanged production admission/provider limits, and continuous live/ready checks. Quota rejection after each user's 20 accepted searches is expected; the test does not rotate synthetic identities to bypass the limit. Auth/source/discovery/stores are fixtures; no actual provider requests occur. It samples harness RSS/peak RSS and retained task count, total CPU time, request latency, response counts and cleanup duration. Progress is checkpointed separately from completion.

Completion metrics are recorded below after the finite run finishes. A ten-minute ASGI fixture pass cannot establish TCP throughput, OCR-heavy sustained capacity or Render sizing.

Separate command `.venv/Scripts/python.exe -m scripts.check_batch4_workers` runs three cohorts of two concurrent retained **12,629,336-byte** Tullow PDFs plus real fixture-brokered Chromium. Limits are unchanged. Samples count owned worker leaders, their RSS and owned temporary bytes; Chromium descendant RSS is **not** included in the leader sum. Existing complete-suite tests separately exercise parser/browser saturation, repeated cancellation, slow/truncated responses, interrupted delivery, queue expiry, per-user/global admission and controlled aggregate provider budgets. Offline runtime smoke exercises both OCR engines and the model. These separate checks must not be described as ten minutes of combined OCR/browser/parser load.

**PASS — worker cohorts:** all three passed in **12.781 / 12.891 / 12.969 seconds**. Across **159 samples**, maximum summed worker-leader RSS was **130,277,376 bytes**, maximum owned temporary storage **32,472,634 bytes**. Each round ended with **zero remaining owned leaders and zero owned directories**, and healthy resource gates. Evidence: `batch4-workers.json` / `.log`. No full descendant-tree RSS/CPU claim follows. The reused process-liveness helper imports existing TestClient fixtures, emitting the same nonfatal deprecation warning.

**NOT RUN — representative combined sustained workload:** ten minutes of simultaneous OCR-heavy parsing, real browser rendering, network socket deliveries and all-descendant CPU/RSS sampling. The safe bounded checks above cover those components separately; they do not establish that combined capacity. Queue-wait percentiles and full-tree CPU/disk-pressure limits were not measured by the sustained ASGI harness. This remains a capacity-acceptance gap; do not mark all non-Linux capacity work closed.

## Search accuracy

The complete backend suite includes frozen identity/year/language/basis/provenance, annual-vs-sustainability, statements/notes/audit, malformed/incomplete/OCR limitations, warm/fresh cache constraints, redirect/SSRF and delivery regressions. No verification rule changed.

Retained content passes: **Tullow Oil 2024, Hermès 2022, Hikma 2022, Krishana FY2023–2024, Apple FY2022–2023, Sasol FY2023–2024, Turkcell 2023, Kosmos 2022**. These are the actual retained requests, not silently substituted requested years. They do not prove fresh discovery or source availability. The Limak 2024 packet remains rejected.

| Requested unresolved case | Current conclusion |
|---|---|
| Avianca 2024 | BLOCKED for live re-evaluation; historical financial/monthly candidates lacked complete annual identity and alternatives denied access |
| Limak Çimento 2024 | PASS safe rejection of retained packet; qualifying requested English annual report still unverified |
| Aeroméxico 2023 | BLOCKED for live re-evaluation; historical 403 and audited/quarterly packets insufficient |
| Tecpetrol 2023/2024 | BLOCKED for live re-evaluation; prior Spanish/quarterly/bond/older material did not establish requested complete English report |
| Aramco Arabic 2023 | BLOCKED for new source/content acceptance; Arabic engine smoke passes but financial-table accuracy remains unresolved |

See the dated [international evidence](international-2026-10-25.md) and [first-search evidence](first-search-2026-10-25.md). No paid providers were called. Unsupported companies remain unsupported; no issuer/year/language/type substitution was introduced.

## Scans

Scanner versions: **pip-audit 2.10.1**, **npm 11.13.0**. Commands:

```powershell
uv export --frozen --no-dev --extra embeddings --no-hashes --no-emit-project -o .local/batch4-runtime-requirements.txt
uv tool run pip-audit --version
uv tool run pip-audit --no-deps --disable-pip -r .local/batch4-runtime-requirements.txt -f json -o .local/batch4-runtime-audit.json
uv export --frozen --extra embeddings --no-hashes --no-emit-project -o .local/batch4-dev-requirements.txt
uv tool run pip-audit --no-deps --disable-pip -r .local/batch4-dev-requirements.txt -f json -o .local/batch4-dev-audit.json
npm.cmd --prefix web audit --json > .local/batch4-web-audit.json
npm.cmd --prefix tests/db audit --json > .local/batch4-db-audit.json
```

**PASS:** runtime 56 dependencies, development 63 dependencies, zero skipped/known findings; both npm audits zero vulnerabilities. No broad exclusions/advisory ignores. Advisory results describe this Windows dependency graph, not exploitability or future image safety. **BLOCKED:** approved general repository secret scanner unavailable (`gitleaks`/`trufflehog` not found); exact known-secret comparisons are narrower. **BLOCKED:** Linux image/OS/browser scan because no Linux image has been built. **BLOCKED:** historical credential revocation remains unconfirmed regardless of these scans.

## Hosted, email, backup and release handoff

**No isolated hosted acceptance ran. No emails were genuinely delivered. No current hosted two-account RLS test ran. No backup or restoration was performed. No credential rotation was confirmed.** These are all BLOCKED on explicit prerequisites, not local passes. Backup mechanism/frequency/retention/RPO/RTO/operator authority remain unknown. No previous known-good release artifact/configuration was established.

[OPERATIONS.md](../OPERATIONS.md#batch-4-release-hosted-acceptance-and-recovery-handoff--11-november-2026) contains the exact isolated-project gate, four migration IDs, read-only ledger/index/policy/grant/relationship queries, two-account test command and supplemental checks, SMTP/DNS/Auth redirect settings, controlled-inbox actions, restore sequence, release/rollback checklist and owner-only revocation steps. No production setting or schema was altered to unblock a test.

## Consolidated R01–R14 decision

| ID | Current status | Batch 4 work / evidence | Remaining owner/runtime action | Public-launch blocker? |
|---|---|---|---|---|
| R01 | BLOCKED — manual P0 | Known-value source/assets scan clear; revocation checklist | Revoke exposed credentials, replace privately, verify and record closure | **Yes** |
| R02 | PASS — closed locally | Full 330-pass backend includes fetching/cache/redirect regressions | Preserve protections; target-runtime acceptance separately | No local defect outstanding |
| R03 | BLOCKED — Linux/Render | Windows installed-runtime smoke; no Linux claim | Build/scan representative image, validate non-root sandbox and runtime assets | **Yes** |
| R04 | BLOCKED — email/Auth | UI fixtures pass; controlled-inbox checklist prepared | SMTP/sender/DNS, confirmation/recovery delivery, expiry/reuse and login acceptance | **Yes** |
| R05 | PASS local / BLOCKED hosted | Production build, static real-API integration, CORS/PDF integrity; public-only build | Approved HTTPS domains/API URL, redirects, SPA rewrite and site security headers | **Yes** |
| R06 | PASS local controls / target capacity pending | Admission/provider/queue tests, finite fixture load and worker measurements | Representative combined load, full process-tree metrics, plan sizing and provider spending controls | **Yes** for target acceptance |
| R07 | PASS Windows / BLOCKED Linux | Owned parser/browser cleanup and pressure regressions; Uvicorn shutdown | Linux detached Chromium containment, cgroups, OCR/ONNX address-space fit, exhaustion | **Yes** |
| R08 | PASS embedded / BLOCKED hosted | 11 PGlite migration/policy tests; isolated ledger/RLS runbook | Isolated current schema/grants/indexes and two-account API/Data API checks | **Yes** |
| R09 | PASS local / BLOCKED hosted | Bounded readiness/liveness tests and Windows shutdown | Actual Supabase outage/recovery, alerts/log retention, Render health routing/restart decision | **Yes** |
| R10 | PASS local lifecycle / BLOCKED recovery | Interrupted-task/store boundary, source/lock/build manifest, release/restore runbook | Reviewed release identity, previous good artifact, actual backup/isolated restore and rollback rehearsal | **Yes** |
| R11 | PASS Windows dependencies / BLOCKED image | 56/63 Python and both npm audits clear | Linux image/OS/browser scan; retain advisory review | **Yes**, image part under R03 |
| R12 | DEFERRED scaling | One-process limits retained; restart/unknown-task behavior tested | Durable task routing/state and shared quotas before horizontal scaling | No, if one worker/instance enforced |
| R13 | PASS frozen/local safe failure; live cohort BLOCKED | Eight retained content passes, Limak rejection, full regression suite | Declare supported scope and authorize finite live cohort/latency evaluation; unresolved companies stay unsupported | Scope/acceptance decision; not every issuer must pass |
| R14 | PASS Batch 4 ledger; DEFERRED unrelated cleanup | Linked current evidence/runbooks into existing docs; preserved historical failures | Older unrelated links/coverage wording cleanup | No |

Linux/Render gates explicitly retained: actual Linux packaging and immutable provenance, sandbox, detached-descendant termination, Arabic WASM under parser bounds, cold/warm ONNX resource fit, cgroup/CPU/PID/tmp exhaustion, complete image scan, target shutdown and readiness routing, plan selection and sustained target capacity. Historical Windows startup stalls were not explained by passing cohorts.

## Modified files

New acceptance-only files: `scripts/batch4_fixture_api.py`, `scripts/check_batch4_frontend.mjs`, `scripts/check_batch4_inventory.py`, `scripts/check_batch4_load.py`, `scripts/check_batch4_documents.py`, `scripts/check_batch4_workers.py`, `tests/test_batch4_acceptance.py`, `web/vite.acceptance.config.ts`, this report. Existing operational/evaluation/verification/TODO/guardrail/decision/Render documentation receives targeted links and evidence updates. No `src/` production behavior, dependency lock, migration, production integration or populated environment file changed. Generated fixture assets/evidence stay local.
