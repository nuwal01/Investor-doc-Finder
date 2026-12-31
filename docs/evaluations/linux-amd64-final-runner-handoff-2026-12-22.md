# IDF 2.1 external Linux/AMD64 validation handoff

> 28 December 2026. This is the execution handoff for the exact ZIP. The [release record](../IDF-2.1-STATUS.md) identifies Git line-ending differences and the remaining gates. No qualifying run is recorded.

**Gate blocked pending an authorized external runner.** The final candidate has passed local manifest verification. The earlier Linux images predate it. The owner closed local WSL investigation on 21 December. [Investigation and prior failures](linux-deployment-plan-2026-11-04.md)

## Runner and input

Provide a disposable native x86-64 Linux host with Linux Docker Engine and CLI, cgroup v2 memory/swap, CPU and PID controllers, Bash, GNU timeout, unzip and sha256sum. Record kernel, architecture, Docker client/server versions, builder and cgroup driver. Docker 28.5.1 is the recorded historical version. The project specifies capabilities rather than a numeric minimum. The builder must support multi-stage targets and linux/amd64, and the runtime must support bind mounts, tmpfs and Chromium's non-root sandbox under the default container security policy. Allow dependency downloads at build time. Run all validation containers offline, without provider or database credentials.

Transfer only the owner-approved candidate ZIP through an approved private channel. On the external runner use a new empty working directory on a dedicated engine with the wrapper's image tags and container names available. Verify the ZIP hash before extraction, then verify the 129-file manifest. From the extracted root, run the following with Bash. The evidence directory must allow both the runner operator and container UID 10001 to write, using scoped ownership or ACLs.

```bash
set -euo pipefail
archive="${ARCHIVE:?Set ARCHIVE to the candidate ZIP absolute path}"
printf '%s  %s\n' 873018bc01048785562d7b06539d91f1bc659e6b17dfeee813dc71b5b4f3f5c6 "$archive" | sha256sum -c -
unzip -q "$archive"
test "$(wc -l < SHA256SUMS)" -eq 129
sha256sum -c SHA256SUMS
mkdir evidence
# Apply the agreed UID mapping/ACL to evidence before the container checks.
uname -srm > evidence/kernel.txt
docker version > evidence/docker-version.txt
docker build --platform linux/amd64 --target production -t idf:production . 2>&1 | tee evidence/build-production.log
docker build --platform linux/amd64 --target verification -t idf:verification . 2>&1 | tee evidence/build-verification.log
docker image inspect idf:production idf:verification --format '{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}}' | tee evidence/images.txt
```

## Five checks on the candidate

Before starting the sequence, prove the effective limits with the actual images. Use the wrapper's flags and mounts. Record UID 10001, a successful evidence write, Docker network mode none and loopback-only interfaces, memory.max 4294967296, memory.swap.max 0, cpu.max quota/period ratio 2 and pids.max 128. Keep the 512 MiB /tmp tmpfs, default seccomp, existing process deadlines and normal sandbox. The wrapper checks several limits but does not itself assert effective swap or network isolation. Missing evidence blocks acceptance.

```bash
set -euo pipefail
bash scripts/run_linux_validation.sh production smoke
bash scripts/run_linux_validation.sh verification cohort-a
bash scripts/run_linux_validation.sh production sandbox
bash scripts/run_linux_validation.sh verification cohort-b
bash scripts/run_linux_validation.sh verification tests
```

| Check | Evidence required for a pass |
|---|---|
| Production smoke | Exit zero from the real offline runtime probe. Verify PDF parsing and navigation, malformed-PDF rejection, browser broker, native English OCR, packaged Arabic OCR engine/data and cached embedding execution. |
| Cohorts A and B | Each completes 20/20 launches within the existing limits. Retain both attempt files showing confirmed cleanup, healthy capacity and zero surviving browser processes. |
| Production sandbox | Chromium's own sandbox status confirms layer 1 (namespace or SUID), PID namespaces, network namespaces and seccomp-BPF. Retain browser version and attestation. |
| Full verification | Linux pytest exits zero, including the corrected shell ownership and OCR fixtures. Record all passes, skips, warnings and failures. Explain platform and opt-in live skips. A required case skipped is an open gate. |

Preserve first failures, both builds, exact local image IDs, wrapper exit codes, per-mode logs, metrics, OOM and cleanup status, package/model inventory, SBOM and dated image scan. Check the tested image IDs again after the run. A failed limit, sandbox, cleanup or critical security check blocks promotion. Verify target startup, capacity and hosted dependencies separately. [Wrapper](../../scripts/run_linux_validation.sh) · [Runtime metrics](../../scripts/check_linux_runtime.py) · [Sandbox attestation](../../scripts/check_linux_sandbox.py)

## Delivery and later staging approvals

After acceptance and publication approval, tag the tested production image ID for the approved private registry and push the **image**. Alternatively use Docker save on that ID, checksum the transfer archive, load it on an approved publishing host, compare the loaded image ID and then tag and push. Neither route needs a source commit or Git push. Record the registry manifest digest, pull by digest and verify the linux/amd64 config/image ID matches the tested ID. Retain the digest for rollback. The source ZIP hash, local image ID and registry digest identify different artifacts. Render supports private GHCR and other documented registries, digest references and compressed images up to 10 GB. [Render image requirements](https://render.com/docs/deploying-an-image)

| Approval | Exact scope |
|---|---|
| External build and publication | Owner designates runner/operator, any runner spend, archive transfer and evidence destination. Separately approve registry namespace, image publication, retention and private pull access. |
| Render staging | Owner approves a separate image-backed Web Service and Static Site, region, compute budget and independently authorized frontend source. Keep the legacy service and auto-deploy main untouched. Use one API instance, one process, manual deployment and independent HTTPS frontend/API origins. Build static assets from matching source using the guarded build. |
| Hosted database and tests | Owner/custodian approves the specific isolated staging Supabase project, reviewed schema/grants, private credential provisioning, exact CORS/Auth callback origins and background-worker claim/finish/catalogue update rights **before startup**. Separate approvals cover schema changes, account/inbox tests, test writes and cleanup. Production credentials and data are excluded. |

The [service audit](render-existing-service-audit-2026-12-22.md) and [staging runbook](../RENDER.md) specify environment names, frontend build settings and post-deployment checks. No staging service or database-access authorization follows from passing the image gate.
