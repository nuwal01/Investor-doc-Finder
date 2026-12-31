# IDF Linux and Render deployment audit — 4 November 2026

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

## Release review — 22 December 2026

The December release candidate includes changed runtime sources and dependency lockfiles. The previous image builds predate this candidate. Local investigation stays deferred under the 21 December decision. A qualifying external runner must build and validate the current inputs.

## 21 December 2026 — owner decision

**Local Linux investigation: Closed / Deferred. Linux acceptance: Open / Not accepted. Production readiness: Not yet approved.**

The current WSL2 Docker policy prevents Chromium from creating the user namespace required for its non-root sandbox. No qualifying alternative local runner is available. Given the time involved, the owner has closed local troubleshooting and declined to install an Ubuntu VM. Direct WSL execution cannot verify the actual IDF images under the required container restrictions.

Both Docker images built. The tested configuration ran as UID 10001 with networking disabled, supported evidence bind-mount writes and enforced 4 GiB of memory with zero additional swap. Production smoke failed at browser startup, sandbox attestation failed with `No usable sandbox!`, and cohorts A and B each passed 0/20. The verification suite recorded 376 passed, 17 failed and 11 skipped **before the fixture corrections**. Since then, the three shell ownership fixtures passed standalone on Linux as UID 10001 with `/tmp` mounted `noexec`, and 30 focused OCR tests passed on Windows. The full Linux verification suite has not been rerun with the corrected fixtures.

**Reopen only when a suitable Linux Docker runner is available.** On that runner, confirm the actual images run as UID 10001 with the existing resource limits, disabled networking and a writable evidence mount. Obtain Chromium's non-root sandbox attestation, pass the complete production smoke test and both startup cohorts, and pass the full verification suite including the corrected shell and OCR fixtures. All of these acceptance requirements remain open. The investigation history and original evidence locations follow.

## Local runner inventory after fixture corrections

The sandbox WSL inventory failed with a logon-session error. A host-context read-only inventory found one registered WSL2 distribution, nod-b01ae6e301e9, stopped. `Get-Service vmcompute,vmms` reported only vmcompute running. The Hyper-V management cmdlet was unavailable and the `Msvm_ComputerSystem` query in `root/virtualization/v2` returned Invalid namespace. There was no accessible managed Linux VM in the inspected inventory. Docker, Podman, Multipass, VirtualBox, VMware and QEMU commands were absent from PATH. Standard Docker Desktop, VirtualBox, VMware Workstation and QEMU executable paths and local Docker/Podman engine pipe checks returned no matches.

The existing WSL Docker candidate previously built both images and demonstrated UID 10001, 4 GiB memory, zero additional swap, an offline container and a writable evidence mount. Its current container policy rejected user namespace creation and Chromium aborted before sandbox attestation. Direct WSL demonstrated unprivileged namespace creation. It does not exercise the actual Docker images under the wrapper's cgroup and network restrictions. No alternative candidate qualified from the inventory.

The smallest outstanding prerequisite is access to a local Linux Docker runner with a reviewed policy that permits Chromium's non-root sandbox while preserving the existing container restrictions. Prove the sandbox attestation, effective memory and swap and offline networking before repeating the five unchanged checks. No distribution, VM or engine was started in this inventory. No new acceptance run occurred. The three corrected shell fixtures have standalone Linux passes under UID 10001 and noexec temp storage. The corrected full OCR fixture still needs a Linux verification-image run. Refer to the dated results below and the saved original run in `.local/linux-full-20261218.3BcInC/`.

## 19 December 2026 — Linux failure attribution and fixture fixes

The production image launched Chromium through Playwright as UID 10001 with chromiumSandbox enabled. The executable started and aborted during sandbox initialization with “No usable sandbox!” A private offline Docker probe with the same default security policy reproduced EPERM from unprivileged user namespace creation. The same UID could create a user namespace directly in the enclosing WSL environment. WSL reported 31,021 available user namespaces and AppArmor disabled. The container reported no effective capabilities and one active seccomp filter. This localizes the restriction to the existing container policy. The probe did not trace which specific seccomp rule denied the syscall. No safe application-side change can supply the missing sandbox under that policy. Use a reviewed Linux runner whose non-root default policy supports Chromium's sandbox and verify it with the sandbox gate.

The wrapper's tmpfs options produced a /tmp mounted noexec. All three shell-ownership tests put their fake Docker executable there. It could not record a call, so the test raised FileNotFoundError before checking cleanup failure, cleanup by returned ID, or name collision respectively. The fixture now places its executable stub in a private temporary directory under the test user's home and reports shell stderr if the call log is absent. All three tests passed as UID 10001 with a noexec temporary filesystem.

The OCR fixture put its pretend executable on the same temporary filesystem. Linux reported X_OK false despite mode 0700, so OCR correctly rejected the configured executable before processing pages. The fixture now supplies the running Python executable while retaining the mocked invocation and language file assertions. A Linux noexec probe confirmed the old candidate failed X_OK and the new candidate passed. The native OCR and OCR availability suites passed 30 tests on Windows. The full OCR fixture has yet to be rerun inside the Linux verification image.

No application, Docker or sandbox settings changed. The offline diagnostic container was removed, the isolated engine stopped and its temporary storage was removed. The earlier Linux verification run remains a failure. Repeat the full container sequence only on a runner that can satisfy both Chromium sandbox attestation and the existing resource gates.

## 19 December 2026 — full local WSL2 validation failed at runtime

The 18 December build session was interrupted at COPY tests. The resumed session used the surviving task-owned image cache and build-context tar generated from the repository allowlist. Builds used host networking for dependency retrieval. The wrapper ran all five runtime checks with networking disabled, default container security policy, 4 GiB RAM, zero additional swap, two CPUs and 128 PIDs.

Both resource limits were verified inside one fresh container after the warm-up and daemon restart. Its cgroup read 4294967296 for memory.max and 0 for memory.swap.max. Both production and verification image builds exited 0.

| Runtime check | Result |
| --- | --- |
| Production smoke | Failed at browser launch after platform, Arabic asset and PDF probes |
| Chromium sandbox | Browser launch failed before sandbox attestation |
| Startup cohort A | 0 of 20 launches passed |
| Startup cohort B | 0 of 20 launches passed |
| Verification tests | 376 passed, 17 failed, 11 skipped, 1 warning in 206.88 seconds |

An offline direct Playwright launch on the production image with the existing sandbox and resource settings captured Chromium's fatal “No usable sandbox!” and SIGABRT. This establishes the browser failure at sandbox initialization. The trace does not identify which namespace or policy check rejected it. No sandbox relaxation or timeout change was made. The verification output also contains three failed shell ownership fixtures with no stub call log and one explicit OCR executable fixture that recovered zero pages. Their exact causes remain unconfirmed. Reproduce those fixtures separately under the wrapper's temporary-filesystem constraints.

Logs are preserved in `.local/linux-full-20261218.3BcInC/`, including resumed build logs, in-container resource values, direct Chromium stderr and archived `runtime-evidence/`. The private inventory was empty at shutdown. Docker reported graceful shutdown. A WSL postcheck found the private root and /mnt/d absent and no Docker, containerd or Chromium processes. Linux acceptance remains open. Repeat the five checks on a runner that supports the required Chromium sandbox with the required resource limits. No deployment occurred.

## 18 December 2026 — same-session restart passed the resource gate

One WSL shell held private PID, network and mount namespaces across both Docker 28.5.1 starts. Both daemons inherited `/non-systemd` and used the same disposable data root. Before the warm-up, the root listed the memory controller but its subtree control was empty. Starting the first daemon and importing the shell image left both limit files absent in `/non-systemd`. After the network-disabled warm-up container, the root subtree control included memory and both files appeared in `/non-systemd`. They remained available after the first daemon and containerd exited. The experiment made no manual controller writes. The snapshots do not identify which runtime component performed delegation.

| In-container reading | Warm-up | Fresh container after restart |
| --- | ---: | ---: |
| Docker SwapLimit capability (server) | false | true |
| memory.max | 4294967296 | 4294967296 |
| memory.swap.max | max | 0 |
| memory.current | 1671168 | 1699840 |
| memory.events | All six counters zero | All six counters zero |

Both probes used UID 10001, no networking, read-only root, 4 GiB memory and 4 GiB total memory plus swap. The fresh container confirmed both required cgroup settings together. The private engine had zero containers before each shutdown. Both daemon/containerd pairs exited and the private directory and sockets were removed. This clears the resource preflight for this sequence. In a new session, check the fresh container values again before IDF validation. Actual builds still require access to the checkout and build dependencies. Neither image builds nor application validation ran.

## 17 December 2026 — controller delegation check before daemon startup

Mounted D: read-only in a private WSL mount namespace and verified access to the IDF Dockerfile. The prospective daemon launcher belonged to cgroup v2 `/non-systemd`. The hierarchy root listed `memory` in `cgroup.controllers`, exposed both limit files and had an empty `cgroup.subtree_control`. The child `/non-systemd` had an empty controller list and lacked both `memory.max` and `memory.swap.max`. WSL had 2 GiB of active swap.

The required delegation was absent before startup. The probe stopped there without writing cgroup controls or starting Docker. A restart with controls already available, a fresh SwapLimit reading and fresh container limits therefore remain untested. The previous container measurements below remain the latest enforcement evidence. The temporary mount was removed. A separate postcheck found /mnt/d absent and no dockerd, containerd or shim processes. No task engine storage, socket or container was created. Readiness remains blocked pending confirmation of both required limits in one fresh container.

## 17 December 2026 — effective container memory and swap limits

**Resource gate failed.** On WSL2 kernel 6.18.58.1, isolated Docker 28.5.1 reported cgroup v2, cgroupfs, MemoryLimit=true and SwapLimit=false. D: was mounted read-only inside the temporary mount namespace. A local shell image ran offline as UID 10001 with the wrapper's `--memory 4g --memory-swap 4g --cpus 2 --pids-limit 128 --network none`. Docker warned about missing swap-limit support and recorded Memory=4294967296 and MemorySwap=-1.

| File read by the container | Kernel value |
| --- | --- |
| /proc/self/cgroup | 0::/ |
| memory.max | 4294967296 bytes |
| memory.swap.max | max (no per-container cap) |
| memory.current | 4653056 bytes at observation |
| memory.events | low=0, high=0, max=0, oom=0, oom_kill=0, oom_group_kill=0 |

The 4 GiB RAM ceiling was configured in the live cgroup. The required zero-byte additional swap ceiling was absent. The shell exited 0 without memory pressure. The WSL root exposed swap controls and 2 GiB of active swap. At daemon startup the root subtree delegation was empty and the daemon's /non-systemd cgroup lacked memory.max and memory.swap.max. After container creation, the root delegated the memory controller and both files appeared in /non-systemd. This points to Docker capability detection against the initial WSL cgroup layout. It does not establish the exact internal detection path. The wrapper requested the intended limits.

The private engine had zero containers after removal. Postchecks found no engine processes, task container cgroup, temporary data/socket directory or /mnt/d mount. The IDF images and suites remain unattempted. Use a runner that reports swap-limit support and demonstrates memory.swap.max=0 together with memory.max=4294967296 before accepting the bounded Linux validation sequence.

## 16 December 2026 — local Docker validation blocked before build

The Windows sandbox lacked a Docker CLI on PATH and could not enumerate WSL due to a logon-session error. A host-context read-only check found one stopped WSL2 distribution. Starting a diagnostic shell in it succeeded (Linux 6.18.58.1-microsoft-standard-WSL2, default UID 0). The Windows host check found no Docker CLI on PATH or standard Docker engine named pipe. Inside WSL, both docker and dockerd binaries exist. The CLI reports 28.5.1, build e180ab8, with only the default context. Bash and GNU timeout are present.

The local server probe `timeout 8 docker --host unix:///var/run/docker.sock version --format "{{.Server.Version}}"` returned “Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?” The socket was absent and a search under /run found no Docker socket. The expected Windows drive mount /mnt/d was also absent. No daemon was started or mount configured.

Static inspection confirmed production and verification image stages, non-root runtime, tini and all three validation scripts mounted by the wrapper. The five modes use a 15-minute timeout with a 15-second kill grace, two CPUs, 4 GiB memory and equal memory-plus-swap limit, 128 PIDs, no network and a 512 MiB tmpfs. Cleanup inspects and removes only the recorded container ID. The repository-root evidence directory was absent. UID 10001 write access and runtime enforcement remain untested.

Both builds and all five validation modes were unattempted. No images, containers, Chromium processes or runtime evidence were created by this validation. Cleanup behavior, sandbox enforcement, startup reliability and production readiness remain open. Resume on a local Linux runner with a reachable daemon, an accessible checkout and a writable evidence mount for UID 10001.

## Decision and scope

### 16 December 2026 — temporary isolated Docker preflight

The explicit temporary setup succeeded in private WSL mount, network and PID namespaces. A task-owned DrvFs mount exposed the Windows checkout at the expected path. A read-only follow-up read the Dockerfile, manifests, named scripts and allowlisted Python sources/tests. Several historical pytest temporary directories beneath excluded .local/ paths denied traversal. No permissions on those directories were changed.

Docker 28.5.1 reported a Linux server with its data root under /tmp/idf-docker.V67GWo. Namespace PID 11 was the daemon and PID 24 was its managed containerd child. The daemon used an empty private configuration, explicit private Unix socket, execution root, PID file, vfs storage, disabled bridge and firewall management. A locally assembled shell image was imported without downloading or building IDF. One network-isolated, read-only container ran as 10001:10001 and wrote a sentinel into a fresh evidence bind mount. WSL read back its expected contents.

The private engine reported zero containers after exit. Both engine processes exited. Two residual containerd socket files were removed with the owned temporary directory. Postchecks found the directory absent, no Docker processes, no test evidence directory and no persistent D: mount. No service or mount configuration was changed.

This establishes reproducible temporary mount, engine and evidence-write access. Actual validation still requires recreating an authorized engine and making image/build dependencies available. Docker warned that swap limits were unavailable during the test run. WSL exposes memory.swap.max and has active swap. Enforcement inside the intended container of the wrapper's 4 GiB memory cap with zero additional swap remains unverified. Verify the effective cgroup limits before relying on the wrapper. No IDF image or runtime check was run.

### 16 December 2026 — WSL service and project access follow-up

The existing Ubuntu 24.04 WSL2 distribution uses WSL init as PID 1. Its default shell runs as UID 0. There is no active systemd instance, systemctl binary, Docker service unit or Docker init script at the inspected service locations. `service docker status` returned `docker: unrecognized service` (exit 1). No dockerd or containerd process was seen. No daemon startup log was found in the inspected locations, so there is no diagnosed daemon crash. The default context is the only configured context and targets `unix:///var/run/docker.sock`. That socket is absent, so it has no ownership or permissions to repair. `docker info` failed to connect.

Windows reports D: as a fixed drive and can read the repository. In the distribution, /etc/wsl.conf explicitly sets automount enabled=false and mountFsTab=false. /mnt is traversable and contains wsl and wslg. The mount table showed no Windows project drive at any path. The expected Dockerfile was unreadable and a search on the distribution root filesystem found no directory with the project name.

There is no registered Docker service to start through its normal mechanism. Running the daemon binary directly would require a separately approved lifecycle for this instance, including the effect of startup on existing Docker state. Project access also requires an approved mapping for the D: project or an accessible checkout on the intended runner. The distribution owner can provide its supported launcher and project mapping, or designate an existing local validation distribution that supplies both. No daemon, mount, account or service configuration was changed. The harmless container probe, Linux build-context check and UID 10001 bind-mount write are blocked. No validation resources were created.

10 November 2026 follow-up: [startup diagnostics and manual runner draft](deployment-readiness-2026-10-26.md#chromium-startup-diagnostics-and-linux-workflow-preparation---10-november-2026) records 40 passing Windows starts, 60 focused passes and 328 backend passes/4 deliberate skips. The pre-broker stall remains unexplained. No Linux execution occurred. Manual workflow/harness files now exist locally; repository identity, authorized evidence retention and actual Docker execution remain prerequisites. Playwright's detached Linux browser group versus IDF's Node-session monitor is an additional containment gate. Preserve all original findings and failed runs below.

**The repository contains a plausible candidate Render architecture, not a validated production runtime. Do not deploy on the strength of the existing Windows results.** Batch 3 should first establish reproducible Linux packaging and prove browser/OCR/model execution within finite limits, then measure capacity and prepare the Render configuration.

This audit inspected source, configuration, documentation and selected existing logs. It did not run application tests, build images, install dependencies, contact the configured Supabase/provider accounts, modify settings/data, push or deploy. Populated environment files and account/session artifacts were not read. Only this report was created. Public Render and Playwright documentation was consulted; no Render dashboard configuration was available for inspection.

Current host checks found no Docker executable; `wsl --status` reports WSL is not installed. Therefore **no Linux compatibility, image security, Linux resource fit or Render sandbox claim is established here**. Read-only shell inspection required the escalated runner because the sandbox runner failed before starting PowerShell. Git status used a command-local ownership exception, without changing Git configuration.

## 1. Actual architecture and deployment setup

### Application

- React/TypeScript/Vite provides the workspace. `web/src/api.ts` initializes Supabase Auth and sends bearer-authenticated requests to the configured API origin with `/api` appended. The browser manages session refresh; the API validates protected requests against Supabase `/auth/v1/user`, rather than trusting decoded JWT claims.
- `src/api/app.py` exports the FastAPI application implemented in `src/api/main.py`. Lifespan builds services, task management and resource gates, validates production configuration, runs real offline capability probes, then starts serial background revalidation.
- `src/agent/factory.py` wires the bounded controller, Exa discovery, optional Groq interpretation/ranking, official-page inspection, SafeFetcher, PDF verification and optional CPU metadata embeddings. Exact catalogue matching precedes semantic candidates; embeddings do not establish document correctness.
- SafeFetcher performs network access in the parent. PDF verification runs in an owned Python subprocess; damaged English text may invoke native Tesseract, and selected Arabic regions invoke Node/Tesseract.js. Dynamic listings use a Node/Chromium subprocess whose permitted HTTP requests are brokered through SafeFetcher.
- Supabase Auth and PostgreSQL/PostgREST hold accounts, shared companies/reports, private history/saves/issues, discovery leases and durable revalidation jobs. Personal operations forward user JWTs; trusted shared operations use the backend key. There is no application PostgreSQL driver or direct database connection-string requirement in the inspected runtime.
- Interactive tasks, recent outcomes and admission/provider counters are process-local. One API process and one service instance are required. Serial revalidation is an asyncio task inside the API, not a separately configured Render worker. Database leases do not make interactive task progress or quotas durable.
- PDF delivery accepts report IDs, independently fetches permitted source bytes and checks PDF signature and stored SHA-256. The backend does not persist a library of PDF files for delivery. A verified metadata cache hit does not establish current source reachability.

### Candidate hosting configuration

`docs/RENDER.md` explicitly proposes **one Docker web service for FastAPI and one separate static site for Vite**, retaining Supabase. This service-type choice comes from project documentation; no pricing plan, region, deployed service, domain, persistent disk or platform resource allocation was confirmed. No root `render.yaml` or `render.yml`, Compose configuration or `.github` CI directory was found in the inspected deployment locations. Absence of a Blueprint is a configuration/reproducibility gap, not proof that dashboard deployment is impossible.

The root `Dockerfile` has Node and uv donor stages, a Debian Bookworm slim Python runtime, a verification stage and a final production stage:

| Component | Current recipe |
|---|---|
| Base versions | Python 3.12.13; Node 24.16.0; uv 0.11.23; version tags, not immutable digests |
| Python | `uv sync --frozen --no-dev --extra embeddings`; project supports Python >=3.12,<3.14 |
| Native tools | `tini`, CA certificates, `tesseract-ocr`, `tesseract-ocr-eng`; Playwright installs its Linux libraries |
| Browser and Arabic engine | Locked `npm --prefix web ci --include=dev`; Playwright 1.64.0 full Chromium; Tesseract.js 7.0.0 |
| Model/data | Build-time FastEmbed model provisioning; Arabic language artifact downloaded with an explicit SHA-256 check |
| Runtime identity | Non-root `idf`, UID 10001; `tini` entrypoint; `/app` working directory |
| Storage | Browser assets `/opt/idf-browsers`; model cache `/opt/idf-models`; Arabic data `/app/.local/ocr-data`; private temporary worker directories |
| Default features | Production environment and embeddings enabled in the image |
| Startup | `/app/.venv/bin/python -m scripts.start_production` |

The launcher forces production validation, one Uvicorn worker, `0.0.0.0`, platform `PORT` (fallback 8000), concurrency/backlog 64, keepalive 5 seconds and graceful shutdown 20 seconds; proxy-header trust is disabled. `EXPOSE 8000` is image metadata, not a requirement to override Render's injected port. Render requires public services to bind `0.0.0.0` and supports Docker images. [Render web services](https://render.com/docs/web-services), [Docker deployment](https://render.com/docs/docker).

The image intentionally retains web development dependencies because backend scripts import Playwright and Tesseract.js from `web/node_modules`. It does **not** copy/build/serve the frontend source or `dist`. The separate static site needs root `web`, build `npm ci && npm run build`, publish directory `dist`, a SPA rewrite and explicit production browser configuration. Vite's local `/api` proxy is not a production reverse proxy.

`.dockerignore` is an allowlist that excludes environment files, Git, local credentials, caches and evidence. It permits Python tests for the verification target; production does not copy those tests. The test image is backend verification only: frontend browser tests and database JS tests/migrations are not packaged by this target.

### Startup and availability

Production validation requires Exa, Groq and both Supabase keys, an HTTPS Supabase origin, explicit non-local HTTPS CORS origins and configured mode. Thus Groq can be optional for deterministic searches while still being **mandatory production startup configuration**.

`check_runtime` requires non-root Linux, checked Arabic data, a synthetic complete PDF/navigation result, malformed-PDF rejection, a real Chromium broker test, English OCR and Arabic engine execution. Embeddings are additionally checked when enabled. The principal capability sequence has a 150-second timeout plus cleanup; no actual Linux startup duration is measured. HTTP serving follows successful lifespan initialization, so liveness cannot be used to bypass a failed startup probe.

`/api/live` is provider-independent liveness. `/api/health` retains UI configuration booleans and is not readiness. `/api/ready` checks local worker cleanup health plus Auth settings and a zero-row catalogue read, with a two-second deadline, a 15-second result cache and one probe at a time. It does not prove all migrations, RLS policies, provider credentials or email delivery work. Concurrent probes can briefly receive not-ready while the first probe is running.

Auth/catalogue failure prevents protected operations and can make readiness 503; Exa/Groq/issuer outages produce bounded task failures without deliberately failing liveness. Revalidation retries availability failures without treating them as invalid documents. Container OOM kills and platform restarts still need testing. Render's HTTP probe expects a successful response within five seconds; consecutive failures can remove traffic and eventually restart the instance. Evaluate the interaction with Supabase outages and the readiness cache. [Render health checks](https://render.com/docs/health-checks).

## 2. Inspection inventory and evidence boundary

Requested documentation resides under `docs/`, not the repository root. Read the relevant current/historical sections of:

- `docs/AGENTS.md`, `CODEX_CONTEXT.md`, `README.md`, `PRD.md`, `ARCHITECTURE.md`, `FLOW.md`, `GUARDRAILS.md`, `DECISIONS.md`, `VERIFICATION.md`, `TODO.md`, `RENDER.md`, `PROJECT_STRUCTURE.md`, `INTEGRATIONS.md`, `OPERATIONS.md`.
- `docs/evaluations/deployment-readiness-2026-10-26.md`, including its **29 October Batch 1** and **4 November final Batch 2** sections. These are the latest batch reports within the existing evaluation, not separate new report files.
- `Dockerfile`, `.dockerignore`, `.python-version`, `pyproject.toml`, `uv.lock`; variable names only from `.env.example` and `web/.env.example`.
- `web/package.json`, `web/package-lock.json`, `web/vite.config.ts`, `web/playwright.config.ts`, `web/src/api.ts`; `tests/db/package.json` and lockfile metadata.
- `scripts/start_production.py`, `check_production_runtime.py`, `check_embeddings.py`, `render_official_page.mjs`, `ocr_native.mjs`.
- `src/config/settings.py`; `src/api/app.py`, `main.py`, `services.py`, `auth.py`, `tasks.py`, `delivery.py`, `readiness.py`, `revalidation.py`; `src/agent/factory.py` and controller domain-extractor configuration.
- `src/runtime/limits.py`, `processes.py`, `parser.py`, `pdf_worker.py`, `embedding_worker.py`, `probe_worker.py`, `preflight.py`; `src/models/embeddings.py` and provider transport configuration; `src/tools/renderer.py`, `ocr.py`, `native_extraction.py` and relevant fetcher/verifier paths; `src/memory/catalogue.py` REST wiring.
- `supabase/README.md` and inventory/schema/RLS declarations in all four migration files: `20261014181841_idf_catalogue_privacy_leases.sql`, `20261014182131_semantic_company_suggestions.sql`, `20261020093819_report_issues_revalidation.sql`, `20261021142430_revalidation_review_cooldown.sql`. This is not a fresh hosted policy audit.
- Focused runtime and renderer/OCR test definitions in `tests/test_runtime_controls.py` and `tests/test_rendering_ocr.py`.
- Existing `.local/batch2-backend-final-2026-11-04.log` and `.local/batch2-resource-final-2026-11-02.log`, limited to relevant result sections.

The inspected backend log confirms **306 passed, four deliberate live skips, one warning, 193.45 seconds**. The inspected Windows pressure log records memory rejection, CPU termination, cleanup and two equal 384-dimensional embedding samples. These are existing results, not tests rerun by this audit. Batch 1 reports patched dependencies and zero reported advisories on 29 October; that is not a current Linux image scan. Earlier Chromium failures and unchanged passing retries remain a reliability uncertainty, not an established Linux failure.

Git status currently lists the project files as untracked. A reviewed release identity and reproducible source artifact are still needed; do not mistake a small `git diff` for evidence that these files are committed. No baseline, commit or remote was changed here.

## 3. Findings and Linux-specific classification

“Already addressed” below means implemented in current source, with local evidence where stated; it does not mean Linux acceptance passed.

| Area | Classification | Evidence, impact and required closure |
|---|---|---|
| Linux execution evidence | **Confirmed problem — acceptance gap** | No Docker runtime/installed WSL on this host, no validated image. Build and test on a controlled Linux environment before selecting capacity. |
| Whole-image reproducibility | **Confirmed problem — configuration gap** | Base tags lack digests; apt artifacts and embedding model revision/digests are not fully frozen. Python/npm locks and Arabic SHA check do not freeze the entire image. |
| Python/native package compatibility | **Potential risk requiring a test** | Lock includes Linux wheels for PyMuPDF 1.28.2, ONNX Runtime 1.31.0, NumPy 2.5.4 and Pillow 13.0.0. FastEmbed is 0.9.1. Wheel listings are not proof of install/import/ABI fit on the selected architecture. Validate target architecture and actual frozen Linux installation, including any source builds. |
| PDF native libraries | **Already addressed in recipe; Linux test pending** | PyMuPDF is pinned; no separate Poppler/Ghostscript invocation was found in inspected parsing/OCR paths. Confirm native imports, rendering and full evidence extraction in the image. Do not install unrelated PDF toolchains speculatively. |
| English OCR | **Potential risk requiring a test** | Tesseract and English data are packaged; Linux uses a different engine from Windows.Media.Ocr. Eight selected pages, <=2400-pixel dimension and 22-second subprocess budget do not prove financial-text accuracy or capacity. |
| Arabic Node/WASM | **Potential risk requiring a test — high priority** | Node inherits parser `RLIMIT_AS` of 768 MiB and CPU limit; V8/WASM virtual address reservations may fail even with low RSS. Current production preflight exercises this unconditionally. A failure can block the entire API startup, not just Arabic searches. Preserve finite isolation; reproduce before selecting a bounded remedy. |
| Optional feature descriptions | **Confirmed documentation/configuration mismatch** | Browser, English OCR and Arabic data/engine are mandatory in current production preflight. Embeddings are conditional, but enabled by the candidate image. Decide supported production capabilities explicitly; do not silently skip failed probes. |
| Browser binary and shared libraries | **Already addressed in recipe; Linux test pending** | Full Chromium installed with `--with-deps`; package and installation path retained in runtime. Verify matching binary, permissions and linked libraries under UID 10001. |
| Browser sandbox | **Potential risk requiring a test — high priority** | Script explicitly enables Linux Chromium sandbox. Non-root user alone is insufficient; Render namespace/seccomp/shared-memory behavior was not verified. Never solve this by disabling sandbox or granting privileged runtime access. |
| Model execution | **Potential risk requiring a test** | One-shot offline ONNX loading per embedding, two configured embedding threads, 1536 MiB address-space cap and 20-second wall limit. Virtual memory, thread stacks and cold loading may exceed limits independently of model file size. |
| Runtime model downloads | **Already addressed** | API embedding worker forces local files only. Explicit build/provisioning downloads the model. Arabic data is installed and hash-checked at build; OCR uses local data and disables its cache. Missing assets fail probes. Controller tldextract uses bundled suffix data, no remote list or disk cache. |
| Writable filesystem | **Potential risk requiring a test** | Image owns `.local` and model directory as `idf`; browser assets need read/execute, `/tmp` and home need suitable permissions. Worker temp paths use private directories; PDF copy, PNG rendering and outputs consume disk. No whole-service temp quota/peak-disk evidence is present. Test ENOSPC, read-only assets and cleanup after interruption. |
| Process creation/cancellation | **Already addressed in source; Linux test pending** | New Linux session, aggregate `/proc` monitor every 100 ms, parser/model hard resource limits, process-group kill and bounded join. Windows Job Objects have passing local pressure evidence. Linux process-group/session behavior and orphan cleanup need real descendant/leader-exit/SIGTERM tests; a process group is not a full security sandbox. |
| CPU/RAM/disk load | **Potential risk requiring a test** | Per-tree caps are not a whole-container capacity measurement; concurrent parser/browser/model work, response buffers and API overhead can overlap. Container cgroups and filesystem capacity must be validated. |
| Startup/readiness | **Potential risk requiring a test** | Real probes precede serving; Linux cold-start duration unknown. Auth/catalogue outage can provoke platform restarts. Measure startup, steady-state probe latency, dependency outages and recovery under load. |
| Task durability/scaling | **Confirmed limitation** | Restart loses interactive progress and resets quotas. Keep one instance/worker; test honest unknown/expired-task behavior and rolling replacement overlap. Sticky routing alone would not fix aggregate quotas or lost state. |
| External outages | **Already addressed at application-policy level; acceptance pending** | Auth/DB errors are safe failures; shared provider budgets, finite retries and safe source handling exist. Test actual timeout/429/403/partial-body cases, dependency recovery and evidence preservation. Readiness does not validate Exa/Groq availability. |
| Windows-only runtime APIs | **Not applicable to Linux branch** | English OCR selects Tesseract on non-Windows; Windows Job Object code is conditional. Shipping `ocr_windows.ps1` does not require PowerShell in Linux. |
| GPU / separately hosted OCR / local SQL server | **Not applicable to current design** | Embeddings use CPUExecutionProvider, OCR is local, persistence uses hosted Supabase HTTP APIs. No GPU or separate Render database/queue service is justified by current code. |
| Image vulnerability status | **Potential risk requiring a scan** | Prior Python/npm scans do not cover the future Debian/browser/Node image or establish current advisory status. No new vulnerability is asserted without a scan and applicability review. |

Playwright recommends non-root isolation and appropriate namespace/seccomp permissions for crawling. Its Docker guidance also identifies shared-memory considerations. These are test inputs, not proof that Render supports a particular Docker runtime flag. [Playwright container guidance](https://playwright.dev/docs/docker).

## 4. Resource requirements and uncertainties

These are **configured limits, not measured requirements or promised throughput**:

| Resource/work | Current bound or evidence |
|---|---|
| API processes | One Uvicorn process plus `tini`; 64 connection concurrency/backlog settings |
| Searches | Four executing, eight waiting/reserved; five active per user; 200 retained task entries; completed task TTL 3600 seconds |
| Admission/provider use | 20 searches/user/hour, 120/process/hour; four shared Exa/Groq attempts concurrently, 60/minute, 600/hour; reset on process restart; not a monetary cap |
| PDF workers | Two trees; each 768 MiB, 60 CPU seconds, 90-second wall limit |
| Browser | One Node/Chromium tree; 1024 MiB, 30 CPU seconds, 25-second wall limit; 40 broker requests, four in-flight broker fetches, 8 MiB aggregate resources |
| Embeddings | One worker, 1536 MiB, 15 CPU seconds, 20-second wall limit; two embedding threads; 384 dimensions |
| Delivery | Two responses through fetch/auth/integrity/send; 40-second deadline each |
| PDF/input bounds | 30 MiB download, 1000 pages, eight million retained raw-text characters, 400,000 final text characters; parser result file <=4 MiB |
| Task-local byte reuse | Up to eight entries and 38 MiB per active fetch scope at default limits, independent of delivery |
| English/Arabic OCR | Eight pages / ten regions respectively, maximum dimension 2400; OCR processes/threads live inside parser trees, not extra unlimited service workers |
| Durable state | Supabase data/index growth depends on reports, users, history, feedback and retention; no production volume estimate available |

Two parser caps + browser cap + embedding cap total **4096 MiB**. This arithmetic is neither observed RSS nor a safe service RAM requirement: these operations can overlap across tasks, and the API, Python objects, buffers, native allocations and page cache add costs. Linux address-space limits also differ from resident memory. The existing 4 GiB / 2 CPU / 128 PID example is only an initial test envelope and may fail legitimately. Do not pick a 4 GiB Render plan on that basis.

Historical docs estimate model weights at approximately 66.5–67 MB and runtime memory at several hundred MB; those are older local estimates, not measurements of the final Linux cache/image/RSS. Total model snapshot, tokenizer, ONNX libraries, Chromium, npm packages, apt files and build caches must be measured separately. Build-machine disk/RAM requirements also differ from runtime requirements.

A practical starting experiment is the existing finite 4 GiB/2 CPU envelope, followed by measured variations in memory, CPU and concurrency. Record failures rather than increasing limits automatically. Required RAM, CPU count, disk allocation, startup duration and supported throughput remain **unknown until measured**. No specific Render pricing plan is recommended by this audit.

Ephemeral runtime storage is compatible with disposable worker files and models baked into the image; persistent application state belongs in Supabase. A persistent Render disk is not currently required by code and would not fix in-memory task durability. Render filesystems are ephemeral by default. If later choosing a disk, review its mount and lifecycle implications separately. [Render disk documentation](https://render.com/docs/disks).

## 5. Pre-deployment configuration checklist

### Application code and release artifact

- [ ] Reproduce Linux failures before modifying code; likely touch points are runtime workers/limits, OCR/model startup, cleanup and focused tests.
- [ ] Establish explicit required/optional production capability policy; retain fail-closed startup for required capabilities.
- [ ] Keep one worker/instance and document restart/rolling-deploy limitations. Durable tasks/shared quotas are required before horizontal scaling, not automatically part of this batch.
- [ ] Prepare a reviewed source baseline and identifiable image with rollback reference; keep secrets/evidence excluded. Current untracked status is not a release artifact.

### Render configuration

- [ ] Prepare a reviewable Blueprint or equivalent exact dashboard specification: Docker API, separate static site, root/build paths, production stage/default command, health path `/api/ready`, one instance, selected region and measured plan capacity.
- [ ] Record runtime architecture, available cgroups/PID/shared-memory limits, sandbox restrictions, startup/shutdown behavior and expected overlap during replacement. Do not assume local Docker flags are configurable on Render.
- [ ] Choose domain names, HTTPS routing, frontend SPA rewrite, frontend security headers and deliberate deployment triggers. No resources should be created by this audit.
- [ ] Confirm Node version for the separate static build (>=22.12 required by package metadata); the API's Docker Node pin does not configure that separate build.

### Environment variables — names only

Do not print values, copy populated environment files, expose build arguments containing credentials, or place server secrets in browser variables. Pydantic list settings such as CORS origins need the supported structured environment encoding; the route's string fallback does not replace Settings parsing.

| Group | Names |
|---|---|
| Required backend production configuration | `EXA_API_KEY`, `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`, `CORS_ORIGINS`, `ENVIRONMENT`, `MODE` |
| Platform/listener | `PORT` |
| Provider/model choice | `GROQ_MODEL`, `ENABLE_EMBEDDINGS`, `EMBEDDING_MODEL`, `EMBEDDING_CACHE_DIR`, `EMBEDDING_THREADS`, `EMBEDDING_LOCAL_FILES_ONLY` |
| Model limits | `EMBEDDING_TIMEOUT_SECONDS`, `EMBEDDING_MEMORY_MB`, `EMBEDDING_CPU_SECONDS` |
| Browser/packaging | `PLAYWRIGHT_BROWSERS_PATH`, `UV_PYTHON_DOWNLOADS`, `UV_LINK_MODE`, `PYTHONUNBUFFERED` |
| Search/request budgets | `MAX_TOOL_STEPS`, `MAX_PROVIDER_CALLS`, `MAX_RETRIES`, `MAX_ELAPSED_SECONDS`, `EXA_NUM_RESULTS`, `MAX_CONCURRENT_TASKS`, `MAX_QUEUED_TASKS`, `MAX_TASKS`, `TASK_TTL_SECONDS`, `QUEUE_WAIT_SECONDS`, `HISTORY_TIMEOUT_SECONDS`, `SEARCHES_PER_USER_HOUR`, `SEARCHES_PER_HOUR` |
| Transport/content | `HTTP_TIMEOUT_SECONDS`, `HTTP_CONNECT_TIMEOUT_SECONDS`, `HTTP_READ_TIMEOUT_SECONDS`, `MAX_DOWNLOAD_BYTES`, `MAX_PAGE_BYTES`, `MAX_REDIRECTS`, `MAX_PDF_PAGES`, `MAX_PDF_TEXT_CHARS`, `MAX_PDF_RAW_TEXT_CHARS` |
| Parser/browser limits | `MAX_CONCURRENT_PARSERS`, `PARSER_TIMEOUT_SECONDS`, `PARSER_MEMORY_MB`, `PARSER_CPU_SECONDS`, `MAX_CONCURRENT_BROWSERS`, `BROWSER_TIMEOUT_SECONDS`, `BROWSER_MEMORY_MB`, `BROWSER_CPU_SECONDS` |
| Delivery/provider/readiness | `MAX_CONCURRENT_DELIVERIES`, `DELIVERY_TIMEOUT_SECONDS`, `MAX_CONCURRENT_PROVIDER_CALLS`, `PROVIDER_CALLS_PER_MINUTE`, `PROVIDER_CALLS_PER_HOUR`, `READINESS_TIMEOUT_SECONDS`, `READINESS_CACHE_SECONDS` |
| Cache freshness | `REPORT_FRESHNESS_HOURS`, `LATEST_FRESHNESS_HOURS`, `UNRESOLVED_RETRY_SECONDS` |
| Frontend build only | `VITE_API_URL`, `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY` |
| Test environment only | `IDF_RUN_LIVE_TESTS`, `IDF_RUN_LIVE_AUTH`, `IDF_BROWSER_RUNTIME_TESTS`, `IDF_TEST_USER_A_EMAIL`, `IDF_TEST_USER_A_PASSWORD`, `IDF_TEST_USER_B_EMAIL`, `IDF_TEST_USER_B_PASSWORD` |

Most limit variables have defaults; listing them does not mean every variable must be overridden. Worker environment explicitly supplies `TMPDIR`, `TEMP`, `TMP`, `PYTHONUTF8`, `OMP_NUM_THREADS`, `OPENBLAS_NUM_THREADS`, while retaining a small OS/path/browser allowlist. Provider keys and ambient proxy variables are omitted. OS filesystem access still needs review; stripped environment is not a complete hostile-native-code sandbox.

### Supabase

- [ ] Confirm intended project and region privately; verify all four migration ledger entries, pgvector/384-dimensional schema, indexes, grants, RLS and restricted RPC access. Never replay existing migrations blindly or migrate at API boot.
- [ ] Configure frontend Site URL and exact confirmation/recovery redirects; verify the browser and backend refer to the same project and appropriate public/server credentials.
- [ ] Run authorized isolated two-account API/Data API tests for history, saves, feedback, shared catalogue writes and forged ownership; check token refresh/expiry and account switching.
- [ ] Test Auth/PostgREST connectivity and failure/recovery; zero-row readiness is not a substitute for these checks.

### Email

- [ ] Select/configure Supabase SMTP, sender identity, recipient/rate policies and provider-required DNS records. SMTP is Supabase configuration, not an implemented application SMTP environment interface.
- [ ] Complete real signup confirmation and recovery with controlled inboxes, including expired/reused links and new-password login. Admin-generated recovery tokens do not prove email transport.

### Security

- [ ] Owner confirms historical credential revocation/rotation without disclosing values; patched libraries do not close this gate.
- [ ] Verify exact CORS origins, HTTPS, frontend API base without duplicating `/api`, SPA routes and appropriate CSP/frame/referrer/content-type policies compatible with PDF controls.
- [ ] Validate sandbox, worker ownership, no untrusted direct browser networking, private-address/redirect blocking, size limits and identical Preview/Open/Download hashes.
- [ ] Scan production image/OS/browser and installed language dependencies; triage actual applicability and time-bound any accepted exceptions.

### Monitoring and health

- [ ] Configure sanitized logs, correlation, retention/access, startup/readiness alerts, OOM/CPU/disk/PID alerts, resource rejection counts, queue/admission/provider budget metrics and billing alerts.
- [ ] Exercise Supabase failure/recovery and platform health behavior without creating a restart storm; keep ordinary issuer/provider failures distinct from process death.
- [ ] Assign incident ownership and record actionable, secret-free failure evidence. Native child stderr is suppressed, so diagnostic harnesses may need safe stage-level failure reporting.

### Backup and recovery

- [ ] Select Supabase backup/PITR or export policy appropriate to the actual plan, retention, recovery-point and recovery-time objectives; none was confirmed in this audit.
- [ ] Restore to an isolated project and verify schema/RLS, relationships and representative evidence. Never restore over the populated project for testing.
- [ ] Preserve reviewed image/source identity and configuration recovery instructions; prove rollback and SIGTERM/restart behavior. Do not back up transient PDFs, tokens or temp directories as durable application state.

## 6. Ordered Batch 3 implementation plan

All file changes below are **proposed**, not performed. Production configuration changes and any deployment remain separately authorized actions.

| Order / priority | Work and reason | Files that may need change | Test and passing evidence |
|---|---|---|---|
| 1 / P0 prerequisite | Obtain a controlled Docker-capable Linux runner, choose target architecture and capture source/config identity. Otherwise no Linux claim is possible. | New CI workflow or local Linux runner instructions; deployment documentation | Record kernel/architecture/Docker versions and source identity; no host credentials in build context; repeatable production and verification builds available. |
| 2 / P1 | Build current recipe first; resolve actual tag/wheel/native failures. Freeze reviewed base digests and model/OS artifacts or record reproducible provenance and remaining variability. | `Dockerfile`, `.dockerignore`, dependency locks only if demonstrated necessary; provisioning helper | Frozen dependency installation and native imports succeed; inventory/SBOM/model hashes saved; second clean build has equivalent reviewed dependency/model inventory. Production contains no test credentials or local artifacts. |
| 3 / P1 early blocker | Validate non-root Chromium launch and real sandbox under restrictions representative of Render. | Browser script, renderer, runtime preflight/tests; image packaging if needed | Full Chromium matches package; no sandbox-disabling flags/privileged workaround; broker rejects private addresses, redirects, POST, WebSockets and service workers; cancellation removes owned processes/files. Record platform restrictions that still require target-host proof. |
| 4 / P1 early blocker | Run PDF/English/Arabic probes under existing finite caps; investigate inherited V8/WASM address-space failure if reproduced. | `src/runtime/pdf_worker.py`, `probe_worker.py`, `processes.py`, `preflight.py`, OCR modules/scripts, focused tests; Dockerfile | Real Linux extraction/OCR executes; malformed/wrong-type/period/language/basis reports stay rejected; positive fixtures retain evidence/page navigation. Any remedy keeps finite memory/CPU/process bounds. Arabic engine execution is reported separately from financial accuracy; unresolved Aramco is not forced to pass. |
| 5 / P1 | Measure offline embedding cold-load time, virtual/RSS memory, threads and model cache; verify artifact reproducibility. | Embedding client/worker, provisioning helper, Dockerfile, focused model tests | Network-disabled inference uses only packaged assets, returns finite 384-dimensional vectors within configured bounds; representative reference vectors match an explicitly selected tolerance; missing/corrupt cache fails safely with no download. |
| 6 / P1 | Validate Linux worker lifetime and container pressure: parser/browser/OCR/model descendants, leader exit, repeated cancellation, memory/CPU/PID/disk exhaustion and SIGTERM. | `src/runtime/processes.py`, runtime workers, `src/api/tasks.py`, `delivery.py`, launcher, runtime tests/harness | No escaping/orphaned work or growing temp storage; limits actually terminate offending work; cleanup gates recover or become unhealthy explicitly; no resource failure quarantines valid evidence. Container stops within the agreed platform grace period. |
| 7 / P1 | Scan the actual production image and language dependencies; inspect native/browser findings and build inputs. | Dockerfile/locks only for applicable fixes; scan workflow and evidence documentation | SBOM and dated scan tied to image digest; no unreviewed release-blocking finding; any exception has applicability evidence, owner and expiry. Revalidate only affected functionality after remediation. |
| 8 / P1 | Boot production image against an authorized isolated acceptance configuration; measure cold startup, readiness, dependency outages, recovery and built frontend integration. | Preflight/readiness if actual defects; proposed Render configuration; targeted integration harness | Correct port/non-root identity, all required probes pass, ready 200 only with healthy critical dependencies, health within platform deadline; intended CORS/Auth redirects and SPA/PDF flows work; outage does not leak secrets or fabricate success. |
| 9 / P1 | Run representative finite local Linux load and choose capacity from measurements, including revalidation and delivery. | New load/resource harness; settings only if measurements justify; operations docs | At least ten minutes at proposed concurrency plus bursts above admission, multiple isolated users, fresh/warm/large/OCR/dynamic/malformed/slow cases and cancellations. Capture RSS/cgroup peak, CPU/throttling, disk/PIDs, queue/latency/errors/provider counts. No unbounded growth, false verification or hash mismatch; health stays within deadline. Select plan/headroom and supported throughput from results. |
| 10 / P1 readiness package | Prepare exact Render service/static-site specification, release identity, secrets-name inventory, health/alert settings, rollback and backup acceptance checklist. | Proposed `render.yaml` or reviewed dashboard specification, `docs/RENDER.md`, verification/operations docs | Validated configuration matches tested artifact and capacity; one worker/instance; no secrets in source/build; owner choices explicitly recorded. Remaining actual Render sandbox/boot, email, hosted privacy and restore tests remain open until separately authorized and completed. |

Use fixtures and offline real binaries first. Paid-provider and hosted write/load acceptance must use an explicitly authorized isolated environment and finite spend; do not point new load tests at the existing populated project by default. A local Linux pass cannot by itself close Render-specific namespace, health-routing or shutdown acceptance.

## 7. Validation commands and expected evidence

**Proposed commands for the later Linux runner; not executed in this audit.** Tools must already be approved/provisioned. Do not paste production credentials into commands or reports. The 4 GiB/2 CPU/128 PID envelope below is an experiment, not a minimum specification or promise of success. The image already includes `tini`.

```sh
docker build --target production -t idf-runtime:batch3 .
docker build --target verification -t idf-checks:batch3 .

docker run --rm --network none --memory 4g --cpus 2 --pids-limit 128 \
  idf-runtime:batch3 /app/.venv/bin/python -m scripts.check_production_runtime \
  --require-linux --embeddings

docker run --rm --network none --memory 4g --cpus 2 --pids-limit 128 \
  idf-checks:batch3 /app/.venv/bin/python -m pytest \
  tests/test_runtime_controls.py tests/test_rendering_ocr.py tests/test_models.py \
  -q -rs --tb=short -p no:cacheprovider

# Full backend gate after focused failures are resolved; live tests remain disabled.
docker run --rm --network none --memory 4g --cpus 2 --pids-limit 128 idf-checks:batch3

docker run --rm --network none idf-runtime:batch3 uv pip check
docker image inspect idf-runtime:batch3 --format '{{.Id}} {{.Size}}'
docker run --rm --network none idf-runtime:batch3 \
  sh -c 'id; du -sh /opt/idf-models /opt/idf-browsers /app/.local/ocr-data /app/web/node_modules /app/.venv; df -h /tmp; df -h /dev/shm'

# After an approved scanner is provisioned, record its version/database timestamp.
trivy image --format json --output batch3-image-scan.json idf-runtime:batch3
```

Retain full pass/fail/skip counts and first-failure evidence; do not keep retrying until a green run hides intermittent startup failures. The full verification target intentionally disables paid discovery and hosted-auth writes. A passing offline suite establishes neither email nor external-source reliability. Image size and `du` are different measurements; record both. Do not dump full container environment/inspect metadata from a credentialed container.

For an authorized isolated API boot, supply credentials through a protected runtime-only secret file (outside source/build context), publish a local port, and use the default image command. Check `/api/live`, `/api/ready`, `/api/health` and a protected endpoint without credentials; missing auth should be denied. Capture cold-start elapsed time, probe latency during load, graceful stop and process/temp cleanup. Use `docker stats`, cgroup peak/events/throttling counters, PID counts and periodic filesystem measurements; a single `--no-stream` sample is not a peak measurement. Add controlled disk pressure and a bounded `docker stop --time 20` test while work is active. Exact harness commands should be delivered with Batch 3's reviewable harness, not invented here as existing scripts.

Separately build/test the frontend with its locked dependencies and approved public build configuration. Existing `web/playwright.config.ts` runs Vite development mode with mocked HTTP, so also exercise the **built** static site against the isolated API. Validate preview/open/download byte equality, callback routes, browser errors and account switching. The backend verification image cannot run the database JS suite as currently packaged; run `npm --prefix tests/db ci` and `npm --prefix tests/db test` separately in the later controlled test environment. Embedded DB tests remain distinct from hosted RLS acceptance.

Expected evidence bundle: source identity; base/image digests; lock hashes; OS/Python/Node/browser/OCR/ONNX versions; model/data hashes and bytes; build and scan results; exact runtime user/cgroup/sandbox configuration; startup/load/pressure/cleanup traces; fixture versus live labels; cohort failures and fresh/warm/delivery timings; credential-free provider counts; selected resource envelope and remaining Render-only gates.

## 8. Outdated documentation identified, not rewritten

- `docs/README.md`, `docs/INTEGRATIONS.md` and `docs/PROJECT_STRUCTURE.md` still mention FastEmbed 0.9.0; current dependency and implementation are 0.9.1.
- `docs/README.md` and `supabase/README.md` emphasize the original two migrations/five tables. There are now four migration files and additional feedback/revalidation tables; current hosted ledger was not rechecked here.
- `docs/README.md` describes the embedding warm/download command and approximate memory without the current production offline one-shot worker distinction. `docs/INTEGRATIONS.md` says an unavailable optional model must not prevent deterministic discovery, while the enabled model is required by production startup preflight.
- `docs/RENDER.md` calls browser/English/Arabic capabilities optional in later sections, but current production preflight unconditionally requires them. Its older suggestion that sticky routing can enable multiple workers is incomplete because quotas also remain process-local.
- `docs/PROJECT_STRUCTURE.md` omits the new `src/runtime/` module group and candidate packaging in its main inventory. Older architecture diagrams do not depict the new subprocess boundary; dated Batch 2 paragraphs partially correct them.
- Several docs under `docs/` still link to `docs/...` as if located at the root, or to `src/...` without moving up a directory. Examples include README verification links and architecture's module-inventory link. These are navigation defects; no repository-wide link rewrite was performed.
- Older “reuse HTML only,” parser-thread cleanup and red-suite statements survive in explicitly historical sections. Batch 1/2 supersede those claims; the latest report/log is 306 passed/four deliberate live skips, not the older 300-pass snapshot. The old Windows pressure failures were subsequently resolved locally, while Linux pressure remains untested.

## 9. Remaining manual actions and completion boundary

1. Provide/authorize a controlled Linux build/test environment and choose target architecture; no installation was performed here.
2. Confirm credential rotation privately, intended domains, Supabase project/region and isolated acceptance accounts/inboxes.
3. After measurement, choose the Render plan/region and confirm sandbox/process/resource restrictions with platform evidence; no exact plan is justified yet.
4. Approve any eventual production integration changes separately. Configure SMTP/Auth redirects, review hosted migration/RLS state and perform controlled-inbox acceptance only within that authorization.
5. Select backup/retention/RPO/RTO, complete an isolated restore, and identify operational owners, alerts and rollback artifact.
6. Review Batch 3 evidence and unresolved supported-cohort failures before any separate deploy/push decision. No part of this audit authorizes deployment.

**Only `docs/evaluations/linux-deployment-plan-2026-11-04.md` was added. No application, Docker, Render, dependency, database, environment, production setting or other documentation file was changed. IDF is not declared production-ready.**

## Batch 3 preparation and local evidence - 5 November 2026

This additive follow-up preserves the 4 November audit and all historical failures above. **Batch 3 Linux acceptance is blocked, not complete.** The available host is Windows 11 Pro 10.0.26100, 64-bit. `Get-Command docker,podman` found neither executable; `wsl --status` reports WSL is not installed. SSH exists, but no authorized remote host was supplied and no controlled Linux execution tool is exposed. GitHub workflow-inspection tools are not a provisioned runner for this uncommitted source. No Docker/WSL/system installation, remote connection, CI dispatch, push or deployment occurred.

The sandbox command runner failed before process startup (`helper_unknown_error: setup refresh had errors`). A read-only escalated location check succeeded on 5 November, followed by approved inspection/test commands. An earlier attempt on 4 November failed automatic approval review because of a usage limit; it did not execute. `git status` initially rejected ownership; a command-local `-c safe.directory=...` exception allowed inspection without changing Git configuration. Status lists all project inputs as untracked; `git rev-parse HEAD` confirms no commit exists. No file was staged or committed.

### Source and artifact identity

An allowlisted 85-file manifest covers Python source/tests, the six scripts copied by Docker, Docker configuration and lock/package inputs. It excludes populated environment files, local credentials, browser sessions and the legacy nested checkout. `.local/batch3-source-manifest-2026-11-05.json` SHA-256 is `f6a7a74996feac1d8e1a30019c092b26bf2289bbfeca75a19ac041cb5837e6c8`. This identifies inspected build inputs, **not** a committed release, complete frontend snapshot or Docker image. Application/build inputs were not changed in this batch.

| Input | SHA-256 |
|---|---|
| Dockerfile | `f11d1958f3b7c89921cdd7f5a79e62ca8a7132b09d72894c2868f95dd6da7b67` |
| .dockerignore | `5db21879a46577a20a33fc62ac2eb9a6bcfc4b557070d38c425ec8a36f13ba36` |
| uv.lock | `6f8fa2eaba553a64888e002a72c691ff877203112f8110769ab800859e7ab668` |
| web/package-lock.json | `cc79ce50d93312e9b05100681fcf6d2cef57bee503a3f26b02342761d81a3b50` |

Local cached model inventory: 67,181,330 logical bytes, including cache metadata; ONNX weights 66,465,124 bytes, SHA-256 `51f1bd0addd6e859e42c2c8021a5e5461385bb676a649f4b269aa445449f2431`. Cache path identifies `Qdrant/bge-small-en-v1.5-onnx-Q`, snapshot `aa8f8b060edb00e03bfdd08813a2949946c8ba55`; application model remains `BAAI/bge-small-en-v1.5`. Arabic artifact is 1,661,906 bytes and matches `f4746c44b02342dd5b3d4f0198000f47d7c49f1a229e63e0f436c0592dcd9639`. All ten local cache/data file hashes are in `.local/batch3-local-artifacts-2026-11-05.json`. These are observed Windows artifacts, not Linux packaged-asset validation or independently authenticated model provenance. No base digest was guessed or dependency upgraded. Mutable base tags, apt sources and build-time model resolution remain reproducibility blockers.

### Browser investigation and local checks

| Check | New result / evidence |
|---|---|
| Focused runtime/browser/model/API collection | **56 passed, 3 failed, 1 skipped, 1 warning; 66.70 s**. `.local/batch3-focused-2026-11-05.log` |
| One instrumented browser diagnostic, unchanged assertions/caps | **3 passed, 0 failed, 0 skipped, 1 warning; 19.59 s**. `.local/batch3-browser-diagnostic-2026-11-05.log` and `batch3-browser-diagnostic-events-2026-11-05.json`; not a stability pass |
| Python frozen runtime advisory scan | **56 dependencies, 0 skipped, 0 findings**, exit 0; `.local/batch3-python-audit-2026-11-05.json`; Windows markers |
| Python frozen development advisory scan | **63 dependencies, 0 skipped, 0 findings**, exit 0; `.local/batch3-python-dev-audit-2026-11-05.json`; Windows markers |
| Existing offline installed-runtime probe | **Passed**, exit 0; `.local/batch3-runtime-smoke-2026-11-05.log`: `platform=win32`, `non_root_linux=false`; real synthetic PDF/navigation, malformed rejection, Chromium fixture broker, Windows English OCR, Arabic engine and offline embedding. Not Linux isolation or Arabic financial accuracy |
| npm web and database-test lockfile scans | **0 reported vulnerabilities**, both exit 0; `.local/batch3-npm-{web,db}-audit-2026-11-05.json` |
| Linux production/verification build; image SBOM/security scan | **Not run**; no Docker-capable Linux runner/image |
| Frontend built-site/API integration; hosted Auth/RLS | **Not run**; no authorized isolated hosting configuration; hosted-auth test skipped deliberately |

The 4 November failures were two `entered.wait()` timeouts before the first browser broker request and one 25-second renderer deadline. The new full focused run reproduces the timeout for the `cancel=False` case, but the other two tests now fail with `Worker files could not be cleaned up` after the bounded two-second cleanup retries. This is additional failure evidence, not an obsolete-test diagnosis.

One diagnostic rerun wrapped `OwnedProcess.start/stop` and `TemporaryDirectory.cleanup` without changing deadlines, assertions, browser flags, environment filtering or containment. Windows process teardown returned in approximately 15-47 ms; cleanup then observed **WinError 32 sharing violations** on profile `journal.baj` and `000003.log` files, recovering within the existing retry bound on this run. Thus transient profile locks after termination are confirmed. Their owner and the reason they sometimes outlast the cleanup bound are unknown; antivirus involvement and broader host contention are hypotheses only. The diagnostic did not reproduce the initial pre-broker startup stall. No timeout increase, sandbox change or speculative process fix was made. One Starlette/httpx deprecation warning persists. The focused command wrapper prints its log after pytest, so its shell exit code is not the pytest result; the recorded pytest summary remains authoritative.

Exact test/scan commands (PowerShell, repository root; output redirected to the named local logs):

```powershell
$env:IDF_RUN_LIVE_TESTS='0'; $env:IDF_RUN_LIVE_AUTH='0'; $env:IDF_BROWSER_RUNTIME_TESTS='1'
.venv/Scripts/python.exe -m pytest tests/test_runtime_controls.py tests/test_rendering_ocr.py tests/test_models.py tests/test_api.py -q -rs --tb=short --durations=10
.venv/Scripts/python.exe .local/batch3_browser_diagnostic.py
.venv/Scripts/python.exe -m scripts.check_production_runtime --embeddings
npm.cmd --prefix web audit --package-lock-only --json
npm.cmd --prefix tests/db audit --package-lock-only --json
uv export --frozen --no-dev --extra embeddings --no-hashes --no-emit-project --output-file .local/batch3-runtime-requirements-2026-11-05.txt
uv tool run --offline pip-audit --no-deps --disable-pip -r .local/batch3-runtime-requirements-2026-11-05.txt -f json -o .local/batch3-python-audit-2026-11-05.json
uv export --frozen --extra embeddings --no-hashes --no-emit-project --output-file .local/batch3-dev-requirements-2026-11-05.txt
uv tool run --offline pip-audit --no-deps --disable-pip -r .local/batch3-dev-requirements-2026-11-05.txt -f json -o .local/batch3-python-dev-audit-2026-11-05.json
```

`uv tool run --offline` reuses the existing scanner installation; pip-audit itself queries advisory services. These scans are not offline security databases, installed Linux inventories or image scans. Scanner warnings recommend hashed exports; installs continue to use the unchanged frozen lock.

Final focused documentation check: seven edited documents have balanced code fences; all 85 recorded build-input hashes are unchanged; `git diff --cached --stat` is empty. This static check does not validate Markdown rendering or execute the proposed Linux commands. No full backend or frontend rebuild was repeated for documentation-only changes. Smoke duration, peak memory/CPU/PIDs and API cold-start/readiness latency were not measured; pytest wall times above are not startup measurements.

### Changes and remaining gates

Only seven existing documentation files are changed: `docs/RENDER.md` adds an executable-command handoff and proposed dashboard specification, corrects mandatory capability descriptions and removes sticky-routing-only scaling advice; this report records environment/source/artifact/failure evidence; `docs/evaluations/deployment-readiness-2026-10-26.md`, `docs/VERIFICATION.md` and `docs/TODO.md` link current results and blockers; `docs/GUARDRAILS.md` and `docs/DECISIONS.md` make the startup and evidence boundaries explicit. Ignored `.local/` artifacts contain the finite diagnostic script, logs, frozen scan exports and manifests. No production application code, Dockerfile, locks, runtime limits, production configuration or schemas changed.

[RENDER.md](../RENDER.md#batch-3-runner-handoff---5-november-2026) now contains proposed production/verification builds, offline checks, inventories, artifact hashing, SBOM/image-scan commands, further acceptance gates and exact known dashboard fields. Missing plan, region, domains, architecture and capacity are explicitly unresolved. No render.yaml was created with invented choices. Public Render documentation confirms that prolonged readiness failures can trigger restarts; the current Supabase-dependent `/api/ready` remains a conditional health-path proposal, requiring outage/recovery and routing validation. Application readiness behavior was not weakened.

**No Linux measurements exist:** OS/kernel/architecture, Docker/image digest, sandbox status, Arabic V8 initialization at 768 MiB, parser/ONNX fit, peak RSS/virtual memory/cgroup memory, CPU/throttling, PID/disk peaks, cold startup/readiness latency and ten-minute load results remain unmeasured. The measured local model byte size is not service RAM, disk capacity or an image-size estimate. Required blockers remain Linux build/native imports, sandbox and broker protections, English/Arabic accuracy and bounded execution, offline model fit, lifecycle/exhaustion/load, actual image scan, isolated built-frontend acceptance, Render outage/shutdown behavior, reviewed release identity, credential confirmation, hosted RLS/email/backup acceptance and unresolved financial-document cohorts. IDF is not production-ready. Nothing was staged, committed, pushed or deployed.
