# Batch 4A — failure investigation, 13 November 2026

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

Subsequent [Batch 4B investigation](batch4b-safe-ocr-2026-11-13.md) prepares native Tesseract execution under the existing parser controls, without changing PowerShell policy/trust. No native engine/English data was found, and the owner requires approval before installation. Real OCR and Krishana acceptance remain blocked; the audit date is visually identified as 11 May 2024 on physical page 116. Batch 4A findings/results below remain historical and unchanged; the native route supersedes signing as the preferred preparation path, not as a passed engine test.

**NOT READY — CRITICAL BLOCKERS REMAIN.** Current Windows backend: **345 passed, zero failed, four skipped**. This does not explain or erase the historical six failures. One confirmed OCR error-classification defect was corrected; neither the historical deadline issue nor English OCR acceptance is closed. No hosted, Linux or Render acceptance occurred.

## Evidence boundary and environment

The November 12 result remains **334 passed, six failed, four skipped**, with a subsequent six-case cohort **five passed, one failed** (direct official PDF). The saved `.local/readiness-2026-11-12/backend.log` is empty. The owner confirmed no separate copy exists and authorized proceeding from retained IDs/assertion summaries. Complete original tracebacks cannot be recovered; the descriptions below are retained summaries, not reconstructed logs. Older `batch4-backend.log` reports a different 330-pass run and must not be substituted.

Both the original `.venv` and November 12 adapter refer to removed bundled interpreter paths. Created ignored `.local/batch4a-python` using the currently installed bundled Python **3.12.14**, with a `.pth` pointing to the existing `.venv/Lib/site-packages`. No packages, locks or old environments were replaced. The initial attempt with the previous adapter failed before pytest started. Results are current alternate-runtime Windows evidence, not an exact recreation of the November 12 host. Async tests ran outside the sandbox because the earlier sandbox socketpair restriction prevents normal asyncio startup. Live provider/Auth opt-ins were zero; local Chromium fixtures were enabled.

New complete stdout/stderr logs are under `.local/batch4a-2026-11-13/`. Each reproduction used a separate pytest process with `-vv --tb=long --durations=0`; no original test or timeout was changed. Passing runs have no failure traceback. `results.json` files retain each exit code and wall time, and the observation cohort has `timings.jsonl` without query/URL/credential payloads.

## The six historical failures

All six passed unchanged individually, again with diagnostic observation, again after the OCR fix, in the focused suite, and in the full suite. A fourth individual cohort validated the reproduction helper after adding a 180-second outer per-case bound (no production/test deadline changed). These are separate runs, not replacements for the historical failures.

| Exact test ID | Retained first failure | Classification and current finding |
| --- | --- | --- |
| `tests/test_accuracy.py::test_previously_verified_sustainability_cache_is_quarantined_and_search_continues` | Line 178: `result.report is None and search.calls > 0`; no report, but zero search calls; agent reached its limit around 5,063 ms. | Historical timing failure before discovery could continue; five-second fixture agent budget includes stale PDF revalidation. Current observation: 1,445.67 ms agent, 1,388.91 ms PDF content, then three fixture searches. No demonstrated stale-cache logic defect; reason for historical delay unknown. |
| `tests/test_international.py::test_documentless_official_page_gets_one_early_alternate_query` | Line 220: expected `COMPLETED`, got `LIMIT_REACHED`. | Historical timing outcome under five-second fixture budget. Current agent 2,148.37 ms; PDF content 2,120.40 ms. Correct alternate-query action order passes. No evidence the scheduler is defective in this run; original slow suboperation unknown. |
| `tests/test_reliability.py::test_direct_official_pdf_can_establish_company_after_full_verification` | Line 75: expected `COMPLETED`, got `LIMIT_REACHED`; repeated in November 12 diagnostics. | Intermittent fixture-budget deadline, still unexplained. Current agent 1,873.70 ms; detailed attribution below. No timeout change or claimed fix. |
| `tests/test_reliability.py::test_initial_pdf_name_mismatch_can_retry_after_official_legal_name_resolution` | Line 101: expected `COMPLETED`, got `COULD_NOT_VERIFY`. | Unresolved historical verification outcome, **not established as a deadline failure**. This fixture already had a 15-second budget before Batch 4A. Current two-worker run 3,274.26 ms; first name mismatch is rejected, official legal name is resolved, second verification succeeds. No obsolete fixture or application defect demonstrated. |
| `tests/test_tools.py::test_pdf_content_period_ignores_upload_path` | Line 147, awaiting verifier: `src/runtime/parser.py:52` raised `ProviderError('source_unavailable', 'PDF processing reached its time limit.')`, before period assertions. | Historical isolated-parser timeout. The parser default is 90 seconds, separate from the five-second controller fixtures. Current individual call passes in 2.36 seconds in the first cohort. No evidence of incorrect reporting-period extraction; original child-stage/resource state unavailable. |
| `tests/test_unfamiliar.py::test_exchange_filing_verified_without_turning_exchange_into_issuer_domain` | Line 127: expected `COMPLETED`, got `LIMIT_REACHED`. | Historical timing outcome under five-second fixture budget. Current agent 1,798.32 ms, PDF content 1,748.17 ms; issuer domain remains empty and exchange provenance is correctly retained. Original delay unknown. |

Inspected controller deadlines, action scheduling, stale revalidation, official legal-name resolution, exchange provenance, PDF worker/cleanup, fixture fetchers and historical verification/lifecycle reports separately. These tests use synthetic PDF/network/search fixtures and real isolated parser workers. They do not launch Chromium. Historical browser startup stalls therefore do not establish the cause of these six failures. Existing assertions and fixture budgets remain unchanged.

## Repeated deadline: known and unknown

The repeated direct-PDF case uses `tests/test_agent.py`'s **five-second** agent setting; production `Settings.max_elapsed_seconds` defaults to **120 seconds**. Enforcement is production controller code; the shortened value comes from the fixture. The independent parser deadline defaults to **90 seconds**, memory to **768 MiB**, CPU to **60 seconds**. No limits were enlarged.

In the successful observed direct-PDF run, total agent time was **1,873.70 ms**; PDF content processing took **1,838.28 ms**, parser extraction **75.39 ms**, financial/audit checks **18.00 ms**, fixture provider attempt **11.15 ms**, process start **32.05 ms**, cleanup **1.12 ms**. Thus most measured elapsed time sits in the worker envelope outside the two instrumented verifier stages. Imports, other verification work, scheduling and result transport are not separately measured. It would be incorrect to attribute all of this to process spawn, PDF parsing or contention.

No new deadline failure occurred, so there is no failing-stage timeline from this investigation. Earlier anomalous host elapsed times/sampling gaps make host interruption a hypothesis, not a proven cause. Correctly enforcing a configured deadline is not itself a defect. A sustained contention/suspend reproduction and a diagnostic capture of an actual recurrence remain necessary before a correction can be justified. **Deadline issue: OPEN, not fixed.**

## English OCR and PowerShell

The actual helper invocation is `powershell.exe -NoProfile -NonInteractive -File scripts/ocr_windows.ps1 -InputFile ... -OutputFile ...`, bounded by the existing OCR timeout inside the owned parser job. Windows PowerShell **5.1.26100.6584** has **Restricted** effective policy, all policy scopes Undefined. A direct invocation with a nonexistent input path fails with `SecurityError` / `UnauthorizedAccess` before input is read. The helper is **NotSigned**, not an invalid-signature result. The PowerShell binary and `en-US`/`en-GB` recognizer assets are present; engine recognition was not executed.

The desktop shell is a different host: PowerShell **7.6.9**, effective **RemoteSigned** at LocalMachine. The helper carries `Zone.Identifier` **ZoneId=3**. An unchanged `pwsh.exe -File` attempt also fails before input access because this Internet-marked script is unsigned. Switching shells is therefore not a demonstrated workaround. No policy, signature, trust store or zone marker was changed; no Bypass, Unrestricted, encoded-command or script-content execution workaround was used.

Owner procedure:

1. Review `scripts/ocr_windows.ps1` and its hash with the machine/security owner. Run `Get-ExecutionPolicy -List` in **Windows PowerShell**, not only PowerShell 7, and `Get-AuthenticodeSignature -FilePath scripts/ocr_windows.ps1`. Keep the Internet marker unless the owner explicitly approves a file-specific trust change.
2. Prefer signing the reviewed helper with an existing, owner-approved code-signing certificate and trusted publisher. The owner can use `Set-AuthenticodeSignature -FilePath scripts/ocr_windows.ps1 -Certificate $approvedCodeSigningCertificate`, then require signature status **Valid**. Codex has not selected a certificate, installed trust or signed anything. A signature alone does not permit scripts under Restricted.
3. Explicitly authorize a **process-only AllSigned diagnostic child** for the signed helper. The proposed child command is `powershell.exe -NoProfile -NonInteractive -ExecutionPolicy AllSigned -File scripts/ocr_windows.ps1 -InputFile <private-manifest> -OutputFile <private-result>`. It must be launched through the existing `OwnedProcess`/Job Object boundary with 768 MiB/60 CPU seconds, a 22-second OCR deadline, at most eight rendered pages and existing cleanup bounds; do not run this command as an unbounded standalone acceptance test. This signed diagnostic wrapper remains to be prepared/run after the owner approves the execution method. No machine-wide or user-wide policy change is requested here.
4. First run a known English image and check recognized text. Then run Krishana's damaged pages and the unchanged financial verifier, retaining page-level audit/statement/notes evidence. A successful engine smoke test is not report-accuracy acceptance.
5. Separately resolve how the real application will execute the approved helper. `worker_environment()` deliberately removes `PSExecutionPolicyPreference`; changing only the launching shell's Process policy will **not** propagate through the current production worker. A process-only diagnostic pass must not be reported as production OCR readiness. No production launcher change is authorized or implemented by this report.

Microsoft documents [Restricted, AllSigned and process-scope policy semantics](https://learn.microsoft.com/en-us/powershell/module/microsoft.powershell.core/about/about_execution_policies?view=powershell-5.1). **OCR engine execution and OCR accuracy both remain BLOCKED** in the present application environment.

## Krishana Phoschem: why it failed

Retained `.local/krishana-discovered.pdf`: **6,125,089 bytes**, **167 pages**, SHA-256 `f1c6aed005fbc014063c6e4cfc00a5d7b01ce3c72bace8c88f8f0bc2d33eac03`. One bounded `SafeFetcher` request to the historically documented [official issuer media endpoint](https://api.ostwal.in/api/v1/media/kpl/investor-info/41a00832-c24c-4882-b095-5ab7bff3eabd) returned identical PDF bytes/hash. No paid discovery call was made. The older [issuer financial-reporting page](https://www.krishnaphoschem.com/financial-reporting/) still linked an old WordPress PDF address that now returned HTML; this is a separate source-link issue, not changed bytes in the retained PDF. This check is not a fresh complete discovery/provenance acceptance run.

Visual inspection of rendered physical pages established:

| Check | Observed evidence |
| --- | --- |
| Identity/year/language | Page 1: Krishana Phoschem, Annual Report 2023–24, English. |
| Scope | Standalone statements; permitted fallback for the diagnostic's default `prefer_consolidated` request, not a forced consolidated acceptance. |
| Auditor | Page 112: Ashok Kanther & Associates opinion addressed to Krishana members, covering standalone statements for year ended 31 March 2024. Native text is badly garbled, despite a legible rendered opinion. |
| Actual statements | Balance sheet page 124, profit and loss page 125, cash flow page 126; substantive figures, comparative year and audit signatures visible. |
| Notes | Substantive notes/accounting policies begin on page 128. |
| Integrity/resources | Current official media bytes match retained hash; PDF opens/rendering works. The observed failure is not a corrupt/truncated PDF or demonstrated parser resource exhaustion. |

Before correction the verifier specifically reported `financial_sections_missing`, **missing audit_opinion**. It did not reject the issuer, year or language. OCR recovery returned unavailable because the PowerShell helper could not execute. Historical project evidence also identifies damaged audit-page extraction and earlier successful recovery; historical OCR success does not validate today's environment.

Refusing to verify without machine-readable audit evidence is correct. Reporting this as proven missing financial content is not: the recovery infrastructure failed before completeness could be assessed. The narrow fix retains attempted physical pages on OCR execution failure and converts only `financial_sections_missing` combined with an unavailable, attempted recovery into `ProviderError('source_unavailable')`. Other content rejections still apply; no report is certified or automatically quarantined on this availability outcome. Financial acceptance rules, OCR selection and resource limits are unchanged.

Post-change direct diagnostic remains unverified with availability failure; attempted pages are **112, 124, 123, 127, 143, 148, 151, 158**. A separate real owned-parser check also returns `ProviderError/source_unavailable` (the worker protocol's generic processing-failure message), never a verified report. Keep Krishana outside currently verified scope until approved OCR and full financial checks genuinely pass. Aramco Arabic acceptance is unaffected and remains unresolved.

## Commands and results

All Python commands below use `.local/batch4a-python/Scripts/python.exe` from the project root. Set `IDF_RUN_LIVE_TESTS=0`, `IDF_RUN_LIVE_AUTH=0`, `IDF_BROWSER_RUNTIME_TESTS=1`, and `PLAYWRIGHT_BROWSERS_PATH` to the absolute `.local/readiness-browsers` path. The individual runner also blanks Exa/Groq variables. No live provider/auth test was opted in.

| Command after the interpreter | Result / retained artifact |
| --- | --- |
| `scripts/check_batch4a.py original-individual` | Six separate runs: **6 passed, 0 failed, 0 skipped**; `original-individual/1.log` through `6.log`. Unchanged tests before source fix. |
| `scripts/check_batch4a.py diagnostic-individual diagnostics` | Six separate runs: **6 passed, 0 failed, 0 skipped**; observation only, with `timings.jsonl`. |
| `-m pytest tests/test_ocr_availability.py -q` | **3 passed, 0 failed, 0 skipped, 1.68 s**; unavailable attempted recovery vs no attempt, and wrong-document rejection. Synthetic, not real OCR. |
| `scripts/check_batch4a.py post-change-individual` | Six separate runs: **6 passed, 0 failed, 0 skipped**; complete separate logs. |
| `scripts/check_batch4a.py bounded-runner-validation` | Fourth individual cohort: **6 passed, 0 failed, 0 skipped** after bounding the diagnostic runner; complete separate logs. |
| `-m pytest tests/test_accuracy.py tests/test_international.py tests/test_reliability.py tests/test_tools.py tests/test_unfamiliar.py tests/test_ocr_availability.py tests/test_rendering_ocr.py -q -rs --tb=long --junitxml=.local/batch4a-2026-11-13/focused.xml` | **149 passed, 0 failed, 0 skipped, 1 warning, 74.34 s**; `focused.log` and XML. |
| `-m pytest tests -q -rs --tb=long --durations=20 --junitxml=.local/batch4a-2026-11-13/full.xml` | **345 passed, 0 failed, 4 skipped, 1 warning, 209.11 s**; `full.log` and XML. Three paid-discovery skips, one hosted Auth/RLS skip. |
| `.local/batch4a-2026-11-13/check_retained_worker.py` with project root on `PYTHONPATH` | Real bounded parser produced expected `source_unavailable`; `retained-worker.json`. No engine recognition occurred. |
| `-m ruff check src tests scripts` | **All checks passed.** |

The existing Starlette/httpx deprecation warning is unchanged. Current collection is 349 cases: the previous 344-case run plus two pre-existing November 12 load-evidence regressions and three new OCR-classification cases. Do not present the count difference as five newly fixed failures. Production frontend build was not rerun: there is no frontend/API-contract/build configuration change in Batch 4A.

## Changes and remaining actions

Production files: `src/tools/ocr.py`, `src/tools/verifier.py`. Added `tests/test_ocr_availability.py`, `scripts/check_batch4a.py`, `scripts/batch4a_diagnostics.py`. Ignored local adapter, logs, PDF renderings and diagnostic scripts retain evidence. Updated this report, VERIFICATION, TODO, GUARDRAILS, DECISIONS, FLOW, the production-acceptance roadmap and deployment-readiness audit. No original failure record was removed.

Remaining: capture an actual deadline/verification recurrence with full diagnostics before assigning historical root causes; owner-approved signed OCR execution followed by accuracy/application-path acceptance; complete credential rotation confirmation, isolated hosted Auth/privacy/email, actual restoration, sustained operational acceptance and Linux/Render validation. Passing local runs close none of these external gates. No staging, commit, push, workflow dispatch, deployment, production database/configuration change, credential rotation or paid-provider request occurred.
