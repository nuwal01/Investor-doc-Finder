# Batch 4B — safe OCR execution and financial evidence, 13 November 2026

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

**14 November follow-up:** the owner subsequently authorized installation. [Batch 4B.1](batch4b1-tesseract-installation-2026-11-14.md) installed verified Tesseract 5.5.4-1 / English 4.1.0-3 and established real English recognition without policy/trust changes. Explicit configured paths supersede the PATH-only installation proposal below. A stricter OpenMP thread cap corrects a demonstrated native-runtime issue. Krishana's individual audit/date pages now have real OCR evidence; complete verification still returns unavailable. The original Batch 4B results and restrictions below remain historical, not current installation status.

**PARTIAL / BLOCKED — NATIVE ENGINE INSTALLATION REQUIRES OWNER APPROVAL. NOT PRODUCTION-READY.** Direct native dispatch and bounded failure handling are implemented and tested with fixtures. Final backend: **370 passed, zero failed, four deliberate live skips**. **No real English OCR executed in Batch 4B.** No Tesseract executable or English traineddata was located in the inspected environment. Krishana remains unverified; visible audit evidence is not substituted for automated verification.

## Inspection and restrictions

Read Batch 4A, the production roadmap, deployment audit, VERIFICATION, GUARDRAILS, DECISIONS and applicable project instructions. Inspected `ocr.py`, `verifier.py`, `ocr_windows.ps1`, parser/probe workers, `OwnedProcess`, worker environment, existing lifecycle tests and retained PDF evidence. Preserved all existing untracked work. Python remains the ignored Batch 4A Python 3.12.14 adapter using the original installed packages; dependencies and locks were not changed.

The actual blocked command is `powershell.exe -NoProfile -NonInteractive -File scripts/ocr_windows.ps1 -InputFile ... -OutputFile ...`. The helper wraps **Windows.Media.Ocr**, not Tesseract. It is one engine adapter, not an essential dependency of OCR or financial verification.

Windows PowerShell 5.1 has effective **Restricted** policy, with MachinePolicy, UserPolicy, Process, CurrentUser and LocalMachine all **Undefined**. Thus this is the host's effective default, not an observed Group Policy or explicit CurrentUser/LocalMachine restriction. PowerShell 7 has effective **RemoteSigned** at **LocalMachine**, with the other scopes Undefined. The unsigned helper has **ZoneId=3** (Internet). That marker is a separate restriction under PowerShell 7: signing/trust could matter there, whereas Windows PowerShell Restricted prohibits scripts irrespective of that marker. The helper's SHA-256 remains `c2bba01bd9a5e530754551d31ddd97b0fd5b91093cf4d4020aeef384415db022`.

No native `tesseract.exe` on PATH, in usual Program Files/per-user installation locations, inspected Program Files trees, AppData/Local, project/D:/soft trees, the Codex package tree or the configured bundled runtime. No matching Windows uninstall registration was found. Searches included case-insensitive executable/data names and ignored/hidden files. This establishes **unavailable in the inspected environment**, not proof that no binary exists anywhere on every disk. The owner does not know another installation path.

Existing `.local/ocr-data` contains only **ara.traineddata.gz (1,661,906 bytes)** for the separate Tesseract.js Arabic path. Bundled/project Tesseract.js/WASM files are not a native Tesseract executable or native English traineddata. Windows English recognizer assets noted in Batch 4A do not satisfy Tesseract's `eng` dependency.

The owner explicitly instructed no installation, download of replacement scripts, policy change or file-trust modification without approval. None was performed. An initial combined tool operation lost its execution runtime and returned no usable result; relevant read-only inventory/source lookups were repeated. This was not an OCR execution attempt or test failure.

## Implementation and evidence boundary

`recover_pdf_text` now prefers a PATH-resolved native **Tesseract** executable on Windows as well as Linux. Windows candidates must end in `.exe`; `.cmd`/`.bat` wrappers cannot silently become a shell-based native path. Invocation is an argument list, no shell: `tesseract <private-image> stdout -l eng --oem 1`. No executable is downloaded or discovered from document-supplied paths. If no native executable exists, the reviewed legacy Windows helper remains subject to its original execution policy, without any bypass flags. A native execution/data failure does not trigger another engine or retry.

The caller remains the existing owned parser process. Its child Tesseract inherits Windows Job Object ownership or Linux process-group containment, the scrubbed environment, one OpenMP thread setting and private temporary directory. Existing parser caps are unchanged: **768 MiB**, **60 CPU seconds**, **90-second parser deadline**, **64-process Windows job cap**, bounded stop/join and directory cleanup. Search deadlines and existing fixture deadlines were not modified.

Selection remains at most **eight pages** with a maximum rendered dimension of **2,400 pixels** and scale at most **2.1**. Native subprocesses retain the divided per-page budget and now also share an explicit **22-second aggregate subprocess deadline**. Rendering remains inside the outer parser deadline. Output is checked for valid UTF-8, bounded size, nonempty text and complete page coverage before recovery is consumed; partial output is discarded. The outer memory bound still contains subprocess output capture. PowerShell JSON must have exactly the selected unique integer page IDs and valid bounded text. These checks do not make the engine's output factually accurate.

Recovery records **required_pages**, attempted pages and unresolved low-quality pages. Missing engines, startup/data errors, timeouts, malformed/empty/partial responses and unresolved extraction must not be converted into proof of absent financial sections. `source_unavailable` applies when incomplete recovery prevents issuer/financial assessment. Complete readable recovery that lacks the required audit/financial evidence still receives content rejection. A wrong document type remains rejected. All existing financial checks still run before acceptance; no human transcript is injected into the verifier.

Unit tests distinguish mocked UTF-8/punctuation transport from recognition accuracy. Actual owned-process tests use a **sleeping Python executable as an OCR substitute**, proving subprocess timeout/cancellation/worker termination and descendant/file cleanup. Existing real allocation/CPU-pressure tests exercise the same ownership boundary. These are not tests of Tesseract's actual memory profile, CPU usage, language initialization or recognition accuracy. Those remain blocked.

## Krishana: retained PDF and visual audit review

Retained file still has **6,125,089 bytes / 167 pages**, SHA-256 `f1c6aed005fbc014063c6e4cfc00a5d7b01ce3c72bace8c88f8f0bc2d33eac03`. No new issuer/provider request was made; Batch 4A's same-day official-media comparison remains the source-integrity evidence. Rendered pages and original extracted text are retained under `.local/batch4b-2026-11-13/`.

All page references below are **one-based physical PDF positions**, not printed folios. No printed page number is substituted for these positions.

| Item | Visual evidence, not OCR output |
| --- | --- |
| Auditor / addressee | Physical 112: Ashok Kanther & Associates, Chartered Accountants; addressed to the members of Krishana Phoschem Limited. |
| Opinion and scope | Physical 112: report on standalone financial statements; opinion reads as an unmodified true-and-fair-view opinion. It expressly links the balance sheet, profit/loss including other comprehensive income, changes in equity, cash flows and accounting policies/explanatory information. This is substantive opinion wording, not a keyword match. |
| Period | Balance sheet as at **31 March 2024**, results and cash flows for the year then ended. |
| Signed report date | Physical 116: **11 May 2024**, Bhilwara; Ashok Kanther signs as partner for the same audit firm. |
| Continuity | Physical 114–116 continue auditor responsibilities and other legal/regulatory reporting; the closing firm/date is part of the same audit report. |
| Statements/notes | Batch 4A visually located balance sheet 124, profit/loss 125, cash flow 126 and notes beginning 128. These are not newly OCR-validated tables or notes. |

The page-112 native text layer remains damaged. Real native recognition could not be run because the executable/data are absent; the fallback PowerShell path remains blocked. The final retained-PDF check through the real owned parser returns **ProviderError / source_unavailable**, with the protocol's generic processing-failure message; it does not return verified evidence. Therefore no OCR word/character accuracy score, audit transcription, machine-extracted opinion type/date or complete-report pass is claimed. Krishana still lacks usable automated audit evidence under the current environment. A successful future engine smoke test alone will not close that gap: compare recovered text against the actual images, then run all unchanged report requirements. Aramco Arabic and other unresolved coverage are unaffected.

## Validation record

All Python commands use `.local/batch4a-python/Scripts/python.exe` from the repository root. For async/browser suites, `IDF_RUN_LIVE_TESTS=0`, `IDF_RUN_LIVE_AUTH=0`, `IDF_BROWSER_RUNTIME_TESTS=1`, `PLAYWRIGHT_BROWSERS_PATH=<absolute project>/.local/readiness-browsers`. Async suites run outside the known sandbox socketpair restriction. No paid providers or hosted accounts were used.

| Command after interpreter | Result |
| --- | --- |
| `-m pytest tests/test_native_ocr.py tests/test_ocr_availability.py -q --tb=long` | Initial dispatch/error contracts: **23 passed**, 4.55 s. Mocked recognition only. |
| `-m pytest tests/test_native_ocr.py tests/test_ocr_availability.py tests/test_native_ocr_lifecycle.py -q -rs --tb=long --junitxml=.local/batch4b-2026-11-13/ocr.xml` | **26 passed**, one existing warning, 9.08 s. `ocr.log`; adds real owned-process lifecycle fixtures. |
| `-m pytest tests/test_ocr_availability.py::test_recovered_audit_must_still_pass_complete_financial_verification -q --tb=long` | **1 passed**, 2.08 s. Synthetic recovery re-runs the complete financial verifier. |
| `-m pytest tests/test_native_ocr.py tests/test_ocr_availability.py tests/test_native_ocr_lifecycle.py tests/test_accuracy.py tests/test_tools.py tests/test_reliability.py tests/test_international.py tests/test_unfamiliar.py tests/test_rendering_ocr.py tests/test_runtime_controls.py -q -rs --tb=long --junitxml=.local/batch4b-2026-11-13/focused.xml` | **208 passed**, one existing warning, 129.49 s. Includes parser/worker resource enforcement and the six historically failing tests; no new deadline failure. Collected before the final Windows batch-wrapper regression was added. |
| `-m pytest tests/test_native_ocr.py tests/test_ocr_availability.py -q --tb=long` | Final contracts, including Windows wrapper rejection: **25 passed**, 4.51 s; `ocr-final-contracts.log`. This rerun follows new code/tests, not an attempt to inflate reliability numbers. |
| `-m pytest tests -q -rs --tb=long --durations=20 -o faulthandler_timeout=120 --junitxml=.local/batch4b-2026-11-13/full.xml` | **370 passed, zero failed, four skipped**, one existing warning, **277.97 s**; complete `full.log` and JUnit XML. Three skips require paid provider opt-in, one requires hosted Auth/RLS opt-in. |
| `.local/batch4b-2026-11-13/check_retained_worker.py` with project root on `PYTHONPATH` | Real owned parser returns expected **ProviderError / source_unavailable**; `retained-worker.json`. Krishana remains unverified; no engine recognition occurred. |
| `-m ruff check src tests scripts` | **All checks passed** at the current source snapshot. |

The warning is the existing Starlette/httpx deprecation. All executed pytest cohorts had zero failures; final collection is 374 cases (349 from Batch 4A plus 25 new cases). These runs follow implementation/test changes; there was no repetition just to produce a passing deadline cohort. No new historical deadline failure occurred. Production frontend build is not relevant: no frontend files changed. Real English engine recognition, Unicode/punctuation accuracy, actual missing/corrupt Tesseract data behavior and Tesseract-specific resource measurements remain **NOT RUN**, not passed or silently counted as mocks. The historical Batch 4A deadline causes remain unknown; no timeout was increased.

## Owner installation proposal — not executed

Prefer an owner/IT-approved **native 64-bit Tesseract 5.x** distribution in a dedicated installation directory, with **English `eng.traineddata`** in that distribution's normal `tessdata` directory. The code uses the LSTM engine (`--oem 1`). No version is yet installed or accepted for IDF; no exact Windows package/hash is claimed pinned.

Sources checked 13 November 2026: [upstream installation instructions](https://tesseract-ocr.github.io/tessdoc/Installation.html) point Windows users to [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki), whose listed 64-bit candidate is **5.5.3.20260724**. [Upstream's latest release](https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.4) is **5.5.4**. Prefer a vetted 5.5.4 Windows build when available through the owner's trusted distribution process; the listed 5.5.3 installer is a candidate requiring version/security review, not an already approved IDF release. Do not fetch an arbitrary repack to match the newest version number.

1. Owner approves the precise distribution/version, destination and English asset source. Do not install into an existing directory holding other project/user files; the distributor warns its uninstaller removes its installation directory. Use an ordinary-user installation if supported, or have the administrator provision files; **OCR itself must run as the ordinary application user**, never administrator.
2. Download only from the approved distributor linked above; check its authenticity using the organization's trusted publisher/signature or independently authenticated checksum process. Record installer/executable/data SHA-256 identities. A hash computed only after download is inventory, not proof of provenance. If no acceptable authenticity verification is available, stop for owner/IT review. No trust marker or security warning should be silently bypassed.
3. Include `eng.traineddata`. If supplied separately, use the official [traineddata guidance](https://tesseract-ocr.github.io/tessdoc/Data-Files.html) and a pinned official English asset. `tessdata_fast` is the initial speed-oriented candidate under existing limits; `tessdata_best` is slower and would need separate resource/accuracy validation. Do not substitute the project's Arabic WASM asset. Keep data alongside the installed engine's normal layout; ambient `TESSDATA_PREFIX` is intentionally not propagated to IDF workers.
4. Provide the approved executable directory on the **local launching process PATH** so the isolated worker inherits it. No production service setting change is authorized. Confirm `tesseract --version` and `tesseract --list-langs` includes `eng`; these are availability checks only.
5. Then authorize the bounded acceptance run: known English images with ground-truth text; Unicode/punctuation comparison; actual native child timeout/cancellation and resource measurements; missing/corrupt data using isolated copies; Krishana's selected pages under existing limits; visual comparison of physical 112 and signed continuation 116; complete unchanged financial verification. Retain all failed attempts. Never repair OCR evidence by manually inserting the audit transcript into verification.

No PowerShell policy/signing/trust change is needed for this native route. Until owner approval and installation, real engine and Krishana acceptance remain blocked.

## Files and remaining gates

Production: `src/tools/ocr.py`, `src/tools/verifier.py`. Tests: new `tests/test_native_ocr.py`, `tests/test_native_ocr_lifecycle.py`, `tests/ocr_process_fixture.py`; updated `tests/test_ocr_availability.py`. Existing resource ownership code, limits, PowerShell helper, dependency locks and frontend are unchanged.

Documentation: this report; VERIFICATION, TODO, GUARDRAILS, DECISIONS, ARCHITECTURE, FLOW, RENDER, README; Batch 4A report, production roadmap and deployment audit. Ignored `.local/batch4b-2026-11-13` stores new evidence without overwriting Batch 4A.

Remaining production blockers: actual OCR/native-engine/financial accuracy acceptance; unresolved historical timing; owner-confirmed credential revocation/replacement; isolated hosted Auth/privacy/email; actual backup restoration; sustained operational acceptance and cloud monitoring; Linux and target Render execution. None is closed by fixture passes. No staging, commit, push, Actions dispatch, deployment, production database/configuration change, credential rotation, paid-provider request, installation, policy change or file-trust change occurred.
