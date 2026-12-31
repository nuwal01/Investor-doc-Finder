# Chromium reliability investigation — 14–15 December 2026

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

## Release review — 22 December 2026

Windows full browser acceptance passed 62 cases, and the real Windows broker capability probe passed. These measurements leave the earlier renderer startup delay and cleanup overrun unexplained.

**Windows acceptance fixture shutdown is fixed for the standard Playwright suite. The intermittent document-renderer launch/cleanup failure remains open.** These two paths start different processes. Neither a Vite fix nor a clean cohort explains the November renderer failure.

## Windows follow-up on 15 December — isolated and overlapping runs

**Renderer acceptance stays open.** A fresh, isolated run of the normal diagnostic test missed its ten-second broker-entry deadline. The original Uvicorn case uses a 15-second deadline and previously also exceeded the five-second cleanup budget. That combination did not recur. The two historical failure markers still lack tracebacks. The Vite fixture fix stands independently.

### Failure captured before deliberate overlap

At 09:25:31 UTC, pytest process 25296 started the isolated normal case. The traceback ends at the test's `asyncio.wait_for(entered.wait(), 10)`. The following times are relative to diagnostic creation.

| Event | Time |
| --- | ---: |
| Python finished starting and assigning the Node worker | 3.178 s |
| Node 19204 began Playwright launch | 4.002 s |
| Chromium 34596 emitted spawn | 4.825 s |
| Test cancelled the render and Python started cleanup | 10.009 s |
| Playwright launch resolved during cleanup | 10.944 s |
| Graceful interval expired and owned termination began | 11.026 s |
| Python confirmed cleanup | 11.143 s |

Worker startup consumed 3.175 s and Playwright launch took 6.943 s. Chromium existed for about 6.12 s before the launch promise resolved. The request never reached context creation or the broker. The ten-second test deadline expired before the default 25-second renderer budget. The timeout came from the test. Pytest exited 1 after writing a complete traceback and JUnit result. Cleanup took 1.135 s, including 23 ms communicating and 88 ms waiting for job exit. Windows membership samples confirm the browser PID and the final job was empty. Termination cut off the Node exit event. The independent Windows exit-code observer was added after this run, so this browser's exact exit code is unknown.

### Controlled comparison

Each row below uses a fresh pytest process for each case. Overlap pairs one test with a separate serial cohort of three fixture renders. The pair test runs two browsers concurrently, giving a maximum of three renderer instances across the two jobs. The next group starts after both jobs empty. Interval comparisons confirm overlap for all 12 foreground renders across nine paired runs.

| Group | Results |
| --- | --- |
| A and D, individual baseline | Normal timed out. Cancellation, two-browser profile isolation and loopback shutdown passed. |
| B, serial baseline | 4/4 passed. Broker entry took 0.801–0.904 s. |
| C and E, two overlap rounds | 6/6 tests and 18/18 background renders passed. |
| F, individual repeats after shutdown | 5/5 passed including normal, pair, loopback, cancellation and injected post-spawn stall. |
| G, final instrumentation | Individual normal and injected stall passed. All three overlap tests and 9/9 background renders passed. |

The matrix totals 19 passed and one failed pytest invocation, plus 31/31 cohort renders. Across 56 render attempts there were 53 matching Node exit events with code 0. Two deliberate stalls reached owned termination with Windows exit code 1. All 56 recorded successful Python cleanup. All 30 runner jobs emptied without an observer stop. The paired tests reached the broker within 2.132 s. The largest observed gap between browsers in the same pair was about 0.532 s, well inside their ten-second rendezvous. The original loopback case passed individually and in each overlap round.

Windows system CPU averaged 27.6% during the failing invocation and available physical memory fell to 1,202 MiB. A passing overlap reached 75% average CPU and 953 MiB free. These system-wide samples cannot resolve subsecond scheduling stalls, paging, file scanning or I/O waits. The first run was unusually slow across two startup stages. A cache effect remains possible. No cache was flushed. Successful launches used the same Chromium installation, private profiles and broker fixtures. The loopback listener uses an ephemeral port. There is no evidence tying the delay to a shared profile, port, navigation, or stale process. Deliberate overlap was unnecessary for this failure and did not reproduce either historical failure. The November launch trace and this trace share a pending launch at cancellation. Their underlying cause and any connection to the earlier two backend failures remain unconfirmed.

The separate G6 regression run used standard pytest capture without the live plugin. All 34 focused cases passed with one warning in 76.73 s. The runner exited 0 in 78.047 s with an empty job. Ruff on the changed Python files and Node syntax validation passed.

### Evidence and repeatability

Local evidence is under `.local/renderer-overlap-2026-12-15/`. The observer used the current bundled Python 3.12.16 with the repository's installed packages because the previous virtual environment launcher referenced a retired runtime. Chrome for Testing 156.0.8078.4 came from the revision 1248 path below. The sandbox login began failing with Windows error 1909 after the first overlap rounds. F and G ran outside that sandbox, so account context also varied across repeats.

* `matrix.csv` records per-render UTC run boundaries, exact child command, workload, CPU, memory, peak membership, PIDs, available exit codes and stage times. Each run directory has `run.json`, `run.log`, `samples.jsonl` and events or cohort stages. See `a1-normal/failures.log` and `a1-normal/results.xml` for the failure.
* The private `matrix.py` observer starts suspended children in separate Windows jobs. It samples membership and host counters every 200 ms and, from C onward, queries exit codes through handles checked for job membership. The `live_trace.py` plugin writes bounded events as they arrive and flushes failure reports at each failed pytest phase. The first serial cohort used the standard per-attempt JSON writer. `summarize.py` builds the CSV. Use fresh labels on replay, for example `python .local/renderer-overlap-2026-12-15/matrix.py r1-normal r2-normal-cohort3 r3-pair-cohort3 r4-entry-cohort3 r5-normal`.
* Individual pytest runs used unbuffered output, full traceback, a 45-second stack dump and a 100-second external ceiling. Cohorts had a 180-second ceiling. The final standalone focused suite used 300 seconds. The application deadlines stayed in force.
* Opt-in events now include observation timestamps, spawn attempt, child errors, first broker request and response size/error count. A–F recorded the attempt when Node returned from spawn. G moved the attempt to the start of the spawn call. The separate successful spawn event always carries the child PID and Node parent PID. The cohort retains the exception class. The normal and pair tests now expose bounded stage traces through pytest capture. The normal test checks ordering, parent identity and response metadata.

For another spontaneous failure, correlate Windows process creation, CPU scheduling, disk and hard-fault timings for the owned PIDs with launch start, spawn, handshake completion and cleanup waits. Capture event-loop scheduling delay and compare against an adjacent successful run under the same account. For the pair test retain both traces and the assertion traceback. Keep raw command lines, environment values, page contents and unrelated process data out of the evidence. No renderer behavior fix follows from this sample.

## Evidence and ownership

### 16 December — final scheduler trace attempt

Reviewed the saved cohort command, process ownership, heartbeat and thread comparison before attempting capture. Windows Performance Recorder 10.0.26100 was installed. Its status showed no active recording. The sandbox token was non-administrative and its privilege listing did not include SeSystemProfilePrivilege. The planned capture was one memory-mode recording around two serial fixture launches with the existing bounded runner, using UTC stage observations, Node and browser PIDs to align kernel events with heartbeat timestamps.

The single current-token command `wpr -start GeneralProfile -start CPU -start DiskIO -instancename IDFFinalWait` returned **0xc5585011**, “Failed to enable the policy to profile system performance.” The conditional two-render cohort therefore never started. A subsequent `wpr -status -instancename IDFFinalWait` reported no recording, and no ETL or new cohort directory existed. No elevation was requested. This was a capture-permission failure before reproduction, not a fast or failed browser run.

The prior same-account pair remains the relevant comparison. Launch took 11.138 versus 0.388 s, including 10.611 versus 0.348 s after spawn. The slow worker serviced 100 heartbeat callbacks. Sampled wait categories occurred in both launches. Available RAM reached 390 MiB, but process fault totals do not identify hard faults. No kernel wait stacks, ready-to-running intervals, context-switch history, hard-fault service times or disk completions were obtained. Dependency waits, scheduling and paging remain unresolved. No Windows renderer or deadline change is justified. Close this Windows-only investigation with an open reliability limitation and proceed to separate Docker/Linux validation. Revisiting Windows attribution would require an independently authorized trace-capable account or diagnostic host and a naturally slow launch.

### 16 December — thread waits and event-loop heartbeat

Two consecutive three-render fixture cohorts ran under the same sandbox account with a single active renderer. Both runners exited 0 with empty jobs, in 21.359 and 6.047 seconds. Chromium launch durations in order were **11.138, 0.388, 0.372, 0.396, 0.315 and 0.290 seconds**. The first Chromium PID 5104 took 10.611 s from spawn notification to Playwright readiness. The following PID 388 took 0.348 s. All six returned the fixture result under the application budget.

**Confirmed.** Node PID 22532 delivered 100 timer callbacks spanning 11.125 s during the slow launch. Its largest adjacent callback gap intersecting launch was 520 ms, versus 337 ms on the next attempt. Node continued servicing its event loop while awaiting Chromium. Continuous main-thread blocking or Node starvation cannot explain the whole wait. A short gap alone cannot discriminate between a busy event loop and dispatch delay.

**Thread evidence.** A separate PowerShell observer read job membership samples and queried the matching Node and Chrome processes through System.Diagnostics.Process.Threads. It retained thread ID, sampled state and Windows wait reason. During launch it obtained 40 Node and 37 browser-root snapshots in the slow case, one each in the adjacent fast case. Slow Chrome thread observations included 150 EventPairLow waits, 121 UserRequest waits, 30 Executive waits and nine Running observations. The fast snapshot also contained UserRequest and EventPairLow. These counts include repeated observations of threads. They identify neither a unique waited-on object nor the responsible thread. Exact context switches, ready-to-running delay and call stacks require a scheduler trace. No kernel trace session was started.

**Possible contributor.** Across 53 post-spawn browser samples available RAM ranged from 390 to 1,666 MiB. The browser accumulated 2.516 CPU seconds, its working set grew from 2.0 to 63.7 MiB and its cumulative fault count rose from 535 to 20,306. Process read bytes rose from 50,743 to 699,627 and write bytes from zero to 396,090. These counters include non-disk I/O and soft faults. A separate host-wide PhysicalDisk latency sample returned 0.94 ms/transfer. It cannot establish file latency during the stall. Memory pressure, paging, file scanning and dispatch delays remain unassigned. Antivirus attribution is unknown.

**Method and commands.** From the repository root use the bundled Python 3.12.16 executable with `.local/wait-2026-12-16/matrix.py first-cohort3 repeat-cohort3` (fresh labels for replay), then run `.local/wait-2026-12-16/compare.py` on the saved captures. Each run.json contains the exact expanded child command. The diagnostic plugin supplied Node with `--require .local/wait-2026-12-16/beat.cjs` using its absolute path. The unreferenced 100 ms timer buffered up to 256 monotonic timestamps and wrote once at process exit. Python sampled process counters at about 200 ms. The separate thread observer polled at 150 ms plus query time. Instrumentation overhead was not independently calibrated. The storage probe was `Get-Counter '\PhysicalDisk(_Total)\Avg. Disk sec/Transfer'`. Historical captures remain in their original directories.

**Decision.** The pending Chromium handshake with a responsive Node event loop is strongly supported. The specific Chromium dependency remains unknown. The next discriminating measurement is an authorized, short Windows scheduler trace with ready-thread, context-switch and wait stacks plus hard-fault and disk completion events, filtered in analysis to the owned process tree. Use a controlled Windows environment if those tracing rights or privacy constraints prevent collection here. The Security log metadata probe `Get-WinEvent -ListLog Security -ErrorAction Stop` returned UnauthorizedAccessException. The trigger of the separate 1909 lockout remains unknown. Renderer reliability and production acceptance stay open.

### Subsequent Windows startup counter experiment, 15 December

The first sandbox fixture render nearly missed the broker deadline. Chromium launch took 8.609 s. The broker received its first request at 9.652 s and returned HTML at 10.522 s. The next three launches in the same Python process took 0.415, 0.394 and 0.356 s. All four used fresh browsers. This first-observed sample has unknown filesystem cache state.

| First sandbox attempt | Measurement |
| --- | --- |
| Runner start to first render event, including Python startup and imports | 0.623 s |
| Python starts and contains Node worker | 0.066 s |
| Playwright import | 0.295 s |
| Spawn attempt to spawn notification | 0.992 s |
| Spawn notification to Playwright readiness | 7.606 s |
| Page ready, first broker request, successful response from render start | 9.630, 9.652, 10.522 s |

**Strongly supported observation.** Between 10:13:35.689 and 10:13:39.312 UTC the independent observer continued sampling. All six owned processes accumulated zero measurable CPU time across these 3.62 s. Chromium PID 29928 stayed at 1.125 CPU seconds, 8.36 MiB working set and 2,475 total faults with unchanged read/write byte counters. System CPU averaged 20.9% over the interval with 1,747–1,962 MiB available at the endpoints. This places a measurable stall after OS spawn and before browser readiness. In this occurrence the Node worker started promptly. A dependency wait or scheduling delay is plausible. The counters cannot distinguish a blocked thread from a runnable thread awaiting dispatch, resolve hard versus soft faults, or measure outstanding storage latency. Endpoint protection involvement remains unresolved.

**Environment comparison.** The same bundled Python 3.12.16, Node 24.24 and repo-local revision 1248 Chromium ran with the fixture-only broker, private profiles and Windows jobs. The normal host-account cohort had four successful launches in 0.215–0.416 s. Three sandbox launches with TEMP and TMP redirected to a private workspace directory took 0.282–0.462 s. The paired Uvicorn and serial cohort produced four successful renders or expected cancellations. Uvicorn reached the broker in 1.660 s in the first sandbox test, 1.461 s in the paired run and 0.806 s under the host account. Host measurements started after the initial sandbox cohort and overlapped some later sandbox runs. Account, run order, concurrent work and cache state are confounded. No account-specific performance conclusion follows.

**Confirmed infrastructure failure.** After successfully starting the sandbox matrix, a subsequent request to start a shell failed in the execution host's CreateProcessWithLogonW call with 1909 (0x775), ERROR_ACCOUNT_LOCKED_OUT. Windows refused a new logon for the referenced account. The existing matrix completed. This gives no evidence of a renderer launch or cleanup failure attributable to the lockout. Determining the lockout trigger would require an authorized security-event reader or the account administrator to correlate audit records. [Windows error reference](https://learn.microsoft.com/en-us/windows/win32/debug/system-error-codes--1700-3999-)

**Decision.** Keep the ten-second test-only deadline for observing broker entry. A successful response may arrive later. The renderer has its own 25-second default budget and the Uvicorn test waits 15 seconds for entry. The original Uvicorn cleanup overrun and the historical overlapping failures remain unresolved. For the next same-account first launch, collect thread wait reasons and CPU dispatch times for the owned processes during a counter plateau, together with an independent event-loop heartbeat and disk latency. Acquire broader tracing permissions separately if needed.

All seven invocations exited 0 with empty jobs. Fourteen sequential cohort renders succeeded and three Uvicorn lifecycle tests passed. Private evidence under `.local/renderer-startup-followup/` includes the adapted `matrix.py`, copied `live_trace.py`, and per-run command, UTC boundaries, trace, 200 ms process samples, exit status and remaining membership. The matrix arguments were `first-cohort4 app-entry overlap-entry-cohort3 temp-cohort3` in the sandbox and `host-cohort4 hostapp-entry` on the host. Peak CPU, faults and byte counts alone cannot attribute the earlier December timeout retrospectively.

The November loopback Uvicorn shutdown test waited 15 seconds for the first broker request. Its trace reached Chromium launch after about 1.13 seconds and never recorded launch completion before cancellation. Cleanup then exceeded five seconds. An unchanged rerun passed. The December 12 UI suite instead completed all 50 test bodies and needed manual fixture-server shutdown. [Original renderer investigation](runtime-diagnostics-2026-11-24.md) · [December 12 UI run](supabase-findings-assessment-2026-12-12.md)

* **Document rendering.** Python takes a bounded browser slot, creates a private directory, and launches Node. On Windows the first thread starts suspended until assignment to a kill-on-close Job Object. Node imports Playwright, resolves Chromium, launches it, creates a context and page, and brokers allowed HTTP through Python. Context closure closes the page. Node awaits browser closure before emitting the result. Python joins the worker, cancels outstanding broker replies, terminates remaining job members and checks exit before removing the private directory and releasing capacity. Cancellation cleanup is shielded. The existing one-second graceful slice, five-second cleanup budget and fail-closed capacity check still apply. The Uvicorn loopback server in the shutdown test belongs to that test.
* **Browser acceptance.** Playwright workers own the UI browser and per-test contexts/pages. The runner separately owns the Vite listener on loopback port 4173. The old web-server plugin launched a shell command, then used Playwright's Windows process-tree termination path. An owned baseline run got HTTP 200 after 1.99 seconds, passed signup/recovery in 5.2 seconds, and logged “Terminating the WebServer” without completing teardown. Four job members remained at the observer cutoff. Repeating the installed library's `taskkill /pid … /T /F` operation on a disposable child returned 1, “Access denied”, in 0.11 seconds and left the child alive. The library ignores this command's status and waits for the server process to exit. The observer terminated only its own job and confirmed it empty.

**Fix.** Playwright global setup now obtains Vite's server object directly and awaits its bind. It returns an awaited close operation for teardown, and closes a partially initialized server on bind failure. This removes the shell, npm and Windows tree-kill dependency from fixture ownership. The normal suite uses a fixed loopback port, refuses collisions and uses fixture Auth values with environment-file loading disabled. The repository's readiness adapter now uses this entry point. The former test-only `IDF_TEST_WEB_COMMAND` override no longer selects the server.

**Renderer diagnostics.** An opt-in Node spawn observer filters for the Playwright-resolved executable, records its PID when Node emits the actual spawn event, then records exit status. The Python collector admits bounded numeric fields. Launch options, URLs, profile contents and browser stderr are excluded. An intermediate instrumentation run showed the Node diagnostics-channel notification precedes assignment of the child PID. Moving PID capture to the child spawn event produced matched spawn/exit records. The cohort records duration and cleanup confirmation and stops if cleanup is uncertain. On Windows it leaves the Linux process census null. [Node diagnostic events](https://nodejs.org/docs/latest-v24.x/api/diagnostics_channel.html)

## Windows validation

Windows 11 x64 build 26200, Python 3.12.16, Node 24.24.0, Playwright 1.64.0. The installed executable was `.local/readiness-browsers/chromium-1248/chrome-win64/chrome.exe`, Chrome for Testing 156.0.8078.4. Inputs were local fixtures with live Auth/discovery disabled. The observer recorded elapsed time, exit code, sampled member PIDs and final active membership in a private Windows job. Peak member counts measure process usage. They do not measure CPU or memory saturation. Prior runs and evidence files were preserved.

| Run | Outcome and wall time | Exit and owned processes |
| --- | --- | --- |
| Baseline focused renderer/lifecycle suite | 32 passed, 93.67 s | 0, empty job |
| Baseline sequential renders | 3/3, 6.69 s | 0, empty job |
| Baseline UI fixture | Test body passed, teardown stalled, 35.41 s | Observer-enforced exit 1, four members before intervention, zero afterward |
| New fixture, three independent one-case UI runners | Passed in 5.48, 7.03 and 11.17 s | Each exited 0 with an empty job |
| Full UI suite | 50/50 desktop/mobile, 188.95 s | 0, peak 17 job members, zero at exit, no manual shutdown |
| Occupied port then two consecutive binds/closes | Fixture regression passed, 1.62 s. The sentinel still answered after rejected setup. | 0, empty job |
| Final focused suite | 34 passed, 101.30 s. Includes simultaneous launches/private profiles, startup cancellation, task exceptions after page creation, forced close, post-spawn stall and synthetic cleanup timeouts. | 0, peak 23 members, zero at exit |
| Two final sequential cohorts | 8/8 in 26.12 s and 8/8 in 25.83 s | Both exited 0, empty jobs. All 16 recorded Chromium PIDs had a matching exit code 0. |
| November's exact Uvicorn/browser case alone | 3/3, 13.61, 10.05 and 6.09 s | Each exited 0, empty job |
| Intermediate backend run under overlapping load | Two failures appeared before the observer stopped the run at 680.80 s. Its terse output ended before pytest printed tracebacks. Collection order points to the normal diagnostic case and the first simultaneous-browser case. Both passed in the focused suite. | Forced exit 1, zero job members after containment. Cause of these failures is unconfirmed. |

Private evidence under `.local/chromium-2026-12-14/` includes the measurement harness, per-run JSON/logs, focused JUnit results and per-attempt stage traces. For example, the post-spawn injected stall took 6.665 seconds in the focused suite and checked that the specific Chromium PID was gone. Injection exercises cancellation of a real browser before its handle is returned. It does not reproduce the spontaneous launch stall.

**Interpretation.** Repeated real launches establish that the executable exists and can initialize. The port collision test isolates listener ownership. Simultaneous renders use distinct profiles, preserve a foreign sentinel directory and close before releasing capacity. Successful UI cases exercise repeated context creation and closure within worker browsers. Earlier failures preceded navigation. No trace attributes the November stall to path selection, profile sharing, stale processes, application HTTP, a port conflict or resource exhaustion. The mixed-load failures leave contention plausible. Preserve the next failing trace, particularly OS spawn versus launch completion, process exit and the individual cleanup waits.

## Reproduction and Linux gate

The final isolated backend run exited 0 in 222.34 seconds with 397 passes, seven skips and one Starlette test-client deprecation warning. The skips cover live Auth, live discovery and three POSIX-only tests. See `.local/chromium-2026-12-14/isolated-final.xml`. This run did not collect a separate end-of-run process census. Ruff, TypeScript and the frontend production build also passed.

Use the repository Python environment with `IDF_BROWSER_RUNTIME_TESTS=1`, installed local Chromium via `PLAYWRIGHT_BROWSERS_PATH`, live flags disabled and empty provider credentials. From the repository root run these checks separately when port 4173 is available:

```text
python -m pytest tests/test_browser_lifecycle.py tests/test_browser_diagnostics.py tests/test_rendering_ocr.py tests/test_batch4_acceptance.py::test_loopback_uvicorn_graceful_shutdown_with_active_work[browser] tests/test_runtime_controls.py::test_busy_real_browser_timeout_cancel_and_concurrency_cleanup
python -m scripts.check_browser_startup_cohort --count 8 --output .local/new-browser-cohort.json
node --experimental-strip-types --test web/fixture-server.test.mjs
node web/node_modules/playwright/cli.js test --config web/playwright.config.ts
```

**Linux/container execution remains unverified.** Windows had no Docker CLI on PATH. The sandbox WSL query failed at logon. A read-only host listing succeeded but did not confirm a running default WSL2 distribution, so the probe did not start one or test its socket. The December 10 missing socket is historical. Static review confirmed the Dockerfile pins Node 24, installs Chromium, uses a non-root user and tini. The renderer requests the Chromium sandbox on Linux. Python uses POSIX process-group termination and session monitoring there; Windows Job evidence cannot establish descendant reaping on Linux.

On an authorized disposable Linux host with Docker, prepare a writable `evidence/` for container UID 10001, then run the existing local validation sequence:

```sh
docker build --target production -t idf:production .
docker build --target verification -t idf:verification .
bash scripts/run_linux_validation.sh production smoke
bash scripts/run_linux_validation.sh production sandbox
bash scripts/run_linux_validation.sh verification cohort-a
bash scripts/run_linux_validation.sh verification cohort-b
bash scripts/run_linux_validation.sh verification tests
```

The wrapper enforces cgroup, PID, time and network bounds and cleans by the owned container ID. Linux sandbox status, repeated container startup and orphan checks remain release gates. Overall IDF production acceptance remains open.
