# Dependency security remediation — 16 November 2026

> Historical evaluation. Results, commands and access assumptions apply to the dated run. See [current IDF 2.1 status](../IDF-2.1-STATUS.md).

Local remediation of GHSA-mf5v-w3w3-f6cg and GHSA-mmhr-3c5m-f64f. Historical November 15 audit findings remain preserved. Credential rotation is still unconfirmed: **Phase 1 remains BLOCKED — OWNER ACTION REQUIRED**. Krishana remains unverified / `source_unavailable`; no OCR or financial verification behavior changed.

## Dependency paths and reachability

IDF directly pins FastAPI **0.143.0**, which requires `opentelemetry-api>=1.44.0`, and BeautifulSoup **4.15.0**, which requires `soupsieve>=1.6.1`. Neither affected package needs to become a new direct application dependency. The existing `[tool.uv].constraint-dependencies` approach now adds security floors `opentelemetry-api>=1.45.2` and `soupsieve>=4.0` alongside the previous certifi/Filelock/Pillow floors.

The [OpenTelemetry maintainer advisory](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-mf5v-w3w3-f6cg) identifies CPU exhaustion in malformed trace-context extraction, involving a long whitespace suffix and embedded newline. The patch rejects oversized input before matching. Installed FastAPI's telemetry code calls `propagate.extract(Headers(scope=scope))` when tracing is configured. IDF creates a plain FastAPI application and configures no tracing provider, MCP integration or JSON trace carrier. Its lock contains no tracing SDK/exporter. Thus the specific exploitable application path is **not demonstrated in the inspected configuration**; future external instrumentation may change that. Conforming HTTP headers exclude embedded newlines, but that is not a defense for arbitrary JSON carriers. The dependency is patched regardless.

IDF **does** pass untrusted fetched HTML through BeautifulSoup and SoupSieve in `src/tools/inspector.py` and `src/tools/publisher_identity.py`. All current selectors are fixed simple tag/attribute selectors, with no descendant combinators or attacker-supplied CSS. The [SoupSieve advisory](https://github.com/facelessuser/soupsieve/security/advisories/GHSA-mmhr-3c5m-f64f) therefore does not establish a reachable instance of its particular selector pattern in IDF. The installed package was affected, and the update retains default relation caching; no `NOCACHE` opt-out or suppression was introduced.

Selected versions: **OpenTelemetry API 1.45.2** and **SoupSieve 4.1.1**. The latter contains the required 4.0 fix plus subsequent selector correctness/performance corrections. Both satisfy their parents and Python 3.12. [SoupSieve's changelog](https://facelessuser.github.io/soupsieve/about/changelog/) describes the major-version changes: top-level CSS selection excludes template contents, and iframe contents no longer form an independent selector document. IDF's inspector already removes templates before text/link extraction; publisher claims now explicitly have a regression against template-only identity. No application selector was changed to restore hidden-template claims. Existing parsing/official-source behavior is checked by focused and complete suites.

## Changes and evidence identity

- `pyproject.toml`: two additional transitive security constraints.
- `uv.lock`: exactly two package version changes, **1.45.1 → 1.45.2** and **3.0.3 → 4.1.1**. All other package versions and direct pins remain unchanged; 64 resolved entries include the application.
- `tests/test_dependency_security.py`: three offline regression cases covering malformed/oversized traceparent rejection plus valid input, adversarial nested descendant selection plus valid links, and template-only versus real publisher identity. CPU-sensitive cases run in a child with a **10-second outer deadline** and **one-second measured operation CPU bound**, so a vulnerable package cannot hang pytest. These test-only guards do not change production deadlines.
- Updated VERIFICATION, TODO, DECISIONS, the deployment evaluation and acceptance roadmap. No application code, frontend/npm manifest, production configuration, credential or installed OS security setting changed.

Ignored evidence: `.local/security-remediation-2026-11-16/`, including original pyproject/lock copies, resolver/install/check/export/audit/test logs and raw package-only audit JSON. The existing Python adapter is **3.12.14**, importing the project packages in `.venv/Lib/site-packages`. All **63** development-inclusive audited pins were compared with installed versions and the new lock: **zero mismatches**. Existing Batch 1 patches remain intact.

`uv` was absent from PATH and the available runtime. Project-version **uv 0.11.23** was installed only into the ignored evidence tools directory using existing pip tooling. Only the two requested packages were then replaced in the actual project package directory, using `--no-deps`; no unrelated upgrade or global tool install occurred.

## Commands and results

Commands below run from the project root. `P = .local/batch4a-python/Scripts/python.exe`, `E = .local/security-remediation-2026-11-16`, `U = E/tools/bin/uv.exe`. Logs use the corresponding names in E.

```text
P -m pip install --disable-pip-version-check --no-input --target E/tools uv==0.11.23
U lock --python P --upgrade-package opentelemetry-api==1.45.2 --upgrade-package soupsieve==4.1.1 --cache-dir E/uv-cache
U pip install --python P --target .venv/Lib/site-packages --no-deps --upgrade opentelemetry-api==1.45.2 soupsieve==4.1.1 --cache-dir E/uv-cache
U lock --check --offline --python P --cache-dir E/uv-cache
U pip check --python E/check-python/Scripts/python.exe --cache-dir E/uv-cache
U export --frozen --no-dev --extra embeddings --no-hashes --output-file E/runtime.txt
U export --frozen --extra embeddings --no-hashes --output-file E/dev.txt
P -m pip_audit --no-deps --disable-pip --strict --progress-spinner off --timeout 20 --cache-dir E/audit-cache -r E/runtime.txt -f json -o E/runtime-audit.json
P -m pip_audit --no-deps --disable-pip --strict --progress-spinner off --timeout 20 --cache-dir E/audit-cache -r E/dev.txt -f json -o E/dev-audit.json
P -X utf8 -m pytest tests/test_dependency_security.py tests/test_tools.py tests/test_international.py tests/test_api.py -q -rs --tb=short
P -X utf8 -m pytest tests -q -rs --tb=long --durations=15 -o faulthandler_timeout=120 --junitxml=E/full.xml
P -m ruff check .
```

Tool provisioning and audit commands set process-local `PYTHONPATH=.local/readiness-tools`; test runs do not inherit that tool path. Pytest explicitly uses `IDF_RUN_LIVE_TESTS=0`, `IDF_RUN_LIVE_AUTH=0`, `IDF_BROWSER_RUNTIME_TESTS=1`, and `PLAYWRIGHT_BROWSERS_PATH` pointing to existing `.local/readiness-browsers`. Approved outside-sandbox execution permits local asyncio sockets and owned workers. No live-provider request or hosted write ran.

| Check | Result |
| --- | --- |
| Targeted lock/install | Passed; only two package versions changed. |
| `uv lock --check` | Passed offline; 64 resolved entries. |
| Corrected `uv pip check` | **63 installed packages checked; all compatible**. |
| Runtime audit, embeddings included | **56 dependencies, 0 vulnerabilities, 0 skipped; exit 0**. |
| Development-inclusive audit | **63 dependencies, 0 vulnerabilities, 0 skipped; exit 0**. |
| Focused regressions | **69 passed, 0 failed, 1 deliberate hosted-auth skip**, one existing Starlette/httpx warning, **41.72 s**. |
| Complete backend | **378 passed, 0 failed, 4 deliberate skips**, one existing Starlette/httpx warning, **315.68 s**, exit 0. Three paid-provider cases and one hosted Auth/RLS case skipped. No pytest retries. |
| Ruff | `P -m ruff check .`: **All checks passed**, exit 0. Earlier new-test-file-only Ruff also passed. |

**R11 local dependency remediation is CLOSED with the above Windows evidence.** The future Linux/image/OS/browser scan remains pending. This closes neither R01 nor Phase 1. The three new regressions passed in the focused and complete suites; the full suite also preserves official-page extraction, parser, redirect, SSRF, cancellation and verification behavior. This is bounded fixture evidence, not a universal HTML-processing latency guarantee or hosted acceptance.

Both pip-audit runs warn that an unhashed export was supplied with `--no-deps`; every dependency is pinned and matched against the hashed lock, with zero skipped packages. This advisory query is not a Linux image scan or proof of absence of unknown vulnerabilities. npm files were unchanged, so npm audits and frontend builds were not repeated.

Preparation failures/limitations are retained: broad ignored-directory discovery encountered inaccessible old audit-cache folders; a first FastAPI source lookup used a nonexistent single-file module before locating its telemetry package. The initial `uv pip check` on the adapter reported **zero packages** and is expressly **not acceptance evidence**: uv does not enumerate its `.pth` package directory. A dedicated ignored checker launcher instead uses a junction to the actual existing `.venv/Lib/site-packages`, without modifying the original launcher or packages. Its first invocation could not initialize the default user cache; the explicit workspace cache fixed that. The final check inspected all 63 actual packages. No failed test was discarded or timeout raised.

Historical exposed credentials still require owner-confirmed revocation/replacement and sanitized integration validation. Hosted Auth/privacy/email, isolated restore, operational and Linux/Render evidence remain outstanding. Nothing staged, committed, pushed, dispatched or deployed; no production settings/database or credential changes.
