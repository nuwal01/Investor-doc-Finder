# IDF database setup

12 December 2026 — The four October migrations below are the pre-change baseline. A fifth migration, `20261212094036_report_issues_report_id_index.sql`, adds the report FK index on feedback and has been validated in embedded PostgreSQL only. A fresh local replay produces eleven explicit secondary indexes. Hosted application remains pending owner review. [Supabase assessment](../docs/evaluations/supabase-findings-assessment-2026-12-12.md)

The current hosted project is owner-confirmed for development/testing; a separate production setup is planned. The owner confirmed on 20 November that it contains only synthetic/test data; this does not authorize hosted writes or deletion. Four local migrations define seven tables with RLS, including feedback/revalidation and review cooldown. Earlier evidence recorded applying the first two migrations to an empty schema; it does not establish the current hosted ledger, grants or RLS. Stage 1 remains access-blocked pending verified narrow metadata access. Do not reset the hosted database or replay migrations. See the [current owner workflow](../docs/evaluations/phase2-owner-readonly-workflow-2026-11-17.md).

Historical hosted checks covered login/logout, admin-generated recovery callbacks, catalogue persistence and two-account data checks. These do not close the current Phase 2 gates. Fresh hosted schema/Auth/privacy and delivered-email evidence remain pending. See [verification](../docs/VERIFICATION.md). Hosted commands below are reference instructions only: require separate approvals for account/session/email activity, fixture writes and cleanup; configured variables are not authorization.

The migration creates only `idf_*` tables and functions in `public` and enables the `vector` extension in `extensions`. It does not seed report URLs or company identities. The schema uses a 384-dimensional vector for metadata embeddings.

The local configuration and migration were generated with Supabase CLI **2.82.0**. Docker is required for the full local Supabase stack. From the repository root:

```powershell
npx --yes supabase@2.82.0 start
npx --yes supabase@2.82.0 db push --local
npx --yes supabase@2.82.0 migration list --local
```

Use the local URL and keys printed by `start` in the backend and web environment files described in the main README. A legacy local `anon` key can occupy the publishable-key variable and a legacy `service_role` key can occupy the server-only secret-key variable. New publishable and secret keys are sent only in `apikey`; signed-in user JWTs go in `Authorization`. Keep the server secret out of all `VITE_*` variables.

Auth redirects permit the local Vite workspace on localhost or 127.0.0.1 port 5173. The password recovery flow returns to `/?auth=recovery`. The local email inbox is at http://localhost:54324. Local email confirmation is disabled in the CLI defaults; configure confirmation and SMTP deliberately before future production use.

Shared companies and verified reports allow signed-in reads. Only the trusted backend can publish them or acquire discovery leases. History and saved reports require `auth.uid() = user_id` for reads and changes, including both sides of updates. Backend personal-data calls forward the user's JWT so these policies remain active. Lease and worker RPCs use `SECURITY INVOKER` with service-role execution grants. Signed-in feedback uses a public invoker wrapper and a caller-validated private definer to enqueue a review. Both internal tables have RLS enabled and zero policies.

The API does not accept arbitrary download URLs. It reads a verified report ID, applies safe fetching again, checks the stored SHA256, and marks changed or broken reports stale. Discovery leases expire after the configured search budget plus 30 seconds and release only for the matching owner.

Run the embedded PostgreSQL and pgvector migration/policy checks with:

```powershell
npm --prefix tests/db ci
npm --prefix tests/db test
```

These checks execute the real SQL in PGlite with simulated Auth roles and claims. The separate opt-in live test uses two existing accounts, checks history and saved-report RLS, and removes only rows it creates. Existing saves are retained. It never creates accounts. Put test account variables in local `.env`, then explicitly opt in from PowerShell:

```powershell
$env:IDF_RUN_LIVE_AUTH = "1"
uv run pytest tests/test_api.py -m live_auth
```

Required variables: `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `IDF_TEST_USER_A_EMAIL`, `IDF_TEST_USER_A_PASSWORD`, `IDF_TEST_USER_B_EMAIL`, and `IDF_TEST_USER_B_PASSWORD`. Use the dedicated migrated project. The explicitly enabled live browser helper can provision isolated accounts; their generated credentials stay in ignored `.local/live-accounts.json`. `scripts.check_live_privacy` uses those accounts without displaying credentials.

Official references checked during implementation: [API keys](https://supabase.com/docs/guides/getting-started/api-keys), [JWT validation](https://supabase.com/docs/guides/auth/jwts), [RLS](https://supabase.com/docs/guides/database/postgres/row-level-security), and [semantic search](https://supabase.com/docs/guides/ai/semantic-search). The [extension version change](https://supabase.com/changelog/extension-version-pinning-ignored) is reflected by creating `vector` without a version clause.
