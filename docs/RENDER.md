# IDF 2.1 staging deployment

> **2.1 preview update.** [Clerk session and database flow](architecture/IDF-2.1-AUTH-ARCHITECTURE.md) and [rollout instructions](implementation/IDF-2.1-CLERK-MIGRATION-PLAN.md) supersede legacy Supabase login and deployment examples below. Leave the production domain unchanged.

Use the [current consolidated handoff](evaluations/final-staging-handoff-2026-12-29.md) for the current candidate checksum, final test evidence and approval sequence. Earlier dated candidate references below are historical.

Use Vercel with project root `web`, Node 24.x and the checked-in `vercel.json`. The guarded Vite build publishes `dist`. The verified frontend domain is `https://idf.pntr.dev`. Render is planned for a separate staging API. The API hostname is pending. Use the existing Supabase project `mvgadwejgnqxzalsnefm`. Obtain owner approval for its schema and background worker before starting the configured service.

Set Supabase Site URL to `https://idf.pntr.dev` after reviewing existing consumers of the shared project. Allow the exact redirects `https://idf.pntr.dev` and `https://idf.pntr.dev/?auth=recovery`. Keep email confirmation enabled. Public signup requires an authorized free SMTP provider with a verified sender. Default Supabase mail supports project team addresses only. Inbox delivery remains an acceptance gate.

Set backend `CORS_ORIGINS=["https://idf.pntr.dev"]`. Set both public Supabase URL variables to `https://mvgadwejgnqxzalsnefm.supabase.co`. Set the public API origin after Render assigns the separate staging hostname.

## Protect the legacy service

Leave `Investor-doc-Finder` at [its existing address](https://investor-doc-finder.onrender.com) and all unrelated n8n services untouched. Its last confirmed configuration auto-deploys from `main`. GitHub now reports a later commit. The live state has not been reverified. Use a separate approved branch or repository for staging, with manual deployment. Do not attach staging to that legacy service or assume pushing documentation to `main` is safe.

## Qualify the release input

1. Use the exact [candidate and checksum](IDF-2.1-STATUS.md#release-identity). The ZIP is build input. It excludes migrations and hosted settings. The [packager](../scripts/package_candidate.py) reads working-tree bytes, so a different checkout can yield a different hash. Compare `SHA256SUMS` before building and record any newly qualified source separately.
2. Follow the [external runner procedure](evaluations/linux-runner-options-and-execution-plan-2026-12-23.md) and [pass criteria](evaluations/linux-amd64-final-runner-handoff-2026-12-22.md). Build the root [Dockerfile](../Dockerfile) with repository context, both `production` and `verification` targets, native Linux/AMD64. Capture resolved base digests, model hashes, exact image IDs, SBOM and vulnerability scan. Base tags can move.
3. Require UID 10001, default security policy, 2 CPUs, 4 GiB memory, zero extra swap, 128 PIDs, 512 MiB tmpfs and offline validation containers. Check effective controls, writable evidence, real Chromium namespace and seccomp status, OCR, both 20-launch cohorts and Linux tests. Keep build downloads and later authorized staging egress distinct from offline validation.
4. The manual qualification workflow verifies the candidate checksum. Full validation has a 120-minute ceiling and uploads evidence. Compatibility jobs have an 18-minute ceiling. Inspect the actual sandbox attestation and all five outcomes.
5. Source delivery uses the dedicated branch and reviewed commit. Record the built image identity. A registry is optional if the owner chooses immutable image delivery.

## Proposed service settings

API hostname, compute capacity and registry are pending. A staging API runs in production mode to enforce preflight. The validation envelope is a test constraint. Choose compute after measuring overhead, effective memory and concurrency. The legacy Free instance is unsuitable. [Compute plans](https://render.com/docs/compute-plans)

| Setting | Separate Web Service | Vercel frontend |
| --- | --- | --- |
| Source | Reviewed GitHub staging branch and commit | Approved matching source revision, root `web` |
| Build | Root Dockerfile, repository context, final production target | Node 24.x, `npm ci --include=dev && npm run build:render` |
| Start or publish | Keep `/usr/bin/tini -- /app/.venv/bin/python -m scripts.start_production` | Publish `dist` and rewrite `/*` to `/index.html` with status 200 |
| Routing | One instance, one Uvicorn process, `0.0.0.0:$PORT`. Candidate health path `/api/ready` | Independent HTTPS origin. No local Vite proxy on Render |
| Storage | Ephemeral working files, packaged browser/OCR/model assets, durable data in Supabase | Static assets only |

### Configuration before startup

- Backend runtime settings are `ENVIRONMENT=production`, `MODE=configured`, `ENABLE_EMBEDDINGS=true`. The launcher forces production and reads Render's `PORT` (fallback 8000). Preserve packaged paths and finite [settings](../src/config/settings.py).
- Supply `EXA_API_KEY`, `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` and `SUPABASE_SECRET_KEY` through protected backend settings. Set `CORS_ORIGINS` to a JSON array of approved canonical frontend HTTPS origins. No wildcard, path or trailing slash.
- The guarded frontend build consumes only `VITE_API_URL` (API origin without `/api`), `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`. Use canonical HTTPS DNS origins and the same Supabase project as the API. Changing these settings requires rebuilding. Never expose provider or server credentials to the frontend. [Build guard](../web/vite.public.ts)
- Configure the staging Auth site and allowlist the exact frontend origin for confirmation and its `/?auth=recovery` callback. Authorize the [database schema, grants and worker](../supabase/README.md) before boot. A configured worker can claim work and change evidence without a user request. Production credentials, data and DNS are out of scope.

## Verify a controlled deployment

1. Record both deployment IDs, API digest and static commit. Confirm preflight and actual target sandbox, then HTTP 200 for `/api/live`, `/api/health` and `/api/ready`. Verify bounded 503 readiness and recovery on dependency outage. Readiness can affect routing after 15 seconds and trigger restart after 60 seconds of consecutive failures. Confirm this behavior before finalizing health routing. [Render health checks](https://render.com/docs/health-checks)
2. Verify HTTPS, deep links, browser assets, CORS allow and deny paths and anonymous rejection. With approved test accounts verify delivered signup/recovery, account switching and cross-owner denial.
3. With approved provider spend, search RR Kabel 2022 and verify issuer, FY 2021–2022, scope and provenance. Compare all three PDF controls against the displayed hash. Test altered and unavailable content with controlled fixtures.
4. Inspect sanitized logs and alerts, measure CPU, memory, disk, PIDs and queue pressure, and stop during active work. The launcher sets a 20-second graceful shutdown timeout. Verify cleanup and loss of in-process task IDs. On failure stop promotion and follow [rollback procedures](OPERATIONS.md#release-and-rollback-checklist).

## OCR assets

Production requires full Playwright Chromium with sandboxing and the broker, English Tesseract and language data, the Arabic engine and data, and cached embeddings when enabled. The static build supplies none of the backend runtime files. The Dockerfile installs these during build. Local English recognition passed on Windows. Krishana Phoschem remains unverified.

Before running searches, provision `.local/ocr-data/ara.traineddata.gz` under the project root from the pinned language-data artifact:

`https://cdn.jsdelivr.net/npm/@tesseract.js-data/ara@1.0.0/4.0.0_best_int/ara.traineddata.gz`

Expected SHA-256: `f4746c44b02342dd5b3d4f0198000f47d7c49f1a229e63e0f436c0592dcd9639`. On Windows, create the directory with `New-Item -ItemType Directory -Force .local/ocr-data`, download with `Invoke-WebRequest`, and verify with `Get-FileHash -Algorithm SHA256`. The candidate Dockerfile provisions and checks this artifact during image construction. Do not download models during a search. This ignored local file is not included in Git; production startup requires the packaged artifact and successful engine execution.

The worker reads local PNG regions and local language data only. Up to ten regions are rendered at a maximum 2400-pixel dimension; the worker has a 60-second subprocess limit inside the existing task deadline. Partial output is accepted only as text to recheck, never as certification. Missing runtime/data, low-confidence recovery, absent financial figures or a failed issuer/period/audit check cannot yield a verified annual report. Fully image-only documents remain unsupported. Windows execution was tested; Arabic accuracy remains insufficient for the Aramco financial tables. Linux execution and Render packaging remain unverified. Secure-fetch and Chromium network-broker protections are unchanged.

See the upstream [local installation](https://github.com/naptha/tesseract.js/blob/master/docs/local-installation.md) and [worker API](https://github.com/naptha/tesseract.js/blob/master/docs/api.md) documentation. No hosting change or deployment was performed.

## Historical notes

The dated records below preserve prior observations and proposed commands. The current staging instructions above supersede historical configuration and runner examples.

<details>
<summary>December review and November preparation evidence</summary>

## Release review — 22 December 2026

Local candidate `idf-2.1-873018bc01048785.zip` contains 129 build inputs plus SHA256SUMS. Reproduce with `python scripts/package_candidate.py` from the root. Archive SHA-256 `873018bc01048785562d7b06539d91f1bc659e6b17dfeee813dc71b5b4f3f5c6`. The proposed configuration used the default production Docker stage. For the static site use root `web`, `npm ci --include=dev && npm run build:render`, publish `dist`, and rewrite `/*` to `/index.html`. Provide exact canonical HTTPS API and Supabase origins and the public Supabase key. The clean build used synthetic settings. The available Render dashboard required sign-in. The checkout had no HEAD or remote. A controlled deployment requires a confirmed staging service, matching source or registry artifact, isolated credentials and authorization for the background worker. Target health, DNS, HTTPS and smoke checks are outstanding.

20 November 2026 — Existing WSL2/Linux Docker tooling was identified without installing or starting it. Three actual Linux shell ownership tests pass against a stub Docker command. Actual production build attempts failed: unsupported `--progress` with missing Buildx, then the supported legacy invocation could not connect because the local daemon socket was absent. Read-only recheck confirmed unavailability. No image was built, no verification image/runtime/SBOM scan or Render test ran. The draft cleanup script now targets only the Docker-created container ID, never a reused name; inspection/removal failure fails the run and retains evidence. See the [complete attempts and next gate](evaluations/autonomous-acceptance-2026-11-19.md). Earlier unavailable-runner statements remain dated history. No workflow dispatch, publication or deployment.

12 November 2026: [current acceptance programme](evaluations/production-acceptance-roadmap-2026-11-12.md) retains all Linux/Render gates. The current build uses loopback fixture configuration and must not be published. No workflow was pushed/dispatched and no target configuration was applied. Windows runtime/suite failures remain open.

Static packaging correction: the Docker context now allowlists the three helper modules imported by tests, and the verification stage copies them explicitly. The production stage excludes these acceptance fixtures. AST import/COPY checks pass; no Linux build has executed. The workflow still lacks durable evidence export and cannot close image-scan, combined-load or Render gates by itself.

11 November 2026: [Batch 4](evaluations/batch4-non-linux-acceptance-2026-11-11.md) adds Windows built-static/real-API fixture integration, shutdown checks and local load evidence. None validates Render, Linux containment, production HTTPS headers, hosted RLS/email or restore. Use the [release/recovery handoff](OPERATIONS.md#batch-4-release-hosted-acceptance-and-recovery-handoff--11-november-2026) before any authorized deployment. The generated `web/dist` is a loopback fixture build and must not be published as production.

10 November 2026: local runner draft `.github/workflows/idf-linux-validation.yml` uses Ubuntu 24.04 and existing Docker targets. It has not been uploaded/dispatched. Docker/WSL remain unavailable locally, repository identity/visibility are unknown, and artifact export is intentionally absent pending authorization; ephemeral evidence retention must be resolved before a useful remote run. See [evidence and unclosed gates](evaluations/deployment-readiness-2026-10-26.md#chromium-startup-diagnostics-and-linux-workflow-preparation---10-november-2026). GitHub's [runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) lists Ubuntu 24.04; this does not prove account entitlement or Render equivalence. No plan, region, domain or capacity is selected.

This project has only been built and tested locally. No Render resources, remote repositories, deployments, or production database changes were created.

**2 November status: candidate recipe only, not a validated Linux image or deployment.** Docker is unavailable and WSL is not installed on this Windows host. Version tags still need reviewed immutable digests; apt packages and model source revisions are not fully frozen. Check tag availability, actual wheel compatibility, browser sandbox support, OCR/ONNX memory fit, ownership of model/profile/temp directories and scans in the built image. The final Windows smoke and pressure probes passed after fixing launcher ownership; they do not close Linux gates. In particular, Linux Arabic Node/WASM inherits the parser's hard 768 MiB address-space bound: V8 reservations may prevent startup. The runtime probe must fail safely; no unlimited-memory exception was added. See [exact Batch 2 evidence](evaluations/deployment-readiness-2026-10-26.md#batch-2-production-runtime-and-resource-controls).

</details>

## Batch 3 runner handoff - 5 November 2026

<details>
<summary>Historical proposal only. Use the external runner procedure above.</summary>

**Preparation only.** Windows 11 Pro 10.0.26100 x64 has no Docker/Podman executable and WSL is not installed. No controlled remote Linux runner was identified in this session's tools or supplied by the owner. An SSH executable is not evidence of an authorized host. No installation, remote execution, CI dispatch or upload was performed. The source is untracked with no HEAD commit; do not use `git archive HEAD`, silently create a commit, or upload the working directory. See the [dated evidence](evaluations/linux-deployment-plan-2026-11-04.md#batch-3-preparation-and-local-evidence---5-november-2026).

The earlier command examples predate the zero-additional-swap requirement. The [historical Linux evaluation](evaluations/linux-deployment-plan-2026-11-04.md) records that work. Use the [final handoff](evaluations/linux-amd64-final-runner-handoff-2026-12-22.md) for current execution.

### Additional acceptance still required

- Inspect Chromium's actual executable/version and shared libraries under UID 10001. Capture sandbox status and namespace/seccomp evidence from the real launched process, not just the `chromiumSandbox` option. Test private requests, unsafe redirects, writes, WebSockets and service workers through the production broker. No `--no-sandbox`, root runtime, privilege escalation or relaxed network checks.
- Exercise English and Arabic processing in the production parser tree at 768 MiB address space, with RSS **and virtual memory**, CPU and wall time recorded. The Arabic startup sample tests engine execution on English text; it does not establish Arabic financial-table accuracy. If V8 fails, preserve the failure before designing a finite isolation remedy; do not raise caps speculatively.
- Exercise offline ONNX at 1536 MiB, 15 CPU seconds, 20 wall seconds and two configured threads. Separate cold model load, warmed filesystem cache and same-process warm inference: production `embed()` creates a new worker for each call. Check actual thread counts, finite 384-dimensional output, missing/corrupt model behavior and deterministic-search fallback.
- Record worker leader-exit/descendant cleanup, repeated cancellation, shutdown, ENOMEM/CPU/PID/ENOSPC rejection and temp-directory growth. Run pressure only in disposable, finite containers; do not fill the host disk. Existing focused tests do not cover every container-exhaustion case.
- Before a ten-minute concurrency-four fixture load plus bursts above admission, supply a reviewed finite scenario harness. Include two isolated users, concurrent delivery, large/OCR/dynamic documents, slow/truncated downloads and cancellation. Capture one-second process RSS/VmSize/PID and disk samples, cgroup memory peak/events and CPU/throttling counters, queue wait, search/delivery latency, failures and rejections. Retain exited containers long enough to collect evidence. `docker stats` alone is insufficient. No capacity claim or plan choice until these measurements exist; 4 GiB/2 CPU/128 PID is only the initial experiment.
- Boot with a protected runtime-only secret file for an **authorized isolated project**, never the populated project. Measure cold startup, `/api/live`, `/api/ready`, `/api/health`, readiness latency and Supabase outage/recovery. Preserve fail-closed protected requests and generic readiness errors. Measure SIGTERM while work is active. Never bake the secret file into the image or dump credentialed container metadata.
- Separately build the frontend with the three approved public Vite variables and locked dependencies. Serve `dist` against that isolated API, exercising SPA callbacks, CORS, authentication, account switching, physical-page navigation, console errors and identical Preview/Open/Download hashes. Current Vite-development mocked tests cannot close this gate; hosted RLS and email remain separate acceptance.

</details>
