# Future Render hosting (not deployed)

The owner's independent Render connection confirmed the legacy service is live at commit `7e5f59b5bf250358a816160185d9879cafaaba83` and found no separate IDF Static Site. IDF 2.1 awaits the [external Linux/AMD64 image gate](evaluations/linux-amd64-final-runner-handoff-2026-12-22.md) before staging.

The [existing-service audit](evaluations/render-existing-service-audit-2026-12-22.md) identifies the live legacy backend and its auto-deploy branch. Keep both untouched and prepare separate staging services for IDF 2.1.

## Release review — 22 December 2026

Local candidate `idf-2.1-873018bc01048785.zip` contains 129 build inputs plus SHA256SUMS. Reproduce with `python scripts/package_candidate.py` from the root. Archive SHA-256 `873018bc01048785562d7b06539d91f1bc659e6b17dfeee813dc71b5b4f3f5c6`. Use the default production Docker stage and the existing manual dashboard specification below. For the static site use root `web`, `npm ci --include=dev && npm run build:render`, publish `dist`, and rewrite `/*` to `/index.html`. Provide exact canonical HTTPS API and Supabase origins and the public Supabase key. The clean build used synthetic settings. The available Render dashboard required sign-in. The checkout had no HEAD or remote. A controlled deployment requires a confirmed staging service, matching source or registry artifact, isolated credentials and authorization for the background worker. Target health, DNS, HTTPS and smoke checks are outstanding.

20 November 2026 — Existing WSL2/Linux Docker tooling was identified without installing or starting it. Three actual Linux shell ownership tests pass against a stub Docker command. Actual production build attempts failed: unsupported `--progress` with missing Buildx, then the supported legacy invocation could not connect because the local daemon socket was absent. Read-only recheck confirmed unavailability. No image was built, no verification image/runtime/SBOM scan or Render test ran. The draft cleanup script now targets only the Docker-created container ID, never a reused name; inspection/removal failure fails the run and retains evidence. See the [complete attempts and next gate](evaluations/autonomous-acceptance-2026-11-19.md). Earlier unavailable-runner statements remain dated history. No workflow dispatch, publication or deployment.

12 November 2026: [current acceptance programme](evaluations/production-acceptance-roadmap-2026-11-12.md) retains all Linux/Render gates. The current build uses loopback fixture configuration and must not be published. No workflow was pushed/dispatched and no target configuration was applied. Windows runtime/suite failures remain open.

Static packaging correction: the Docker context now allowlists the three helper modules imported by tests, and the verification stage copies them explicitly. The production stage excludes these acceptance fixtures. AST import/COPY checks pass; no Linux build has executed. The workflow still lacks durable evidence export and cannot close image-scan, combined-load or Render gates by itself.

11 November 2026: [Batch 4](evaluations/batch4-non-linux-acceptance-2026-11-11.md) adds Windows built-static/real-API fixture integration, shutdown checks and local load evidence. None validates Render, Linux containment, production HTTPS headers, hosted RLS/email or restore. Use the [release/recovery handoff](OPERATIONS.md#batch-4-release-hosted-acceptance-and-recovery-handoff--11-november-2026) before any authorized deployment. The generated `web/dist` is a loopback fixture build and must not be published as production.

10 November 2026: local runner draft `.github/workflows/idf-linux-validation.yml` uses Ubuntu 24.04 and existing Docker targets. It has not been uploaded/dispatched. Docker/WSL remain unavailable locally, repository identity/visibility are unknown, and artifact export is intentionally absent pending authorization; ephemeral evidence retention must be resolved before a useful remote run. See [evidence and unclosed gates](evaluations/deployment-readiness-2026-10-26.md#chromium-startup-diagnostics-and-linux-workflow-preparation---10-november-2026). GitHub's [runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) lists Ubuntu 24.04; this does not prove account entitlement or Render equivalence. No plan, region, domain or capacity is selected.

This project has only been built and tested locally. No Render resources, remote repositories, deployments, or production database changes were created.

Use the candidate Docker web service for FastAPI and a separate static site for the Vite build, retaining Supabase for Auth and PostgreSQL. Before hosting, run the opt-in live acceptance suite and real two-account RLS checks against an isolated migrated project. An operator must review and apply migrations deliberately.

Backend dependency graph remains `uv sync --frozen --no-dev --extra embeddings`; this alone is not the complete browser/OCR runtime. The candidate `Dockerfile` installs Python 3.12.13, Node 24.16.0, UV 0.11.23, locked Python/npm dependencies, full Chromium and Linux libraries, English Tesseract, checked Arabic data and the existing embedding model. Its default final stage is production; the separate verification stage adds development tests. `.dockerignore` allowlists source/build inputs and excludes environment files, Git, local credentials, caches and evidence artifacts.

Start with `python -m scripts.start_production`, which forces production validation and exactly one Uvicorn worker, binds `$PORT`, limits connections to 64/backlog 64 and sets 20-second graceful shutdown. Production lifespan rejects incomplete credentials, non-HTTPS/unsafe origins and fixture mode; it runs actual offline parser/browser/OCR/model probes under the non-root Linux user before starting revalidation. No migration runs at boot. Model downloads occur only during explicit build/provisioning, never during API searches. Set exact `CORS_ORIGINS` and server-only secrets privately.

**2 November status: candidate recipe only, not a validated Linux image or deployment.** Docker is unavailable and WSL is not installed on this Windows host. Version tags still need reviewed immutable digests; apt packages and model source revisions are not fully frozen. Check tag availability, actual wheel compatibility, browser sandbox support, OCR/ONNX memory fit, ownership of model/profile/temp directories and scans in the built image. The final Windows smoke and pressure probes passed after fixing launcher ownership; they do not close Linux gates. In particular, Linux Arabic Node/WASM inherits the parser's hard 768 MiB address-space bound: V8 reservations may prevent startup. The runtime probe must fail safely; no unlimited-memory exception was added. See [exact Batch 2 evidence](evaluations/deployment-readiness-2026-10-26.md#batch-2-production-runtime-and-resource-controls).

Example local Linux acceptance commands, **not run here** (use finite host-appropriate cgroup limits; these numbers are a starting test envelope, not measured capacity):

```sh
docker build --target production -t idf-runtime:batch2 .
docker run --rm --init --network none --memory 4g --cpus 2 --pids-limit 128 idf-runtime:batch2 /app/.venv/bin/python -m scripts.check_production_runtime --require-linux --embeddings
docker build --target verification -t idf-runtime-checks:batch2 .
docker run --rm --init --network none --memory 4g --cpus 2 --pids-limit 128 idf-runtime-checks:batch2
```

Then boot the production image against an explicitly authorized isolated acceptance configuration, verify `/api/live`, `/api/ready`, Auth, real PDF delivery, multi-account load and SIGTERM cleanup. Scan the actual OS/browser/image, measure peak RSS/CPU/tmp storage and choose the Render plan. Do not disable Chromium sandbox or add privileges to force a pass. Render's permitted sandbox/cgroup behavior remains unknown. Keep one service instance until durable task state and shared quotas exist.

Use `/api/ready` as the candidate Render HTTP health path: it checks local startup/cleanup health and bounded cached Auth/catalogue access. `/api/live` and the compatible `/api/health` remain process liveness, with no external calls. Readiness returns only `ready`/`not_ready`, never provider errors or paths. Exa/Groq outages and temporary admission saturation do not mark the process dead. Render uses repeated failed HTTP health checks for traffic routing and eventual restart; assess critical-dependency outage behavior during acceptance. See [Render health checks](https://render.com/docs/health-checks).

Frontend root directory: `web`. Build: `npm ci && npm run build`; publish directory: `dist`. Set only `VITE_API_URL`, `VITE_SUPABASE_URL`, and `VITE_SUPABASE_PUBLISHABLE_KEY` as frontend build variables. Add a rewrite from `/*` to `/index.html`. Add the frontend HTTPS origin and password-recovery redirect to the Supabase Auth allowlist.

## Required production Chromium runtime

Production policy (5 November 2026): PDF parsing, Chromium, English OCR and the Arabic OCR engine/data are mandatory startup capabilities. Their use during an individual search is conditional, but their installation and successful startup probes are not optional. Keep failures fail-closed. Embeddings are conditional on `ENABLE_EMBEDDINGS`; the candidate image enables them and therefore requires their probe to pass. Disabling embeddings is an explicit supported configuration choice, never an automatic response to a failed probe. No runtime policy changed in Batch 3.

`src/tools/renderer.py` starts `scripts/render_official_page.mjs` as a local Node subprocess. That script imports `web/node_modules/@playwright/test`, currently pinned to 1.64.0, and launches full Chromium with `channel: 'chromium'`. The API service therefore needs Node.js 22.12+, the repository's `scripts/` directory, `web/node_modules` including development dependencies, Chromium, and its Linux shared libraries. Building the separate frontend static site does not provide those files to the API service. Without them, JavaScript-only listings can fail discovery; ordinary static listings do not require Chromium.

For a future Linux image, install these dependencies during image construction, from the repository root:

```sh
npm --prefix web ci --include=dev
PLAYWRIGHT_BROWSERS_PATH=/opt/idf-browsers npm --prefix web exec -- playwright install --with-deps chromium
```

Persist `PLAYWRIGHT_BROWSERS_PATH=/opt/idf-browsers` in the runtime environment and grant the API user read/execute access to that directory. Retain the installed browser, shared libraries, and Node dependencies in the final image. Do not use `--only-shell`, because the current launch configuration selects full Chromium. The Linux dependency installer needs package-manager privileges during the build; browsers must not be downloaded during each search. See [Playwright browser installation](https://playwright.dev/docs/browsers).

A custom Debian/Ubuntu Docker image is the documented hosting preparation for controlling Python, Node, and browser libraries together; the candidate Dockerfile has not yet been built or validated. Render supports Docker when additional OS packages are required. A native Python service should only be used with rendering after checking that the same runtime requirements are present. See [Render Docker guidance](https://render.com/docs/docker).

If an official Playwright image is used as a starting point, match its tag to the pinned package version and install the application package separately; the image supplies browsers and OS dependencies, not `@playwright/test`. Its default root setup is intended for tests. Public-page rendering needs a non-root browser user and verified browser isolation; merely adopting the test image does not establish a production security boundary. Sandbox support on the selected Render runtime still needs validation. See [Playwright Docker guidance](https://playwright.dev/docs/docker).

The current fallback delegates permitted page/script/fetch/XHR GET requests to Python's existing DNS-pinned `SafeFetcher`. Service workers, WebSockets, other request methods, and unnecessary resource types are blocked. Public-address checks, redirect validation, response-size limits, and timeouts still apply; discovered PDF links subsequently undergo the normal PDF verification. Keep this routing in place when packaging the browser. Do not replace it with unrestricted browser requests or an external browser service to work around failed sources. Before any future deployment, test dynamic discovery through the actual API under its runtime user and check that private-address and unsafe-redirect rejection still pass.

Conditional damaged-text recovery needs `tesseract-ocr` and `tesseract-ocr-eng` in the production Debian runtime image; English engine execution is mandatory at startup. Install them during image construction, never during a search. English OCR is bounded to eight selected pages and 22 seconds of subprocess time; its results still have to satisfy the same company, period, title, audit and financial-content checks. Batch 4B also prefers native Tesseract on Windows when provisioned, avoiding a script-policy dependency. Approved Windows native Tesseract 5.5.4-1 and English data 4.1.0-3 were installed and real recognition tested in Batch 4B.1. Scanned financial tables remain unreliable and Krishana stays unverified/source_unavailable. This Windows evidence does not validate Linux OCR/resource limits or the combined Render image. [Installation, recognition and limitations](evaluations/batch4b1-tesseract-installation-2026-11-14.md). Fully image-only PDFs are still unsupported.

Keep exactly one API worker and one service instance. Scaling requires durable interactive task state and shared aggregate quotas; sticky routing alone is insufficient. Database leases prevent duplicate catalogue work, but do not make in-memory HTTP tasks durable. A service restart loses active task progress; verified results remain persisted.

Do not run schema migrations automatically at every web-service startup. Preserve isolated IDF migrations, test on an empty local Supabase database, and back up data before future production changes. These commands are preparation notes, not evidence of a completed deployment.

## Required production Arabic engine; conditional text recovery

The Arabic fallback uses pinned `tesseract.js` 7.0.0 in `web/node_modules`, Node, and local WASM. Keep web development dependencies installed for the API runtime (`npm.cmd ci --prefix web` on Windows; `npm ci --prefix web` on Linux). It does not use the Windows OCR language packs. The Windows machine tested here has only English OS OCR available.

Before running searches, provision `.local/ocr-data/ara.traineddata.gz` under the project root from the pinned language-data artifact:

`https://cdn.jsdelivr.net/npm/@tesseract.js-data/ara@1.0.0/4.0.0_best_int/ara.traineddata.gz`

Expected SHA-256: `f4746c44b02342dd5b3d4f0198000f47d7c49f1a229e63e0f436c0592dcd9639`. On Windows, create the directory with `New-Item -ItemType Directory -Force .local/ocr-data`, download with `Invoke-WebRequest`, and verify with `Get-FileHash -Algorithm SHA256`. The candidate Dockerfile provisions and checks this artifact during image construction. Do not download models during a search. This ignored local file is not included in Git; production startup requires the packaged artifact and successful engine execution.

The worker reads local PNG regions and local language data only. Up to ten regions are rendered at a maximum 2400-pixel dimension; the worker has a 60-second subprocess limit inside the existing task deadline. Partial output is accepted only as text to recheck, never as certification. Missing runtime/data, low-confidence recovery, absent financial figures or a failed issuer/period/audit check cannot yield a verified annual report. Fully image-only documents remain unsupported. Windows execution was tested; Arabic accuracy remains insufficient for the Aramco financial tables. Linux execution and Render packaging remain unverified. Secure-fetch and Chromium network-broker protections are unchanged.

See the upstream [local installation](https://github.com/naptha/tesseract.js/blob/master/docs/local-installation.md) and [worker API](https://github.com/naptha/tesseract.js/blob/master/docs/api.md) documentation. No hosting change or deployment was performed.

## Batch 3 runner handoff - 5 November 2026

**Preparation only.** Windows 11 Pro 10.0.26100 x64 has no Docker/Podman executable and WSL is not installed. No controlled remote Linux runner was identified in this session's tools or supplied by the owner. An SSH executable is not evidence of an authorized host. No installation, remote execution, CI dispatch or upload was performed. The source is untracked with no HEAD commit; do not use `git archive HEAD`, silently create a commit, or upload the working directory. See the [dated evidence](evaluations/linux-deployment-plan-2026-11-04.md#batch-3-preparation-and-local-evidence---5-november-2026).

On an already authorized Linux Docker host, transfer only reviewed source/build inputs, excluding credentials and local caches/evidence. Keep the allowlisted `.dockerignore`. Select and record architecture before building; do not infer Render architecture or use emulation as native acceptance. The following Bash commands are **proposed, unexecuted**. Run from the reviewed repository root; retain first failures and exit codes, stop at a failed gate, and do not retry automatically. No command starts a credentialed API or contacts paid discovery providers.

```bash
set -euo pipefail
mkdir -p .local/batch3-linux
evidence="$PWD/.local/batch3-linux"
uname -srmo > "$evidence/host.txt"
docker version >> "$evidence/host.txt"
docker info --format '{{.OSType}} {{.Architecture}} {{.CgroupVersion}}' >> "$evidence/host.txt"
sha256sum Dockerfile .dockerignore pyproject.toml uv.lock .python-version web/package.json web/package-lock.json > "$evidence/config.sha256"
# First build the current recipe, before changing bases or dependency versions.
docker build --pull --target production -t idf-runtime:batch3 . 2>&1 | tee "$evidence/production-build.log"
docker build --target verification -t idf-checks:batch3 . 2>&1 | tee "$evidence/verification-build.log"
docker image inspect idf-runtime:batch3 --format '{{.Id}} {{.Os}} {{.Architecture}} {{.Size}} {{.Config.User}} {{json .RepoDigests}}' > "$evidence/image.txt"
docker run --rm --network none --memory 4g --cpus 2 --pids-limit 128 idf-runtime:batch3 \
  /app/.venv/bin/python -m scripts.check_production_runtime --require-linux --embeddings \
  2>&1 | tee "$evidence/runtime.log"
docker run --rm --network none --memory 4g --cpus 2 --pids-limit 128 idf-checks:batch3 \
  /app/.venv/bin/python -m pytest tests/test_runtime_controls.py tests/test_rendering_ocr.py tests/test_models.py \
  -q -rs --tb=short --durations=10 -p no:cacheprovider 2>&1 | tee "$evidence/focused.log"
# Only after focused gates pass:
docker run --rm --network none --memory 4g --cpus 2 --pids-limit 128 idf-checks:batch3 \
  2>&1 | tee "$evidence/backend.log"
docker run --rm --network none idf-runtime:batch3 uv pip check > "$evidence/python-compatibility.txt"
docker run --rm --network none idf-runtime:batch3 sh -c \
  'id; cat /etc/os-release; node --version; tesseract --version; tesseract --list-langs; dpkg-query -W; du -sk /opt/idf-models /opt/idf-browsers /app/.local/ocr-data /app/.venv /app/web/node_modules; df -k /tmp /dev/shm' \
  > "$evidence/installed-inventory.txt" 2>&1
docker run --rm --network none idf-runtime:batch3 sh -c \
  'find /opt/idf-models /opt/idf-browsers /app/.local/ocr-data /usr/share/tesseract-ocr -type f -exec sha256sum {} + | sort' \
  > "$evidence/artifacts.sha256"
# Use an already approved/provisioned scanner, only after building production.
trivy --version > "$evidence/scanner-version.txt"
trivy image --format cyclonedx --output "$evidence/sbom.cdx.json" idf-runtime:batch3
trivy image --format json --output "$evidence/image-scan.json" idf-runtime:batch3
trivy image --severity HIGH,CRITICAL --exit-code 1 idf-runtime:batch3
```

The local image ID is not a registry manifest digest; locally built images may have empty RepoDigests. Preserve both identities when available. Resolve the three current base tags with `docker buildx imagetools inspect`, record registry/index and selected-platform manifest digests, then propose reviewed `tag@sha256:...` changes. No digest is invented here. Record apt versions and download origins, FastEmbed source URL/revision and every model hash; compare a second clean build's inventory before calling the build reproducible. Mutable apt repositories and unpinned model revision remain open even after base pinning. Hash collection alone is provenance evidence, not a trusted model allowlist or corruption test.

### Additional acceptance still required

- Inspect Chromium's actual executable/version and shared libraries under UID 10001. Capture sandbox status and namespace/seccomp evidence from the real launched process, not just the `chromiumSandbox` option. Test private requests, unsafe redirects, writes, WebSockets and service workers through the production broker. No `--no-sandbox`, root runtime, privilege escalation or relaxed network checks.
- Exercise English and Arabic processing in the production parser tree at 768 MiB address space, with RSS **and virtual memory**, CPU and wall time recorded. The Arabic startup sample tests engine execution on English text; it does not establish Arabic financial-table accuracy. If V8 fails, preserve the failure before designing a finite isolation remedy; do not raise caps speculatively.
- Exercise offline ONNX at 1536 MiB, 15 CPU seconds, 20 wall seconds and two configured threads. Separate cold model load, warmed filesystem cache and same-process warm inference: production `embed()` creates a new worker for each call. Check actual thread counts, finite 384-dimensional output, missing/corrupt model behavior and deterministic-search fallback.
- Record worker leader-exit/descendant cleanup, repeated cancellation, shutdown, ENOMEM/CPU/PID/ENOSPC rejection and temp-directory growth. Run pressure only in disposable, finite containers; do not fill the host disk. Existing focused tests do not cover every container-exhaustion case.
- Before a ten-minute concurrency-four fixture load plus bursts above admission, supply a reviewed finite scenario harness. Include two isolated users, concurrent delivery, large/OCR/dynamic documents, slow/truncated downloads and cancellation. Capture one-second process RSS/VmSize/PID and disk samples, cgroup memory peak/events and CPU/throttling counters, queue wait, search/delivery latency, failures and rejections. Retain exited containers long enough to collect evidence. `docker stats` alone is insufficient. No capacity claim or plan choice until these measurements exist; 4 GiB/2 CPU/128 PID is only the initial experiment.
- Boot with a protected runtime-only secret file for an **authorized isolated project**, never the populated project. Measure cold startup, `/api/live`, `/api/ready`, `/api/health`, readiness latency and Supabase outage/recovery. Preserve fail-closed protected requests and generic readiness errors. Measure SIGTERM while work is active. Never bake the secret file into the image or dump credentialed container metadata.
- Separately build the frontend with the three approved public Vite variables and locked dependencies. Serve `dist` against that isolated API, exercising SPA callbacks, CORS, authentication, account switching, physical-page navigation, console errors and identical Preview/Open/Download hashes. Current Vite-development mocked tests cannot close this gate; hosted RLS and email remain separate acceptance.

### Proposed Render dashboard specification (not applied)

| Setting | Proposed value / unresolved choice |
|---|---|
| API type/runtime | Web service / Docker |
| Root / Dockerfile / build context | Repository root / `./Dockerfile` / repository root |
| Final target / command override | Existing final `production` stage / no override; use image CMD and tini |
| Listener / process count | `0.0.0.0:$PORT`, supplied by platform; one Uvicorn process, one instance; no autoscaling |
| Deploy triggers / pre-deploy | Manual only; no migration command; no automatic previews |
| Health path | `/api/ready` remains a **conditional candidate**, blocked on outage/restart acceptance below |
| Backend configuration | `ENVIRONMENT=production`, `MODE=configured`, `ENABLE_EMBEDDINGS=true`; preserve packaged paths and current finite limits |
| Runtime secret names | `EXA_API_KEY`, `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`; supply privately at runtime |
| CORS | Exact approved frontend HTTPS origin as a JSON array in `CORS_ORIGINS`; no invented domain |
| Frontend | Separate Static Site with root `web`, build `npm ci --include=dev && npm run build:render`, publish `dist`. Pin Node 24.16.0 for this build. |
| Frontend configuration | `VITE_API_URL` = API HTTPS origin without `/api`; matching `VITE_SUPABASE_URL` and public `VITE_SUPABASE_PUBLISHABLE_KEY`; `SKIP_INSTALL_DEPS=true` for the explicit npm-ci build |
| SPA routing | Rewrite `/*` to `/index.html`; test auth callbacks and deep links |
| Plan / region / domains / architecture | Owner selection pending measured capacity and target compatibility; no default selected |
| Persistent disk | None proposed; disposable files only, durable data remains in Supabase |

Render documents removal from routing after 15 seconds of consecutive failed checks and restart after 60 seconds. A prolonged Supabase outage can therefore restart an otherwise live API when `/api/ready` is used. This is an identified compatibility risk, not solved by the two-second probe timeout or fifteen-second cache. Do not claim outage acceptance or silently switch to `/api/live` (which would stop dependency-aware routing). A target-tested health/routing decision is required before applying this proposal. See [Render health checks](https://render.com/docs/health-checks), [Docker configuration](https://render.com/docs/docker), and [static build settings](https://render.com/docs/static-sites), consulted 5 November 2026.
