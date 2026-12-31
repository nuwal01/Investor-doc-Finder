# IDF 2.1 Clerk migration plan

## Pre-implementation audit · 31 December 2026

Clean qualification branch at 260ae45. Root AGENTS.md absent. Reviewed docs/AGENTS, context, README, PRD, TODO, architecture, API, Render, status, database guide and migrations. The Vite SPA uses Supabase JS 2.117.3 for stored sessions, email/password, recovery and token refresh. App remounts the workspace by UUID. Private views require a session. FastAPI current_user calls /auth/v1/user. Search creates private history before dispatch and finishes asynchronously. Poll, clarify, PDF, issues, history and saved routes require a bearer. Personal PostgREST calls forward it. Catalogue and worker operations use separate server authority.

All seven tables have RLS locally. Companies and reports allow authenticated reads. Leases and jobs have no browser policy. History, saved and issues reference auth.users UUIDs with cascading deletion. The first two check auth.uid() for CRUD. Issues check it for reads and both private submission functions. Clerk subjects are strings. Hosted aggregate checks for users and the three personal tables returned 401 even after retry. Live counts, grants, ownership and schema drift remain unknown. No hosted SQL executed.

Supplied Vercel preview returned 200 and its public bundle contains the specified Render and Supabase origins. web/vercel.json specifies Vite, npm ci --include=dev, npm run build:render, dist and SPA fallback. Git deployment is disabled for this branch. Guarded build allows three public settings. No local Clerk configuration detected. Node minimum 22.12. Render public health, ready and live each returned 200 without Access-Control-Allow-Origin for the preview. OPTIONS /api/search with authorization and content-type returned 400. Anonymous POST /api/search with RR Kabel 2022 annual report returned 401. OpenAPI paths match. CORS blocks browser reads and the UI labels every failed health fetch as a local outage. Private Render/Vercel settings unverified. Legacy deployment recorded on main. Do not repoint it or start a worker against unreviewed data.

## Owner checklist in rollout order

1. Sign in to the intended Clerk development instance. Under Configure, enable email/password, required email verification and email-code password recovery. In [Supabase integration](https://clerk.com/docs/guides/development/integrations/databases/supabase) activate native integration and record the Clerk domain. Verify new sessions include role authenticated. Use the instance publishable key in Vercel Preview. No JWT template.
2. In Supabase project mvgadwejgnqxzalsnefm review authentication providers and existing users, migration ledger, current grants and all authenticated policies, including non-IDF schemas. Run the three scripts/inspect_phase2_*_readonly.sql inspections with a read-only role. Confirm counts and references without exporting personal data.

~~~sql
select count(*) from auth.users;
with refs as (
  select 'saved' as source,user_id from public.idf_saved union all
  select 'history',user_id from public.idf_history union all
  select 'issues',user_id from public.idf_report_issues
)
select source,count(*),count(distinct user_id),count(*) filter (where u.id is null) as orphaned
from refs left join auth.users u on u.id=refs.user_id group by source;
~~~

3. Stop on drift, unexpected issuers, unapproved worker access or unrelated grants to authenticated. Confirm a restorable backup. Rehearse on an isolated copy before owner review of supabase/migrations/20261231000100_clerk_owners.sql. It takes exclusive locks on three tables and replaces owner foreign keys. Schedule a quiet window. After approval apply the reviewed migration and configure the single row below using the actual issuer and stable preview origin. Confirm the existing Supabase JWT issuer matches first. Never leave third-party trust enabled with an empty configuration.

~~~sql
insert into idf_private.clerk_config(issuer,supabase_issuer,origins)
values ('https://<Clerk-domain>', 'https://mvgadwejgnqxzalsnefm.supabase.co/auth/v1',
        array['https://<preview-host>']);
~~~

4. In Supabase Authentication → Third-Party Auth → Add integration → Clerk enter the matching Clerk domain and save. Keep Supabase Auth enabled. Sign out and back in to renew claims. The registration RPC takes no arguments. Verify it returns a stable, different UUID for each approved test user.
5. Verify Render service source and revision. Preserve the legacy service if it tracks main or serves production. Use a preview-only revision of this same FastAPI app with the approved worker destination. Set CLERK_ISSUER and CORS_ORIGINS per the [environment matrix](IDF-2.1-ENVIRONMENT-VARIABLES.md). Example for the original preview only, replace with the actual active origin after redeploy.

~~~json
["https://investor-doc-finder-xwvu16ot7-shreynuwal01gmailcoms-projects.vercel.app"]
~~~

6. Use Vercel Settings → Environment Variables → Preview for the four build inputs. Create a Preview from the qualification commit under Deployments. Confirm its actual hostname matches Clerk redirect settings, Render CORS and the private origins array. Prefer a stable branch alias. Rebuild after changes. Check OPTIONS permits Authorization and Content-Type, then run the [acceptance checklist](../evaluations/IDF-2.1-PREVIEW-ACCEPTANCE.md).

## Compatibility and rollback

No account import or automatic linking. Existing accounts continue on the legacy paired UI/API. The same email in Clerk starts a separate library. Before a future migration verify control of both accounts, deduplicate identities, audit password-hash compatibility and OAuth continuity, retain the Supabase UUID as a stable external reference and review a one-to-one link migration separately. Do not overwrite passwords, reassign rows or delete accounts.

For rollback restore the prior paired frontend/API revisions and settings. Keep the registry, configuration and data when Clerk owners exist. If no Clerk identity has enrolled and trust has been removed after checking other consumers, review supabase/rollback/20261231000100_clerk_owners.sql. It refuses to orphan Clerk owners. Confirm legacy access, owner counts, cascading foreign keys and feedback submission on the restored copy. No hosted SQL or trust changes were made in this run.
