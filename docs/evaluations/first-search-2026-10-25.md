# IDF 2.2 first-search reliability investigation

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

## Critical Turkcell follow-up — 25 October 2026

**Fresh-search failure reproduced; reliable external availability is not established.** The user confirmed failure during search with default filters. The exact original manual task cannot be identified from the available privacy-preserving aggregate logs. Owner-authenticated recovery returned 404 for the candidate task IDs; that does not distinguish expiry from another owner, and no owner access control was bypassed. The findings below establish the cause of newly captured failures, not the unknown historical manual request.

### Confirmed divergence and targeted corrections

All captured comparisons use `Turkcell 2023 annual report`, default filters: English, prefer consolidated, end year 2023, no country/start-year constraint. Hosted identity is Turkcell, alias Turkcell, domain `turkcell.com.tr`. Explicit fresh bypass retains that identity and skips report-cache acceptance. The separate isolated harness starts with zero companies and zero reports in `MemoryCatalogue`; it uses real providers and verification, but no authenticated API or hosted writes.

1. **Intermittent download timeout, not renewed query starvation.** Request `74aaec7d-d9cd-4478-a4a5-5c9cea1378b7` verified in 62.322s. Identical fresh request `0daa2ac2-606e-48c4-9fe0-131a1848a24a` failed in 96.542s. Both executed the specific second query, received the same official `20F2023.pdf` candidate, and attempted it. The successful fetch took 23.966s, returned HTTP 200/application/pdf and 3,060,586 bytes. The failure attempted that exact URL twice: 25.010s and 25.012s, both `http_timeout`, with one allowed source retry. It never reached parsing for that PDF. The two SEC alternatives each returned 403 without a retry. Three provider queries returned eight candidates each in the failed run; later navigation and unrelated PDFs exhausted the existing action budget. No redirect, decompression or legitimate-report rejection caused this captured failure. Retry success is explained by a later completed download; warm success instead comes from existing current evidence.
2. **Mixed outcomes hid the useful timeout.** `_finish_unverified` prioritized incomplete unrelated PDFs over failed PDF downloads and advised another year/name. It now uses the existing `source_unavailable` outcome for interrupted PDF downloads, says those documents could not be checked, and separately states that other downloaded candidates failed verification. No unavailable PDF becomes verified. A test failed before the change and passes afterward.
3. **HTTP timeout telemetry incorrectly said cancellation.** The outer `asyncio.timeout` cancels its inner request before converting the exception to `TimeoutError`. `http_attempt` previously counted that as `cancelled`, although the action correctly recorded `http_timeout`. The fetcher now checks its own deadline's `expired()` state; true external cancellation remains cancellation. Both cases are tested. Fetch limits and retry policy are unchanged.
4. **A transient polling failure could hide a later backend result.** The frontend previously fabricated terminal `failed` on one polling HTTP error and never polled again. A deterministic browser test reproduced this with HTTP 503 followed by backend success on desktop and mobile. The UI now makes at most three additional GET attempts, with 1/2/3-second delays, against the same task. It never resubmits discovery. Exhaustion shows an unknown outcome and an explicit same-task status-check button; 401/404 and other permanent errors do not enter the automatic retry loop. Backend rejection remains rejection. This is a separately confirmed UI defect, **not established as the user's original cause**. Request IDs now appear in collapsed search details.

There is no evidence in these captured runs of filter drift, shared-state corruption, a cached failure overriding success, useful-query starvation, or verification randomness. The fresh outage did not remove the previously verified hosted catalogue entry: the post-outage normal search still returned the same hash. No timeout expansion, extra provider queries, speculative concurrency, company-specific URL seed or weaker content policy was added.

### Live results and cache conditions

| Path | Before correction | After correction | Cache/provider interpretation |
|---|---|---|---|
| Normal existing-catalogue search | 3.616s verified | 4.794s verified | Current evidence, no revalidation needed, Exa/Groq/embedding 0 |
| Fresh source run 1 | 62.322s verified | 41.928s verified | Report bypass, Exa 2 / Groq 0 / embedding 1 each |
| Immediate normal retry | 2.158s verified | 1.792s verified | Verified cache, all providers 0 |
| Subsequent normal lookup | 1.602s verified | 2.039s verified | Verified cache, all providers 0 |
| Fresh source run 2 | 96.542s unresolved | 39.524s verified | Before Exa 3 / embedding 0; after Exa 2 / embedding 1; Groq 0 |
| Truly empty isolated catalogue | 92.288s unresolved | Not repeated after diagnostic-only change | Zero companies/reports initially; Exa 3 / embedding 2; official PDF timed out twice |
| Identical isolated retry | 104.064s unresolved | Not repeated | One discovered company, zero reports; Exa 3 / embedding 1; PDF timed out twice |
| Later isolated explicit fresh | 52.455s verified | Not repeated | Exa 3 / embedding 1; actual official PDF verified; no hosted write |

The original successful 72.019/36.394s pair also selected the same PDF/hash. Those successes did not establish future reachability. The new after pair has **n=2**, live network conditions differ, and the code changes do not accelerate discovery or parsing. **No causal latency improvement or reliable p95 is claimed.** The original polling-interrupted task `d37360d3-cfcb-47dc-afdd-aecd910504ae` lacked a recoverable final task and had anomalous ~6,040s aggregate elapsed time. An isolated subsequent lookup recorded 1,490.109s. Both are retained but excluded from benchmarks; the exact interruption cause is not established.

Nested stage totals below are seconds, not additive components. Result receipt includes submission/authentication and polling overhead; database totals include multiple operations. PDF download is included in HTTP fetch; content includes parsing and checks.

| Stage | Before success | Before failure | After success 1 | After success 2 |
|---|---:|---:|---:|---:|
| End-to-end result receipt | 62.322 | 96.542 | 41.928 | 39.524 |
| Agent total | 60.212 | 95.601 | 40.766 | 39.040 |
| Search provider execution | 3.438 | 2.985 | 1.125 | 1.054 |
| HTTP fetch, all candidates | 33.351 | 80.052 | 26.924 | 28.746 |
| Official-page inspection | 3.934 | 23.473 | 4.655 | 5.293 |
| PDF parse/extract | 13.169 | 9.150 | 6.440 | 5.707 |
| PDF content verification | 19.623 | 9.247 | 8.751 | 7.715 |
| Financial/audit checks | 0.700 | Not reached for target PDF | 0.162 | 0.264 |
| Database requests | 2.533 | 2.930 | 2.627 | 1.723 |
| Local embedding | 1.339 | Not invoked | 1.832 | 0.020 |
| Response decoding | 0.019 | 0.045 | 0.007 | 0.005 |

The failed request spent 50.022s, about 52% of end-to-end time, on the target PDF's two timeout attempts. It made 15 issuer HTTP attempts versus six in each successful hosted fresh run. All four had two SEC HTTP 403 responses. Three PDFs were parsed in each run; the failed run parsed unrelated candidates, not the timed-out target. No repeated-download saving is claimed for these diagnostic changes. The pre-existing permanent-denial suppression and bounded retry tests remain passing.

### Actual document and browser delivery

The verified document is [Turkcell's official 2023 Form 20-F](https://s.turkcell.com.tr/SiteAssets/Hakkimizda/yatirimci-iliskileri/documents/pdf/20F2023.pdf): English, consolidated, year ended 31 December 2023, 352 physical pages, SHA-256 `4d0e596c190f34863afb95ef09f105109851e2a8cdefb2f6a803bfeb16b54ae2`. All successful captured searches selected those same bytes under unchanged v9 verification.

The final real browser search returned verified catalogue metadata in 3.527s with zero providers. Preview, Open and Download each delivered 3,060,586 bytes with that same SHA-256; all five physical destinations passed (balance 206, income 208, cash 211, notes 212, audit 202), as did evidence/private issue controls. Delivery checks took 52.969s in aggregate. Two ancillary health requests were navigation-aborted; report-control errors were empty. A separate final startup check returned HTTP 200, configured API, expected anonymous history 401 and zero page errors. These successful deliveries do not guarantee the next external download.

### Changes, tests and evidence retention

Runtime changes: `src/agent/controller.py` (mixed-outcome classification), `src/tools/fetcher.py` (timeout telemetry), `web/src/App.tsx` (bounded same-task polling and unknown state), `web/src/SearchProgress.tsx` (honest disconnected progress and request ID). Reproduction support: `scripts/check_first_search.mjs` (safe error output, owner-scoped task recovery, submission-ID checkpoint), new `scripts/check_isolated_discovery.py` (empty local catalogue with real bounded providers). Tests: `tests/test_first_search.py`, `web/tests/workspace.spec.ts`.

Before correction, both new backend diagnostic tests failed; both desktop/mobile temporary-poll tests failed. After correction, the first focused backend batch passed **64 tests, 1 skipped**; the subsequent batch including the combined incomplete-candidate/timeout/recovery test, scheduling and international fixtures passed **56 tests**. These batches overlap and must not be added. The full browser fixture suite passed **34 tests**. Ruff and the final production build passed. Existing focused tests cover transient evidence preservation, cached-failure recovery, identical constraints, deduplication, permanent denial, strict content/SSRF checks, owner privacy and PDF byte consistency. No database schema or integration configuration changed.

Ignored evidence is retained in `.local/turkcell-regression-{before,active,after}-1-*.json`, `.local/turkcell-regression-isolated-*.json`, `.local/turkcell-regression-controls-*`, original and pre-restart API log snapshots, and `.local/turkcell-regression-measurements.json`. Sixteen complete harness task records used **Exa 21 / Groq 0 / local embeddings 8** (including the excluded isolated outlier); the browser adds one zero-provider task. The incomplete polling-interrupted task's aggregate log adds **Exa 2**, so known observed Exa usage is **23**, not billing reconciliation. No private history was enumerated across owners, no hosted cache records were deleted, and no failed candidate was published.

Remaining limitations: the original manual request is uncorrelated; source availability remains intermittent; process-local task details expire and disappear on restart. Use the displayed request ID and owner-authenticated task capture promptly for the next manual failure. No push or deployment occurred. The local site is http://127.0.0.1:5173/.

---

25 October 2026, Asia/Calcutta. This continues the existing local application. No push, deployment, schema migration, credential change or production integration configuration change was performed. This report supersedes no earlier evidence: [IDF 2.1](international-2026-10-25.md) remains the historical baseline.

## Confirmed causes

1. **Alternate-query starvation at the five-action boundary.** Turkcell's initial successful trace executed the specific second query and verified `20F2023.pdf` in 31.457 seconds. Later 81.544/64.416-second failed traces executed the first and third queries, but never the second, while checking unrelated 2026 interim/2025 reports and stock/bond pages. In `Agent._find`, an official-page inspection queued the early second query at five actions; the next loop immediately prepended the third query. Combined ranking then left the unexecuted search behind navigation until the action budget was exhausted. The loop now schedules a threshold query only when none is already pending. A regression exercises exactly five source actions within an eight-action budget. This is a confirmed scheduling cause in addition to variable Exa candidates.

2. **Transient failures polluted cache state.** `_cached` quarantined after every exception, including `TransientSourceError`; the PDF delivery route reset verification time to 1970 after every fetch exception. Both behaviors were reproduced with failing fixtures before correction. Stale lookup now quarantines trusted verification failures, retains evidence on availability/technical failures, and never returns stale unverified content. Delivery still returns 502 on an outage; observed byte/signature mismatch still invalidates. A new delivery test fails once, retries, and checks the same SHA-256 across inline/open/download dispositions.

3. **Negative-outcome reuse preceded verified memory.** A two-minute unresolved entry returned before checking whether another task had published a report. A deterministic fixture populated the catalogue between identical requests and reproduced the hidden verified result. An exact-only cache check now precedes negative reuse, without adding embeddings/providers. Availability, deadline, cancellation and technical outcomes are not remembered. Mixed live failures for Tecpetrol/Avianca/Limak/Aeroméxico previously replayed immediately with no new source calls; updated retries actually try again. Fully checked negative outcomes remain short lived, constraint isolated and explicitly bypassable.

4. **Repeated HTML inspection/rendering wasted time.** Krishana's stale `.pdf` URLs served 64,887-byte HTML, and the same route was fetched for verification again with another provenance path. Official inspection repeatedly rendered identical routes, including approximately 12.5 seconds on a repeated check. Stale HTML URLs now remain eligible for link inspection but cannot be reverified as PDF bytes within that task. Exact official inspection results can be reused for the same fetcher, URL and complete company identity, at most eight results/8 MiB per task. Other issuers/tasks never share this result. Baseline and intermediate timings remain in the measurement tables; removing repeated operations did not establish an overall speedup for Krishana.

5. **A permanent denial could be fetched again through different provenance.** Action identity deliberately includes provenance, so alternate evidence may legitimately rescue a candidate. A request-local safe-fetcher table now suppresses repeat HTTP 401/403/404/410 destinations (maximum 32) without suppressing timeout recovery, changing budgets or sharing failures between searches. A fixture verifies one network attempt for three accesses, and a new request genuinely retries. Live counts are reported only where observed.

6. **Broad exceptions hid technical failures as content rejection.** Unexpected verifier exceptions inherited `could_not_verify` and a generic reason. A failing fixture showed this. Such attempts now carry `verification_technical_failure`, sanitized user wording and no private exception text. Existing task statuses remain unchanged; no unsupported success state was invented.

## External variability and remaining uncertainty

Kosmos's same official 2022 URL downloaded and verified in the first 21.508-second baseline. The next fresh request timed out twice at 25 seconds on that URL; investor pages returned 403, and alternate PDFs failed completeness or period checks, producing an 80.399-second failure. This is direct evidence of temporary source availability. An intermediate updated request failed after 98.073 seconds, then a fresh repeat verified in 51.443 seconds. Those observations cannot support a universal latency or first-search reliability claim.

Sasol's reported manual first-failure/retry-success sequence was not reproduced in the initial live matrix: every measured fresh Sasol attempt verified its actual complete Annual Financial Statements. The timestamped failing manual task or equivalent original trace is missing, so this report does not assign the cache or queue defect as Sasol's proven historical cause.

Exa returned different Turkcell candidates between successful and failed runs; the missing execution of its queued second query is separately established from code/actions. No verification randomness, inconsistent filter propagation, alias defect, duplicate frontend submission or cross-account data leak was established by these runs. Default constraints remain English/prefer consolidated; Limak remains TR/en/prefer consolidated. No company-specific report URL is seeded into discovery.

## Method and evidence

The actual local React/Vite application, authenticated FastAPI routes, Exa, issuer HTTP/PDF parser and existing hosted catalogue were exercised. Each case compares fresh report-cache bypass, identical normal retry, subsequent normal lookup and another fresh bypass. Existing company identities and shared data are preserved. Fresh is a cold *report-cache path*, not an empty company database. Empty-memory and controlled failure/retry behavior are separate deterministic fixtures. An unresolved normal repeat is not called a verified warm-cache hit.

The nine cases are Sasol 2024, Turkcell 2023, Kosmos Energy 2022, Krishana Phoschem Limited FY 2023–2024, Tecpetrol 2024, Apple 2023, Avianca 2024, Limak Çimento 2024 and Aeroméxico 2023. Aramco was not searched and remains unresolved. Each task preserves its normal action/provider/retry/time bounds. Searches are sequential; no uncontrolled concurrency was introduced.

Ignored evidence: `.local/idf22-before-{0..3}-*.json`, `.local/idf22-before-rest-{4..8}-*.json`, initial `.local/idf22-after-*.json`, final targeted traces and `.local/idf22-measurements.json`. Original partial `idf22-before` Tecpetrol traces and interrupted browser execution are retained separately. The first harness used page evaluation and was interrupted by page navigation; API-based polling corrected the harness, without changing application acceptance.

Per-task diagnostics use monotonic time and the task ID as correlation ID; `X-IDF-Request-ID` identifies submissions. Provider/auth/database and issuer HTTP measurements exclude request bodies, authorization, token/signed query values and document contents. Default UI remains grouped with collapsed attempts. Structured stage totals are local logs; no diagnostic event table or schema was added. Stages nest and can overlap, so their sum is not total latency. See [operations](../OPERATIONS.md) for exact measurement and retry paths.

Measured result tables, final validation counts, provider ledger and remaining blockers are completed below from captured artifacts. Per-company fresh samples are two observations per complete phase: report their values/median, not a credible p95 or an SLA. Network conditions and candidate order differ between phases.

<!-- measured-results -->

## Recorded latency and result matrix

All values are seconds to terminal API result receipt, excluding PDF delivery. Each complete phase has two fresh observations per company. `V` means verified; `U` means unresolved. Before is the current IDF 2.1 implementation, initial fixes are the first IDF 2.2 matrix, and final includes the scheduling guard and complete timing capture. There is no broad end-to-end improvement across companies. No per-company p95 is estimated from n=2.

| Company/year | Before fresh pair | Initial fixes fresh pair | Final targeted fresh pair |
|---|---|---|---|
| Sasol 2024 | 6.909 V / 5.849 V | 17.075 V / 12.212 V | 13.360 V / 6.364 V |
| Turkcell 2023 | 31.457 V / 22.001 V | 81.544 U / 64.416 U | 72.019 V / 36.394 V |
| Kosmos Energy 2022 | 21.508 V / 80.399 U | 98.073 U / 51.443 V | Not rerun in this phase |
| Krishana Phoschem Limited FY 2023-2024 | 78.440 V / 76.387 V | 92.460 V / 94.517 V | 89.716 V / 91.063 V |
| Tecpetrol 2024 | 95.853 U / 95.969 U | 75.661 U / 73.878 U | Not rerun in this phase |
| Apple 2023 | 25.034 V / 20.082 V | 20.991 V / 20.369 V | 20.921 V / 18.204 V |
| Avianca 2024 | 26.637 U / 10.936 U | 12.801 U / 8.855 U | Not rerun in this phase |
| Limak Çimento 2024 | 17.857 U / 16.442 U | 16.664 U / 15.549 U | Not rerun in this phase |
| Aeroméxico 2023 | 17.523 U / 12.300 U | 30.023 U / 26.306 U | Not rerun in this phase |

Latest full four-path comparison uses final targeted runs where available, otherwise the explicitly labeled initial-fix matrix. `E` is Exa calls; every row used Groq 0. `hit` is a verified catalogue hit; unresolved normal repeats below performed new discovery, not a verified warm lookup.

| Case / phase | First fresh | Immediate normal retry | Subsequent normal lookup | Fresh repeat |
|---|---|---|---|---|
| Sasol 2024 / final | 13.360s V / E1 | 2.070s V / E0 hit | 1.503s V / E0 hit | 6.364s V / E1 |
| Turkcell 2023 / final | 72.019s V / E2 | 1.786s V / E0 hit | 1.652s V / E0 hit | 36.394s V / E2 |
| Kosmos Energy 2022 / initial fixes | 98.073s U / E3 | 1.538s V / E0 hit | 2.434s V / E0 hit | 51.443s V / E1 |
| Krishana Phoschem Limited FY 2023-2024 / final | 89.716s V / E3 | 2.336s V / E0 hit | 1.615s V / E0 hit | 91.063s V / E3 |
| Tecpetrol 2024 / initial fixes | 75.661s U / E3 | 85.591s U / E3 | 76.022s U / E3 | 73.878s U / E3 |
| Apple 2023 / final | 20.921s V / E2 | 1.674s V / E0 hit | 3.218s V / E0 hit | 18.204s V / E2 |
| Avianca 2024 / initial fixes | 12.801s U / E3 | 7.020s U / E3 | 7.540s U / E3 | 8.855s U / E3 |
| Limak Çimento 2024 / initial fixes | 16.664s U / E3 | 12.990s U / E3 | 18.431s U / E3 | 15.549s U / E3 |
| Aeroméxico 2023 / initial fixes | 30.023s U / E3 | 26.037s U / E3 | 26.757s U / E3 | 26.306s U / E3 |

## Stage evidence

The table uses recorded nested stage totals, not an additive latency decomposition. Rendering contains multiple HTTP resources; `pdf_content` includes extraction and verification. A dash means the stage was not separately instrumented/captured before the new diagnostics, not zero work. Final diagnostics wait for cleanup/history independently of the earlier result receipt.

| Company / phase / fresh run | Result receipt | HTTP fetch | Official inspection | Provider attempts | PDF content | PDF parse/extract | Financial/audit | DB requests | Embeddings |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sasol / before / fresh_first | 6.909 | 2.171 | — | 0.449 | 1.601 | — | — | — | 0.013 |
| Sasol / before / fresh_repeat | 5.849 | 2.271 | — | 0.382 | 1.609 | — | — | — | 0.008 |
| Sasol / after / fresh_first | 17.075 | 4.995 | — | 1.312 | 3.203 | 1.920 | 0.149 | 2.998 | 3.986 |
| Sasol / after / fresh_repeat | 12.212 | 6.867 | — | 0.479 | 2.298 | 1.533 | 0.154 | 2.131 | 0.014 |
| Sasol / final / fresh_first | 13.360 | 2.969 | — | 1.330 | 3.209 | 1.919 | 0.211 | 3.906 | 1.819 |
| Sasol / final / fresh_repeat | 6.364 | 2.595 | — | 0.401 | 1.750 | 1.049 | 0.130 | 1.455 | 0.018 |
| Turkcell / before / fresh_first | 31.457 | 23.565 | 5.484 | 2.840 | 2.556 | — | — | — | 0.010 |
| Turkcell / before / fresh_repeat | 22.001 | 15.677 | 5.653 | 1.603 | 2.584 | — | — | — | 0.007 |
| Turkcell / after / fresh_first | 81.544 | 70.001 | 55.743 | 3.406 | 6.037 | 5.943 | — | 1.256 | — |
| Turkcell / after / fresh_repeat | 64.416 | 53.923 | 45.681 | 1.110 | 5.689 | 5.613 | — | 2.217 | — |
| Turkcell / final / fresh_first | 72.019 | 58.298 | 11.215 | 3.094 | 8.137 | 6.125 | 0.173 | 2.288 | 0.013 |
| Turkcell / final / fresh_repeat | 36.394 | 24.625 | 8.449 | 1.567 | 7.414 | 5.623 | 0.156 | 2.807 | 0.012 |
| Krishana / before / fresh_first | 78.440 | 23.579 | 60.731 | 6.065 | 6.112 | — | — | — | 0.396 |
| Krishana / before / fresh_repeat | 76.387 | 24.978 | 62.084 | 1.305 | 8.342 | — | — | — | 0.037 |
| Krishana / after / fresh_first | 92.460 | 24.082 | 72.343 | 4.455 | 7.953 | 6.552 | 0.240 | 2.564 | 0.017 |
| Krishana / after / fresh_repeat | 94.517 | 26.458 | 76.493 | 1.967 | 7.238 | 6.170 | 0.195 | 2.020 | 0.041 |
| Krishana / final / fresh_first | 89.716 | 17.404 | 69.959 | 4.887 | 7.371 | 6.382 | 0.158 | 2.558 | 0.030 |
| Krishana / final / fresh_repeat | 91.063 | 21.941 | 71.494 | 1.625 | 7.288 | 6.200 | 0.167 | 3.251 | 0.021 |
| Apple / before / fresh_first | 25.034 | 14.883 | 14.024 | 4.802 | 0.940 | — | — | — | 0.486 |
| Apple / before / fresh_repeat | 20.082 | 15.996 | 14.578 | 0.728 | 0.772 | — | — | — | 0.015 |
| Apple / after / fresh_first | 20.991 | 14.653 | 14.659 | 3.143 | 0.669 | 0.227 | 0.048 | 1.824 | 0.027 |
| Apple / after / fresh_repeat | 20.369 | 16.303 | 16.169 | 0.892 | 0.662 | 0.243 | 0.054 | 1.651 | 0.015 |
| Apple / final / fresh_first | 20.921 | 7.620 | 7.242 | 10.165 | 0.633 | 0.233 | 0.046 | 3.110 | 0.011 |
| Apple / final / fresh_repeat | 18.204 | 13.812 | 13.703 | 0.918 | 0.722 | 0.255 | 0.074 | 2.399 | 0.021 |

## HTTP, reuse and provider accounting

| Latest recorded phase | Issuer HTTP attempts | HTTP 403 responses | Timeout actions | Denied requests avoided | HTML reads reused | Exact inspections reused |
|---|---:|---:|---:|---:|---:|---:|
| Sasol 2024 / final | 2 | 0 | 0 | 0 | 0 | 0 |
| Turkcell 2023 / final | 13 | 0 | 1 | 0 | 0 | 4 |
| Kosmos Energy 2022 / after | 17 | 10 | 3 | 0 | 0 | 1 |
| Krishana Phoschem Limited FY 2023-2024 / final | 116 | 0 | 0 | 54 | 12 | 6 |
| Tecpetrol 2024 / after | 60 | 0 | 0 | 0 | 0 | 36 |
| Apple 2023 / final | 8 | 0 | 0 | 0 | 0 | 2 |
| Avianca 2024 / after | 60 | 4 | 0 | 0 | 0 | 48 |
| Limak Çimento 2024 / after | 60 | 4 | 0 | 0 | 0 | 12 |
| Aeroméxico 2023 / after | 60 | 40 | 0 | 0 | 0 | 0 |

The captured-task ledger contains **97 unique tasks: Exa 132, Groq 0, local embeddings 37**. This includes initial/extra/partial baseline runs, both matrices, final targeted repeats and any saved PDF-control tasks. It excludes uncaptured interrupted requests and is not an invoice reconciliation. The separately downloaded SEC candidate probe used zero providers. Normal catalogue hits used zero providers; unresolved retries can now consume providers again because unavailable paths are genuinely rechecked.

The 54 avoided Krishana requests in the two final fresh runs are repeated denied/missing dynamic resources, including HTTP 404; they are not 54 observed HTTP 403 responses. Zero live duplicate-403 savings are claimed. The 403-specific deduplication guarantee is deterministic-fixture evidence. Krishana's unchanged document hash and standalone basis agree across before/intermediate/final runs. Removing stale attempts freed action budget that could be spent on the existing consolidated-preference pass and other navigation; overall time did not improve.

## Verified documents and delivery

| Query | Actual verified document | Basis / physical destinations (balance, income, cash, notes, audit) |
|---|---|---|
| Sasol 2024 | [Annual Financial Statements, year ended 30 June 2024](https://www.sasol.com/sites/default/files/2025-06/Annual%20Financial%20Statements%20for%20the%20year%20ended%2030%20June%202024.pdf) | Consolidated / 25, 23, 27, 32, 14 |
| Turkcell 2023 | [2023 Form 20-F](https://s.turkcell.com.tr/SiteAssets/Hakkimizda/yatirimci-iliskileri/documents/pdf/20F2023.pdf) | Consolidated / 206, 208, 211, 212, 202 |
| Kosmos Energy 2022 | [2022 Annual Report](https://www.kosmosenergy.com/wp-content/uploads/2023/04/Kosmos-2022-Annual-Report.pdf) | Consolidated / 92, 93, 95, 96, 88 |
| Krishana Phoschem FY 2023–2024 | [Officially linked annual-report PDF](https://api.ostwal.in/api/v1/media/kpl/investor-info/41a00832-c24c-4882-b095-5ab7bff3eabd) | Standalone / 124, 125, 126, 128, 112; preference allows this, consolidated-only would not |
| Apple 2023 | Verified 2023 Form 10-K; actual discovered URL retained in the task/controls evidence | Consolidated / 33, 32, 35, 36, 52 |

Real browser cached checks passed for all five: matching verified Preview/Open/Download SHA-256, five financial destinations, evidence display and owner-authenticated issue-form controls. Search receipt times in that separate feature run were 3.127/3.983/1.848/1.910/3.760 seconds respectively, with zero providers. These are feature-run observations, not a new latency benchmark. Independently re-reading all five downloaded PDFs passed complete financial content, exact basis, stored hash and every physical destination, with zero providers (`.local/idf22-downloaded-content.json`). No new feedback complaints were submitted.

The browser harness retained aborted health/issue reads during navigation. It was not a wholly error-free network session; all report checks themselves passed. A separate startup check tests page errors and reachability. One final Apple submission returned HTTP 503 before a task was captured; its original response detail was not retained, so Auth versus catalogue cause is unconfirmed. Only that missing fresh-repeat measurement was retried, and it verified in 18.204 seconds. The harness now records supported safe pre-task API failures; the earlier uncaptured request is not counted as a measured successful task or used to claim zero provider usage.

## Remaining blockers

- **Sasol historical symptom:** original failed manual task/time/trace is unavailable. All new measured fresh Sasol requests passed; no historical cause is asserted without that trace.
- **Turkcell:** the final second query runs and verified twice; 72.019/36.394-second times still include variable source access. First-run success on these two trials is not continuous reliability.
- **Kosmos:** official download timeouts remain possible. The independently probed SEC alternative is 152 pages, about 594,673 extracted characters. Physical page 91 visibly contains audit content, but extracted English quality is approximately 0.00185 and the vector page has zero embedded images. Existing damaged-English OCR selects only physical pages 1 and 5, so the audit/financial text remains unverified. Missing evidence in extraction is not proof the document lacks an audit. Bounded recovery for damaged vector-font mappings remains open; no completeness requirement was relaxed.
- **Krishana:** genuine standalone annual report passes consistently in these runs, but stale official templates, rendering waits and the bounded consolidated-preference pass still make fresh searches slow. No overall speedup is claimed.
- **Tecpetrol 2024:** accessible candidates fail annual financial-report identity/completeness, with unavailable alternatives. No qualifying requested English report verified.
- **Avianca 2024:** audited financial packets/monthly material did not establish accepted full annual-report identity; other paths can deny access.
- **Limak 2024 TR/en:** reachable financial packet failed full annual-report identity, with unavailable alternatives. English and TR issuer evidence were not certified; filters were retained.
- **Aeroméxico 2023:** official pages returned 403 and reachable packets did not establish full annual-report identity. No successful report is claimed.
- **Aramco:** unchanged and unresolved; zero additional discovery calls.

## Final validation and changed components

| Check | Actual result / local evidence |
|---|---|
| Backend fixtures/security/integration | **238 passed, 1 skipped, 3 live-provider tests deselected**; `.local/idf22-backend-final.log`. Real browser fallback security uses fixture responses. Starlette/httpx deprecation warning remains. |
| Desktop/mobile browser fixtures | **30 passed**, `.local/idf22-browser.log`; mocked Auth/API, separate from live discovery. |
| Embedded database | **11 passed**, `.local/idf22-db.log`; actual migrations with Auth shim, not a new hosted two-account acceptance. |
| Static checks | Ruff passed for `src`, `tests`, `scripts`; JavaScript harness syntax check passed. |
| Production build | TypeScript/Vite passed once, 1,971 modules; `.local/idf22-build.log`. |
| Real startup browser | HTTP 200, heading visible, configured API, anonymous history 401 expected, zero page errors; `.local/startup-evidence.json`. Both 5173 and 8000 listeners confirmed. |
| Live search matrix | Nine baseline and nine initial-fix four-path cases; four final targeted four-path cases. Original/partial/interrupted attempts retained separately. All use real providers and current strict PDF policy. |
| Live delivery/content | All five previously verified companies passed byte equality, page/evidence/issue controls and independent downloaded-content re-verification. |

New regressions in `tests/test_first_search.py` cover temporary revalidation recovery, failed-first/same-filter retry, exact cache precedence, technical failure sanitization, permanent denial per-task deduplication, transient downloads, exact rendered-page reuse/issuer isolation, stale HTML retry elimination, five-action query scheduling and aggregate counts beyond the detail limit. `tests/test_api.py` adds transient delivery recovery with unchanged hashes and retains changed-byte invalidation/privacy checks. `tests/test_language_retry.py` now requires deadline failures to remain retryable. Existing full-suite tests cover rejected-first/passing-later candidates, exact duplicate actions, budgets, sustainability/incomplete-report rejection, cache hit/revalidation, authentication, ownership, SSRF and PDF hash integrity.

Changed production components: `src/agent/controller.py` (cache/retry/query scheduling/reasons/timings), `state.py` (monotonic result timing and complete summaries); `src/api/main.py`, `tasks.py`, `auth.py` (correlation, lifecycle timing, outage-safe delivery, Auth observation); `src/tools/diagnostics.py`, `fetcher.py`, `inspector.py`, `verifier.py`, `exa.py` (sanitized bounded metrics, denial/inspection reuse, extraction/financial stages, provider observation); `src/memory/catalogue.py` and `src/models/groq.py` (payload-free transport timing only). No verification identity/content rule or financial scope threshold changed.

Changed harnesses: new `scripts/check_first_search.mjs`, `summarize_first_search.py`, and wrapped-task compatibility in `investigate_international.py`. Existing live browser/PDF feature harness was reused. Ignored `.local` helpers render/probe/download-check actual evidence and generate these tables; they never seed discovered URLs or write catalogue records.

Documentation updated in place: `FLOW.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `VERIFICATION.md`, `TODO.md`, `CODEX_CONTEXT.md`; added `OPERATIONS.md`, this evaluation and its frozen JSON inputs. `AGENTS.md` and `GUARDRAILS.md` required no requirement changes. Prior evaluation reports remain intact. Private user history, saves, feedback, authentication and source protections are preserved. Both local services remain available at **http://127.0.0.1:5173/** and **http://127.0.0.1:8000/api/health**. No GitHub push or application deployment occurred.

