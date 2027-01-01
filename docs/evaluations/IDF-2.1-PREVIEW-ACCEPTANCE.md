# IDF 2.1 preview acceptance · 31 December 2026

**Blocked.** Candidate implementation 1c4ae85 on idf/2.1-staging-qualification. No new deployment or hosted SQL. No change to main, production DNS or legacy Render settings.

## Live evidence

[Existing preview](https://investor-doc-finder-xwvu16ot7-shreynuwal01gmailcoms-projects.vercel.app) returned 200. Chromium found the search control and reproduced the offline message. The deployed bundle contains the requested Render and Supabase origins. Render returned 200 on /api/health, /api/live and /api/ready without an allow-origin header for this preview. Search OPTIONS returned 400. Chromium blocked health and the RR Kabel search. Direct anonymous POST /api/search returned 401. No authenticated search or official PDF was obtained.

Supabase account and personal-table count probes returned 401. Clerk application listing and Vercel identity checks exited 1. No authenticated dashboard was available. Live RLS, issuer trust, mail and deployment settings remain unverified.

## Local evidence

- Windows Node 26.15.0. Clean npm ci --include=dev, TypeScript, normal Vite build and guarded build:render succeeded. Four public inputs verified with build canaries. Guarded JS bundle 611.13 kB, 172.07 kB gzip, above Vite's 500 kB warning threshold.
- Configuration tests 4/4. Fixture lifecycle 3/3. Existing desktop/mobile Playwright 74/74 with simulated legacy Auth/API after selecting cached Chromium 1248. The final Clerk-only controls and rejection path were compiled but have no live browser coverage.
- Built UI and loopback FastAPI 10/10 with fixture accounts, stores and discovery. Preview, Open and Download SHA-256 matched. Zero page errors or unexpected console errors. Two expected 404 messages during cancellation.
- Disposable PGlite 23/23 including distinct simulated Clerk subjects, invalid claims, owner CRUD, anonymous denial, private feedback, legacy row preservation and guarded rollback. This uses local JWT claim settings.
- Local FastAPI with the supplied exact origin returned 200 on search preflight and 401 with CORS for anonymous search. An unlisted origin received 400 without permission.
- Python 3.12.16, Ruff passed. Ephemeral RSA verification tests exercised signature, issuer, audience, authorized origin, expiry, future nbf, role, pending status, malformed subject/session and owner RPC binding. First run encountered Windows temp access errors and a discovery timeout. With a fresh temp directory 474 passed, 2 missing-dependency failures, 26 skipped and 4 deselected. After installing the locked Hugging Face dependency the focused rerun passed 41 with 1 deselected. Final full non-live run completed in 205.58 seconds with 476 passed, 26 skipped, 4 deselected and one Starlette TestClient deprecation warning.
- Project skill validation passed. Official Clerk skills installed locally with the source revision in skills-lock.json.

## Remaining acceptance

Follow the [owner checklist](../implementation/IDF-2.1-CLERK-MIGRATION-PLAN.md#owner-checklist-in-rollout-order) and [environment matrix](../implementation/IDF-2.1-ENVIRONMENT-VARIABLES.md). Record the new preview URL and Render revision before testing.

- [ ] Test Clerk signup, delivered verification, bad credentials, login, reload, profile, delivered recovery and logout with controlled accounts. Confirm private views and protected API calls fail after logout.
- [ ] Test two real users and anonymous reads through PostgREST and FastAPI. Verify each user's saved reports, search history and feedback remain private across switches.
- [ ] Check cold start, readiness and exact CORS. Submit RR Kabel 2022 once. Poll the same task. Confirm official issuer, year, report evidence and matching PDF hashes. Save, reload and reopen from history.
- [ ] Capture sanitized browser/API errors and deployment identifiers. Keep Linux qualification and production acceptance separate.

## Individual account rollout check, 1 January 2027

At revision 9d20caf the public preview Clerk environment returned force_organization_selection=true. The deployed preview uses the inspected Supabase origin. Anonymous POST of an empty object to /rest/v1/rpc/idf_current_owner with its publishable key returned 404 PGRST202. The ownership function is absent from the exposed PostgREST schema cache. This result cannot distinguish a missing migration from a stale cache. No personal records were requested.

In the preview Clerk instance choose Configure → Organizations → Organization settings → Membership optional (Personal Accounts). Verify with python -m scripts.check_clerk_personal followed by the public development issuer. An active individual session needs no organization claim. Keep pending-session rejection. Follow the shared-project migration/trust review in the implementation plan before applying the owner migration. If the exact function already exists with the correct grants, refresh PostgREST schema cache. Retest with a fresh individual session and two controlled identities. FastAPI verifies the pinned issuer, signature, timestamps, authorized origin, configured audience when set and authenticated role. PostgREST receives the same bearer. The private mapping uses issuer and subject.

The same deployment origin received HTTP 400 on Render OPTIONS /api/search with authorization and content-type. Configure the exact stable preview origin. Local results: 476 backend passes, 26 skips, four deselections; the new policy regression also passed in a separate two-test Clerk run. PGlite passed 23, fixture browser passed 74, configuration passed five and lifecycle passed three. TypeScript, guarded production build and Ruff passed. Real signup, Google sign-in, existing-user access and private search/save/readback remain open.
