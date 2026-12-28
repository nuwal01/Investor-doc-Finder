#!/usr/bin/env bash
# Invoked only on an authorized disposable Linux runner. No host installations.
set -euo pipefail
target=${1:?target required}
mode=${2:?mode required}
case "$target:$mode" in production:smoke|production:sandbox|verification:cohort-a|verification:cohort-b|verification:tests) ;; *) exit 2 ;; esac
name="idf-validation-$mode"
# Cleanup must use Docker's ID file, never a name that could already belong to
# another run. A failed create/name collision must not remove that container.
cid_directory=$(mktemp -d "$PWD/evidence/$mode-cid.XXXXXX")
cid_file="$cid_directory/id"
cleanup() {
  status=$?
  cleanup_failed=0
  if [[ -s "$cid_file" ]]; then
    container_id=$(cat "$cid_file")
    if [[ "$container_id" =~ ^[a-f0-9]{64}$ ]]; then
      docker inspect "$container_id" --format "{{.State.ExitCode}} {{.State.OOMKilled}} {{.HostConfig.Memory}} {{.HostConfig.NanoCpus}} {{.HostConfig.PidsLimit}}" > "evidence/$mode-container.txt" 2>/dev/null || cleanup_failed=1
      docker rm -f "$container_id" >/dev/null 2>&1 || cleanup_failed=1
    else
      cleanup_failed=1
    fi
  fi
  if (( cleanup_failed )); then
    printf 'Owned container inspection/cleanup failed; ID evidence retained.\n' >&2
    if (( status == 0 )); then status=1; fi
    exit "$status"
  fi
  rm -f -- "$cid_file"
  rmdir -- "$cid_directory"
  exit "$status"
}
trap cleanup EXIT
# Keep Docker default seccomp/security policy; no privileged or sandbox bypass.
timeout --signal=TERM --kill-after=15s 15m docker run --name "$name" --cidfile "$cid_file" \
  --network none --memory 4g --memory-swap 4g --cpus 2 --pids-limit 128 \
  --tmpfs /tmp:rw,nosuid,nodev,size=512m,mode=1777 \
  -e PYTHONPATH=/app -e IDF_BROWSER_RUNTIME_TESTS=1 -e IDF_RUN_LIVE_TESTS=0 -e IDF_RUN_LIVE_AUTH=0 \
  -v "$PWD/evidence:/evidence" \
  -v "$PWD/scripts/check_linux_runtime.py:/validation/check_linux_runtime.py:ro" \
  -v "$PWD/scripts/check_linux_sandbox.py:/validation/check_linux_sandbox.py:ro" \
  -v "$PWD/scripts/check_browser_startup_cohort.py:/app/scripts/check_browser_startup_cohort.py:ro" \
  "idf:$target" /app/.venv/bin/python /validation/check_linux_runtime.py "$mode"
