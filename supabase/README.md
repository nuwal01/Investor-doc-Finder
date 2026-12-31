# IDF 2.1 database and Auth

> **2.1 preview update.** [Clerk session and database flow](../docs/architecture/IDF-2.1-AUTH-ARCHITECTURE.md) and [rollout instructions](../docs/implementation/IDF-2.1-CLERK-MIGRATION-PLAN.md) supersede legacy Supabase login and deployment examples below. Leave the production domain unchanged.

The intended staging integration uses the existing shared project. Twenty isolated SQL/RLS checks passed locally. Hosted schema parity, effective permissions, isolation, worker authorization, controlled inbox recovery and production restore remain open. Migration 20261212094036 is prepared locally and requires hosted index preflight before owner approval.


## Auth diagnostics

28 December 2026. The existing project's public `GET /auth/v1/settings` returned 200 with email enabled, signup allowed and automatic confirmation off. The local project URLs and publishable keys matched. These checks do not verify email delivery, dashboard redirect settings or an individual password. The supplied Auth logs show rejected credentials and repeated signup. Neither identifies the precise credential problem.

One browser client persists and refreshes sessions. [Signup](https://supabase.com/docs/reference/javascript/auth-signup) can mask an existing address. Display the same guidance for either result. [Password login](https://supabase.com/docs/reference/javascript/auth-signinwithpassword) sends the password unchanged. [Auth events](https://supabase.com/docs/reference/javascript/auth-onauthstatechange) control the workspace. [Recovery](https://supabase.com/docs/reference/javascript/auth-resetpasswordforemail) requires a recovery event and a matching session at update time. No separate profile insert is required for login. FastAPI checks the current bearer with Auth on protected requests and requires a registered UUID. A private API failure alone does not establish an incorrect password.

Dashboard review pending approval for changes. Under Authentication check URL Configuration for the intended Site URL and exact local redirects `http://127.0.0.1:5173` and `http://127.0.0.1:5173/?auth=recovery`. Add missing local entries only if this project is approved for local callbacks. Preserve confirmation. Compare Email provider password policy with the UI minimum of eight for new passwords. Check SMTP sender, template confirmation links, delivery logs and rate limits before retrying. Do not increase limits or change Site URL to diagnose a password rejection. Test delivered links and two-user isolation only with authorized disposable accounts.

[Release status](../docs/IDF-2.1-STATUS.md) · [Local setup](../docs/README.md) · [Staging configuration](../docs/RENDER.md) · [Recovery](../docs/OPERATIONS.md#backup-and-isolated-restoration)

## Environment boundaries

| Environment | Evidence and permissions |
| --- | --- |
| Local fixtures | Disposable PGlite PostgreSQL with pgvector and simulated Auth. On 23 December the two policy/inspection suites passed 20 tests. The 21 December full run included one additional recovery case with three fresh synthetic restores. |
| Historical hosted development | Earlier login and callback checks and the first two recorded migrations do not establish current parity. The owner described synthetic data on 20 November. Treat this as a dated observation. The metadata-only inspection remains blocked, ledger access deferred and Support response unverified. |
| Hosted staging | Requires its own project, reviewed schema and grants, staging-only server credentials and worker authorization. Hosted account, RLS, email and recovery tests remain outstanding. |
| Production | No production validation or changes authorized. Keep credentials and data isolated from staging. |

## Local schema

The [migration directory](migrations/) contains five SQL files. Review the versions approved for the target individually. The candidate ZIP excludes SQL.

| Version | Purpose |
| --- | --- |
| [20261014181841](migrations/20261014181841_idf_catalogue_privacy_leases.sql) | Company/report metadata, 384-dimensional vectors, history, saves, leases, policies and RPCs |
| [20261014182131](migrations/20261014182131_semantic_company_suggestions.sql) | Semantic issuer suggestions |
| [20261020093819](migrations/20261020093819_report_issues_revalidation.sql) | Owner feedback, private submission and leased revalidation |
| [20261021142430](migrations/20261021142430_revalidation_review_cooldown.sql) | Review cooldown and private function permissions |
| [20261212094036](migrations/20261212094036_report_issues_report_id_index.sql) | Feedback report-ID index. Hosted application remains on hold pending [index preflight](../docs/evaluations/supabase-migration-20261212094036-owner-preflight.md). |

All seven public tables enable RLS. Authenticated users read `idf_companies` and `idf_reports`. They manage only their own `idf_history` and `idf_saved` rows. They read their own `idf_report_issues` and submit through `idf_submit_report_issue` and its private helper. `idf_search_leases` and `idf_revalidation_jobs` have no browser policies. API personal operations forward the signed-in JWT. The legacy service-role JWT and newer server secret each belong only on the backend.

The current SQL grants the service role broad IDF table rights. Effective hosted rights require inspection. A configured API automatically starts a serial worker that can call `idf_claim_revalidation` and `idf_finish_revalidation`, read company/report records and conditionally replace or quarantine evidence. These RPCs are restricted to the service role. The backend also publishes shared records and coordinates leases. Obtain approval for these operations before startup. [Service wiring](../src/api/services.py) · [Feedback store](../src/memory/feedback.py)

## Local verification

From the repository root, the following full suite runs migrations in disposable local databases. Only run it when local migration execution is in scope.

```powershell
npm.cmd --prefix tests/db ci
npm.cmd --prefix tests/db test
```

The package script includes `policies.test.mjs`, `inspection.test.mjs` and `recovery.test.mjs`. The [local CLI configuration](config.toml) permits loopback port 5173, uses inbox port 54324 and has local email confirmations disabled. For a separately authorized, empty local CLI stack, the historical CLI version was 2.82.0. Check local state with `npx --yes supabase@2.82.0 migration list --local`. Never treat local configuration as a description of hosted Auth.

## Hosted checks still required

1. Confirm the intended isolated project. Obtain supported metadata-only access or a sanitized export through the [inspection handoff](../docs/evaluations/supabase-hosted-inspection-handoff-2026-12-14.md). Compare table/column definitions, RLS policies, indexes, role membership, grants, function security and extension compatibility. Ledger collection needs separate approval. No SQL Editor, administrative role or service key for inspection.
2. Review schema differences before seeking permission for any provisioning or migration. Store keys privately. The API and browser must point to the same staging project. Configure the exact HTTPS confirmation origin and `/?auth=recovery` return URL.
3. With separate approval for accounts, inboxes, writes and cleanup, verify signup, confirmation, sign-in/out, expired links, recovery and session switching. Exercise two-account reads, changes and denials for history, saves and issues. Check anonymous denial and privileged RPC boundaries. Keep email links and tokens out of logs.
4. Prove real backup coverage, isolated restoration and compatible rollback before production. Preserve authorization, target, timestamps and redacted results.

Official references checked during implementation: [API keys](https://supabase.com/docs/guides/getting-started/api-keys), [JWT validation](https://supabase.com/docs/guides/auth/jwts), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), and [semantic search](https://supabase.com/docs/guides/ai/semantic-search). The [extension version change](https://supabase.com/changelog/extension-version-pinning-ignored) is reflected by creating `vector` without a version clause.
