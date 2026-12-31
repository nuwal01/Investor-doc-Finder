# Phase 2 local Auth and privacy implementation — 17 November 2026

> Dated Supabase record. Hosted access and writes require separate authorization. See [current status](../IDF-2.1-STATUS.md) and [database boundaries](../../supabase/README.md).

Scope: authorized local source/tests/documentation only. No hosted request, account creation, real email, hosted database/worker operation, schema/migration/RLS/Auth/SMTP/redirect change, provider call or credential change was performed by this work. Previously running development services were not restarted or used. Local synthetic records do not establish financial verification or hosted acceptance.

## Changes and rationale

- `web/src/api.ts`: authenticated API 401s notify the application with the request's token. A delayed rejection for an older token cannot invalidate the current account. A tab-local workspace lock blocks subsequent protected API requests after rejection/logout; it contains only a boolean, no token or identity.
- `web/src/App.tsx`: authentication rejection and logout immediately unmount private workspace state. The lock survives reload and automatic SDK session restoration; explicit successful login or a genuine recovery event unlocks it. Remote logout failure is reported as unconfirmed, not successful revocation. Initial session loading cannot overwrite a newer Auth event. Recovery permission requires `PASSWORD_RECOVERY` and is bound to that user; a query marker plus an unrelated existing session is insufficient. Dialog keys distinguish the dialog from the workspace and reset fields on account changes without clearing the email when switching form modes.
- `web/src/AuthDialog.tsx`: explicit successful password login releases the workspace lock. Existing server-side validation and SDK password-update operation remain authoritative.
- `tests/test_api.py`: live saved-report checks now fail explicitly when the catalogue is empty instead of silently skipping the branch. No hosted fixture was created. Added bidirectional saved-report fixture checks and four mocked Auth-denial cases covering absent, expired, revoked and anonymous credentials across protected reads/writes/search/PDF routes.
- `tests/db/policies.test.mjs`: synthetic company/report/users exist only in embedded PGlite. Both accounts save the same report and can see only their own save; cross-owner read/update/delete, forgery and reassignment checks run in both directions. Anonymous reads cover all seven tables. Browser/anonymous execution of privileged catalogue/lease/job/private-helper RPCs is denied; anonymous feedback submission is denied. Existing migrations and RLS design are unchanged.
- `web/tests/workspace.spec.ts`: actual Supabase JS client with intercepted fixture HTTP tests recovery from A's existing session into B's recovery session, rejects marker/expired-link update authorization, checks API-401 cleanup, failed logout plus reload, stored-session refresh, refresh rejection before/after access-token expiry, and delayed A rejection after B login. The existing A/B history/workspace scenario remains covered.

## Session semantics and limits

The installed SDK's `GoTrueClient._callRefreshToken` preserves a still-valid access token when proactive refresh fails non-retryably, and removes the session after access-token expiry. The regression advances only the mocked browser clock to test both branches; no application/provider timeout or expiry setting changes. API tests mock Auth's 401 response and verify denial; they do not establish when hosted Auth begins returning that response. Backend request validation is unchanged.

The workspace lock is a local privacy control, not server revocation, token erasure or a replacement for RLS. A failed remote logout can leave the SDK's persisted credential present; the application remains locked in that tab after reload and reports failure. Other devices and actual hosted token/session behavior require subsequent acceptance. Real confirmation/recovery link expiry/reuse, SMTP delivery, secure-password-change policy and dashboard configuration remain untested.

## Validation ledger

Evidence directory: ignored `.local/phase2-local-2026-11-17/`. All fixtures use synthetic identities and endpoints. No live gate enabled. `P` below is `.local/batch4a-python/Scripts/python.exe`.

Commands:

```text
P -m pytest tests/test_api.py tests/test_evidence_features.py -q -m "not live_auth and not live" --tb=short
node --test tests/db/policies.test.mjs
P -m pytest -q -rs --tb=short
node web/node_modules/playwright/cli.js test --config web/playwright.config.ts --grep "recovery|authentication rejection|logout|expired stored|revoked refresh|late rejected"
node web/node_modules/playwright/cli.js test --config web/playwright.config.ts --output .local/phase2-local-2026-11-17/browser-final-results
node web/node_modules/playwright/cli.js test --config web/playwright.config.ts --output .local/phase2-local-2026-11-17/browser-acceptance-results
.venv/Scripts/ruff.exe check src tests scripts
node web/node_modules/typescript/bin/tsc -b web
node web/node_modules/vite/bin/vite.js build web --config web/vite.acceptance.config.ts --outDir ../.local/phase2-local-2026-11-17/final-dist
```

Commands redirected output to the named evidence logs. Backend live flags `IDF_RUN_LIVE_AUTH` and `IDF_RUN_LIVE_TESTS` were `0`. Corrected broad backend run uses `IDF_BROWSER_RUNTIME_TESTS=1`, `PLAYWRIGHT_BROWSERS_PATH=.local/readiness-browsers` resolved absolutely, and `PYTHONPATH` containing the existing `.venv/Lib/site-packages` plus checkout. Browser runs use that browser path, empty `VITE_API_URL`, and `IDF_TEST_WEB_COMMAND=node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 4173 --strictPort`. They intercept Auth/API traffic; port 4173 is separate from the owner's development frontend. Build uses `vite.acceptance.config.ts` with env-file loading disabled and explicit synthetic public Supabase settings; it preserves existing `web/dist` and does not certify a hosted production build.

- Focused backend: **23 passed, one live test deselected, zero failures**, one existing Starlette/httpx warning, **6.00 s**.
- Embedded SQL: **12 passed, zero failed/skipped**, **2.716 s**; simulated roles/Auth only.
- Initial focused browser cohort: **eight case passes and eight case failures observed**, then teardown stalled; no clean run completion claimed. Changes made while the development test server was running mean this is a development diagnostic cohort, not acceptance evidence. The email field regression came from remounting on every mode change; duplicated workspace elements came from the dialog sharing the workspace's React key. Both were corrected. The refresh test also initially asserted incorrect SDK revocation behavior. Original errors/traces retained.
- One corrected browser launch failed before tests because the prior test server still held port 4173. No passing cases claimed for that attempt.
- Initial broad backend run: interrupted with incomplete progress, including failure/error/skip markers and no complete traceback summary. It lacked the established worker Python/browser environment; do not assign every incomplete failure a root cause or count it as a completed suite. Raw partial log retained. Corrected run uses established adapter settings; no test/resource deadline was increased.
- Process cleanup preparation: sandbox CIM inspection was denied; scoped elevated inspection succeeded. `Stop-Process` failed internally; normal `taskkill` required force. Only positively identified PIDs belonging to this task's stalled test runner/Vite/Python invocation were force-stopped. No unrelated browser or existing API/frontend service was targeted.
- First complete browser run: **43 passed, three failed**, **3.4 min**, exit 1. Two failures asserted immediate logout for a revoked refresh token while access remained valid; SDK source inspection justified testing preservation until expiry followed by removal. The third asserted mobile visibility of the intentionally hidden sidebar account label; corrected to session-element presence. No application security control was weakened to satisfy these assertions.
- Ruff: passed. TypeScript: passed. Final production-pipeline fixture build: **1,971 modules**, **0.886 s** Vite time. Output-directory/config-loader warnings are nonfatal; no server credentials configured into this build.
- Corrected complete backend: **383 passed, zero failed, four deliberate live skips**, one existing Starlette/httpx warning, **365.51 s**, exit 0. Skips: one hosted Auth test and three paid-provider discovery tests. No pytest retries. This does not erase the interrupted initial run.
- Corrected complete browser: **46 passed, zero failed/skipped**, **3.1 min**, exit 0, desktop and mobile, one worker and zero automatic retries. This final run completed normal teardown without forced process cleanup. It follows identified code/test corrections, not unexplained repetition to accumulate passes. Browser mocks prove local behavior only.

Changed files: `web/src/api.ts`, `web/src/App.tsx`, `web/src/AuthDialog.tsx`, `web/tests/workspace.spec.ts`, `tests/test_api.py`, `tests/db/policies.test.mjs`, this report, `docs/VERIFICATION.md`, `docs/TODO.md`, `docs/GUARDRAILS.md`, the Phase 2 plan and production acceptance roadmap. Ignored local logs, traces and build outputs retained separately. No migration, dependency or production configuration file changed. The checkout was already untracked; no Git baseline/HEAD diff is claimed, and the index remains empty.

## Outstanding hosted requirements

Still require owner-approved dedicated A/B accounts and controlled inboxes: actual signup/confirmation, real recovery delivery and link expiry/reuse, actual refresh/expiry/revocation behavior, API plus direct Data API isolation, complete hosted grants/RPC/RLS comparison, and feedback/job ownership. Negative hosted writes still require approval because broken permissions could allow them. The live test still needs an approved verified report and controlled account/data scope; this task adds no automatic hosted seeding or migration replay.

Phase 1 limitations remain: owner-confirmed historical revocation, no independently inspected revocation record, exact historical credential-value absence unprovable. Krishana stays unverified / `source_unavailable`. Phase 2 hosted acceptance and IDF production readiness are not declared complete. No staging, commit, push, workflow dispatch or deployment.
