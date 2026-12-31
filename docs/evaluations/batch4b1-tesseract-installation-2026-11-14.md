# Batch 4B.1 — vetted native OCR installation, 14 November 2026

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

**Installation and real English recognition succeeded. Krishana remains UNVERIFIED / `source_unavailable`. IDF is NOT production-ready.** The owner explicitly authorized this local installation, superseding Batch 4B's installation gate. No administrator privileges, global PATH changes, PowerShell execution-policy changes or file-trust changes were needed.

Follow-up: [physical page 127 investigation](#physical-page-127-follow-up--14-november-2026) identifies a sideways low-resolution equity table. Orientation-only diagnostics improve speed/readability but retain incorrect amounts/dates; no diagnostic text or relaxed limit was promoted into production verification.

## Package selection and verification

Reviewed the Batch 4B report, production roadmap, VERIFICATION, GUARDRAILS, DECISIONS, OCR/verifier, parser/probe workers and ownership/lifecycle tests. Preserved existing local files and untracked work.

The [current upstream stable release](https://github.com/tesseract-ocr/tesseract/releases/tag/5.5.4) is **5.5.4**, released 28 October 2026, with security fixes. The [upstream Windows installation instructions](https://github.com/tesseract-ocr/tessdoc/blob/main/Installation.md) reference [UB Mannheim](https://github.com/UB-Mannheim/tesseract/wiki), whose available installer was **5.5.3.20260724**. That older candidate was not installed: upstream's 5.5.4 release addresses 17 advisories, including [GHSA-jrf4-mx9r-v94h](https://github.com/tesseract-ocr/tesseract/security/advisories/GHSA-jrf4-mx9r-v94h), affecting earlier releases through 5.5.3. No silent downgrade occurred.

Selected the maintained **MSYS2 UCRT64 native x86-64 package, 5.5.4-1**, built 3 November 2026. [Package/version/hash/build evidence](https://packages.msys2.org/packages/mingw-w64-ucrt-x86_64-tesseract-ocr), [packaging recipe](https://github.com/msys2/MINGW-packages/tree/master/mingw-w64-tesseract-ocr), [build job](https://github.com/msys2/msys2-autobuild/actions/runs/41704975247/job/126157758114). The recipe names Alexey Pavlov and Ray Donnelly; MSYS2 CI builds/packages it. This is a native Windows runtime assembled from verified packages, not an installed MSYS2 shell, compiler or system package manager.

Downloaded 49 resolved package archives (64,579,122 bytes), with finite size/count/network-time bounds. **All 49 SHA-256 checks and detached OpenPGP signature checks passed; all 49 deliberately altered copies failed verification.** Archive hashes matched the repository database; the Tesseract archive additionally matched the separate package webpage. Signatures were checked against full developer fingerprints published in the [MSYS2 keyring documentation](https://www.msys2.org/dev/keyring/), using its official keyring. Exact per-package signers/hashes are retained in `.local/batch4b1-2026-11-14/signature-results.json`; the Tesseract/English signer fingerprint is `5f944b027f7fe2091985aa2efa11531aa0aa7f57`.

The executable is **not Authenticode-signed**. Authenticity was established through the distribution's verified detached package signatures, not by treating an unsigned executable or a locally calculated hash as trusted. OpenPGP.js **6.3.2** was used only in the ignored local audit directory because no GPG executable was available. Before importing it, Node's built-in crypto verified its npm registry ECDSA signature and SHA-512 integrity. Its provenance record and registry metadata are retained; it was not added to application dependencies. Reviewed its applicable published advisories (older fixed versions); this is not an exhaustive third-party security audit.

Runtime package dependencies include Leptonica **1.87.0-2**, libarchive **3.8.11-1**, curl **8.23.0-2**, OpenSSL **3.6.5-1**, ICU **78.3-4**, GCC runtime/libgomp **16.2.0-7**, plus image/compression libraries. Exact versions/hashes for all 49 packages are in `package-manifest.json`. Static PE import and delayed-import inspection selected **41 native binaries** (one OCR executable and required DLLs), plus English data and licenses. Only regular files in approved archive locations were extracted; no package hooks or unrelated executables ran. Native imports resolve to the dedicated directory or Windows system libraries.

Follow-up dependency review consulted [curl's 8.23.0 advisory table](https://curl.se/docs/vuln-8.23.0.html), [OpenSSL 3.6 advisories](https://openssl-library.org/news/vulnerabilities-3.6/), and the upstream Leptonica/libarchive advisory pages. Curl lists zero published issues for that version. OpenSSL's September 2026 advisories identify 3.6.5 as a patched release. Libarchive [GHSA-6vpf-5947-22g5](https://github.com/libarchive/libarchive/security/advisories/GHSA-6vpf-5947-22g5) affects through 3.7.9 and is fixed in 3.8.0; installed 3.8.11 is beyond that boundary. Leptonica's advisory page has no published entries; absence of entries is not an exhaustive vulnerability assessment. No complete image/SBOM scanner was run; this local package review does not close the Linux image-security gate. Preserve the full version output: some Leptonica-reported compile-time codec versions differ from installed runtime package versions, so they are not interchangeable inventory evidence.

## Installed identities and configuration

Dedicated root: `D:\soft\Ai agents\Investor Doc Finder\.local\tesseract-5.5.4-ucrt64`.

| Component | Identity |
| --- | --- |
| Engine archive | `mingw-w64-ucrt-x86_64-tesseract-ocr-5.5.4-1-any.pkg.tar.zst` |
| Archive SHA-256 | `a38f3f00d23ff9e05f2e6df87a65ec7f10b6735b131548e87aa15016a79538b2` |
| Executable | `bin/tesseract.exe`; actual version **5.5.4** |
| Executable SHA-256 | `1038246a7a73eb5c1be1816f36bbd0b375c5365136ecaab50be64d3385e673f4` |
| Engine DLL SHA-256 | `9a6e139504f3dbbc5db5aa3ed87c8fa641c7f9b4a6d7f0899cda2a381d48d704` |
| English package | `mingw-w64-ucrt-x86_64-tesseract-data-eng` **4.1.0-3**, official `tessdata_fast` 4.1.0 lineage |
| English archive SHA-256 | `543111e842aeebe248839902945b3883f9bf79b58787a1696d6ac211c13f7029` |
| Language asset | `share/tessdata/eng.traineddata`, **4,113,088 bytes**; `--list-langs` reports `eng` |
| Language SHA-256 | `7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2` |

`installed-inventory.json` records every installed executable/DLL/data hash and its source package. The [English packaging recipe](https://github.com/msys2/MINGW-packages/blob/master/mingw-w64-tesseract-data/PKGBUILD) establishes the model lineage; a model-package version is not an engine version.

Only `TESSERACT_EXECUTABLE` and `TESSERACT_DATA_DIR` were added/updated in ignored local `.env`, pointing to the absolute executable and data directory above. Other settings were preserved without printing their contents. `.env.example` documents these optional names. Blank settings preserve PATH discovery for Linux/other installations. No Windows path is hardcoded in shared production code.

Explicit operator paths are passed through parser/probe request files, not inherited alongside server credentials. Missing/relative/network paths and Windows script wrappers fail closed; missing/empty English data gets `english_data_missing`. Native startup/corrupted data failures remain availability failures. No fallback follows a configured native failure. No PowerShell is used for the installed native path. Existing PowerShell helper policy/Internet marker is unchanged.

## Confirmed threading correction and failed attempts

Initial native clean recognition succeeded, but the six-page diagnostic and normal eight-page selection timed out on physical 112 (3.667-second and 2.75-second per-page budgets). Each of physical 112, 116, 124, 125, 126 and 128 also timed out in a separate one-page diagnostic using the existing 22-second cap. Logs and complete attempt metadata remain in the original directory; they were not overwritten by later results.

The existing environment set `OMP_NUM_THREADS=1`, which does not cap Tesseract's explicitly requested OpenMP teams. [Tesseract 5.5.4 source](https://github.com/tesseract-ocr/tesseract/blob/5.5.4/src/lstm/fullyconnected.cpp) uses an explicit `num_threads` clause; [upstream guidance](https://tesseract-ocr.github.io/tessdoc/FAQ.html#can-i-increase-speed-of-ocr) specifies `OMP_THREAD_LIMIT=1`. A controlled page-112 comparison changed only that stricter thread setting: the same image completed in **4.047 seconds**, versus the earlier **22.141-second timeout**. This demonstrates a threading contribution to the new native-engine failure, not the cause of historical Batch 4 failures.

Added **`OMP_THREAD_LIMIT=1`** to the scrubbed worker environment and a regression asserting ambient settings cannot override it. This tightens the intended one-thread constraint. Parser **768 MiB / 60 CPU seconds / 90 wall seconds**, OCR **22 seconds aggregate / divided per-page budget / eight pages / 2,400-pixel maximum dimension**, Windows process cap and cleanup deadline are unchanged. No retries or adaptive timeout increase were added.

After correction, all six individual report pages produced readable OCR. Normal eight-page extraction still timed out on physical **127** at its **2.75-second** budget, after successfully recognizing 112, 124 and 123. It discarded partial results as designed. The separate unchanged complete parser/verifier returned **`ProviderError: source_unavailable`**, in **20.391 seconds**. No report was certified or written to a catalogue.

Final stage-instrumented verification confirmed the same required/attempted pages and page-127 timeout, with the internal reason **“Local text recovery is unavailable; financial completeness could not be assessed.”** It completed in **13.546 seconds**, peak aggregate job committed memory **174.91 MiB**, with owned directory removal and a healthy gate. Instrumentation recorded normal OCR output and did not replace it or alter selection, acceptance rules or deadlines. This confirms an extraction deadline, not a proven missing audit or financial section.

Earlier audit-tool setup failures are retained as failed preparation attempts: Python could not directly read the zstd repository database (used existing Windows tar instead); virtual `omp` required explicit unique-provider resolution; absent inline signature metadata required official detached signature files; the armored keyring initially used the wrong parser. Unsupported GitHub advisory API/raw-file fetches used public documentation fallbacks. No archive was executed before successful verification. No OCR or pytest success is inferred from those preparation attempts.

## Recognition evidence and limitations

Actual OCR calls use approved PDF pages rendered by PyMuPDF, inside the existing owned Windows Job Object and restricted worker environment. Full output, per-call times, configured deadlines, peak aggregate job committed memory and cleanup evidence are retained in `final/actual-*.json`. Job peak committed memory is **not RSS**. No psutil package was installed when it proved unavailable. A supplementary sandbox CIM process inventory was access-denied; it was not treated as process-count or memory evidence. Owned native PID liveness and Job Object measurements supply the recorded lifecycle evidence.

Clean image: **1,680 × 1,092 pixels**, derived from an 800 × 520-point image-only PDF at scale 2.1 (**151.2 effective pixels per PDF inch**). Compared against its rendered image and known text: issuer/year, date, prose, `Café`, pound sign, commas, decimal points, parentheses and negative amounts were recovered. The title hyphen became `—-`; whitespace/column spacing was collapsed. All **seven** numeric amount strings were preserved, including `(456.78)`, `-123.45` and `2,345,678.90`. Whitespace-normalized Levenshtein distance is **1 / 300 characters (0.33% character error rate)**. This is a small clean fixture, not a financial-table accuracy benchmark.

Retained Krishana SHA-256 remains `f1c6aed005fbc014063c6e4cfc00a5d7b01ce3c72bace8c88f8f0bc2d33eac03` (6,125,089 bytes, 167 pages). Batch 4A's official-media byte comparison is retained; no new paid-provider/source request was needed. All six rendered pages are **1,250 × 1,768 pixels**, scale 2.1 / 151.2 effective DPI. The initial harness incorrectly labeled image-document point dimensions as pixels; the corrected PNG pixel measurements above and final artifacts are authoritative. Original measurements remain preserved with this correction.

All page numbers here are **one-based physical PDF positions**, never substituted printed folios.

| Physical page | OCR and visual comparison |
| --- | --- |
| 112 | Recovered independent audit, exact issuer, standalone scope, 31 March 2024 period, and substantive true-and-fair-view wording. It links the balance sheet, profit/loss, equity, cash flows and explanatory policies. Large firm header is garbled in OCR; the page image shows Ashok Kanther & Associates. Opinion reads as unmodified; this is not merely an audit keyword match. |
| 116 | OCR correctly identifies Ashok Kanther & Associates and Bhilwara / **11 May 2024**, with the superscript date suffix misread as a quotation mark. Visual signature identifies partner Ashok Kanther; OCR omits/damages signature/registration details. Same audit continuation, not an unrelated auditor mention. |
| 124 | Balance-sheet heading recovered, but issuer spelling, column years and multiple figures are wrong/missing. In particular visual 2024/2023 column labels became 2004/2003, and total assets/equity figures were corrupted. Numeric-column reliability is inadequate. |
| 125 | Profit/loss heading and statement body recognized, with character/figure/column errors; no blanket table-accuracy pass. |
| 126 | Cash-flow heading and operating/investing/financing sections visible and recognized; negative numbers and dense columns remain error-prone. |
| 128 | Substantive accounting-policy text recovered: corporate information, preparation/compliance, functional currency and measurement. OCR changes section 133 to 132 and subheading 1.1 to 1.2. These visible errors prevent treating OCR as a verbatim authoritative transcription. |

The statements share issuer, reporting period and audit firm/date; notes refer to the same statements and their 11 May approval. These observations establish relevant evidence exists in the source. **They do not establish that the complete existing automated financial rules pass.** Normal extraction remains incomplete and individual table OCR is imperfect. No human transcript, alternate page selection or diagnostic result was injected into production verification. The correct current outcome is technical unavailability, not a permanent claim that the issuer omitted financial evidence.

Actual missing data failed before launch; deliberately corrupted isolated data failed at native startup; a deliberately shorter 0.001-second diagnostic cap raised `TimeoutExpired`. All returned unavailable and removed their temporary files. Actual native-child cancellation and Python-worker termination each stopped both owned processes and removed the directory in **0.031 seconds**. Normal calls also removed private OCR files/directories. Memory/CPU pressure enforcement is separately covered by the real owned-worker regression tests; ordinary OCR memory measurements alone are not proof of forced limit enforcement.

Final individual-page OCR durations / peak aggregate job committed memory: physical 112 **2.016 s / 133.53 MiB**; 116 **1.734 s / 133.74 MiB**; 124 **1.860 s / 133.50 MiB**; 125 **1.765 s / 133.13 MiB**; 126 **2.093 s / 133.79 MiB**; 128 **1.860 s / 133.67 MiB**. Clean recognition took **4.594 s** in the final cohort. These are observed samples, not latency guarantees. Cleanup completed within the existing five-second budget; sub-timer-resolution values were recorded as zero, not asserted instantaneous. `accuracy-summary.json` contains calculations and a final successful hash comparison of every installed binary/data file.

## Commands and validation ledger

Interpreter `P = .local/batch4a-python/Scripts/python.exe` (existing Python 3.12.14 adapter). Evidence root `E = .local/batch4b1-2026-11-14`. Shell output redirects retain complete logs. Browser regressions use `IDF_BROWSER_RUNTIME_TESTS=1` and `PLAYWRIGHT_BROWSERS_PATH` pointing at the existing `.local/readiness-browsers`. No live-test opt-in or paid-provider request was made.

| Command / run | Exact outcome |
| --- | --- |
| `P -m pytest tests/test_native_ocr.py tests/test_ocr_availability.py -q --tb=long` (initial configuration implementation) | **25 passed**, 14.21 s. |
| `node E/bootstrap_verify.mjs`; `P E/package_audit.py resolve`; `P E/package_audit.py download`; `node E/verify_packages.mjs` with manifest archive filenames; `P E/install_native.py` | Package provenance/signature/install evidence described above; 49 authentic signatures, 49 tamper rejections, 41 native runtime files. |
| `P E/configure_local.py` | Only two approved local OCR keys configured; no secret values printed. |
| `P -c "import runpy; runpy.run_path('E/acceptance.py', run_name='__main__')"` | Actual version/language, clean recognition, missing/corrupt data and timeout checks; initial retained extraction failed. Replace `E` in the run-path string with the evidence directory. `actual-acceptance.log`. |
| Same acceptance command with `--pages` | Six single-page OCR timeouts before thread correction; `actual-pages.log`. |
| Same acceptance command with `--thread-check` | Controlled tighter-thread page-112 success; `thread-check.log`. |
| Same acceptance command with `--final` | Clean recognition plus six single-page recoveries succeed; normal extraction still fails on 127; full verifier unavailable. `final-acceptance.log`, `final/`. |
| `P -c "import runpy; runpy.run_path('E/cancellation.py', run_name='__main__')"` | **2/2 real native lifecycle scenarios passed**; `cancellation.log`, `actual-cancellation.json`. |
| `P -m pytest tests/test_native_ocr.py tests/test_native_ocr_lifecycle.py tests/test_ocr_availability.py tests/test_native_extraction.py tests/test_runtime_controls.py tests/test_tools.py tests/test_rendering_ocr.py -q -rs --tb=long --durations=15 -o faulthandler_timeout=120 --junitxml=E/focused.xml` | **113 passed, zero failed, zero skipped**, one existing Starlette/httpx deprecation warning, **65.75 s**; `focused.log`. Includes real memory/CPU pressure enforcement and synthetic financial recovery/privacy boundaries. |
| `P -m pytest tests -q -rs --tb=long --durations=20 -o faulthandler_timeout=120 --junitxml=E/full.xml` | **375 passed, zero failed, four skipped**, one existing warning, **363.95 s**; `full.log`. Three provider-credit opt-ins and one hosted Supabase Auth/RLS opt-in deliberately skipped. No pytest retry cohort was needed. |
| `P -m ruff check src tests scripts` | **All checks passed**; `ruff.log`. |
| `P -m scripts.check_production_runtime`, with process-local `TESSERACT_EXECUTABLE`, `TESSERACT_DATA_DIR` and existing `PLAYWRIGHT_BROWSERS_PATH` | **Passed** on Windows: actual synthetic PDF/navigation, malformed rejection, real Chromium fixture broker, English OCR and Arabic engine. Embedding probe disabled; no live-provider or Linux claim. `preflight.log`. |
| Acceptance command with `--diagnostic`, then `--diagnostic-fixed` after correcting the diagnostic fixture | First worker exited **1** (harness error, retained); corrected worker exited **0** and recorded **source_unavailable**, physical-127 timeout, actual OCR output and cleanup. `full-diagnostic.log`, `full-diagnostic-fixed.log`, `diagnostic-fixed/actual-full_diagnostic.json`. This is a diagnosed availability failure, not a financial verification pass. |

No frontend files changed, so the production frontend build is not relevant to this batch. Tests with mocked OCR output remain distinguished from actual engine execution above. No historical deadline was increased or declared explained. The supplementary instrumented full-verifier harness initially exited 1 because its `SimpleNamespace` omitted the `fetch` interface marker used by `PdfVerifier`; production's worker already supplies it. The failed harness artifact remains `actual-full_diagnostic.json`; correction and rerun use a separate `diagnostic-fixed/` directory. This preparation error is not a content rejection or a passing test.

## Files changed and outstanding work

Production/configuration: `.env.example`, `src/config/settings.py`, `src/tools/ocr.py`, `src/tools/verifier.py`, `src/runtime/parser.py`, `src/runtime/preflight.py`, `src/runtime/probe_worker.py`, `src/runtime/processes.py`. Tests: `tests/test_native_ocr.py`, `tests/test_runtime_controls.py`. Documentation: this evaluation, VERIFICATION, TODO, GUARDRAILS, DECISIONS, Batch 4B evaluation, production roadmap and deployment-readiness evaluation. Ignored local changes: dedicated native runtime, audit packages/proofs/scripts/results/images and only two OCR keys in `.env`.

No owner installation or administrator approval remains necessary. Future package upgrades must repeat signature/hash/advisory review; this extracted local runtime does not auto-update. Resolve bounded full-report recovery and table-quality limitations before expanding Krishana's supported scope. Preserve unknown historical deadline causes. Owner-confirmed credential rotation, isolated hosted Auth/RLS and delivered emails, actual restore, operational/cloud monitoring, Linux and Render validation remain separate blockers. **Nothing was staged, committed, pushed, dispatched or deployed.** No production settings/database or credential changes, Windows security-policy/file-trust changes, global PATH mutation or paid-provider requests occurred.

## Physical page 127 follow-up — 14 November 2026

**Investigation completed; production timeout/reliable financial recovery remains unresolved. Krishana remains unverified.** Read the current OCR/verifier/financial-content code and deployment evaluation. Used the retained official-byte-matched PDF, existing verified Tesseract and unchanged worker ownership. No application code, configuration, credential, model or dependency changed in this follow-up. Diagnostics and new logs are isolated in `.local/krishana-page127-2026-11-14/`; previous Batch 4B.1 failures remain intact.

### What is on the page and why it is selected

Physical **127** contains the **statement of changes in equity for the year ended 31 March 2024**, including equity share capital, other equity, reserves/retained earnings, other comprehensive income, comparative years, signatures and audit-firm attribution. It is a numerical financial statement, **not substantive explanatory notes**. Physical 128 begins the notes. The existing financial checker explicitly requires balance sheet, income statement, cash flow, notes, audit and governance; changes in equity is not a separately named required section. That does not justify dropping a damaged selected page to make recovery appear complete.

The PDF is a portrait page, approximately **595.20 × 841.68 points**, with **rotation metadata 0**. Its embedded **595 × 842 RGB raster** already contains text sideways, effectively about **72 source DPI**. Production renders it at scale 2.1 to **1,250 × 1,768 pixels**; enlargement does not create missing detail. A visually upright diagnostic raster is **1,768 × 1,250**, obtained by a 90-degree clockwise raster transform, with the same pixel count and resolution. Source PDF bytes remain unchanged. The page has no separate printed label in its PDF page-label metadata; all references here are physical positions.

The hidden text layer is damaged: the verifier's extraction yields **2,452 characters**, with common-word quality **0.0130**, below the existing 0.09 selection threshold. It has an image and forms a singleton damaged run. After the long damaged audit run's boundaries (112, 124, 123), the existing selector picks 127, then 143, 148, 151 and 158. The same eight candidates were observed in full verification. The selector is using extraction quality and run boundaries, not claiming page 127 is a notes page.

Hidden text directions are also unreliable here: all **1,782 layout-span characters** report direction `(1, 0)`, despite the visibly sideways raster. Neither PDF rotation metadata nor this text-layer direction can safely select the correcting rotation. No hardcoded company/page-number orientation rule was added.

### Exact failing operation and stage measurements

Normal verification launches the existing native command for private **`page-126.png`** (zero-based filename, physical 127): `tesseract.exe <private-image> stdout -l eng --oem 1 --tessdata-dir <approved-English-directory>`. The timeout occurs in **`subprocess.run` waiting for that OCR process**, not in PDF parsing, rasterization, PNG writing, worker admission or cleanup. Four native calls start; partial results are discarded after the fourth times out. Both OpenMP thread settings remain one.

The eight selected pages divide the existing 22-second OCR budget into **2.75 seconds per page**. The per-page cap expires even though the aggregate 22-second deadline and outer 90-second parser deadline still have time remaining. No borrowing, retry, timeout increase or concurrency increase was introduced.

| Normal full-verifier stage | Measured time |
| --- | ---: |
| Owned worker launch/Job assignment | 0.047185 s |
| Worker imports after handshake | 1.164189 s |
| Text extraction across all 167 pages | 0.237368 s |
| Page-127 text extraction | 0.001028 s |
| Rasterization of eight selected pages | 0.068904 s |
| Page-127 rasterization | 0.007002 s |
| PNG encoding/writing of eight pages | 0.503384 s |
| Page-127 PNG encoding/writing | 0.054533 s |
| Four native process launches, total | 0.032716 s |
| Four OCR calls, including their launches | 8.555108 s |
| Page-127 OCR before timeout | **2.776379 s wall / 2.671875 s native CPU** |
| Recovery call, including rendering and OCR | 9.148099 s |
| Verifier execution inside worker | 9.715217 s |
| Worker handshake-to-exit | 11.516695 s |
| Owned-process stop/join | 0.000172 s |
| Owned-directory cleanup | 0.000620 s |
| Total parent operation | 11.569618 s |

These are nested measurements; do not add rows together. Native launch measures process creation, not completion of DLL/model initialization. OCR time includes native initialization, image processing and recognition; the CLI does not expose separate internal recognition-stage timings here.

The complete owned job used **10.593750 CPU seconds** against the unchanged 60-second cap and peaked at **173.81 MiB aggregate committed memory** against 768 MiB. This is not RSS. Job accounting recorded **11 cumulative processes**, not 11 simultaneously active processes; zero remained active at worker exit. The gate remained healthy, the native timeout killed its process, and all private directories were removed. No competing IDF diagnostic/test workload ran during the three OCR measurements. Other host activity was not exhaustively profiled, but page-127 native CPU was approximately 96% of its elapsed time, so waiting on other work is not the dominant measured cost. No memory-limit or total CPU-limit termination occurred.

### Controlled comparison and actual quality

Three distinct diagnostic scenarios were run, without retries to manufacture a pass:

| Scenario | OCR wall / CPU | Budget | Result |
| --- | --- | --- | --- |
| Normal full-verifier page 127 | 2.776379 / 2.671875 s | 2.75 s | Timeout; complete verification returns `source_unavailable`. |
| Original sideways page alone | 2.687249 / 2.593750 s | Existing one-page 22 s | Engine completes but text is garbled and rejected by `improved_text`; page remains unresolved. |
| Same pixels, 90-degree correction only | **1.820778 / 1.765625 s** | **2.75 s** | Heading/body become readable; figures/dates remain inaccurate. Diagnostic readability gate accepts it, which is not a financial-accuracy pass. |

The isolated unrotated call finishing near 2.75 seconds demonstrates timing variability around the threshold; it does not erase the normal-path failure. Orientation is a **demonstrated contributor**: correcting it reduced CPU work and elapsed time without a larger image or timeout. The measured evidence supports a CPU-heavy recognition operation on sideways, low-resolution table content. It does not isolate every internal Tesseract algorithm or establish the cause of earlier unrelated historical deadlines.

The actual page images and OCR outputs were compared visually. Original extraction consists largely of isolated symbols/letters and broken numbers; original sideways OCR begins with unrelated-looking fragments and reversed/misread rows. Corrected-orientation OCR recovers the statement-of-changes-in-equity heading and 2024 report year, but still makes material errors:

| Visual source item | Corrected-orientation OCR error |
| --- | --- |
| Opening other-comprehensive-income balance `(12.19)` | `(12.15)` |
| Closing 2024 total other equity `23,876.31` | `23,576.31` |
| Closing 2023 total other equity `23,089.80` | `23,089.60` |
| Prior-year dividend `148.19` in total column | `143.19` |
| Comparative share-capital heading, March 31, 2023 | March 31, 2028 |
| April 1, 2023 opening row | April 2, 2023 |
| Signed date May 11, 2024 | May 12, 2024 |

Some amounts, such as `7,055.23` and `4,044.29`, survive, but correct isolated tokens do not establish column/row accuracy. No document-wide numeric accuracy percentage is claimed from these spot checks. The existing financial acceptance rules were not modified, and these inaccurate numbers were **not accepted as financial evidence**.

### Technical decision and final status

An orientation correction is a promising preprocessing direction, but the experiment uses a human-inspected rotation and does not solve numeric reliability. The misleading PDF metadata prevents promoting it as a general automatic correction from the available evidence. Additional OCR orientation passes would also need validation inside the same budgets. No new model was downloaded and no guessing, digit repair, reference-transcript injection, page exclusion or financial-check bypass was implemented.

Changing the per-page allocation alone would not fix the original page: even a completed unrotated call produced unacceptable text. Increasing source rendering size cannot recover detail absent from the embedded low-resolution image. The safe current decision is **retain unverified / `source_unavailable`**. Financial completeness has not been established; this is not a claim that the issuer omitted the equity statement, audit or notes.

### Follow-up commands, failures and regression results

Use `P = .local/batch4a-python/Scripts/python.exe`, `E = .local/krishana-page127-2026-11-14`. The diagnostic invocation is `P -c "import runpy; runpy.run_path('.local/krishana-page127-2026-11-14/diagnose.py', run_name='__main__')" MODE`, with separate modes **baseline**, **single**, **rotated**, **inspect**, in that order. Each produces its own JSON/log; existing files are not overwritten. All recognition executes inside existing `OwnedProcess`, capacity one, 768 MiB/60 CPU seconds, outer 90-second worker deadline and normal cleanup. `inspect` performs only extraction/selection inspection. The single-page 22-second diagnostic is the existing one-page budget, not a production limit change.

The first read-only JSON summarization omitted explicit UTF-8 and failed under Windows cp1252; rerunning the reader with `-X utf8` fixed analysis, not application execution. The first baseline's `native_launch` event page field inadvertently used the last rendered page (158); launch timings remain valid and their page correspondence follows the adjacent ordered `ocr` event. That diagnostic labeling was corrected before later scenarios. All OCR events, page-127 extraction/render measurements and failure tracebacks have the correct physical page. No original failure was overwritten or counted as a success.

| Follow-up check | Result |
| --- | --- |
| `P -m pytest tests/test_native_ocr.py tests/test_native_ocr_lifecycle.py tests/test_ocr_availability.py tests/test_native_extraction.py tests/test_runtime_controls.py tests/test_tools.py tests/test_rendering_ocr.py -q -rs --tb=long --durations=15 -o faulthandler_timeout=120 --junitxml=E/focused.xml` | **113 passed, zero failed, zero skipped**, one existing warning, **48.54 s**. |
| `P -m pytest tests -q -rs --tb=long --durations=20 -o faulthandler_timeout=120 --junitxml=E/full.xml` | **375 passed, zero failed, four deliberate live skips**, one existing Starlette/httpx warning, **211.00 s**. Three paid-provider tests and one hosted Auth/RLS test remain skipped. No pytest retries. |
| `P -m ruff check src tests scripts` | **All checks passed**. |

Browser tests used process-local `IDF_BROWSER_RUNTIME_TESTS=1` and the existing `.local/readiness-browsers`. Paid-provider and hosted opt-ins were not enabled. No frontend changes or build. Application code, original tests, resource limits, local OCR settings and installed package hashes were not changed. Files changed in this follow-up: this evaluation and the deployment-readiness evaluation; ignored diagnostic script, images, JSON and logs under `E`. No staging, commit, push, Actions dispatch, deployment, production database/configuration or credential changes occurred. Other production gates remain open.
