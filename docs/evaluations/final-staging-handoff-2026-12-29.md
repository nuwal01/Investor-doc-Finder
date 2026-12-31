# IDF 2.1 staging handoff — 31 December 2026

Staging qualification is open. This is the current deployment procedure for Vercel, a separate Render API and the existing Supabase project. Historical evaluations retain their dated results.

## Matched diagnostics and Linux OCR correction — 31 December 2026

Current qualification head c80b784d650e50d2d106e97b75569b5771d94294. Staging remains blocked. The following results supersede earlier hypotheses.

[Matched trace](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52907673141) and [replication](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52907982282) ran on public standard Ubuntu 24.04 x64 and ARM64. The untraced production sandbox probe failed. An unprivileged strace of the same launch script in a disposable derivative observed clone(CLONE_NEWUSER) returning EPERM on both systems twice. Docker 28.0.4 reported built-in seccomp. CapEff was zero, Seccomp 2, userns_clone 1 and the namespace ceiling positive. The [versioned Moby rule](https://github.com/moby/moby/blob/v28.0.4/profiles/seccomp/default.json#L595-L647) requires clone argument zero masked by 0x7e020000 to equal zero without CAP_SYS_ADMIN. CLONE_NEWUSER (0x10000000) fails that condition and the default errno is 1. This rule is sufficient to deny the observed call. AppArmor restrictions were also enabled. No independent AppArmor denial was established. Do not weaken the policy or treat a traced process as sandbox attestation.

The same original OCR worker on both CPUs reached English recognition, then Node exited with signal 5 and V8 CodeRange virtual-memory exhaustion under inherited RLIMIT_AS 805306368. No JS preload readiness marker was reached. Smaller heaps, fewer arenas and worker reservation experiments did not resolve startup. Physical RAM exhaustion was not demonstrated.

[Corrected production builds](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52908483520) passed matched offline checks on both architectures. Linux uses installed native Tesseract LSTM for Arabic with the same SHA-256 pinned model, 10-region ceiling, segmentation 3/6, conservative integer word confidence, original text thresholds and one shared OCR deadline. No network download or fallback on error. Non-Linux retains Tesseract.js. Both runs passed offline embeddings, the PDF/English/Arabic worker and synthetic Arabic word checks at confidence 91 for cover and balance regions. These samples do not certify accuracy on a full financial-report corpus. No Oracle VM was used. The final OCR-only run omitted Chromium and full Linux acceptance intentionally.

Local regression evidence for c80b784 includes 11 focused passes and Windows backend 475 passed, 30 skipped, one warning in 168.75 seconds (.local/paired-final-win.log). Ruff and the 133-input ZIP manifest check passed.

Evidence under .local/pair-<job>.log uses job IDs 163797311639 and 163797312084 for baseline, 163798313096 and 163798313272 for replication, 163799947190 and 163799947502 for corrected builds. All used UID 10001, 4 GiB RAM, zero additional swap, 2 CPUs, 128 PIDs and loopback only. Keep Linux acceptance open until a runner meeting the unchanged sandbox policy passes the original untraced checks and both cohorts.

## Earlier compatibility probes — 31 December 2026

Staging remains blocked. Qualification branch 6bea6ba adds CI diagnostics only after candidate a98d2ba. That diagnostic used the previous candidate. Standard public GitHub runners only, at most two jobs together, 18 minutes per job, no deployment or credential inputs. The full validation job was intentionally excluded. [Initial matrix](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52906048173) and [Jammy retry](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52906235291).

| Standard runner | Docker | Production build | Non-root Chromium |
| --- | --- | --- | --- |
| Ubuntu 22.04 x64 | 28.0.4 | Passed after selecting cached Python 3.12 for Path.walk | no_usable_sandbox |
| Ubuntu 26.04 x64 | 29.4.2 | Passed | no_usable_sandbox |
| Ubuntu 24.04 ARM64 | 28.0.4 | Passed natively | no_usable_sandbox |

Each sandbox check used the original production wrapper, reported UID 10001, memory.max 4294967296, memory.swap.max 0, cpu.max 200000 100000, pids.max 128 and lo only. All returned exit 1 with limited false and no Docker OOM kill. AppArmor and built-in seccomp were present. This does not identify a specific denied syscall. No broad suite should follow these failures. Local logs under .local use runner-163792736249-final.log, runner-163791997922.log and runner-163791997855.log respectively.

Native ARM64 built a 384-dimensional BGE vector and separately passed offline embedding. OCR failed in the unmodified runtime worker. [ARM-only diagnostic](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52906398787) retained parser and container limits. Offline embedding passed again. Synthetic PDF and English OCR passed before the Arabic Node child exited -5 with fatal virtual-memory exhaustion markers. The worker returned 1 with limited false. It sets RLIMIT_AS to 768 MiB before spawning Node. Address-space exhaustion within that inherited cap is a strong hypothesis, not proof of physical RAM exhaustion or an ARM-specific defect. No AMD64 OCR comparison under this diagnostic was performed. See .local/runner-163793198129-final.log. Preserve caps and compare the same synthetic worker on AMD64 before choosing a fix.

For matched offline checks append -f compatibility_only=true -f ocr_only=true to the dispatch command below. Omit ocr_only to include the untraced sandbox and disposable trace image. Use full validation only after runner eligibility is established.

## Source and release

Repository https://github.com/nuwal01/Investor-doc-Finder is public. On 30 December the reviewed 16-file qualification change was committed and pushed only to idf/2.1-staging-qualification at 3602d6b66eeec08d334a33cce071c1a8a3848748 from main be9375e499f21ac90898b25f2d226eaa46fdfb0d. Use git show --stat 3602d6b for the exact file list. Other local documentation and templates remain outside the commit. web/vercel.json excludes this branch from automatic Git deployments.

Final candidate is `.local/candidates/idf-2.1-7120fdbde4b1d9e5.zip`.
SHA-256 is `7120fdbde4b1d9e5b21382054a6f67f0583e055b91f5b541d51c58e1794ea614`.
It contains 133 inputs plus SHA256SUMS, 1,092,526 bytes. Every member and manifest hash was compared with current normalized source. The packager now canonicalizes textual CRLF to LF so Linux CI can reproduce the Windows archive.

Before the 30 December changes, compared with the preceding a3bb73db3e28d3df candidate, semantic input changes are Dockerfile, .dockerignore, scripts/check_linux_runtime.py, tests/test_international.py and tests/test_linux_effective_limits.py. The latter adds seven synthetic enforcement checks. Other byte differences are line endings. Docker COPY inputs are validated against the archive and default-deny .dockerignore.

The archive contains application, Docker, frontend and runtime verification inputs. Credentials, local env files, caches, node_modules, Git metadata, operational documentation, CI configuration and migrations are excluded by allowlist. Hosted migrations require their separate owner preflight. Keep this runbook and the reviewed workflow alongside the archive.

## Qualification update — 30 December 2026

30 December branch HEAD a98d2baf849efa1ce90c353bc3b5356de3ba1b11. The second commit 46167cf reports a fixed sandbox error category without raw browser logs. The third waits for non-zombie Linux session members after group termination within the original five-second deadline. A synthetic process census test covers unrelated sessions and zombies. The first candidate and both intermediate archives are superseded.

Files in the three qualification commits relative to main

```text
.dockerignore
.github/workflows/idf-linux-validation.yml
Dockerfile
scripts/check_batch4_frontend.mjs
scripts/check_linux_runtime.py
scripts/check_linux_sandbox.py
scripts/package_candidate.py
src/api/auth.py
src/runtime/processes.py
tests/test_auth_boundaries.py
tests/test_international.py
tests/test_linux_effective_limits.py
tests/test_native_ocr_lifecycle.py
web/src/App.tsx
web/src/AuthDialog.tsx
web/src/api.ts
web/tests/workspace.spec.ts
web/vercel.json
web/vite.render.config.ts
```

[Run 1](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52683398175) had 478 passed, 13 browser failures and 11 skips. [Run 2](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52684302837) had 477 passed, 14 failed and 11 skipped. The sandbox probe reported no_usable_sandbox. The extra OCR worker termination failure observed a still-live descendant after cleanup. The previous implementation sent SIGKILL but only awaited the leader and its pipes. The test does not establish how long the descendant survived.

[Final run 52685248486](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52685248486) reproduced the final ZIP digest and built both AMD64 targets. Local evidence directories are .local/dec30-ci, .local/dec30-ci2 and .local/dec30-ci3 in run order. Retain images.txt (local image IDs only), build logs, candidate.json, per-mode metrics, logs and container exit records. No registry publication occurred.

| Final Linux check | Result |
| --- | --- |
| Production smoke | Failed at browser after platform, Arabic asset and valid/invalid PDF checks. Later OCR/embedding stages and real readiness remain unverified. |
| Sandbox | Failed with no_usable_sandbox, exit 1, limited false. Exact denying rule unknown. |
| Cohort A / B | 0/20 and 0/20. Browser exits before readiness. |
| Verification | 479 passed, 13 browser failures, 11 skipped (7 Windows, 4 live). Shell and OCR fixtures passed including worker termination. One passing rerun cannot rule out every race. |

Every container reported UID 10001, memory.max 4294967296, memory.swap.max 0, cpu.max 200000 100000, pids.max 128 and loopback only. All exited 1 without OOM kill. These partial workloads cannot qualify smaller hosts. Use a trusted Linux AMD64 runner with demonstrated Chromium namespace and seccomp sandbox support under unchanged controls. Neither current GitHub-hosted Docker nor prior WSL Docker qualifies. Do not repeat unchanged dispatches or weaken isolation.

## Windows verification on 30 December

Final runs 7 and 8 each passed 473 with 30 skipped, one Starlette warning, in 207.97 and 209.53 seconds. PowerShell reproduction with a new temporary path per run follows.

```powershell
$env:PLAYWRIGHT_BROWSERS_PATH=(Resolve-Path .local/readiness-browsers).Path
.local/auth28-python/Scripts/python.exe -m pytest -q -rs --tb=short --basetemp=".local/recheck-$([guid]::NewGuid())" tests
```

See .local/dec30-backend1.log through dec30-backend8.log. Run 1 had 471 passes and one Python descendant readiness timeout (isolated retest passed), run 2 passed 472. Runs 3–4 had 471 passes and runs 5–6 had 472, each with one Uvicorn browser-entry timeout. All skipped 30 (23 optional runtime, three POSIX and four live). Runs 3–6 lacked the installed browser path. Playwright's default executable was absent, explicit path present. This explains those launch failures, without closing historical Windows timing issues. Focused OCR passed 4/4 using a fresh workspace temp directory after default pytest temp access failed.

Playwright passed 74 desktop/mobile fixture cases (.local/dec30-browser.log). Loopback integration passed 10 checks against FastAPI using an existing local fixture bundle, synthetic identities and discovery, including PDF hash equality (.local/dec30-integration.json). Config passed 4/4, TypeScript, Ruff and guarded Vite build passed. Build used synthetic API and publishable-key inputs only in the local process. No loopback URL or matching local backend secret found in .local/dec30-dist. These frontend checks preceded the Linux-only cleanup correction. No live credentials, hosted acceptance or deployment.

## Changes in this handoff

- Dockerfile and .dockerignore include the runtime probe in the verification image so its new tests can import it.
- scripts/check_linux_runtime.py now requires effective zero swap and only the loopback network interface, in addition to the existing memory, CPU and PID limits.
- tests/test_linux_effective_limits.py rejects unlimited swap, wrong resource values and external interfaces using synthetic cgroup evidence.
- .github/workflows/idf-linux-validation.yml checks the reviewed candidate checksum before building, retains synthetic evidence for seven days using a pinned official action and allows a bounded 120-minute job for builds and five 15-minute checks.
- scripts/package_candidate.py canonicalizes line endings.
- web/.env.example identifies Vercel and the existing Supabase project.
- This runbook, docs/IDF-2.1-STATUS.md, docs/RENDER.md and the production acceptance roadmap link the current handoff.

## Local verification on 29 December

| Final check | Result |
| --- | --- |
| Windows backend run 1 | 472 passed, 30 skipped, 0 failed in 243.36 seconds |
| Windows backend run 2 | 472 passed, 30 skipped, 0 failed in 234.20 seconds |
| Desktop and mobile Playwright | 74 passed in 3 minutes with simulated Auth and API responses |
| Built frontend and loopback FastAPI | 10 passed with the existing synthetic fixture frontend and simulated providers |
| Public configuration checks | 4 passed |
| TypeScript, Ruff and guarded Vite production build | Passed using synthetic public build inputs |
| GitHub workflow | YAML and build dependency checks passed locally. Remote execution pending |

Each backend run skipped 23 opt-in browser runtime checks, three POSIX shell tests, three live provider tests and one real account/RLS test. Each reported one Starlette TestClient deprecation warning. Seven new checks exercise synthetic cgroup and interface values. Effective Linux enforcement requires container evidence.

Final evidence paths are .local/handoff-final1.log, .local/handoff-final2.log, .local/handoff-browser.log and .local/handoff-integration.json. The fresh frontend is .local/handoff-dist. Earlier full-suite evidence remains preserved.

Local runtime versions were Python 3.12.16 and Node 26.15.0. Vercel's requested Node 24.x remains a target-build acceptance check. The Linux Dockerfile supplies Node 24.16.0 and Python 3.12.13. Source and archive checks passed, including a private-value scan against existing backend credentials with values withheld. No matching credential values or prohibited env/cache paths appeared in the candidate.

## Linux qualification and CI

Current WSL distribution starts on x86_64 and has Docker 28.5.1 installed. Docker info cannot reach the default daemon. The project drive is unavailable at /mnt/d. Local image builds and runtime checks were blocked. Prior temporary-engine builds passed, but default container policy prevented Chromium user namespaces. Direct WSL execution cannot certify the Docker image. No new qualifying local VM or authorized remote host is available.

GitHub has zero registered self-hosted runners. [Manual run 52683398175](https://github.com/nuwal01/Investor-doc-Finder/actions/runs/52683398175) on ubuntu-24.04 matched the candidate digest and built both targets. Final dispatch command follows.

```text
gh workflow run idf-linux-validation.yml --repo nuwal01/Investor-doc-Finder --ref idf/2.1-staging-qualification -f candidate_sha256=7120fdbde4b1d9e5b21382054a6f67f0583e055b91f5b541d51c58e1794ea614
```

The workflow uses read-only repository permissions, pinned checkout/upload actions, disabled checkout credential persistence, no application secrets, native AMD64 and sequential checks. Source verification fails before building when the checksum differs. Review evidence before approving public artifact retention. The public repository's workflow and logs are visible. Runtime fixtures and dependency inventories are the intended exported content.

Standard public Linux runners are free under GitHub's documented policy. Check remaining included artifact storage before dispatch and avoid paid overage. Docker base images still use version tags, so retain resolved base digests and qualify the built image digest before deployment. Matching source checksums alone cannot guarantee identical rebuilt image bytes. [GitHub runner terms](https://docs.github.com/en/actions/reference/runners/github-hosted-runners)

Required checks remain production build, verification build, production smoke with OCR/embeddings, sandbox attestation, cohort A, cohort B and complete Linux tests including corrected shell/OCR fixtures. Effective constraints are UID 10001, 4 GiB memory, zero swap, two CPUs, 128 PIDs, disabled networking and 512 MiB tmpfs. No privileged mode or custom weakened seccomp policy is used.

Offline smoke does not establish real production API readiness. After image qualification, review dependency scan, image digest, model inventory and source identity, then authorize configured staging startup. Capture real /api/ready, shutdown and target sandbox evidence. Image export/registry publication is a subsequent authorized action.

## Vercel

Use root web, Node 24.x, install npm ci --include=dev, build npm run build:render and output dist. web/vercel.json supplies SPA routing. The guarded build reads only three explicit public settings, rejects unsafe keys and noncanonical HTTPS origins, and avoids local env files. Its final bundle scan previously removed the SDK localhost fallback. Auth callback URLs derive from window.location.origin.

| Variable | Required value |
| --- | --- |
| VITE_API_URL | Exact HTTPS origin from the new Render service, no trailing slash or /api |
| VITE_SUPABASE_URL | https://mvgadwejgnqxzalsnefm.supabase.co |
| VITE_SUPABASE_PUBLISHABLE_KEY | Existing project's publishable key, copied privately |

The owner confirms idf.pntr.dev is attached. Keep deployment on hold until the API is healthy. Preview domains require separately reviewed exact Auth redirects and CORS entries before account testing. Avoid broad wildcard grants.

## Render

Create IDF-2.1-Staging only after approval. Use the repository above with the reviewed staging branch and recorded commit. Repository root is the Docker context, Dockerfile is /Dockerfile and production is the final/default target. Keep one instance and one worker because task state and quotas are process-local.

Keep startup `/usr/bin/tini -- /app/.venv/bin/python -m scripts.start_production`. Render supplies PORT. The launcher binds 0.0.0.0, forces production and retains preflight. Health routing is /api/ready, liveness is /api/live, and /api/health reports configuration presence. PDF routes authenticate before lookup, verify the complete content hash before delivery, retain finite delivery bounds and use private/no-store responses.

| Variable | Required value |
| --- | --- |
| ENVIRONMENT | production |
| MODE | configured |
| ENABLE_EMBEDDINGS | true |
| CORS_ORIGINS | ["https://idf.pntr.dev"] |
| SUPABASE_URL | https://mvgadwejgnqxzalsnefm.supabase.co |
| SUPABASE_PUBLISHABLE_KEY | Existing project public key |
| SUPABASE_SECRET_KEY | Existing backend credential, protected runtime setting |
| EXA_API_KEY | Protected provider credential |
| GROQ_API_KEY | Protected provider credential |
| PORT | Render-assigned port |

Keep image-provided PLAYWRIGHT_BROWSERS_PATH=/opt/idf-browsers and EMBEDDING_CACHE_DIR=/opt/idf-models. Python 3.12, locked uv dependencies, Node, full Chromium, English Tesseract, Arabic OCR assets and cached embeddings are packaged by Docker. Preserve the remaining bounded Settings defaults.

Render Free has 512 MB RAM. The required qualification envelope is 4 GiB, with individual child caps of 768 MiB for PDF parsing, 1024 MiB for browsers and 1536 MiB for embeddings. Caps alone do not prove actual peak consumption, but Free cannot supply the required envelope and has no successful full-workload evidence. It is unsuitable for this release under current requirements. [Render pricing](https://render.com/pricing)

A free-compatible alternative is an already-owned or donated native AMD64 Linux Docker host with enough capacity and an approved HTTPS ingress, subject to the same tests. No such host is currently available. GitHub's standard public runner offers a free qualification route, not a persistent API. Oracle's free AMD micro instances are too small for this envelope and its larger free Arm option requires new architecture qualification. No verified free persistent substitute is currently ready. [Oracle free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)

Keep Investor-doc-Finder, n8n-cloud and N8N-Nexus untouched. Region, image registry and qualifying compute remain owner decisions. No paid selection is authorized.

## Supabase and controlled accounts

After approval, review Authentication → URL Configuration. Intended Site URL is https://idf.pntr.dev. Allowed redirects are exactly https://idf.pntr.dev and https://idf.pntr.dev/?auth=recovery.

The existing project is shared. Inventory its current consumers and templates before changing the project-wide fallback Site URL. Requests with explicit allowlisted redirects use those destinations. Existing consumers relying on the fallback can be affected. Hosted configuration was not inspected or changed during this handoff.

Use two authorized disposable identities and controlled inboxes. Record signup acceptance separately from delivered mail. Verify confirmation, duplicate signup privacy, correct/incorrect password login, reload, refresh, authenticated search, private history/saved-report isolation, logout, recovery, expired/reused link, password update, same-password rejection and 429 handling. Never put tokens, inbox bodies or account passwords in public evidence. Check Supabase and SMTP logs for acceptance, delivery, bounce and suppression events. Keep confirmation and all RLS protections enabled.

Schema parity, pending index migration preflight, privileged inspection access and Free-plan leaked-password deferral remain open under the existing Supabase records. Configured startup activates a database-writing revalidation worker. Approve its target and write scope before starting the new service.

## Free email decision

Resend remains blocked by the owner-confirmed PNTR DKIM restriction. Brevo's documented domain authentication also requires DNS verification and does not establish a solution to that restriction. [Brevo authentication](https://help.brevo.com/hc/en-us/articles/12163873383186-Authenticate-your-domain-with-Brevo-Brevo-code-DKIM-DMARC)

SMTP2GO is a conditional free option. Its plan documents 1000 messages/month, 200/day and a 25/hour limit without a verified domain. Single-sender verification supports users unable to edit DNS, using an email confirmation link. Strict sender-domain DMARC can prevent that method, and recipient UI may show the provider's domain. Account eligibility and an owned receiving mailbox remain prerequisites. Provider signup articles give inconsistent free-mailbox guidance, so confirm eligibility before relying on it. Domain verification of a website does not establish mailbox availability. [Free plan](https://support.smtp2go.com/hc/en-gb/articles/223087947-Free-Plan) · [Verified senders](https://support.smtp2go.com/hc/en-gb/articles/115004408567-Verified-Senders) · [Setup requirements](https://www.smtp2go.com/blog/from-sign-up-to-sending-get-started-with-smtp2go/)

After owner approval, create only a free account, verify an eligible existing sender mailbox, obtain dedicated SMTP credentials privately and configure Supabase custom SMTP with mail.smtp2go.com and the provider-supported TLS port, typically 587. Record the exact verified sender and display name. Preserve DNS security policies. Test controlled delivery before public signup. SMTP traffic originates at Supabase, so Render's SMTP-port restriction does not govern these messages.

Until a sender is verified, use Supabase's built-in service for authorized project-team inbox tests within its current limits. Public signup remains gated. A mail-send event proves only provider acceptance. [Supabase SMTP](https://supabase.com/docs/guides/auth/auth-smtp)

## Ordered approval and acceptance actions

Security review remains open for Pillow 13.0.0 through FastEmbed. On 29 December the reviewed advisory still lists no patched version. Source search found no ImageMath divide/modulo use in IDF. Obtain an explicit reachability/risk decision and scan the final Linux image before promotion. This review does not substitute for a fresh complete dependency audit. [GHSA-rr9w-vmjp-9cg9](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)

1. Review the completed branch run before selecting a new runner. Preserve the legacy service's main branch.
2. Obtain all Linux results and actual sandbox proof. Stop promotion if the default policy rejects namespaces. Resolve image scan findings and record immutable digest before deployment.
3. Supply a free qualifying AMD64 host or resolve the hosting constraint. The specified Render Free plan cannot meet the current envelope.
4. Approve shared-project worker access and Auth/SMTP changes after consumer and schema review. Verify sender eligibility and controlled inbox delivery.
5. Approve creation of the separate staging API, then record its real origin. Configure Vercel with that origin, the public Supabase key and the verified frontend domain.
6. Verify target startup/readiness, CORS allow/deny, all account flows, owner isolation, real report verification, identical PDF bytes, overload behavior, cancellation and shutdown. Record deployment IDs and candidate/image identities.
7. Review remaining security, backup/restore, observability and production acceptance roadmap items before production approval. Staging evidence alone does not close those gates.
