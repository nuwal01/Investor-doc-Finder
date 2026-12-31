# Local setup and verification

> **2.1 preview update.** [Clerk session and database flow](architecture/IDF-2.1-AUTH-ARCHITECTURE.md) and [rollout instructions](implementation/IDF-2.1-CLERK-MIGRATION-PLAN.md) supersede legacy Supabase login and deployment examples below. Leave the production domain unchanged.

## Signing in locally

Use `http://127.0.0.1:5173` consistently. Switching to localhost, another port or another browser changes browser storage. Match `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY` to the API's `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY`. Restart Vite after edits. Leave `VITE_API_URL` empty for the local proxy. Never copy a server secret into Vite.

For an existing account use Sign in. Repeating signup cannot change its password. If credentials are rejected, check the address and password manager entry. Only the account owner should request recovery. Open the newest link and choose a new password only in the recovery dialog. A query marker alone grants no rights. See [Auth checks](../supabase/README.md#auth-diagnostics).

Start with the [IDF 2.1 status](IDF-2.1-STATUS.md). This guide uses Windows PowerShell from the root of the repository. See [Render staging](RENDER.md) for the separate hosted build and [API](API.md) for request and error behavior.

**Before starting an API**, check the destination of any existing private settings. A configured process starts a database-writing review worker even without search traffic. Use a clean checkout with empty credentials for UI and fixture checks, or an explicitly authorized isolated database. Keep provider and account credentials in private storage.

## Windows setup

Use Python 3.12 or 3.13, Node.js 22.12+ (Node 24 was tested), npm, and [uv](https://docs.astral.sh/uv/). Python 3.12 is selected by `.python-version`. Dependencies are pinned in `pyproject.toml`, `uv.lock`, and the npm lockfiles. In PowerShell from the repository root:

```powershell
uv sync --frozen --group dev --extra embeddings
npm.cmd --prefix web ci --include=dev
npm.cmd --prefix web exec -- playwright install chromium
npm.cmd --prefix tests/db ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path web/.env)) { Copy-Item web/.env.example web/.env }
```

The local dynamic-page discovery fallback uses Node and the pinned `@playwright/test` package in `web/node_modules` at API runtime. Keep the web development dependencies installed even when only running FastAPI. Both the fallback and browser tests launch `channel: 'chromium'`, which requires the full Chromium binary; a headless-shell-only installation is insufficient. Static-page discovery still works without this runtime, but JavaScript-only report listings can remain unresolved.

Install Chromium as the Windows account that starts the API. Playwright normally stores it in `%USERPROFILE%\AppData\Local\ms-playwright`. If using `PLAYWRIGHT_BROWSERS_PATH`, set the same directory during installation and in the shell that starts both servers. Re-run the install command after changing the pinned Playwright version. An "Executable doesn't exist" error means the matching browser is absent or inaccessible to that account. See [Playwright browser installation](https://playwright.dev/docs/browsers). Once both servers are running, `node scripts/check_browser_startup.mjs` checks that Chromium can launch and load the workspace.

The install commands can download packages and browser binaries. The release build used Node 24.16.0. Keep local settings in the ignored files created above. Restart the affected process after changes.

## Environment variables

| Variable | Location | Purpose |
| --- | --- | --- |
| `EXA_API_KEY` | root `.env` | Required for fresh live discovery |
| `GROQ_API_KEY` | root `.env` | Interpretation of unclear requests and optional action ranking |
| `GROQ_MODEL` | root `.env` | Default `openai/gpt-oss-20b` |
| `SUPABASE_URL` | root `.env` | Local or dedicated configured Supabase endpoint |
| `SUPABASE_PUBLISHABLE_KEY` | root `.env` | Server validation and user-scoped requests; legacy anon keys work |
| `SUPABASE_SECRET_KEY` | root `.env` | Trusted shared catalogue operations; legacy service-role keys work |
| `ENABLE_EMBEDDINGS` | root `.env` | Set `true` for CPU metadata vector retrieval; default `false` |
| `VITE_SUPABASE_URL` | `web/.env` | Public Auth endpoint |
| `VITE_SUPABASE_PUBLISHABLE_KEY` | `web/.env` | Public browser key |
| `VITE_API_URL` | `web/.env` | Optional API origin; empty uses the local Vite proxy |

Never put the secret/service-role key in a `VITE_` variable. Clear requests can avoid model calls. Production startup requires both provider keys, and embeddings are optional for exact retrieval. Supabase is required for protected website searches and persistent account data. Limits, freshness, origins, and model-cache settings are documented in [Settings](../src/config/settings.py) and sanitized examples.

The default browser proxy forwards `/api` to `http://127.0.0.1:8000`. An empty Supabase configuration leaves protected operations unavailable. For PostgreSQL policies and Auth boundaries see the [database guide](../supabase/README.md). For local CPU embeddings, provision the cached model with `.venv/Scripts/python.exe -m scripts.check_embeddings` before enabling it. This initial download needs network access.

## Start locally

From the project root, start both services as hidden background processes:

```powershell
./scripts/start-local.ps1
```

The launcher verifies the listeners and proxy, reuses reachable IDF services, and writes logs/PIDs under ignored `.local/`. Vite uses port 5173 with `strictPort`, so a conflict produces an error instead of changing the website URL. The launcher does not terminate unrelated processes or reload an existing API after environment changes.

For two VS Code PowerShell terminals, run the API from the project root in terminal 1:

```powershell
.venv/Scripts/python.exe -m uvicorn src.api.app:app --host 127.0.0.1 --port 8000
```

From the same project root in terminal 2:

```powershell
npm.cmd --prefix web run dev
```

Open `http://127.0.0.1:5173`. Health: `http://127.0.0.1:8000/api/health`. API documentation: `http://127.0.0.1:8000/docs`. Sign in, enter a company/year, and follow progress or clarification. Results expose evidence, preview, open, download, and save. Saved reports and history are private. PDF requests accept verified report identifiers and recheck destination safety and stored content hashes.

Discovery can verify publicly accessible official PDFs even when an investor listing is unavailable. A direct PDF must independently establish the requested company, period and complete annual-report contents. Access-denied sources remain restricted. One transient connection retry is permitted within the existing task budget. Official downloads containing Word or other non-PDF bytes cannot produce a verified PDF result; an inspected official report page may be offered separately. See [live reliability results and limits](VERIFICATION.md).

Policy `idf-pdf-v9` requires actual balance-sheet, income/profit-and-loss and cash-flow tables with financial figures, substantive notes, and an independent audit for the issuer and period. These must form a coherent consolidated or standalone set. Results show scope and prefer consolidated content; one bounded additional discovery pass precedes a verified standalone fallback. Submission letters require an enclosed cover and complete financial content. Recognized NSE/BSE/SEC PDF routes retain filing provenance, distinct from company publication. HTML at an old PDF URL triggers bounded page inspection. Old policy versions cannot authorize cache reuse or PDF delivery.

Unicode names and Turkish, Arabic and Japanese report terms are retained in native-language queries. Explicit language is preserved. The English-only embedding model is skipped for non-English reports or non-Latin names. Financial-title rules cover a limited set of English, Turkish, Arabic and Japanese conventions; unsupported aliases, damaged text, and other layouts can still fail verification. See the [frozen evaluation](evaluations/unfamiliar-2026-10-17.json) for independently established expectations, not application seeds.

`node scripts/run_unfamiliar_browser.mjs` runs frozen unfamiliar queries and existing regressions sequentially, fresh then cached. Only query strings reach IDF; reference URLs never enter discovery or the catalogue. It uses real providers and overwrites its named local acceptance artifacts, so it requires separate authorization for provider spend and writes to the isolated target.

Only with an approved provider budget and database access, the same agent can run independently of HTTP/React. The ephemeral form uses a temporary catalogue.

```powershell
.venv/Scripts/python.exe -m src.cli "RR Kabel 2022 annual report"
# Provider discovery with empty, nonpersistent catalogue; still needs EXA_API_KEY:
.venv/Scripts/python.exe -m src.cli "RR Kabel 2022 annual report" --ephemeral
```

## Checks

```powershell
.venv/Scripts/python.exe -m pytest -m "not live and not live_auth" -q
.venv/Scripts/python.exe -m ruff check src tests scripts
npm.cmd --prefix tests/db test
npm.cmd --prefix web run test:config
node --test web/fixture-server.test.mjs tests/acceptance_harness.test.mjs
npm.cmd --prefix web run build
# First setup, or after a Playwright version change:
npm.cmd --prefix web exec -- playwright install chromium
npm.cmd --prefix web test
# Or run the combined checks after dependency/browser setup:
./scripts/check.ps1
```

Use a clean test environment. Explicitly keep `IDF_RUN_LIVE_TESTS` and `IDF_RUN_LIVE_AUTH` off. Set `IDF_BROWSER_RUNTIME_TESTS=1` in the test shell for the real broker regression with fixture HTTP. The combined script covers Ruff, non-live pytest, database, normal build and browser tests. The configuration and harness tests above are separate. The database suite executes local SQL in disposable PGlite instances. Do not run it during a review that prohibits migration execution.

## Troubleshooting

- If Python cannot start, check `.venv/Scripts/python.exe --version` and the Python home in `.venv/pyvenv.cfg`. Recreate a frozen environment in a clean checkout with a supported interpreter. The December Windows checks used a separate Python 3.12.16 launcher because the original interpreter had moved.
- If the workspace fails to connect, check ports 5173 and 8000, `/api/live` and `/api/ready`. A process can be live with missing configuration. Inspect the launcher's local stderr logs without sharing token or query data.
- If PowerShell blocks scripts, use the two terminal commands above. For native OCR configure absolute paths for `TESSERACT_EXECUTABLE` and `TESSERACT_DATA_DIR`. See [runtime assets](RENDER.md#ocr-assets).
- For a failed PDF open, retry a transient source outage. A changed revision requires a fresh search. Preserve the displayed request ID for investigation.

## Live checks and historical evidence

Provider discovery consumes credits. Hosted workspace and recovery helpers can create accounts, change passwords or write catalogue data. Catalogue revalidation and backfill scripts can alter stored evidence. Run only against a specifically approved destination and scope. [Operations and rollback](OPERATIONS.md) · [Historical verification](VERIFICATION.md)

The October unfamiliar-company evaluation verified 17 of 18 requests. Earlier login and recovery callback checks used dedicated accounts and an admin-generated token. Delivered signup and recovery emails still require controlled-inbox testing. Historical credential replacement was owner-confirmed in November. [Historical credential record](OPERATIONS.md#historical-credential-owner-action)

## Operational limits

English OCR can recover up to eight damaged pages with a provisioned Tesseract executable and English data. General image-only PDF support remains incomplete. Unknown companies can establish publisher identity through inspected same-origin publisher metadata and investor navigation, without requiring their domain to resemble an English name. Explicit organization aliases and issuer identifiers are retained; article mentions and search snippets alone are insufficient. These publisher claims are not an independent worldwide issuer registry. Unsupported or ambiguous documents fail verification. “Latest” requests require a recent complete discovery pass and may ask for a specific year when a candidate cannot be checked. Active HTTP task state is in process; use one API worker and one instance until both task state and aggregate quotas can be shared. Shared verified reports and private user records persist in configured Supabase.

Unresolved searches have a short process-local retry window (default 120 seconds, at most 256 entries). An eligible repeated request during that window can return the previous unresolved status with a countdown and no provider calls. This is not a verified report cache hit. “Search live sources again” always bypasses it. Set `UNRESOLVED_RETRY_SECONDS=0` to disable, or a value up to 600 seconds. Successful verified reports retain their existing catalogue freshness checks.

Damaged Arabic text can additionally use local native Tesseract recovery on Linux and Tesseract.js elsewhere for recovery of at most ten selected cover, audit and financial regions, bounded to 60 seconds within the existing task deadline. Both paths use the pinned Arabic model. The JavaScript path also requires Node and the locked web dependencies; see [runtime preparation](RENDER.md#ocr-assets). No PDF is uploaded, and OCR confidence does not establish financial completeness. Unreadable or unreliable financial figures still fail verification. The Arabic Aramco case remains unresolved; this is not general scanned-PDF or worldwide language support.
