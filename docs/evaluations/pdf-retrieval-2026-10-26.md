# PDF retrieval investigation — 26 October 2026

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

The recorded Turkcell failure was an **overall download deadline reached after HTTP 200 headers**, twice in one task. Historical partial-byte counts are unavailable, so a stalled body cannot be distinguished from a steadily slow transfer. Current live transfers succeed but vary. No first-download or end-to-end search speedup is established.

Completed PDF bytes now support bounded same-task reuse and concurrent duplicate suppression. Separate connect/read limits and detailed failure metrics improve diagnosis without increasing the 25-second overall deadline. Financial acceptance and delivery hash checks are unchanged.

Evidence: [frozen measurements](pdf-retrieval-2026-10-26.json), [earlier evaluation](first-search-2026-10-25.md), and `.local/pdf-retrieval-*` artifacts. Work remained local; no push, deployment, production integration, schema, hosted catalogue/history/saves or account configuration changes.

## Historical cause and request trace

Failed request: `0daa2ac2-606e-48c4-9fe0-131a1848a24a`, in `.local/turkcell-regression-active-1-fresh_repeat.json`. Resource: [official Turkcell 2023 Form 20-F](https://s.turkcell.com.tr/SiteAssets/Hakkimizda/yatirimci-iliskileri/documents/pdf/20F2023.pdf).

| Attempt | Headers received after | Response | Elapsed | Time after headers | Partial bytes |
|---|---:|---|---:|---:|---|
| First | 2.390 s | 200, application/pdf, identity | 25.009 s | 22.619 s | Not captured |
| Controller retry | 0.895 s | 200, application/pdf, identity | 25.011 s | 24.116 s | Not captured |

Both attempts used the same URL, with zero redirects. DNS/TCP/TLS completed before the headers; their individual historical durations are unknown. These were not connection-establishment failures. The outer `asyncio.timeout(25)` covered the full transfer/redirect chain, with no separate socket-read deadline. Attempt records said `cancelled`, but surrounding transport/fetch records explicitly identify `TimeoutError` / `http_timeout`. Current pre-edit source already checked `deadline.expired()` to distinguish that case; this work adds phase, timeout kind and partial-byte evidence.

The controller explicitly scheduled one retry (`retry_scheduled: true`), not a duplicate frontend task. Failed attempts consumed 50.020 seconds. Total issuer `http_fetch` work was 80.052 seconds; execution including history completion was 96.786 seconds. Other candidate/page work explains the remainder. Nested stage totals must not be added together.

Earlier successful request `74aaec7d-d9cd-4478-a4a5-5c9cea1378b7` received 3,060,586 bytes in 23.966 seconds, with headers at 0.756 seconds. This supports variable body-transfer latency, but does not establish a CDN, ISP, congestion, packet-loss or throttling cause. No packet capture or source-side logs are available.

## Transport and current live evidence

The fetcher creates/closes a session and connector per hop, disables DNS caching and connection reuse, validates public DNS answers at connection time, and follows redirects explicitly. There is no pool queue in that transport configuration. New downloads pay setup costs; current measurements place most time in the body. Pooling was left unchanged, preserving the existing DNS/redirect security boundary.

Streaming already used 64 KiB chunks and bounded manual gzip/deflate decoding. The target returned identity encoding; decompression is not implicated. Current decode bookkeeping cost 0.63–1.29 ms in three direct probes.

All three post-change direct probes returned HTTP 200, `application/pdf`, identity encoding, declared and received length 3,060,586, and zero redirects. Times below are milliseconds. Connection includes DNS/TLS; headers and first-body-byte are cumulative from request start, not independent additive stages.

| Sample | DNS | Connection including DNS/TLS | Headers | First body byte | Body duration | HTTP attempt |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 17.73 | 427.86 | 635.75 | 635.90 | 10,864.42 | 11,505.40 |
| 2 | 3.09 | 431.87 | 644.57 | 644.76 | 16,912.99 | 17,563.95 |
| 3 | 2.36 | 417.60 | 616.31 | 616.47 | 9,081.50 | 9,701.87 |

Separate curl probe (n=1): same URL/user agent, identity encoding, proxy disabled, certificate validation enabled, connect/total limits 10/25 seconds. DNS took 280.602 ms; TCP a further 11.925 ms; TLS a further 1,053.842 ms. First response byte arrived at 1,537.314 ms; total was 10,684.399 ms. It received all 3,060,586 bytes, HTTP/1.1 200, no redirects, certificate result zero, remote IP `176.235.24.49`. Different TLS implementations and source conditions prevent treating this as a controlled client-performance comparison.

Diagnostics retain selected status/type/encoding/content-length metadata, timings and byte counters. They exclude full headers, cookies, authorization, bodies and exception messages. Diagnostic URL query values remain redacted. Application tracing does not separately expose TCP and TLS; see [aiohttp timeout definitions](https://docs.aiohttp.org/en/stable/client_reference.html#aiohttp.ClientTimeout) and [trace lifecycle](https://docs.aiohttp.org/en/stable/tracing_reference.html).

## Comparable before/after probes

Same Windows machine, official URL and 25-second overall limit; sequential direct probes, three new task scopes per version, two identical fetches per scope. Baseline ran before implementation edits. Network conditions were not randomized. Later lock-deadline/error-classification refinements do not change successful serial-transfer handling.

| Version / sample | First fetch | Identical second fetch | Network downloads | Bytes transferred |
|---|---:|---:|---:|---:|
| Before 1 | 10.811 s | 13.662 s | 2 | 6,121,172 |
| Before 2 | 11.940 s | 10.608 s | 2 | 6,121,172 |
| Before 3 | 10.618 s | 10.113 s | 2 | 6,121,172 |
| After 1 | 11.516 s | 0.29 ms | 1 | 3,060,586 |
| After 2 | 17.569 s | 0.36 ms | 1 | 3,060,586 |
| After 3 | 9.706 s | 0.25 ms | 1 | 3,060,586 |

Every returned PDF had SHA-256 `4d0e596c190f34863afb95ef09f105109851e2a8cdefb2f6a803bfeb16b54ae2`. The measurable benefit is removing a second successful same-task download. First-fetch median changed from 10.811 to 11.516 seconds: **no first-fetch speedup or improved live failure rate is demonstrated**. All six baseline network transfers and three post-change transfers succeeded. The historical timeout was not reproduced in these samples.

## Changes and preserved requirements

- `src/tools/fetcher.py`: one exact overall deadline includes duplicate-read lock wait and redirects. Separate connect and idle-read limits; DNS/connection/header/first-body-byte/body/decode metrics; encoded/decoded partial bytes, last-byte idle duration, failure phase and timeout kind. External cancellation propagates without retry or partial caching.
- Completed HTML/PDF responses may be reused within one search: at most eight entries and `max_download_bytes + 8 MiB` total (38 MiB by default). No transient failure or partial body is cached. Every verifier invocation still checks issuer, period, provenance, language, report identity and complete financial evidence. Original redirect chains and encoded/decoded size budgets survive reuse. Byte reuse does not certify a report.
- Up to 32 task-local locks coalesce the same fetcher, validated fragment-free URL and size budget. Query strings remain distinct. Waiter cancellation cannot cancel the owner; owner cancellation discards partial bytes and releases the lock. No detached fetch workers, cross-user PDF cache or cross-task delivery cache. Different redirect aliases/size budgets are conservatively not coalesced.
- The controller remains the sole retry owner: at most one source retry, constrained by existing retry/action/task budgets. HTTP 408/429/500/502/503/504, connection interruptions, incomplete transfers and timeouts are eligible. Permanent denial/missing responses, invalid responses, certificate errors and policy violations are not. Existing task-local 401/403/404/410 suppression remains.
- `src/config/settings.py`, `.env.example`: connect/read defaults 10 seconds each; overall remains 25 seconds. The 30 MiB download cap, 2 MiB page cap, five redirects, 120-second agent budget, 18 actions and 10 provider calls remain. Read timeout means an idle gap, not total body duration. Legitimate gaps over ten seconds can still fail, as can continuous progress exceeding the total deadline.
- `src/agent/controller.py`: records upstream task deadline/budget events. Transport cancellation plus `task_deadline` distinguishes agent expiration from source timeout. Cancellation alone cannot identify shutdown versus explicit discard or another caller.
- Frontend unchanged: polling and manual status recovery use GET on the same task ID. Existing ordinary duplicate-search query locking remains; explicit fresh searches keep their existing semantics. Delivery still independently refetches and compares the verified hash on every API request.

## Live search and browser validation

One isolated server began with **zero companies/reports**. Real Auth, Exa, PDF HTTP, strict verifier and UI were used; catalogue/history were injected process-local stores. No discovered URLs or acceptance results were seeded. This is live source/browser evidence, **not hosted-database acceptance or a comparable search-latency benchmark**.

| Path (n=1 each) | Result | Agent result time | Browser capture time | Exa / Groq / embeddings | Issuer HTTP attempts |
|---|---|---:|---:|---|---:|
| Empty catalogue | Verified, uncached | 54.908 s | 56.933 s | 2 / 0 / 3 | 6 |
| Identical normal retry | Verified cache hit | 0.011 s | 1.961 s | 0 / 0 / 0 | 0 |
| Subsequent lookup | Verified cache hit | 0.003 s | 1.399 s | 0 / 0 / 0 | 0 |
| Explicit fresh sources | Verified, uncached | 44.649 s | 46.412 s | 2 / 0 / 1 | 6 |

The normal retry followed success; live failed-first recovery was not demonstrated. Controlled interruption/503 fixtures cover that case. Memory catalogue timings exclude hosted database latency; browser timings include Auth/UI/polling/capture overhead.

Discovery downloaded the target once per run, in 9.936 and 10.105 seconds, with all 3,060,586 bytes. These traces had **zero PDF reuse hits**, so the direct duplicate-read savings cannot be attributed to these searches. Their issuer HTTP totals were 19.109/19.000 s; official page stages 7.671/5.503 s; provider attempts 4.887/0.993 s; PDF parse/extract 14.279/14.798 s; full PDF-content stages 23.732/21.377 s. Stages nest. Four task IDs and complete stage summaries are preserved in the frozen JSON.

Exactly four search POSTs and zero page errors were recorded. Preview/Open/Download hashes all matched the verified SHA-256. Independent rereading of the 352-page downloaded PDF passed complete consolidated 2023 financial verification. Browser fragments, stored destinations and independently extracted destinations agreed. Rendered pages were inspected:

| Control | Physical page | Printed page / content |
|---|---:|---|
| Balance sheet | 206 | F-6, consolidated financial position |
| Income statement | 208 | F-8, consolidated profit or loss |
| Cash flows | 211 | F-11, consolidated cash flows |
| Notes | 212 | F-12, notes section index; note 1 follows on F-13 |
| Audit | 202 | F-2, independent audit opinion |

The existing notes-index destination remains; page 212 itself is not claimed to contain all substantive notes. No financial-page-selection rule changed.

## Regressions, files and reproduction

**125 backend tests passed, 1 skipped**, captured in `.local/pdf-retrieval-backend-final.log`. The skipped check requires opt-in live auth. The existing Starlette/httpx deprecation warning remains. **8 desktop/mobile browser tests passed** for bounded polling, one-POST behavior, PDF controls, owner isolation and navigation. Focused Ruff and JavaScript syntax checks passed. No frontend build was needed.

New `tests/test_pdf_retrieval.py` exercises actual aiohttp sockets with a test-only local resolver mapping: success, delayed headers, stalled body with five partial bytes, refused connection, interrupted declared-length response, permanent 403/404/410, transient 429/503, controller retry/cache lookup, duplicate reuse, owner/waiter cancellation, overall/connect/task/lock-wait deadlines, redirect/size preservation, certificate rejection, cache-memory bounds, and period rejection despite reused bytes. Existing focused tests retain SSRF, compressed-size, strict financial acceptance, provider budgets and changed-byte delivery rejection coverage. No runtime SSRF exemption was added.

Modified implementation files: `src/tools/fetcher.py`, `src/config/settings.py`, `src/agent/controller.py`, `.env.example`. Added tests above and harnesses `scripts/probe_pdf_retrieval.py`, `scripts/serve_retrieval_evaluation.py`, `scripts/check_retrieval_browser.mjs`. Documentation updates link this evaluation from context, operations, architecture, flow, decisions and verification. Existing evidence remains intact.

Reproduce direct probes: `python -m scripts.probe_pdf_retrieval <official-url> --output <unique-local-json> --samples 3`. For isolated browser testing, run `python -m scripts.serve_retrieval_evaluation` (8001), Vite on 5174 with `VITE_API_URL=http://127.0.0.1:8001`, then `node scripts/check_retrieval_browser.mjs`. The harness uses the existing local acceptance account without printing credentials. Restart only the isolated server for an empty catalogue; never clear shared data.

Backend command: `.venv/Scripts/python.exe -m pytest tests/test_pdf_retrieval.py tests/test_first_search.py tests/test_tools.py tests/test_pipeline.py tests/test_api.py tests/test_agent.py tests/test_evidence_features.py -q`. Browser command: `npm.cmd --prefix web run test -- --grep 'polling|verified navigation|search progress, PDF'`.

Remaining limits: historical body progress/cause cannot be reconstructed; external variability can still exceed deadlines; sample sizes are small; independent delivery requests still incur network retrieval and hash validation. Task-local reuse removes repeated completed downloads when they occur, without guaranteeing first-search availability.
