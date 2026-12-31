# IDF 2.1 international discovery investigation

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

Updated 25 October 2026, Asia/Calcutta. This continues the existing local application. No application deployment, GitHub push, schema migration, credential change, or production integration change was performed. Aramco was not searched again and remains unresolved.

## Cases and method

The user supplied the exact years and filters in [the evaluation input](international-2026-10-23.json). Defaults are English and prefer consolidated. Limak additionally uses country TR and explicitly selected English/prefer consolidated. A preferred basis is not an explicit consolidated-only constraint.

The actual Chromium UI, configured FastAPI backend, Exa, official HTTP sources, strict PDF verifier, and existing hosted catalogue were exercised. Fresh means the report cache was explicitly bypassed; existing company identities/domains can still be read. No answer URLs were injected into discovery. Independent probes use only URLs already present in the task trace, do not save reports, and spend zero discovery/model calls. Synthetic regressions are separate evidence.

Owner-scoped task traces retain interpreted requests, selected companies/aliases/domains, Exa queries and returned candidates, rank, source eligibility, actions, retry markers and PDF rejection reasons. New bounded task-local diagnostics add provider/HTTP/page/content/catalogue timings, response status/MIME/size/signature, redirect results, transport failure types and cancellation. No HTTP headers, tokens, exception bodies or private model reasoning are recorded. Diagnostic query parameters are redacted. Timings nest: do not add every diagnostic stage to calculate a total.

## Confirmed causes and targeted changes

1. **Candidate priority wasted the bounded search.** Source trust did not participate in ranking; third-party press releases could precede known issuer sources. Annual Form 20-F names were poorly recognized, quarterly statements and transcripts could rank as useful reports, and relative navigation inherited relevance from an investor directory. The controller now prefers issuer sources and inspected issuer document links, recognizes annual filing labels for ranking, demotes quarterly/press-release/transcript/bond material, and gives one existing alternate query an early turn after an official page exposes no document links. Nothing is accepted from ranking alone. Navigation uses the link's actual path/label and normalizes scheme-less `www.` links.

2. **The same official HTML was downloaded repeatedly.** Apple's successful filing-detail page took 9.3 seconds to inspect, then another 7.3 seconds during provenance checking in the first baseline. A later run also fetched an already-read page through an equivalent redirect. Successful bounded HTML reads can now be reused only within one search and one fetcher, including after a validated redirect. At most eight reads/8 MiB are retained; PDF bytes, failures and cross-task reads are not cached. Delivery and durable revalidation still fetch independently. DNS/IP/scheme/redirect checks remain in force for network requests.

3. **Sasol's PDFs were found, but document selection and recognition failed.** The integrated reports page returned HTTP 200 and exposed direct PDF links; no JavaScript/viewer resolution was required. Its 23.9 MB integrated report downloaded as a real PDF but lacked verified audit, cash-flow and notes sections. The separately probed 129-page Form 20-F did not contain the complete financial statement set; references to other exhibits were insufficient. The 131-page Annual Financial Statements has an actual annual title, audited consolidated and separate accounts, substantive notes and a directors' report. Its title was unsupported and the combined audit wording/explicit section dividers were not understood. The verifier now recognizes an actual cover heading `Annual Financial Statements`, combined audited scope, and short explicit financial-section dividers. Narrative title mentions, extracts, missing sections, incoherent bases and wrong periods remain rejected. A regression explicitly prevents a missing standalone table from borrowing the consolidated table.

4. **Turkcell's source responses exposed a fetcher restriction.** The baseline spent two 25-second attempts on a news page, timed out on the official PDF, and rejected company pages that sent compressed bodies despite `Accept-Encoding: identity`. The fetcher now supports bounded streaming gzip/deflate decoding, caps both encoded and decoded bytes, and rejects malformed, incomplete, concatenated/trailing or oversized compressed content. Unsupported encodings still fail closed. No TLS, DNS, IP, redirect, credential or provenance checks were disabled.

5. **“Source unavailable” hid content failures.** `_finish_unverified` previously replaced an actual PDF rejection when any other source failed, including third-party HTTP 403. It now preserves downloaded-PDF verification failures and their reason codes, while separately noting inaccessible alternatives. Pure source failures distinguish HTTP 403, timeouts and connection failures. A failure before full verification does not establish financial completeness, language or jurisdiction; those cases remain unverified.

6. **The progress panel displayed the entire event history by default.** Repeated attempts and the old queued event remained visible after completion. The default panel now groups stages, shows a terminal result and frozen elapsed time, and puts attempt details/provider counts behind a collapsed disclosure. Detailed task diagnostics remain owner scoped.

## Apple measurements

All requests were `Apple 2023 annual report`, English/prefer consolidated, forced fresh. Browser search time includes API/auth/history start and polling; delivery time is measured separately.

| Run | Search time | Exa / Groq / embedding | Actions | Retry | PDF controls |
|---|---:|---|---:|---:|---|
| Before A | 84.689 s | 2 / 0 / 1 | 12 | 1 | Same verified SHA-256 |
| Before B | 53.115 s | 3 / 0 / 1 | 14 | 0 | Same verified SHA-256 |
| Intermediate ranking/read reuse | 20.928 s | 2 / 0 / 1 | 9 | 0 | Same verified SHA-256 |
| Intermediate repeat | 74.900 s | 2 / 0 / 1 | 9 | 1 | Same verified SHA-256 |
| Final A, early alternate query | 27.532 s | 2 / 0 / 1 | 6 | 0 | Same verified SHA-256 |
| Final B, sequential repeat | 19.602 s | 2 / 0 / 1 | 6 | 0 | Same verified SHA-256 |

Before A spent 66.34 seconds in HTTP fetches, including a 25-second timeout and 4.72-second retry/verification of a quarterly statement extract; provider time was 6.41 seconds and PDF-content time 5.48 seconds. The intermediate slow repeat spent approximately 62 seconds in official-page inspection, including a 25-second timeout/retry before the alternate query. This confirmed the need to advance the existing alternate query earlier.

Final A/B HTTP totals were 14.85/13.34 seconds, Exa attempt totals 2.90/0.79 seconds, PDF-content totals 2.39/1.75 seconds, and catalogue publication 4.47/0.46 seconds. Publication includes embedding time; these values must not be double counted. First-use local embedding startup contributed 3.32 seconds in Final A. The official filing-detail read was reused for provenance in both runs. Strict financial checks were retained; neither a shorter PDF sample nor an LLM acceptance shortcut was introduced.

Two final runs demonstrate an observed improvement, not a latency guarantee. External site/provider behavior varies; the 74.9-second intermediate result is retained rather than omitted. An overlapping cache request took 38.8 seconds because it waited behind the same-query fresh search; its actual company/catalogue reads were about 0.4 seconds. That run is not an isolated cache latency benchmark. The initial isolated Apple catalogue run was 3.515 seconds with zero providers.

## Sasol result

Fresh browser discovery completed in **10.234 seconds**, using Exa 1, Groq 0, embedding 1. Actual verified URL:

[Sasol Annual Financial Statements for the year ended 30 June 2024](https://www.sasol.com/sites/default/files/2025-06/Annual%20Financial%20Statements%20for%20the%20year%20ended%2030%20June%202024.pdf)

The verified report is English, consolidated, FY 2023–2024, ending 2024-06-30. Its physical PDF destinations are balance sheet 25, income statement 23, cash flows 27, notes 32 and audit opinion 14. Fresh and cached Preview/Open/Download returned the stored verified SHA-256. The cached request took 1.498 seconds and used zero providers. Integrated-report and incomplete Form 20-F probes remain rejected; no landing page is labeled as a PDF.

## Company outcomes

| Exact query | Before, browser time | Post-change fresh result | Exa / Groq / embedding | Remaining limitation |
|---|---|---|---|---|
| Apple 2023 annual report | Verified, 84.689 / 53.115 s fresh | Verified, final 27.532 / 19.602 s | 2 / 0 / 1 each | Official-site latency remains variable |
| Sasol 2024 annual report | Source unavailable, 122.865 s | Verified annual financial statements, 10.234 s | 1 / 0 / 1 | Resolved for this request |
| Avianca 2024 annual report | Source unavailable, 40.410 s | Could not verify, 32.827 s | 3 / 0 / 0 | Downloaded financial-statement/monthly candidates did not establish a complete annual-report identity; some alternatives denied access |
| Limak Çimento 2024 annual report, TR/en/prefer consolidated | Source unavailable, 30.622 s | Source unavailable, 11.750 s | 3 / 0 / 0 | Connection failures in this run; later zero-provider probe downloaded the 44-page financial packet but still failed annual-report identity. No qualifying English annual report or TR evidence was certified |
| Aeroméxico 2023 annual report | Source unavailable, 26.329 s | Could not verify, 36.688 s | 3 / 0 / 1 | Annual-report pages returned HTTP 403; reachable audited/quarterly packets did not establish the required annual-report identity |
| Turkcell 2023 annual report | Source unavailable, 97.946 s | Verified 2023 Form 20-F, 54.361 s agent time | 2 / 0 / 2 | Protected PDF delivery is intermittent; see transport evidence below |
| Tecpetrol 2023 annual report | Source unavailable, 95.524 s | Could not verify, 70.870 s | 3 / 0 / 0 | Spanish memoria, financial packets, quarterly/bond material and older annual candidates did not verify as the requested complete English 2023 report |
| Kosmos Energy 2022 annual report | Verified after timeout/retry, 56.320 s | Verified, 20.681 s | 1 / 0 / 1 | First fresh preview fetch timed out; later cache-enabled delivery passed |

All names were interpreted as the intended company names; no alias-resolution defect was confirmed for these cases. Accent folding already handled Çimento and Aeroméxico. This does not establish worldwide alias, language or regulator coverage. Country restrictions, JavaScript-only Sasol links, SSRF rejection of Sasol's PDF and missing direct Sasol links were not supported as root causes. The existence of a qualifying English report for each unresolved company remains unconfirmed; a rejected candidate does not prove that no report exists elsewhere.

## Cache, transport and feature evidence

No catalogue flush or unrelated history/save/account deletion was performed. Successful fresh searches publish through the existing catalogue upsert. Fixed-year constraints and current verification requirements still gate reuse. Failed requests do not create a successful report entry; the existing short unresolved-result cache and explicit fresh bypass remain covered by regressions.

The warm four-company run used **zero Exa, Groq and embedding calls**. Apple, Sasol and Kosmos returned identical Preview/Open/Download bytes and passed all five physical-page navigation checks, the stored evidence panel and private issue-form controls. Turkcell's first warm preview request timed out; its separately recorded repeat passed the same transport and feature checks with zero providers, after a 24.896-second cache-enabled search/revalidation. Kosmos's first fresh preview also timed out before its later successful cached transport. Those failures are retained in the evidence. The browser harness also records aborted health/issue reads on navigation; these are not JavaScript page errors and are not presented as a completely clean live network run.

Across 26 unique recorded tasks, `.local/international-provider-ledger.json` totals **47 Exa calls, zero Groq calls and 20 local embedding calls**. This includes original baselines, intermediate/final repeats and cache checks, and is not a provider invoice reconciliation. The eight post-change fresh cases used 18 Exa calls in total; independent probes used zero providers.

The four IDF 2.1 features are additionally covered by the desktop/mobile browser suite, backend evidence/constraint/revalidation tests, and embedded database feedback/ownership/lease tests. Live issue-form checks did not submit new complaints; database/private-feedback fixture checks are not represented as new hosted two-account acceptance.

Independent re-reading of all four actual downloaded PDFs passed complete consolidated financial content, SHA-256 equality and equality of every stored physical destination. This used zero providers and is recorded in `.local/international-downloaded-content.json`. Sasol's cover, physical balance-sheet page 25 and audit page 14 were also rendered for inspection. Combined-audit wording cannot assign an unscoped generic table to either basis: actual scoped headings or explicit section dividers are required for the newly supported combined wording.

## Files changed

| Files | Purpose |
|---|---|
| `src/agent/controller.py`, `src/agent/state.py` | Source ranking/early alternate query, task-local read lifetime, timing fields, preserved content failures |
| `src/tools/diagnostics.py`, `src/tools/errors.py`, `src/tools/verifier.py` | Bounded task diagnostics, safe reason codes, PDF-content timing |
| `src/tools/fetcher.py`, `src/tools/inspector.py` | Safe bounded decoding, same-task HTML reuse, redirect destination reuse and relevant link resolution |
| `src/tools/document_identity.py`, `src/tools/financial_content.py` | Actual annual-financial cover recognition and coherent, explicit combined-audit section scope |
| `web/src/SearchProgress.tsx`, `App.tsx`, `types.ts`, `styles.css` | Grouped progress, terminal elapsed time and collapsed details |
| `tests/test_international.py`, `web/tests/workspace.spec.ts` | Discovery, compression, redirect reuse, strict identity/basis, progress and existing feature regressions |
| `scripts/check_accuracy_browser.mjs`, `scripts/investigate_international.py` | Exact filtered case selection, timing/transport/features and independent zero-provider probes |
| Evaluation JSON/report; `docs/README.md`, `TODO.md`, `PRD.md`, `VERIFICATION.md`, `FLOW.md`, `GUARDRAILS.md`, `DECISIONS.md` | Reproduction input, measured results, changed contracts and remaining limits |

Ignored `.local/international-*` artifacts contain the evidence. Existing schemas, user-data stores, provider configuration and deployment configuration were not edited.

## Evidence and reproducibility

All sanitized runtime artifacts below are ignored local files, separate from fixture tests:

- `.local/international-before-baseline-{0..7}.json` and screenshots: cache-enabled original-code matrix; only Apple was a verified catalogue hit, other rows entered live discovery.
- `.local/international-apple-before{,-repeat}-cold-0.json` and corresponding browser summaries: repeated fresh baselines.
- `.local/international-after-cold-{0..5}.json`: first post-change task traces. The browser process was interrupted before its aggregate included every saved task; use the individual traces for Turkcell.
- `.local/international-final-cold-{6,7}.json` and `international-final-browser-cold.json`: remaining fresh cases and first Kosmos preview failure.
- `.local/international-apple-final-repeat-cold-0.json`: slow intermediate repeat.
- `.local/international-apple-final-{a,b}-cold-0.json` and corresponding browser summaries: sequential final measurements.
- `.local/international-warm-final-*` and `.local/international-turkcell-delivery-retry-*`: cache, PDF transport, evidence/navigation/issue-form checks.
- `.local/international-sasol-{20f,afs}-probe.*`, `international-sasol-afs-content.json`, `international-limak-connection-probe.*`: independent zero-provider probes, not seeded discovery.
- `.local/international-backend-final.log`, `international-browser-final.log`, `international-db-tests.log`, `international-production-build.log`, and `startup-evidence.json`: test/build/runtime evidence.

Run selected live cases with `IDF_EVALUATION_FILE=docs/evaluations/international-2026-10-23.json`, optional `IDF_QUERY_INDEX` or comma-separated `IDF_QUERY_INDICES`, then `node scripts/check_accuracy_browser.mjs cold <unique-suite-name>`. Use `warm` for cache-enabled checks and `IDF_CHECK_FEATURES=1` for evidence/navigation/issue-form checks. These commands use the existing isolated local acceptance account and configured live providers. Preserve unique suite names to retain earlier results. Each task retains the unchanged configured provider/step/retry/elapsed bounds.

The local website is **http://127.0.0.1:5173/** and API health is **http://127.0.0.1:8000/api/health**. Final validation counts and any remaining Turkcell transport failure are summarized at the top of [VERIFICATION.md](../VERIFICATION.md).
