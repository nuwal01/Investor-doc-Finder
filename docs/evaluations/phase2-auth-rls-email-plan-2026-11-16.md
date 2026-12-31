# Phase 2 Auth, RLS and email acceptance — inspection and plan

> Dated Supabase record. Hosted access and writes require separate authorization. See [current status](../IDF-2.1-STATUS.md) and [database boundaries](../../supabase/README.md).

10 December local revalidation: **16 embedded SQL tests and 50 desktop/mobile mocked-browser tests pass**; complete backend **395 passed / seven skips**, including the deliberately unexecuted hosted-Auth case. [Current evidence](acceptance-followup-2026-12-10.md). Corrected stale A1/owner-workflow wording to exclude migration ledger and row counts from baseline access; ledger remains separately deferred. No hosted connection, accounts, mail, SQL, policy or fixture write. Role evidence/support response remains missing; no P2 hosted requirement is newly passed.

## Current local acceptance and data scope — 20 November 2026

Owner confirms **only synthetic/test data** in the intended development project; this supersedes the prior unknown-data requirement without authorizing hosted operations. No known existing sanitized permissions export was supplied, so role suitability/connection evidence and resumption permission remain blockers. [Fresh local batch evidence](autonomous-acceptance-2026-11-19.md): **385 final backend passes / seven skips (four live, three POSIX-only); 15 embedded SQL passes; 50 mocked browser passes**. One preceding full-suite browser-entry timeout remains in the mission ledger with its passing unchanged reproduction; it is not hidden by the final pass. Invalid/expired callback guidance and current-role column/sequence inspection coverage improved without changing recovery/RLS permissions. All hosted Auth/RLS/email requirements remain pending; no hosted connection/SQL/write occurred.

## Environment clarification — 19 November 2026

Local follow-up in progress: reproduced silent invalid/expired email callbacks in signed-in and signed-out browsers; a fixed safe next-step message now survives SDK initialization without authorizing recovery or rendering URL error descriptions. Eight focused desktop/mobile checks pass. Embedded metadata scripts now include current-role column/sequence rights; all **15 local SQL tests pass**. Hosted expiry/reuse, role suitability and email delivery remain pending. See [fresh failures/results](autonomous-acceptance-2026-11-19.md); complete local validation is recorded there as it finishes.

The owner confirms the current matched Supabase project is intended for development/testing, with a separate production setup planned after acceptance. The dashboard `main — PRODUCTION` branch label does not change that purpose. **Real-user/customer data presence remains unconfirmed and explicitly requires owner confirmation; existing records are not assumed disposable.** The 18 November local comparison matched backend and both frontend Vite modes to the screenshot reference privately, without a hosted connection.

Stage 1 remains partial/access-blocked. No new connection or SQL execution is authorized. An existing narrow role's effective permissions, memberships, ownership, connection-target equality and TLS verification remain unestablished; the Roles screenshots alone cannot approve `supabase_read_only_user`. No `postgres`, `service_role`, broad administrator/data-reader fallback, role creation or grants. See the [updated assessment](phase2-stage1-readonly-inspection-2026-11-17.md#owner-environment-clarification--19-november-2026) and [existing-role evidence checklist](phase2-owner-readonly-workflow-2026-11-17.md#existing-role-evidence-gate--19-november-2026). Explicit resumption permission is required after evidence review. All hosted acceptance requirements and Phase 1 evidence limitations remain pending/unchanged; this update changes planning documentation only.

## Owner-assisted alternative prepared — 17 November 2026

[Dashboard/SQL split, minimum existing permissions, sanitization and identity checklist](phase2-owner-readonly-workflow-2026-11-17.md), with separate ready-to-run catalog and migration-version SQL scripts. **Preparation only: no new hosted connection or SQL execution.** Ordinary catalog access is separated from narrow ledger SELECT(version); no role/grant creation, service-key fallback or privileged login is authorized. Managed Auth/SMTP/redirect settings require dashboard/scoped configuration evidence, not private Auth table reads. Stage 1 stays partial/access-blocked and all hosted acceptance requirements remain pending.

## Stage 1 read-only hosted inspection — 17 November 2026

[Fresh observations, exact attempts and complete uninspected-item ledger](phase2-stage1-readonly-inspection-2026-11-17.md). **PARTIAL — full inventory access-blocked; no hosted acceptance pass.** Publishable-key Auth settings returned HTTP 200: signup/email enabled, email auto-confirm disabled, anonymous signup disabled. Local CLI confirmation remains disabled, a known local/hosted difference. Data API OpenAPI root returned HTTP 401; inspection stopped without service-secret/login/permission escalation. No suitable read-only database or management connection was found in inspected configuration; existing read-only access/profile information is requested, not assumed absent everywhere. Migration ledger, hosted schema/grants/RLS/RPCs, full Auth/session/password, SMTP/templates and Site URL/redirect settings remain uninspected. Initial sandbox transport failures are retained. No hosted SQL, writes, accounts, emails, services, workers, cleanup or settings changes. Owner-accepted local results and Phase 1 evidence limitations remain separate.

## Hosted procedure prepared — 17 November 2026

The owner accepted the local implementation for its approved scope. [Proposed hosted procedure and per-operation approval register](phase2-hosted-acceptance-procedure-2026-11-17.md) now specifies A/B signup and inbox setup, metadata-only schema/ACL comparisons, exact Auth/session/email and bidirectional privacy cases, bounded fixtures, worker/queue isolation and exact-ID cleanup. **Preparation only: no hosted connection or operation performed; every hosted acceptance requirement remains pending.** Eight requested emails and finite request budgets are proposed, not approved. Schema/RLS/grants, Auth/SMTP/redirect/DNS changes and destructive cleanup require separate concrete approval. Normal API startup and global-scope lease/job RPC effects have an explicit worker gate. Phase 1 evidence limitations remain visible.

## Local implementation follow-up — 17 November 2026

Final local validation: **383 backend passes / four live skips; 23 focused passes / one live deselection; 12 PGlite passes; 46 mocked desktop/mobile browser passes**, zero final failures. Ruff, TypeScript and fixture production build pass. Earlier failures/interrupted attempts remain in the linked ledger. These results do not replace hosted evidence.

The owner subsequently authorized local implementation and fixture tests only. [Changes, regression evidence and retained failures](phase2-local-auth-2026-11-17.md) address saved-test omission, recovery/account binding, session rejection and workspace cleanup, with expanded bidirectional SQL/API isolation and anonymous/privileged-operation checks. The original inspection below remains historical. Local coverage advances P2-08–P2-15 preparation; **no hosted requirement is newly passed**. Actual schema/Auth/email inventory, approved A/B accounts/inboxes and hosted-write/email/cleanup approval remain required. No hosted settings or migrations were changed.

Date: 16 November 2026. **Inspection and planning only; no acceptance requirement newly passed.**

## Scope and inherited gates

Read the current acceptance roadmap, deployment evaluation, `docs/AGENTS.md`, CODEX_CONTEXT, relevant PRD/guardrail/decision/operations guidance, all four SQL migrations, local Supabase configuration, API authentication and personal-data stores, frontend authentication, and existing policy/API/browser/live harnesses. This exercise inspected local definitions, not actual hosted schema or current dashboard settings. No hosted requests, tests, account creation, emails, database writes, service restarts or configuration changes were performed. Only this plan and the roadmap changed.

Phase 1's latest runtime verification records owner-confirmed replacement/revocation, successful replacement integration checks and normal local service restart. The owner identified the configured project as dedicated non-production development and authorized normal job writes. **Do not ask for that same confirmation again.** It does not establish that all existing data/accounts are disposable or authorize new acceptance writes, account creation, email delivery, schema changes or cleanup. Services left running by the previous task were not controlled in this exercise; this is not a claim that their independently authorized background work stopped.

Exact absence of historical credential values remains unprovable because reference values/fingerprints were not retained. Provider revocation is owner-confirmed, not independently inspected. Hosted account acceptance remains skipped. No unconditional Phase 1 closure or production-readiness claim follows from this plan. The earlier 378 backend passes / four deliberate skips and 11 embedded-policy passes are historical, not fresh Phase 2 results. Krishana remains unverified / `source_unavailable`.

## Complete requirement mapping

“Present” below means inspected source behavior, never a hosted acceptance pass. All hosted acceptance rows still need fresh evidence.

| ID | Requirement | Current implementation / evidence gap |
| --- | --- | --- |
| P2-01 | Positively identify isolated target, permitted accounts/data/actions; never infer isolation from populated environment variables | Dedicated development role is owner-confirmed. Disposable fixture boundary, account ownership, email budget and cleanup scope remain unspecified. |
| P2-02 | Compare hosted migration ledger with all four migration definitions; do not replay blindly | Four local files present. Current hosted ledger/definition equality not inspected. Older database README describes only two migrations/five tables and must not be used as current acceptance evidence. |
| P2-03 | Required tables, columns, indexes, vector extension/dimension, foreign keys and relationships | Local definitions contain seven tables, vector(384), exact lookup/HNSW and owner/job indexes, user/report/company relationships. Hosted extension version, indexes, constraints and dimensions need comparison. |
| P2-04 | Grants, privileges, RLS, restricted RPC access and revalidation ownership | Explicit local policies/grants, restricted write/job RPCs and owned worker leases exist. Hosted effective grants, PUBLIC/default grants, function owners/security modes/search paths, role inheritance and exposed schemas untested. |
| P2-05 | Signup, required email confirmation, login and logout | SDK/UI paths present. Local CLI email confirmation is disabled; historical hosted probe said auto-confirm false. Current hosted configuration and actual pre-confirmation denial/confirmation/login/logout not accepted. |
| P2-06 | Token refresh, expiration and revoked-session behavior | SDK persistence/automatic refresh; backend validates through Auth for protected requests. Actual refresh rotation, expiry, revocation and multi-session behavior untested in this programme. |
| P2-07 | Password recovery, update and login with new password | SDK/UI paths exist. Prior admin-generated recovery link is separate historical evidence, not delivered email. Need new-password success, old-password rejection and session behavior after update. |
| P2-08 | Expired and reused confirmation/recovery links, redirects | SDK URL session detection plus recovery query marker exist. No explicit expired/reused-link UI handling found; fresh signed-out and already-signed-in scenarios required. |
| P2-09 | Account switching clears previous private UI state | Workspace keyed by user ID remounts; request cleanup exists. Mocked coverage present. Real A→B switching, stale responses, refresh failure, multiple tabs and logout failure need evidence. |
| P2-10 | Missing/invalid/expired credentials and anonymous requests denied | API returns 401 for missing/invalid credentials, rejects anonymous Auth users; local Data API grants deny anon. Need actual API and Data API matrix, including no token, malformed token and anonymous Auth distinction. |
| P2-11 | A reads/writes/deletes own history and saved reports | Owner-filtered stores forward user JWT; owner RLS present. Real-account test exists but not run here; saved branch silently omitted if shared catalogue empty. |
| P2-12 | B cannot read, modify or delete A's private data; forged/reassigned owner IDs rejected | Local owner policies include USING and WITH CHECK; fixture and live test paths exist. Fresh A/B API plus direct Data API tests needed, including empty-result responses and unchanged A records. |
| P2-13 | Private feedback ownership and revalidation permissions | Own feedback select; bounded authenticated submission RPC; service-only job management and worker lease checks. Full hosted A/B/anonymous denial and job-owner matrix missing. |
| P2-14 | Shared verified catalogue readable as intended; browser cannot alter verification decisions | Authenticated shared read; trusted server writes. Need hosted SELECT and denied INSERT/UPDATE/DELETE, exact read-RPC behavior and unchanged verification fields after attempts. |
| P2-15 | Privileged RPCs unavailable to browser roles | Catalogue publication, discovery leases and job claim/finish restricted in migrations. Need all signatures, wrapper/private-helper access and effective roles tested; intentionally allowed feedback submission must remain available. |
| P2-16 | Actual signup confirmation email delivery to controlled inboxes | No fresh delivery evidence; local config has no enabled custom SMTP block. Need received message, safe redirect, successful confirmation and login, expired/reused link cases. |
| P2-17 | Actual password recovery email delivery to controlled inboxes | No fresh delivery evidence. Need received message, safe redirect, password update/new login, expired/reused links and wrong-account browser context. Generated links and local inbox capture do not substitute. |
| P2-18 | Honest final acceptance evidence and isolation of test categories | Retain commands, identities as A/B aliases, timestamps, statuses, assertions, failures/skips and cleanup outcomes. Separate local PGlite, mocked browser/API, real hosted API/Data API and real email evidence. All required hosted groups must pass before Phase 2 closure. |

## Inspected schema and access model

Migrations: `20261014181841_idf_catalogue_privacy_leases.sql`, `20261014182131_semantic_company_suggestions.sql`, `20261020093819_report_issues_revalidation.sql`, `20261021142430_revalidation_review_cooldown.sql`.

| Objects | Intended access in current definitions |
| --- | --- |
| `idf_companies`, `idf_reports` | Authenticated shared reads; server publication. Reports preserve company/year/language identity, verification evidence, hash and vector(384). |
| `idf_history`, `idf_saved` | Authenticated own-row CRUD; owner checks on existing and replacement rows. User foreign keys cascade; history report deletion sets reference null, saves cascade. |
| `idf_report_issues` | Authenticated own-row reads. Submission goes through bounded RPC, not direct browser table writes. |
| `idf_search_leases`, `idf_revalidation_jobs` | Server-only table access; matching owner/worker and lease requirements on operations. |
| Resolve/match/suggest RPCs | Authenticated read access to shared catalogue; invoker functions with explicit grants/search paths. |
| Company/report upsert, lease and job RPCs | Trusted service execution; browser and anonymous execution revoked. |
| `idf_submit_report_issue` / private helpers | Public invoker wrapper delegates to controlled definer helper. Authenticated submission intentionally allowed; inner `submit_issue_once` no longer directly executable by authenticated role. Per-user bound, deduplication, bounded attempts and 24-hour reopening cooldown are defined. |

`src/api/auth.py` asks `/auth/v1/user` to validate the bearer token rather than trusting decoded claims. `src/memory/personal.py` derives owner from that user and forwards the user JWT. Catalogue privileged calls use the server secret; browser config uses public credentials. Feedback submission can enqueue work; the normal API lifespan starts a revalidation worker. Therefore a feedback test can cause catalogue revalidation even if its request itself only appears to submit a private issue.

## Confirmed gaps and risks needing reproduction

**Confirmed local configuration/harness gaps:**

- `supabase/config.toml` has email `enable_confirmations=false`, `secure_password_change=false`, local wildcard redirects and no enabled SMTP block. It has refresh rotation enabled and anonymous sign-in disabled. These are local stack settings, not an assertion about hosted settings. Do not use this configuration unchanged to claim confirmation-required acceptance; review secure-password-change policy separately rather than blindly toggling it.
- `test_live_supabase_two_account_rls` only exercises saved rows when a report exists. A passing result with an empty catalogue can omit that requirement. Require an approved verified fixture and explicit coverage accounting before running acceptance.
- `supabase/README.md` retains older two-migration/five-table and hosted-test claims. Treat them as historical until reconciled with current four-migration/seven-table definitions and fresh hosted evidence. No automatic migration replay.
- Live harness coverage does not establish the entire matrix: anonymous access across all objects, all privileged RPCs, feedback/job ownership, refresh/expiry/revocation and delivered expired/reused links remain incomplete.

**Source-level risks, not demonstrated hosted exploits:**

- `web/src/api.ts` throws on 401 but does not itself clear session/private UI. `App.tsx` clears workspace on user change; test whether rejected/revoked sessions leave old private data visible until an Auth event arrives, including offline sign-out and multiple tabs.
- `App.tsx` opens password-update mode for a recovery event **or any existing session with `auth=recovery`**; `AuthDialog.tsx` only requires a session for update. This does not demonstrate unauthenticated access. It does require wrong-account, expired-link and reused-link tests so a stale session cannot mislead the user about which account is being updated.
- No explicit callback-error handling for expired/reused links was found. SDK failure behavior and user-visible outcomes need testing rather than inference from the success UI.
- Logout uses the SDK's default scope. Supabase documents global sign-out by default and access-token validity until expiry after revocation. Define the required revocation latency, then measure Auth/API, direct Data API and refresh-token outcomes separately; do not promise immediate invalidation or silently relax requirements. [Supabase sign-out semantics](https://supabase.com/docs/guides/auth/signout).
- Inspect hosted anonymous-sign-in policy as well as the database `anon` role: API rejects `is_anonymous`, but policies relying solely on `auth.uid()` do not themselves impose a registered-user condition. Establish whether any anonymous Auth session could reach direct Data API paths before declaring the registered-only requirement satisfied.
- Persisted browser sessions and callback tokens require private handling of traces/storage/logs. Existing Playwright configuration retains traces on failure; future real-account tests must avoid publishing credentials, recovery links, inbox contents or private history in those artifacts.
- Long-running history updates use the initiating user's token. Test expiry/refresh during a task for reliable final history state; this is not evidence of cross-user access.

No current hosted data leak or broken hosted policy was demonstrated by this source inspection. Incomplete evidence must not be classified as a passed control or a confirmed exploit.

## Existing harness side effects

| Harness | What running it can do / limitation |
| --- | --- |
| `tests/db/policies.test.mjs` | Executes four migrations and simulated roles in embedded PGlite. Useful local SQL regression, not real hosted Auth. Not run during this inspection. |
| `tests/test_api.py`, `tests/test_evidence_features.py`, `web/tests/workspace.spec.ts` | Fixture/mock coverage exists. Browser mocks do not establish real sessions or email delivery. Future offline runs must explicitly exclude live gates and use fixture configuration. |
| `test_live_supabase_two_account_rls`, `scripts/check_live_privacy.py` | Signs in two existing accounts, creates/modifies/deletes private test rows and signs out. Reads local account secrets privately; populated file alone does not identify a safe target. Does not create users; saved coverage is conditional. |
| `scripts/check_live_workspace.mjs` | Can admin-create preconfirmed users and run searches, save/history writes and paid-provider work. Not approved by this planning request; preconfirmed users cannot establish signup-email acceptance. |
| `scripts/check_live_recovery.mjs` | Admin-generates recovery link, changes password, updates local account record and signs out. Does not establish email delivery. |

Even a negative write/RPC test can mutate data if the control is broken. Use only owner-approved fixture targets with a cleanup manifest. Do not run these scripts against arbitrary existing reports/accounts.

## Required access and owner inputs

- Existing development project identification is accepted. Specify permitted fixture records/accounts, whether a separate disposable project is needed, and the allowed cleanup boundary. Do not provide URLs/project identifiers or credentials in public reports.
- Two distinct dedicated users A/B with owner-controlled inboxes and no personal data. For signup acceptance, create them through the real email-confirmation flow only after approval; do not substitute admin-preconfirmed users. Confirm retention/deletion expectations.
- Existing `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, backend-only `SUPABASE_SECRET_KEY`; browser `VITE_SUPABASE_URL` and `VITE_SUPABASE_PUBLISHABLE_KEY`. The existing live test also expects `IDF_TEST_USER_A_EMAIL`, `IDF_TEST_USER_A_PASSWORD`, `IDF_TEST_USER_B_EMAIL`, `IDF_TEST_USER_B_PASSWORD`. Store privately, never paste values into chat/output. Read-only hosted schema/Auth metadata requires suitable owner dashboard/SQL access or a sanitized export; application keys alone do not establish full configuration visibility.
- Controlled inbox access, intended frontend origins/recovery callback, SMTP readiness, sender authorization and SPF/DKIM/DMARC status, link expiry/rate-limit settings and a finite email/test-attempt budget. SMTP credentials belong in the provider's approved secret configuration, not Vite or test logs. Supabase's default sender restricts recipients and is not a production delivery service; verify the actual setup before any delivery attempt. [Official SMTP guidance](https://supabase.com/docs/guides/auth/auth-smtp).

## Ordered implementation and testing plan — not executed

1. **Agree the acceptance boundary.** Carry Phase 1 limitations forward; accept existing development-role confirmation without assuming disposable data. Obtain approval for the precise accounts, fixture IDs, email count/window, session/password changes, worker interaction and cleanup. No paid-provider search is necessary for the initial Auth/RLS matrix.
2. **Read-only hosted inventory.** Compare ledger IDs and definitions with all four files using the OPERATIONS schema checklist. Include tables/columns, vector extension/version/dimension, index definitions, FKs, RLS expressions, effective grants/default privileges, RPC signatures/security/search paths/owners and exposed schemas. Inspect current Auth confirmation, signup/anonymous flags, password policy, session/refresh settings, Site URL/redirect allowlist, email templates/SMTP and link expiry/rate limits. Collect metadata only, not private rows or secret values. This determines whether any schema/settings correction is actually needed.
3. **Propose only evidenced fixes.** After implementation authorization, reproduce source risks with local fixture tests and make narrowly scoped fixes if demonstrated. Make saved-report coverage fail explicitly when its prerequisite is absent. Bind live harnesses to the approved project/accounts/fixture manifest and finite budgets; sanitize diagnostics. Prepare exact hosted diffs if inventory reveals drift; obtain separate approval before applying them. Do not replay migrations or change policies speculatively.
4. **Local regression gate.** Run offline API/auth/feedback tests excluding `live_auth` and `live`, PGlite policy tests, and mocked browser tests. Add refresh/401/recovery-error/account-switch cases and a complete role/RPC matrix where missing. Record exact commands/counts/skips/failures. These local results remain a separate evidence category. No Docker/WSL installation is assumed.
5. **Prepare approved hosted prerequisites.** Only after steps 1–4, apply separately approved settings/schema fixes if needed. Ensure confirmation remains enabled, appropriate redirects and working authorized sender/inboxes. Select a legitimately verified report fixture without weakening financial acceptance. Coordinate existing revalidation activity and fixture ownership so feedback tests cannot affect unrelated catalogue records.
6. **Real signup and confirmation.** Create A/B via normal signup, record actual delivered messages without storing their bearer links in reports, confirm unconfirmed login denial, then follow confirmation and verify successful login. Test expired and reused confirmation links with separately budgeted requests and actual configured expiry; do not disable confirmation or shorten unrelated settings to force success.
7. **Hosted isolation and authorization matrix.** With confirmed A/B sessions, check own history/saves/feedback, B read/update/delete denial, owner forgery/reassignment, no-token/invalid-token denial, shared catalogue reads, verification-write denial and every restricted RPC. Exercise API and direct Data API separately. Verify A's records are unchanged after negative attempts. Test jobs/leases only on approved owned fixtures and with bounded worker behavior; browser execution denial is distinct from service-worker ownership enforcement.
8. **Session and recovery matrix.** Verify login/logout scopes, refresh/rotation/reuse, expiry and revoked sessions through all relevant paths, including account switching while requests finish and multi-tab state. Send actual recovery email, follow its redirect, update password, verify new-password login and old-password failure. Test expired/reused recovery links both signed out and with the other user already signed in. Measure documented revocation windows rather than treating a successful sign-out response as proof of immediate access-token invalidation. Any unmet required semantics stays open pending an explicitly reviewed fix/decision.
9. **Cleanup and review.** Delete only approved run-created rows/accounts, checking foreign-key cascades and worker/job effects first. Revoke test sessions as approved. Record cleanup successes/failures and any retained fixtures. Consolidate fresh matrix evidence with failures/skips visible; Phase 2 closes only when hosted migration/Auth/two-account/privacy and delivered-email requirements genuinely pass. Phase 3 hosted acceptance and production launch remain separate gates.

Dependencies: hosted comparison precedes schema fixes; sender/redirect/confirmation readiness precedes emails; confirmed A/B accounts plus a known verified report precede isolation tests; recovery/session tests need controlled inboxes and permitted account changes. Cleanup must wait for owned jobs and tests to finish. Local fixture work can proceed independently after implementation authorization, even if SMTP/hosted access remains blocked.

## Explicit approvals before actions with side effects

This is an approval inventory, not an approval request to run anything now.

| Proposed action | Approval required |
| --- | --- |
| Local code/test/config implementation | A subsequent instruction to implement; this task authorizes planning docs only. |
| Create A/B accounts, sign in/out, refresh/revoke sessions, update passwords, issue/resend confirmation/recovery emails | Approve dedicated accounts/inboxes, finite attempts/email budget and intended account/session changes. These alter hosted Auth state even without SQL table writes. |
| History/save/feedback fixtures; negative table/RPC writes; worker/job processing | Approve exact isolated data scope, catalogue impact and worker behavior. Prior authorization for normal jobs does not authorize arbitrary acceptance fixtures. |
| Migrations/schema/RLS/grants/RPC or Auth/SMTP/redirect/session-policy changes | Review and explicitly approve each concrete proposed change after read-only inventory. No production changes under this plan. |
| Sender DNS changes or new mail service | Separate approval; no purchase or infrastructure change is assumed. |
| Cleanup, account deletion, fixture deletion or job cancellation | Approve scoped manifest, cascade consequences and retention; never bulk-reset a populated project. |
| Search/provider-consuming scripts | Separate bounded provider authorization if later required; earlier Phase 1 allowance is not reused. |

Inspection outcome: planning complete; implementation and hosted acceptance **not performed**. No tests were executed, so no fresh pass/fail counts are reported. No staging, commits, pushes, workflow dispatch or deployment occurred.
