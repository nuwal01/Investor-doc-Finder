# Investor Doc Finder

The owner confirmed the current hosted project is for development/testing and contained only synthetic/test data on 20 November. A separate production setup is planned. Four October migrations define the baseline. A fifth local migration adds a feedback FK index. Hosted schema/permissions and delivered-email acceptance remain open. Hosted test/setup commands below require separate target/access/account/email/write approvals. [December Supabase assessment](evaluations/supabase-findings-assessment-2026-12-12.md) · [Master checklist](evaluations/autonomous-acceptance-2026-11-19.md) · [Production roadmap](evaluations/production-acceptance-roadmap-2026-11-12.md)

International discovery investigation (25 October 2026): source ranking, task-local HTML reuse, bounded compressed responses, annual-financial-statement recognition and concise progress are implemented. Apple and Sasol have measured live results; several international requests remain unverified. See [the case-by-case investigation](evaluations/international-2026-10-25.md) and [current validation](VERIFICATION.md). The application remains local at http://127.0.0.1:5173/.

Coding sessions: start with [CODEX_CONTEXT.md](CODEX_CONTEXT.md) for source entry points and links to the architecture, flows, guardrails, decisions, and verification evidence.

Current feature acceptance (23 October 2026): financial-page navigation, stored verification evidence, optional country/language/period/basis filters, and private report issues are implemented. Country means issuer incorporation/domicile; unknown evidence fails closed. See the new feature section in [VERIFICATION.md](VERIFICATION.md). Aramco remains unresolved and delivered-email acceptance remains pending. No push or application deployment was performed.

IDF is an agent for finding verified official annual reports from natural-language requests. A React workspace displays the agent's progress, clarification questions, evidence, and PDF results. FastAPI hosts an independent bounded agent; Supabase provides accounts and persistent memory.

## Implementation status

The bounded Python agent, secure discovery/verification tools, Supabase authentication and catalogue adapters, private history/saves, SQL migration, React workspace, and PDF delivery are implemented. See [verification](VERIFICATION.md), [requirements](PRD.md), [architecture](PROJECT_STRUCTURE.md), and [checklist](TODO.md). The workspace opens with an honest connection notice when credentials are absent; it never invents reports or accounts.

The frontend and API are configured for local use at **http://127.0.0.1:5173/**. Exa, Groq, metadata embeddings, and the intended development Supabase project use ignored environment files. Earlier records describe applying the first two migrations to an empty schema; that does not prove the current four-migration hosted state or absence of real-user data. Nothing was pushed to GitHub or deployed by acceptance work.

Final local acceptance on 20 October 2026 passed the production TypeScript/Vite build and a Chromium smoke check of the built files. A genuine natural-language request used exactly one Groq interpretation call and reused the correct verified PDF; the clear-request control used no model or discovery calls. Live two-account privacy and a real hosted recovery callback/password update passed. Public signup completion and delivered confirmation/recovery emails remain blocked until controlled test inboxes are configured and ready. See [the acceptance evidence and limitations](VERIFICATION.md#final-local-acceptance--20-october-2026).

The 19 October frozen search evaluation remains **17/18 verified fresh and cached results**, with matching PDF controls and complete financial statements. Aramco remains unresolved: live official sources were inaccessible, and the independently downloaded Arabic reference still fails reliable financial-table extraction. Final acceptance did not repeat those provider calls. This small evaluation does not establish worldwide coverage.

## Windows setup

Use Python 3.12 or 3.13, Node.js 22.12+ (Node 24 was tested), npm, and [uv](https://docs.astral.sh/uv/). Python 3.12 is selected by `.python-version`. Dependencies are pinned in `pyproject.toml`, `uv.lock`, and the npm lockfiles. In PowerShell from this folder:

```powershell
uv sync --frozen --group dev --extra embeddings
npm.cmd --prefix web ci
npm.cmd --prefix web exec -- playwright install chromium
npm.cmd --prefix tests/db ci
if (!(Test-Path .env)) { Copy-Item .env.example .env }
if (!(Test-Path web/.env)) { Copy-Item web/.env.example web/.env }
```

The optional dynamic-page discovery fallback uses Node and the pinned `@playwright/test` package in `web/node_modules` at API runtime. Keep the web development dependencies installed even when only running FastAPI. Both the fallback and browser tests launch `channel: 'chromium'`, which requires the full Chromium binary; a headless-shell-only installation is insufficient. Static-page discovery still works without this runtime, but JavaScript-only report listings can remain unresolved.

Install Chromium as the Windows account that starts the API. Playwright normally stores it in `%USERPROFILE%\AppData\Local\ms-playwright`. If using `PLAYWRIGHT_BROWSERS_PATH`, set the same directory during installation and in the shell that starts both servers. Re-run the install command after changing the pinned Playwright version. An "Executable doesn't exist" error means the matching browser is absent or inaccessible to that account. See [Playwright browser installation](https://playwright.dev/docs/browsers). Once both servers are running, `node scripts/check_browser_startup.mjs` checks that Chromium can launch and load the workspace.

Edit `.env` and `web/.env` locally; these are the runtime files. The `.env.example` files are blank templates. Preserve existing configured files. Keep secrets out of chat and Git. The current hosted database does not require Docker. For an optional fully local database/Auth stack, install Docker Desktop and follow [supabase/README.md](../supabase/README.md):

```powershell
npx --yes supabase@2.82.0 start
npx --yes supabase@2.82.0 db push --local
```

These commands apply the IDF migrations to the local stack. Copy its URL and keys into the environment files only when switching away from hosted Supabase. Its recovery inbox is at `http://localhost:54324`. Docker was unavailable during verification; the hosted project and embedded PostgreSQL were tested instead.

## Environment variables

| Variable | Location | Purpose |
| --- | --- | --- |
| `EXA_API_KEY` | root `.env` | Required for fresh live discovery |
| `GROQ_API_KEY` | root `.env` | Interpretation of unclear requests and optional action ranking |
| `GROQ_MODEL` | root `.env` | Default `openai/gpt-oss-20b`, verified against current Groq documentation |
| `SUPABASE_URL` | root `.env` | Local or dedicated configured Supabase endpoint |
| `SUPABASE_PUBLISHABLE_KEY` | root `.env` | Server validation and user-scoped requests; legacy anon keys work |
| `SUPABASE_SECRET_KEY` | root `.env` | Trusted shared catalogue operations; legacy service-role keys work |
| `ENABLE_EMBEDDINGS` | root `.env` | Set `true` for CPU metadata vector retrieval; default `false` |
| `VITE_SUPABASE_URL` | `web/.env` | Public Auth endpoint |
| `VITE_SUPABASE_PUBLISHABLE_KEY` | `web/.env` | Public browser key |
| `VITE_API_URL` | `web/.env` | Optional API origin; empty uses the local Vite proxy |

Never put the secret/service-role key in a `VITE_` variable. Groq is optional for clear requests, and embeddings are optional for exact retrieval. Supabase is required for protected website searches and persistent account data. Limits, freshness, origins, and model-cache settings are documented in [Settings](../src/config/settings.py) and sanitized examples.

The configured local `.env` has `ENABLE_EMBEDDINGS=true`. `web/.env` has the matching public Supabase connection and an empty `VITE_API_URL`, using `/api` → `http://127.0.0.1:8000`. Restart FastAPI after backend environment edits and Vite after browser environment edits.

Historical credentials were found in the example template and exposed in an inspection output during configuration. The template was sanitized; the owner confirmed revocation/replacement and normal local services restarted on 16 November. Replacement integration checks passed then. Exact absence of unknown historical values remains unprovable; do not reproduce them or request another rotation without new evidence. Keep replacement values private.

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
npm --prefix web run dev
```

Open `http://127.0.0.1:5173`. Health: `http://127.0.0.1:8000/api/health`. API documentation: `http://127.0.0.1:8000/docs`. Sign in, enter a company/year, and follow progress or clarification. Results expose evidence, preview, open, download, and save. Saved reports and history are private. PDF requests accept verified report identifiers and recheck destination safety and stored content hashes.

Discovery can verify publicly accessible official PDFs even when an investor listing is unavailable. A direct PDF must independently establish the requested company, period and complete annual-report contents. Access-denied sources remain restricted. One transient connection retry is permitted within the existing task budget. Official downloads containing Word or other non-PDF bytes cannot produce a verified PDF result; an inspected official report page may be offered separately. See [live reliability results and limits](VERIFICATION.md).

Policy `idf-pdf-v9` requires actual balance-sheet, income/profit-and-loss and cash-flow tables with financial figures, substantive notes, and an independent audit for the issuer and period. These must form a coherent consolidated or standalone set. Results show scope and prefer consolidated content; one bounded additional discovery pass precedes a verified standalone fallback. Submission letters require an enclosed cover and complete financial content. Recognized NSE/BSE/SEC PDF routes retain filing provenance, distinct from company publication. HTML at an old PDF URL triggers bounded page inspection. Old policy versions cannot authorize cache reuse or PDF delivery.

Unicode names and Turkish, Arabic and Japanese report terms are retained in native-language queries. Explicit language is preserved. The English-only embedding model is skipped for non-English reports or non-Latin names. Financial-title rules cover a limited set of English, Turkish, Arabic and Japanese conventions; unsupported aliases, damaged text, and other layouts can still fail verification. See the [frozen evaluation](evaluations/unfamiliar-2026-10-17.json) for independently established expectations, not application seeds.

`node scripts/run_unfamiliar_browser.mjs` runs frozen unfamiliar queries and existing regressions sequentially, fresh then cached. Only query strings reach IDF; reference URLs never enter discovery or the catalogue. It uses real providers and overwrites its named local acceptance artifacts, so run it only when a new live verification pass is warranted.

The same agent can run independently of HTTP/React:

```powershell
.venv/Scripts/python.exe -m src.cli "RR Kabel 2022 annual report"
# Provider discovery with empty, nonpersistent catalogue; still needs EXA_API_KEY:
.venv/Scripts/python.exe -m src.cli "RR Kabel 2022 annual report" --ephemeral
```

## Hosted Supabase and email acceptance

Four local migrations define catalogue/privacy/leases, semantic suggestions, feedback/revalidation and review cooldown. The first two were historically recorded as applied; the current hosted ledger and definitions require read-only comparison through verified narrow access. Do not reset the hosted database or replay migrations. See [database setup](../supabase/README.md) and the [owner inspection workflow](evaluations/phase2-owner-readonly-workflow-2026-11-17.md).

The local Auth origin is `http://127.0.0.1:5173`; recovery returns to `http://127.0.0.1:5173/?auth=recovery`. The actual recovery callback passed again on 20 October using an admin-generated token, without email transport. Read-only hosted Auth settings confirmed email signup enabled, signup not disabled, and automatic email confirmation off. These settings do not establish that signup or email delivery succeeds. Hosted Site URL and allowed redirects must permit these URLs; add localhost equivalents only if using that hostname. See Supabase's [redirect configuration](https://supabase.com/docs/guides/auth/redirect-urls) and [SMTP/recipient restrictions](https://supabase.com/docs/guides/auth/auth-smtp).

To finish email acceptance, add two inboxes you control as `IDF_TEST_USER_A_EMAIL` and `IDF_TEST_USER_B_EMAIL` in root `.env`; keep test passwords there too. Use **Create an account**, follow the delivered confirmation link, sign in/out, request **Forgot password?**, follow the delivered recovery link, update the password and sign in again. Record delivered-link results before marking email checks complete. The isolated acceptance accounts use reserved example.com addresses, with generated credentials in ignored `.local/live-accounts.json`; they cannot prove delivery.

## Checks

```powershell
.venv/Scripts/python.exe -m pytest -m "not live and not live_auth" -q
.venv/Scripts/python.exe -m ruff check src tests scripts
npm.cmd --prefix tests/db test
npm.cmd --prefix web run build
# First setup, or after a Playwright version change:
npm.cmd --prefix web exec -- playwright install chromium
npm.cmd --prefix web test
# Or run the combined checks after dependency/browser setup:
./scripts/check.ps1
```

To inspect the production build locally, run `npm.cmd --prefix web run preview -- --port 4173 --strictPort` in a separate terminal, then `node scripts/check_production_acceptance.mjs`. This checks the built assets and the real API proxy, without searches or account changes. It is a local preview, not a deployment. Keep the API on port 8000 and the normal local workspace on 5173 running.

Browser tests use a real browser and Supabase JS client with mocked HTTP fixtures. PostgreSQL tests execute the migration and policies with simulated Auth claims. Neither proves live provider or account integration. The separate opt-in discovery suite spends real provider credits:

```powershell
$env:IDF_RUN_LIVE_TESTS = "1"
.venv/Scripts/python.exe -m pytest tests/test_live_discovery.py -m live -q
```

For two existing dedicated accounts, configure `IDF_TEST_USER_A_EMAIL`, `IDF_TEST_USER_A_PASSWORD`, `IDF_TEST_USER_B_EMAIL`, and `IDF_TEST_USER_B_PASSWORD` locally, then set `IDF_RUN_LIVE_AUTH=1` in the shell and run the `live_auth` test. No account is created automatically. See [database instructions](../supabase/README.md).

The separate live browser helper can provision isolated test accounts when explicitly enabled. Its `discovery` mode requires an empty company/report catalogue and refuses to clear data. That check already passed; the current catalogue contains the discovered report. Recheck models and real privacy without clearing it:

```powershell
$env:IDF_RUN_LIVE_BROWSER = "1"
node scripts/check_live_workspace.mjs models
$env:IDF_RUN_LIVE_AUTH = "1"
.venv/Scripts/python.exe -m scripts.check_live_privacy
node scripts/check_live_recovery.mjs
```

Recovery changes only the isolated acceptance account's password and updates its ignored credential file. It uses an admin-generated token and sends no email. Sanitized outputs/screenshots are in `.local/`; keep account/session files private. Current multi-company results are recorded separately in [VERIFICATION.md](VERIFICATION.md).

For annual-report acceptance, `node scripts/check_accuracy_browser.mjs cold` signs into the existing isolated account and submits four regression queries through the real interface, with **Search live sources again** selected. `warm` repeats them with catalogue reuse enabled. The optional third argument `holdout`, `additional`, or `unseen` selects other company/year combinations; `spellings` exercises unaccented and alternate-spelling requests. These helpers do not seed URLs or clear data. They save downloaded PDFs, screenshots, task evidence, and Preview/Open/Download hashes under `.local/`.

Damaged English PDF text layers can use bounded local OCR (at most eight pages). IDF prefers a preinstalled native `tesseract` executable with English `eng.traineddata` on Windows and Linux, inside the existing isolated parser. On Windows, if native OCR is absent, the existing `Windows.Media.Ocr` helper remains subject to Windows PowerShell execution policy and English OS language capability. No document is sent to an OCR service and no engine/data is downloaded during a search. Missing or incomplete recovery remains an availability failure when required evidence cannot be assessed; readable inadequate evidence still fails financial verification. This is partial text-layer recovery, not general image-only PDF support. Native engine installation and actual accuracy acceptance remain pending in the current Windows environment; see [Batch 4B](evaluations/batch4b-safe-ocr-2026-11-13.md) and [runtime preparation](RENDER.md).

Run the real Chromium network-broker regression after browser installation with `$env:IDF_BROWSER_RUNTIME_TESTS = "1"` followed by the Python tests. HTTP is mocked in that regression; it verifies private-address and POST blocking and does not establish live discovery.

`python -m scripts.audit_legacy_catalogue --legacy-version idf-pdf-v1` previews legacy report revalidation. Add `--apply` to patch only matching old rows in place. It records quarantine/revalidation evidence and checks existing saved/history references; it does not delete reports or reset the catalogue. Old verification versions cannot authorize PDF delivery or bypass fresh verification.

For startup-only proof without HTTP mocks, run `node scripts/check_browser_startup.mjs`. `node scripts/check_unconfigured_browser.mjs` verifies the connection notice using a temporary second frontend. The original startup failure had no server listeners; dependencies and the Vite proxy were present. If it recurs, inspect `.local/api.stderr.log` and `.local/web.stderr.log`, then request `http://127.0.0.1:5173/api/health`.

The separate public CPU embedding model is BAAI/bge-small-en-v1.5, version 1.5, 384 dimensions through FastEmbed 0.9.0. Its tested ONNX weights occupy about 66.5 MB; runtime memory is several hundred MB. Warm/download it with `.venv/Scripts/python.exe -m scripts.check_embeddings`. Metadata embeddings never establish verification. See [integration decisions and limitations](INTEGRATIONS.md).

## Operational limits

Scanned PDFs need future OCR support. Unknown companies can establish publisher identity through inspected same-origin publisher metadata and investor navigation, without requiring their domain to resemble an English name. Explicit organization aliases and issuer identifiers are retained; article mentions and search snippets alone are insufficient. These publisher claims are not an independent worldwide issuer registry. Unsupported or ambiguous documents fail verification. “Latest” requests require a recent complete discovery pass and may ask for a specific year when a candidate cannot be checked. Active HTTP task state is in process; one API worker is supported until durable task state/sticky routing is added. Shared verified reports and private user records persist in configured Supabase.

Unresolved searches have a short process-local retry window (default 120 seconds, at most 256 entries). Repeating the same company, period, language and statement scope during that window returns the previous unresolved status with a countdown and no provider calls. This is not a verified report cache hit. “Search live sources again” always bypasses it. Set `UNRESOLVED_RETRY_SECONDS=0` to disable, or a value up to 600 seconds. Successful verified reports retain their existing catalogue freshness checks.

Damaged Arabic text can additionally use local Tesseract.js recovery of at most ten selected cover, audit and financial regions, bounded to 60 seconds within the existing task deadline. It requires Node, the pinned web dependencies and preinstalled Arabic language data; see [runtime preparation](RENDER.md#optional-local-arabic-text-recovery). No PDF is uploaded, and OCR confidence does not establish financial completeness. Unreadable or unreliable financial figures still fail verification. The Arabic Aramco case remains unresolved; this is not general scanned-PDF or worldwide language support.

Future hosting preparation is documented in [docs/RENDER.md](RENDER.md). Nothing has been deployed.
