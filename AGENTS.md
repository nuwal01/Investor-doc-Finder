# IDF 2.1 project instructions

Read docs/AGENTS.md, docs/CODEX_CONTEXT.md and docs/IDF-2.1-STATUS.md before editing. Check git status -sb and preserve unrelated changes. Use idf/2.1-staging-qualification for this preview. Keep main, the legacy Render service and idf.pntr.dev unchanged.

## Architecture

React/Vite in web calls FastAPI in src/api. Clerk manages preview sessions. Supabase PostgreSQL stores catalogue, private history, saved reports and feedback. See docs/architecture/IDF-2.1-AUTH-ARCHITECTURE.md. Keep provider, parser, SSRF, evidence and PDF hash limits intact. Require the verified bearer for personal operations and enforce RLS. Never log credentials, callback URLs or private records. Never use browser-provided owner IDs.

## Local commands

Use Python 3.12 and Node 24.x. Run from the repository root in PowerShell.

~~~powershell
uv sync --locked --extra embeddings
npm.cmd --prefix web ci --include=dev
npm.cmd --prefix tests/db ci
npm.cmd --prefix web exec -- playwright install chromium
uv run --no-sync ruff check src tests
uv run --no-sync pytest -m "not live and not live_auth" -q
npm.cmd --prefix tests/db test
npm.cmd --prefix web run test:config
node --test web/fixture-server.test.mjs tests/acceptance_harness.test.mjs
npm.cmd --prefix web run test:browser
npm.cmd --prefix web run build
npm.cmd --prefix web run build:render
~~~

Use npm.cmd --prefix web run dev and uv run --no-sync uvicorn src.api.app:app --host 127.0.0.1 in separate terminals only with a reviewed database destination. Configured startup runs a writing worker. Keep live tests off during local validation. Use an unused workspace --basetemp path if Windows denies pytest temp access.

## Release

Follow .agents/skills/idf-preview-release/SKILL.md. Restore official Clerk skills with npx.cmd skills add clerk/skills -a codex -y when absent. Review migration, grants, restoration and provider trust before hosted changes. Never commit local settings or promote a preview. Distinguish fixture results from live evidence. Update the acceptance record and affected guides.
