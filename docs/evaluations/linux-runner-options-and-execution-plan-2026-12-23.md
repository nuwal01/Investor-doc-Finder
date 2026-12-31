# IDF 2.1 external runner decision — 23 December 2026

> 28 December 2026 update. The repository inventory below is historical. GitHub now reports one active manual workflow, zero runs and main at `be9375e`. The workflow checks out a ref and omits private evidence export. No runner has qualified the ZIP. Use the [current source comparison](../VERIFICATION.md#candidate-evidence) and [release gates](../IDF-2.1-STATUS.md) alongside the external procedure.

**Linux gate BLOCKED.** The repository cannot currently dispatch a GitHub-hosted validation job. No external runner has executed the candidate. The cheapest practical first trial is a disposable slot on an **existing, owner-authorized native x86-64 Linux machine** with Docker and no incremental charge. No such slot has been identified. There is no demonstrated qualifying paid or free alternative yet.

## What was actually checked

| Read-only check | Observed result | Consequence |
|---|---|---|
| Public repository and default branch | Public, `main`, commit `7e5f59b5bf250358a816160185d9879cafaaba83`. Recursive Git tree was complete, 41 paths, zero workflow files. | This is the auto-deployed legacy source. Keep it untouched. [Commit](https://github.com/nuwal01/Investor-doc-Finder/commit/7e5f59b5bf250358a816160185d9879cafaaba83) |
| Public Actions API | Workflow list returned 0, run history returned 0, workflow directory returned HTTP 404. Repository runner inventory returned HTTP 401 to the unauthenticated request. | No dispatchable workflow or prior runtime evidence. Registered private/self-hosted runner availability is unknown. A manual dispatch needs a workflow on the default branch and write access. [Workflows](https://api.github.com/repos/nuwal01/Investor-doc-Finder/actions/workflows) · [Runs](https://api.github.com/repos/nuwal01/Investor-doc-Finder/actions/runs) · [Dispatch requirements](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow) |
| Local inputs | Unborn local main, no Git remote. Recomputed ZIP SHA-256 and checked all 129 file hashes and exact ZIP membership. | The archive below is the build input. The [local workflow draft](../../.github/workflows/idf-linux-validation.yml) checks out a Git ref, has a 45-minute total job limit, and lacks private evidence export and effective swap/network assertions. It cannot run this archive as written. |

The historical Linux run built both older images, then smoke, sandbox, both cohorts and pytest exited 1. Chromium reported “No usable sandbox!” there. These are historical results on the closed local environment. No GitHub runner or VPS kernel, Docker daemon, cgroup or Chromium result was measured in this investigation. [Previous evidence and final candidate requirements](linux-amd64-final-runner-handoff-2026-12-22.md)

## Runner choices

| Option | Cost and fit | Decision |
|---|---|---|
| Existing disposable native Linux host | Zero incremental compute cost if already available. Direct private ZIP transfer needs no Git changes. Requires a dedicated local daemon, cgroup v2 and enough disk for both images, build cache, scan and export. | **First choice.** Ask the custodian for the source-free preflight below before transferring IDF. |
| GitHub-hosted `ubuntu-24.04` x64 | Public standard runner is free, 4 vCPU, 16 GB RAM, 14 GB SSD. Private standard runner is 2 vCPU, 8 GB RAM, 14 GB SSD, subject to included minutes/billing. The published x64 image inventory lists Docker client/server 28.0.4. Actual version, free disk, default policy and container limits require a job. | Hardware is plausible, disk headroom unproven. No safe execution path in this repository. A separately authorized **existing** private manual workflow could accept the approved archive and export evidence before the VM expires. The job must run on the VM, allow both builds plus five bounded checks, and preserve the image on success. Single-core slim and ARM labels do not meet this gate. [Runner sizes and billing](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#choosing-github-hosted-runners) · [Image inventory](https://github.com/actions/runner-images/blob/main/images/ubuntu/Ubuntu2404-Readme.md) |
| Temporary external x86-64 VPS | Example budget comparator: DigitalOcean Basic, 4 vCPU, 8 GiB RAM, 160 GiB SSD, listed at USD 0.07143/hour (about USD 0.15 compute for two hours, before tax/extras). Dedicated Docker daemon on the disposable VM; ample space relative to the standard Actions allocation. | Straightforward private-transfer fallback. Request the operator’s preflight on a representative existing host first. Owner must approve region, price cap and destruction after evidence export before any purchase. [Provider pricing](https://www.digitalocean.com/pricing/droplets) |
| Managed larger Actions x64 runner | A 4-core option has 16 GB RAM and 150 GB disk. Requires eligible account, billing and a dispatch path. | Consider only if the standard job demonstrates a storage bottleneck and a managed workflow already exists. Buying disk or CPU does not establish sandbox compatibility. [Larger runner specifications](https://docs.github.com/en/actions/reference/runners/larger-runners) |

**Why the sandbox is the deciding test.** The published Moby 28.0.4 default profile restricts namespace-creating operations on x86-64 under ordinary container capabilities. Chromium needs usable nested PID and network namespaces as well as its own seccomp filter. A healthy host browser, host sudo access or a successful Docker build supplies none of that evidence. A conventional VPS running the same policy can encounter the same failure. Keep the daemon's normal built-in policy, capabilities and host security settings throughout. If the candidate attestation fails, record the first failure and stop promotion. [Versioned default profile](https://github.com/moby/moby/blob/v28.0.4/profiles/seccomp/default.json) · [Docker seccomp](https://docs.docker.com/engine/security/seccomp/) · [Candidate attestation](../../scripts/check_linux_sandbox.py)

## External operator procedure

Run the Bash blocks in order in one shell on the approved **external** disposable host. Use a local Docker Engine with the standard security policy and UID mapping, native AMD64 builder, Bash, GNU coreutils/timeout, ACL utilities, unzip and an approved image scanner. Docker has no project-mandated numeric minimum. Use an empty working directory and dedicated daemon where the two image tags and wrapper container names are available. Build-time access to public dependencies is required. All runtime checks use offline containers. Keep private evidence outside shared logs; no application credentials are needed.

### 1. Cheap host and container preflight (no IDF source required)

```bash
set -euo pipefail
umask 077
work=$(mktemp -d)
cd "$work"
mkdir evidence
setfacl -m u:10001:rwx "evidence"
setfacl -d -m "u:$(id -u):rwx,u:10001:rwx" evidence
test "$(uname -s)/$(uname -m)" = Linux/x86_64
case "$(docker info --format '{{.OSType}}/{{.Architecture}}')" in
  linux/x86_64|linux/amd64) ;;
  *) echo 'Native Linux AMD64 daemon required' >&2; exit 1 ;;
esac
test "$(docker info --format '{{.CgroupVersion}}')" = 2
{
  uname -srm
  cat /etc/os-release
  docker version
  docker buildx version
  docker info --format '{{.CgroupVersion}} {{.CgroupDriver}} {{json .SecurityOptions}}'
  df -h .
  docker system df
} | tee evidence/host.txt
limits=(--network none --memory 4g --memory-swap 4g --cpus 2 --pids-limit 128
        --tmpfs /tmp:rw,nosuid,nodev,size=512m,mode=1777)
docker pull --platform linux/amd64 python:3.12.13-slim-bookworm
docker run --rm --pull=never "${limits[@]}" --user 10001:10001 \
  python:3.12.13-slim-bookworm sh -ec '
    test "$(id -u)" = 10001
    cd /sys/fs/cgroup
    test "$(cat memory.max)" = 4294967296
    test "$(cat memory.swap.max)" = 0
    read -r quota period < cpu.max
    test "$quota" -eq "$((2 * period))"
    test "$(cat pids.max)" = 128
    test "$(ls /sys/class/net)" = lo
    echo effective_limits=passed
    id -u; cat /proc/sys/user/max_user_namespaces
    if unshare --user --pid --net --fork true; then echo namespace_probe=allowed
    else rc=$?; echo namespace_probe_exit=$rc; fi
  ' 2>&1 | tee evidence/namespace-preflight.txt
```

Record runner image/version and available Docker storage as well as working-directory space if the daemon uses another filesystem. Confirm `name=seccomp,profile=builtin` (or the documented equivalent for that engine) and enabled filtering. A refused namespace probe is a provider-specific warning; it exercises one syscall path. A missing `unshare` is inconclusive. Only the actual image can attest Chromium's selected sandbox. If the operator cannot supply ordinary Docker, native AMD64, or the prescribed limits without changing policy, stop here.

### 2. Verify private input and build the images

Set `ARCHIVE` to the absolute path delivered through the approved private channel. Keep it outside the extracted source. Preserve build output and the resolved base references for this run.

```bash
archive=${ARCHIVE:?Set ARCHIVE to the privately delivered candidate ZIP}
printf '%s  %s\n' 873018bc01048785562d7b06539d91f1bc659e6b17dfeee813dc71b5b4f3f5c6 "$archive" | sha256sum -c - | tee evidence/archive.txt
mkdir source
(umask 022 && unzip -q "$archive" -d source)
cd source
test "$(wc -l < SHA256SUMS)" -eq 129
sha256sum -c SHA256SUMS > ../evidence/manifest.txt
mv ../evidence ./evidence
for target in production verification; do
  docker build --progress=plain --platform linux/amd64 --target "$target" \
    -t "idf:$target" . 2>&1 | tee "evidence/build-$target.log"
done
image_record() {
  docker image inspect idf:production idf:verification \
    --format '{{.Id}} {{.Os}}/{{.Architecture}} {{.Config.User}} {{.Size}}'
}
image_record | tee evidence/images-before.txt
```

### 3. Prove effective isolation on both images

The following check uses the image's own user. Docker's recorded network mode and the interfaces visible to that user must agree. Preserve the log on assertion failure.

```bash
for target in production verification; do
  cid=$(docker create "${limits[@]}" -v "$PWD/evidence:/evidence" \
    "idf:$target" sh -ec '
      test "$(id -u)" = 10001
      cd /sys/fs/cgroup
      test "$(cat memory.max)" = 4294967296
      test "$(cat memory.swap.max)" = 0
      read -r quota period < cpu.max
      test "$quota" -eq "$((2 * period))"
      test "$(cat pids.max)" = 128
      test "$(ls /sys/class/net)" = lo
      grep -Eq "^Seccomp:[[:space:]]+2$" /proc/self/status
      awk '\''$2 == "/tmp" && $3 == "tmpfs" {print; seen=1} END {exit !seen}'\'' /proc/mounts
      touch "/evidence/$1-uid-write"
      id -u; cat memory.max memory.swap.max cpu.max pids.max; ls /sys/class/net
    ' sh "$target")
  (
    trap 'docker rm -f "$cid" >/dev/null' EXIT
    test "$(docker inspect -f '{{.HostConfig.NetworkMode}}' "$cid")" = none
    docker inspect -f '{{.HostConfig.NetworkMode}} {{json .HostConfig.Tmpfs}}' "$cid"
    docker start -a "$cid"
    test "$(docker inspect -f '{{.State.ExitCode}} {{.State.OOMKilled}}' "$cid")" = '0 false'
  ) > "evidence/$target-isolation.txt" 2>&1
  cat "evidence/$target-isolation.txt"
done
```

### 4. Run the five candidate gates, retain the first failure

```bash
run_gate() {
  local target=$1 mode=$2 rc=0
  bash scripts/run_linux_validation.sh "$target" "$mode" \
    >"evidence/$mode-wrapper.log" 2>&1 || rc=$?
  printf '%s %s %s\n' "$target" "$mode" "$rc" | tee -a evidence/results.txt
  return "$rc"
}
for check in 'production smoke' 'verification cohort-a'; do
  read -r target mode <<< "$check"
  if ! run_gate "$target" "$mode"; then
    # Preserve the first failure and record sandbox diagnostics separately.
    run_gate production sandbox || true
    exit 1
  fi
done
run_gate production sandbox
run_gate verification cohort-b
run_gate verification tests
image_record > evidence/images-after.txt
cmp evidence/images-before.txt evidence/images-after.txt
```

On failure, preserve the evidence directory before the runner expires. If smoke or cohort A fails, the commands collect the sandbox result once on the same images and exit with failure. Report remaining steps as untested. Each wrapper retains its original 15-minute outer deadline.

| Gate | Evidence to accept |
|---|---|
| Image identity and containment | Both builds succeed as linux/amd64. Both isolation checks pass. Inspect the tmpfs record for 512 MiB, mode 1777, nosuid and nodev; evidence writes belong to UID 10001. |
| Smoke | Real offline parser/navigation, malformed PDF rejection, brokered browser, English OCR, Arabic engine/data and cached embeddings all pass. |
| Chromium | Production `sandbox.log` records the browser version and four true fields: layer 1 (Namespace or SUID), PID namespace, network namespace, seccomp-BPF. |
| Reliability | Both cohort JSON files show 20/20 successful attempts, healthy capacity, confirmed cleanup and zero surviving new browser processes. |
| Regression and evidence | Full Linux pytest exits zero including the corrected OCR and shell fixtures. Record counts and justify skips. Required skips, OOM kills, missing evidence, cleanup failures or unresolved critical scan findings block acceptance. Review each wrapper log, metrics JSON, container exit/OOM record and package/model inventory. |

Before releasing a successful runner, retain the dated vulnerability report and SBOM for the tested production ID using an approved scanner. For example, with preapproved Trivy on the host and its DB available, run the following. Host scanning and private export are separate from the offline container tests. Budget space for the export. On an ephemeral runner, a digest record alone cannot recover an unpublished image.

```bash
production_id=$(docker image inspect -f '{{.Id}}' idf:production)
trivy --version > evidence/scanner.txt
date -u > evidence/scan-time.txt
trivy image --image-src docker --format cyclonedx -o evidence/production.cdx.json "$production_id"
trivy image --image-src docker --scanners vuln --format json -o evidence/production-vulns.json "$production_id"
docker image save -o ../idf-production.tar idf:production
(cd .. && sha256sum idf-production.tar) > evidence/image-transfer.sha256
```

Return the sanitized evidence and, on success, the checksummed image tar through the approved private channel before teardown. Review scan results and record operator acceptance against the exact image ID. No registry publication is part of the trial.

## Decision before staging

**Next owner action:** designate an existing disposable native Linux/AMD64 host or existing private runner workflow, its operator and the private evidence destination. Supply only the non-secret host/workflow identifier and access route. If none exists, a capped VPS trial needs separate spending approval. A runner that fails sandbox attestation under the required defaults is disqualified for this candidate even if all resource checks pass.

After a successful gate, obtain separate approval to publish the tested image and verify the pulled registry digest against its config ID. Staging also requires a separate Render image-backed Web Service, Static Site with matching frontend source, exact HTTPS origins and isolated Supabase with authorized background-worker access before backend startup. Staging health, authenticated search, matching Preview/Open/Download bytes and shutdown still require the running service. **IDF 2.1 has not been deployed.** [Render audit](render-existing-service-audit-2026-12-22.md) · [Staging runbook](../RENDER.md)
