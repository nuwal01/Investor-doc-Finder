# Runtime diagnostics and local acceptance — 24 November 2026

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

15 December follow-up — Additional Windows shutdown runs and per-process renderer diagnostics are recorded in the [Chromium reliability investigation](chromium-reliability-investigation-2026-12-14.md). The original startup timeout remains open.

Status: **LOCAL DIAGNOSTIC BATCH VALIDATED; INTERMITTENT RELIABILITY AND HOSTED/INFRASTRUCTURE GATES OPEN. NOT READY — CRITICAL BLOCKERS REMAIN.** This report supplements the [master execution checklist](autonomous-acceptance-2026-11-19.md), preserving its historical failures and external gates.

## Scope and implementation

Reviewed current project instructions, runtime preflight, worker ownership/cleanup, renderer and browser diagnostics, relevant lifecycle tests, current roadmap, access proposal and acceptance evidence. No hosted operations, provider calls, normally configured API services or revalidation workers were started. Tests used only fixture API instances, including owned loopback Uvicorn listeners. The owner-approved baseline metadata design still has no verified hosted access profile; ledger access is deferred and the support inquiry remains unsent. No new approval is inferred from continuing local work.

The November 20 offline capability probe failed with only a ProviderError category. Add fixed stage names and monotonic elapsed milliseconds to the real offline preflight CLI: platform, Arabic asset, valid PDF, malformed PDF, browser, OCR worker/cleanup and optional embedding. Original exceptions and cancellation propagate unchanged. No settings, paths, URLs, exception messages or document contents enter this diagnostic output. The overall 150-second probe budget and all worker/resource limits are unchanged. OCR worker and cleanup remain a combined stage, so its duration must not be described as pure recognition time.

The current full backend run reproduced a browser-entry failure. Add opt-in cleanup substage timings (graceful close, owned termination, pipe communication and Job Object exit wait) using the existing bounded browser diagnostic collector. The one-second graceful slice and five-second total cleanup budget are unchanged. Two injected cleanup-wait regressions verify that timeout still marks capacity unhealthy, closes the job handle and raises runtime_busy. These changes improve attribution; they are not a startup workaround or a demonstrated correction of the intermittent failure.

Application/test files changed in this batch:

- `src/runtime/preflight.py`
- `scripts/check_production_runtime.py`
- `src/runtime/processes.py`
- `src/tools/renderer.py`
- `tests/test_preflight_diagnostics.py` (new)
- `tests/test_browser_diagnostics.py`

## Environment and exact evidence

`E = .local/acceptance-2026-11-24`; `P = E/python/Scripts/python.exe`. The old virtual-environment launcher points to an unavailable desktop runtime. A fresh local adapter uses installed Python **3.12.14**, created with `venv --without-pip`, and a .pth reference to the existing project site-packages. No package installation, dependency upgrade or owner environment edit. Original adapters and logs preserved.

Test processes explicitly disable `IDF_RUN_LIVE_TESTS` and `IDF_RUN_LIVE_AUTH`, blank all five provider/Supabase credential settings, enable the existing local Chromium runtime and use a fresh workspace-local pytest basetemp for each run. No hosted endpoint or customer data is used. Browser/lifecycle runs require local loopback sockets and owned subprocess execution outside the restrictive tool sandbox.

| Command / attempt | Result | Evidence |
| --- | --- | --- |
| `P -m pytest tests/test_preflight_diagnostics.py tests/test_runtime_controls.py -q -k 'preflight or prerequisite or failure_identifies or cancellation_propagates or cli_failure' --tb=long` | Initial sandbox setup: **1 passed, 6 errors, 34 deselected, 1 warning, 4.13 s**. Shared system pytest temp directory denied; no application assertion failure. | `E/focused.log` |
| Same command with `--basetemp=E/focused-temp` | **7 passed, 0 failed, 34 deselected, 1 warning, 1.41 s** | `E/focused-local-temp.log` |
| `P -X utf8 -m pytest tests -q -rs --tb=long --durations=15 --basetemp=E/backend-temp -o faulthandler_timeout=120 --junitxml=E/backend.xml` | **390 passed, 1 failed, 7 skipped, 1 warning, 216.79 s** | `E/backend.log`, `E/backend.xml` |
| `P -X utf8 -m pytest 'tests/test_batch4_acceptance.py::test_loopback_uvicorn_graceful_shutdown_with_active_work[browser]' -q -s --tb=long --durations=5 --basetemp=E/browser-reproduction-temp` | Unchanged individual reproduction: **1 passed, 0 failed, 1 warning, 2.82 s**; case **1.68 s** | `E/browser-reproduction.log` |
| `P -X utf8 -m pytest tests/test_preflight_diagnostics.py tests/test_batch4_acceptance.py tests/test_browser_diagnostics.py tests/test_browser_lifecycle.py tests/test_runtime_controls.py -q -rs --tb=long --durations=10 --basetemp=E/lifecycle-temp` | **77 passed, 0 failed/skipped, 1 warning, 81.23 s** | `E/lifecycle.log` |
| `P -X utf8 E/runtime_probe.py` | **Passed**: actual local PDF/navigation, malformed rejection, Chromium fixture broker, English OCR, Arabic engine and offline embedding. Provider/Supabase credentials explicitly blank; only local engine/cache paths read privately. | `E/runtime-probe.log` |
| `P -m ruff check src tests scripts` | **All checks passed** after all source/test changes | `E/ruff.log` |
| `P -X utf8 -m pytest tests -q -rs --tb=long --durations=15 --basetemp=E/backend-final-temp -o faulthandler_timeout=120 --junitxml=E/backend-final.xml` | Final diagnostic code: **393 passed, 0 failed, 7 skipped, 1 warning, 202.37 s** | `E/backend-final.log`, `E/backend-final.xml` |

The warning is existing Starlette/httpx deprecation. Seven full-suite skips are three paid-provider cases, one hosted two-account Auth case and three POSIX-only shell cases. No retry plugin or automatic retries. Explicit investigative reruns do not erase failures or prove reliability.

Offline probe stage timings in milliseconds: platform **0.000**, Arabic asset **16.000**, valid PDF **1,203.000**, malformed PDF **734.000**, browser **1,672.000**, OCR worker/cleanup **14,109.000**, embedding **5,938.000**. Zero is timer resolution, not literally no work. No OCR accuracy/financial-completeness or Linux/Render claim. The old undifferentiated capability-probe failure remains unexplained.

No frontend or dependency files changed. Frontend/build/SQL/advisory checks were not repeated solely for passing counts; their November 19–21 results remain historical. Eight new regression cases account for the increase from the previous 385-test pass total to 393. The earlier 390-pass/one-failure run had the six preflight cases but preceded the two cleanup cases.

Read-only infrastructure recheck: `wsl.exe --list --running --quiet` returned **-1** under the tool sandbox; permitted unsandboxed repetition returned **0** with an existing running distribution. `P E/docker_availability.py` privately verified the default WSL2 instance was already running, then tested only `/var/run/docker.sock` inside that instance. The socket test returned **3 (absent)**; no Docker server was queried, no distribution/daemon started and no build attempted. Evidence: `E/wsl-availability.json`, `E/wsl-availability-unsandboxed.json`, `E/docker-availability.json`. Linux container validation remains blocked; local shell ownership checks from November 20 are not new container evidence.

Documentation changed: this report, VERIFICATION, TODO, GUARDRAILS, DECISIONS, the acceptance roadmap, master acceptance report and deployment-readiness evaluation. Private local helpers/runtime adapter and all new logs reside beneath E. Existing evidence and local work were preserved.

`P E/check_changed_evidence.py`: current private-value comparison (exact, URL-encoded, JSON-escaped and base64) covered **242 repository text files, 10 batch logs/XML files and three existing frontend files**, **zero matches**. Values remained in memory; no values or credential fingerprints retained. This is not a new general entropy/advisory scan and cannot establish absence of unknown historical secrets or secrets embedded in images. `E/current-secret-comparison.json` records counts only. Git index remains empty. A broad local helper-file discovery encountered sandbox-denied cache/temp directories; it was not a completed scan and no rights were changed. The stated comparison used explicit accessible inventories instead.

## Reproduced failure: evidence and limits

Exact ID: `tests/test_batch4_acceptance.py::test_loopback_uvicorn_graceful_shutdown_with_active_work[browser]`.

First failing wait: `asyncio.wait_for(entered.wait(), 15)`, raising TimeoutError. This is the test-only wait for the broker's first fetch, before the test normally requests shutdown. Stage evidence from the complete new traceback:

- Owned Python-side launch: **89.620 ms**.
- Node bootstrap: **363.012 ms**; Playwright import: **510.893 ms**; executable discovery: **0.077 ms**.
- Chromium launch began at **1,131.788 ms** since diagnostic creation; no completion event before cancellation/cleanup began at **15,293.770 ms**.
- Cleanup failed after **5,008.029 ms**; overall render **20,260.864 ms**. The initial trace did not distinguish pipe communication from job exit waiting; the new cleanup stages will support that distinction on a future failure.

This locates the delay inside Chromium launch, before navigation or document parsing. It does **not** identify the Chromium/OS cause, establish CPU/memory pressure or rule contention in/out. The initial cleanup failure is likewise unresolved. An unchanged individual pass is evidence of intermittency, not repair. The original November 20 cause cannot be retroactively inferred from this new trace. Do not increase deadlines or relax containment based on these observations.

## Remaining gates and decision

Phase 1 owner-confirmed credential rotation and November 16 runtime checks remain historical evidence; unknown historical credential values cannot be exhaustively ruled out. November 19/20 clean audits and frontend checks are dated evidence, not fresh November 24 execution.

Phase 2 hosted metadata access, actual Auth/RLS equivalence, dedicated two-account tests and delivered confirmation/recovery emails remain blocked. Baseline catalog design approval does not authorize connection, role provisioning or SQL. Phase 3 intended HTTPS/origin/header/redirect acceptance, Phase 4 real isolated backup restoration and release identity, Phase 5 target monitoring/capacity and intermittent browser reliability, and Phase 6 real Linux image/runtime/Render validation remain open. Existing local fixture, browser, SQL and load results remain separately dated in the master ledger.

Krishana Phoschem remains **unverified / source_unavailable**. No OCR change or financial-table acceptance was attempted. **NOT READY — CRITICAL BLOCKERS REMAIN.** No staging, commit, push, workflow dispatch, publication, deployment, hosted operation or credential change.
