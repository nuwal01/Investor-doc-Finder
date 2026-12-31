# Supabase findings assessment — 12 December 2026

> Dated Supabase record. Hosted access and writes require separate authorization. See [current status](../IDF-2.1-STATUS.md) and [database boundaries](../../supabase/README.md).

**Local disposition:** one foreign-key index migration prepared, two intentional RLS findings covered by regression tests, ten existing secondary indexes retained. Signup and recovery can display a compromised-password rejection and accept a retry. The hosted Auth warning remains open.

**Hosted evidence:** the supplied read-only assessment identified Investor Document Finder as `ACTIVE_HEALTHY`, PostgreSQL 17.12, region `ap-northeast-1`, with **no health-advisor findings**. The assessment supplied the unused-index count and FK column position. It did not supply per-index names, a statistics interval, a ledger or an effective grant inventory. This review used local files, disposable databases, browser fixtures and public vendor documentation. Hosted schema parity, Auth behavior, user isolation and delivered email remain open acceptance gates.

## Warning · `auth_leaked_password_protection`

**Deferred — Free plan limitation.** On 14 December 2026 the owner confirmed that project `mvgadwejgnqxzalsnefm` is on Free and chose to stay on Free during development/testing. The owner declined to upgrade to Pro solely for leaked-password protection. This Pro-and-above control is unavailable on the current plan. The Security Advisor warning remains an open security acceptance item.

When enabled, Supabase Auth checks proposed passwords against Have I Been Pwned's Pwned Passwords service. A match rejects signup or a password change, including the new password chosen after recovery. The current hosted project lacks that check. Requesting a reset link supplies only an email address. Existing users can still sign in with their current password. The installed SDK can return advisory `data.weakPassword` alongside a successful login. IDF currently accepts that session without displaying the advisory. [Supabase password security](https://supabase.com/docs/guides/auth/password-security)

| Flow | Source and observed behavior |
| --- | --- |
| Signup | `web/src/AuthDialog.tsx` calls `signUp` and checks `result.error` before either closing the dialog or showing the confirmation message. |
| Reset and update | `resetPasswordForEmail` returns to `/?auth=recovery`. In `web/src/App.tsx`, the SDK's `PASSWORD_RECOVERY` event binds the update dialog to the session's user ID. `updateUser({ password })` checks for an error before showing success or clearing the recovery URL. A marker or expired link alone cannot authorize the update. |
| Rejection and retry | The SDK creates an Auth error carrying the server's message. `errorMessage` in `web/src/types.ts` passes that text to the dialog's accessible alert. The form stays open, re-enables submit and accepts another password. |
| Configuration | `supabase/config.toml` sets local minimum length 8, no required character classes, email signup enabled, anonymous sign-in disabled, local email confirmation disabled and local recovery redirects. The November public settings observation recorded hosted email/signup enabled, anonymous signup disabled and email auto-confirm disabled. The 12 December advisor reported leaked-password protection disabled. The 14 December plan confirmation came from the owner. [Historical read-only evidence](phase2-stage1-readonly-inspection-2026-11-17.md) |

**Test without credentials or mail.** In `web/tests/workspace.spec.ts`, an invented, locally recognized sentinel makes the fixture return HTTP 422, `weak_password`, and reason `pwned` to the real SDK on signup and recovery update. Both cases assert the password-choice alert and absence of success, then retry with a different invented input. The recovery test checks the successful update belongs to the callback user. No breach database query is necessary. Existing cases cover invalid login, reset acknowledgment, expired/reused links and account switching. The historical admin-generated callback harness tests a different path and cannot establish inbox delivery. [Auth password-strength implementation](https://github.com/supabase/auth/blob/master/internal/api/password.go)

**Before production approval**, the owner must reconsider the plan and leaked-password protection for the intended production project and record the decision. If enablement is approved on an eligible plan, the control is **Authentication → Sign In / Providers → Email → Prevent use of leaked passwords**. Verify the saved state and refreshed Security Advisor result before closing the warning. [Email provider settings](https://supabase.com/dashboard/project/_/auth/providers?provider=Email)

## Info · `rls_enabled_no_policy` on two internal tables

Both tables deliberately use default-deny RLS for ordinary clients. The four October migrations grant `service_role` table access. The local role fixture models its `BYPASSRLS` attribute. In `src/memory/catalogue.py`, `SupabaseREST.request` uses the publishable key plus the user's JWT for user-scoped calls. Backend calls without a user token use the server secret or legacy service-role key. No policy or privilege migration is warranted.

| Table | Components, callers and authority |
| --- | --- |
| `public.idf_search_leases` | Migration `20261014181841` enables RLS, revokes table privileges from `anon` and `authenticated` and grants neither role a lease policy. The search controller calls `PostgresCatalogue.lease` to acquire, retry and release through the backend. Only `service_role` among application roles can execute the invoker acquire/release RPCs. Acquisition removes expired leases. Release requires the matching key and owner. |
| `public.idf_revalidation_jobs` | Migration `20261020093819` revokes all table privileges from PUBLIC, `anon` and `authenticated`. The backfill script's explicit enqueue path inserts via `FeedbackStore.enqueue`. `RevalidationWorker` uses service-only invoker claim/finish RPCs. The signed-in issues API also deliberately allows **indirect** creation/reuse of a job. `FeedbackStore.submit` forwards the user's JWT to the public invoker wrapper. Its private, empty-search-path definer validates the caller, report and feedback, enforces a per-user limit and deduplicates. Migration `20261021142430` adds the 24-hour reopen path and removes client execution of the original helper. The client receives its own issue/status. The private definer runs with its owner's authority. Direct job access and choosing worker outcomes require separate privileges. |

Previously, tests covered anonymous reads, some signed-in denials, feedback isolation and privileged RPC denial. `tests/db/inspection.test.mjs` now checks both tables' RLS flags, zero policies and effective table and column rights for both client roles and the service fixture. `tests/db/policies.test.mjs` exercises signed-in SELECT/INSERT/UPDATE/DELETE denial on both tables and runs worker claim/finish and lease acquire/release under the simulated service role. This establishes the migrated local design. Hosted PUBLIC/inherited/default grants, RPC ownership and actual role attributes require separate metadata evidence.

## Info · `unindexed_foreign_keys`

Local PostgreSQL catalog inspection after the four original migrations resolved `pg_constraint.conkey[1]` to attribute **2**, `public.idf_report_issues.report_id` (UUID), referencing `public.idf_reports.id`. The constraint is `idf_report_issues_report_id_fkey` with default `NO ACTION` on delete/update. The four existing issue indexes were:

| Index | B-tree keys in order |
| --- | --- |
| `idf_report_issues_pkey` | `id` (primary key) |
| `idf_report_issues_user_id_job_id_category_key` | `user_id, job_id, category` (unique) |
| `idf_report_issues_owner` | `user_id, report_id` |
| `idf_report_issues_job` | `job_id` |

Owner feedback reads filter on both owner and report. Worker propagation filters on job. The application normally upserts or quarantines reports and preserves their IDs. When a parent report is deleted or its ID updated, PostgreSQL must check for referencing issues across **all** owners. A report-leading index lets that check locate matches, including establishing that none exist, without scanning the issue table as it grows. There is no measured hosted speedup. [PostgreSQL foreign keys](https://www.postgresql.org/docs/17/ddl-constraints.html#DDL-CONSTRAINTS-FK)

The pinned CLI 2.82.0 generated the file with `supabase migration new report_issues_report_id_index`. The migration adds one ordinary nonunique B-tree. Replaying the full chain changed the count of valid, unconditional, report-leading indexes from zero to one. The index adds disk space and maintenance/WAL on issue inserts, deletes and report-key changes. The initial build scans the table and blocks concurrent writes while permitting reads. The pinned runner batches the statements and ledger insert transactionally, which precludes `CREATE INDEX CONCURRENTLY` in this migration. [Prepared migration](../../supabase/migrations/20261212094036_report_issues_report_id_index.sql) · [CLI runner](https://github.com/supabase/cli/blob/v2.82.0/pkg/migration/file.go) · [PostgreSQL index creation](https://www.postgresql.org/docs/17/sql-createindex.html)

**Owner release decision.** Keep version `20261212094036` pending until an authorized review confirms the target has the same FK and lacks a valid, equivalent leading index under any name. Review table size and write activity and choose a window that can tolerate the write lock. If drift or unacceptable blocking is found, defer and review a separate rollout. No hosted migration, ledger reconciliation or SQL execution was performed.

## Info · ten unused indexes

The four-migration baseline contains exactly ten explicitly created secondary indexes, separate from PK/unique indexes. The table maps the ten local candidates to their query paths. Matching these names to the ten hosted rows is **inferred from the baseline and count**. Dates identify the defining migration, not the hosted build or statistics reset date. The only supplied usage evidence is the advisor observation. A quiet development project, small tables, optional retrieval and infrequent FK maintenance can all produce zero observed scans.

| Local index | Defined (2026) | Decision | Query or integrity operation |
| --- | --- | --- | --- |
| `idf_reports_exact_idx` | Oct 14 | Keep | `PostgresCatalogue.exact` filters by company, type and language, optionally by end year, and orders newest first. The upsert unique key uses the period text. |
| `idf_reports_embedding_idx` | Oct 14 | Keep | HNSW cosine operator class matches `idf_match_reports` distance ordering and limit. `idf_suggest_companies` also computes distances but groups by company. Its aggregation alone does not establish HNSW use. Exact metadata checks still gate reuse. |
| `idf_history_owner_idx` | Oct 14 | Keep | `PersonalStore.history` filters by user and orders by creation time descending, limited to 100. |
| `idf_history_report_idx` | Oct 14 | Keep | Report-side FK lookup for `ON DELETE SET NULL` preserves history when a parent disappears. |
| `idf_saved_owner_idx` | Oct 14 | Keep | Owner's newest 100 saves in `PersonalStore.saved`. The owner/report uniqueness check serves a different ordering. |
| `idf_saved_report_idx` | Oct 14 | Keep | Report-side `ON DELETE CASCADE` across owners. The owner-first unique index supports save/unsave and deduplication. |
| `idf_search_leases_expiry_idx` | Oct 14 | Keep | Acquire deletes all expired leases by `expires_at`. Single-key contention and release use the PK. |
| `idf_revalidation_pending` | Oct 20 | Keep | Partial `available_at` index for queued/processing rows. Claim filters by due time or expired lease and orders by availability then ID with `SKIP LOCKED`. |
| `idf_report_issues_owner` | Oct 20 | Keep | `FeedbackStore.own` lists one user's issues for one report. The new report-only index and the deduplication unique index serve different predicates. |
| `idf_report_issues_job` | Oct 20 | Keep | Claim, finish, expired final attempts and cooldown reopening propagate status by job ID. Also covers the job FK. |

No removal candidate has demonstrated redundancy. Any later proposal needs the individual advisor names, index definitions and sizes, statistics reset/observation dates and representative query plans and activity across search, owner lists, feedback, worker and maintenance cycles. The December index is outside the original ten. [Catalogue and lease SQL](../../supabase/migrations/20261014181841_idf_catalogue_privacy_leases.sql) · [Feedback and queue SQL](../../supabase/migrations/20261020093819_report_issues_revalidation.sql) · [Personal queries](../../src/memory/personal.py) · [Feedback queries](../../src/memory/feedback.py)

## Validation on 12 December

| Local check | Result |
| --- | --- |
| Full backend suite, `python -m pytest tests -q -rs` | **395 passed, seven skipped**, 269.20 s. Skips were one opt-in live Auth test, three live discovery tests and three POSIX-only tests on Windows. Browser-runtime fixtures were enabled. One Starlette TestClient deprecation warning. |
| Embedded PostgreSQL/pgvector, `node --test tests/db/policies.test.mjs tests/db/inspection.test.mjs` | **19 passed**, zero skips. Includes direct client denial, private feedback RPC, worker-role operations, owner isolation, exact/vector matching and catalog checks. |
| Migration validation | The new FK index assertion first failed on the four-migration schema at the missing index. Both suites then replayed the five-file chain. A separate transaction-per-file replay checked unique ordered version prefixes, resolved column 2 and compared the actual index catalogs before and after the fifth file. |
| Desktop/mobile Playwright, `node web/node_modules/playwright/cli.js test --config web/playwright.config.ts` | **50 passed**, exit 0. Includes compromised-password rejection and successful retry on signup and recovery update in both viewports. Auth and API HTTP were mocked. The loopback Vite fixture server required manual shutdown after all 50 cases passed to let the runner exit. |
| Ruff, `python -m ruff check src tests scripts` | Passed. |
| TypeScript, `node web/node_modules/typescript/bin/tsc -b web --force` | Passed, including the modified browser tests. |
| Production build, Vite with `web/vite.acceptance.config.ts` | Passed, 1,971 modules transformed using fixture public configuration. Vite reported its future native-loader import warning and the separate output directory. |

## Acceptance handoff

1. **Auth.** Carry the Free-plan deferral and open warning into the production approval review. The local signup and recovery tests establish the UI's response to a simulated rejection. Hosted enforcement, controlled-inbox delivery, real sessions and two-account isolation require separate evidence.
2. **Database:** the owner decides whether to authorize the FK index rollout once equivalent-index, target and lock-window checks are available. The baseline metadata-only access design and deferred ledger permission retain their existing limits. [Owner preflight and decision record](supabase-migration-20261212094036-owner-preflight.md)
3. **RLS and index retention:** keep the two policy-free tables and all ten existing indexes. A future authorized metadata review can reconcile individual advisor names and effective hosted grants. The connected health result and local tests do not establish hosted acceptance.
