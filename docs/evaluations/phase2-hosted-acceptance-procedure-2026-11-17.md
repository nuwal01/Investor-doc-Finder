# Hosted Phase 2 acceptance procedure — proposed, not executed

> Dated Supabase record. Hosted access and writes require separate authorization. See [current status](../IDF-2.1-STATUS.md) and [database boundaries](../../supabase/README.md).

20 November access proposal: **PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED**. See the [minimum-privilege profile](supabase-minimum-privilege-access-proposal-2026-11-20.md) and [evidence/approval checklist](supabase-inspection-evidence-checklist-2026-11-20.md). Baseline catalog inspection excludes optional ledger access and all queue/lease row counts. No existing role is verified; PUBLIC/inherited permissions can prevent a dedicated role meeting the strict profile. Local SQL tests: **15 passed, zero failures/skips**. No hosted operation or permission change. This proposal supersedes broader generic inspection examples; current synthetic-only data confirmation remains valid.

17 November 2026. Local Phase 2 implementation is accepted for its approved scope. This document authorizes nothing. No hosted connection, SQL query, account creation, mail, fixture write, worker start or test was performed while preparing it. Only local planning documents changed.

The [requirement matrix P2-01–P2-18](phase2-auth-rls-email-plan-2026-11-16.md) remains the acceptance checklist. The [local implementation report](phase2-local-auth-2026-11-17.md) records 383 backend passes/four live skips, 12 embedded SQL passes and 46 mocked browser passes; those are historical local evidence, not hosted results. Phase 1 revocation remains owner-confirmed, not independently inspected; exact historical credential-value absence remains unprovable. Krishana remains unverified / `source_unavailable`. No production-readiness claim.

## 1. Approval boundaries and prerequisite record

Use a private run manifest, with public reports referring only to aliases A, B, C, R, H-A/H-B, S-A/S-B, I-A/I-B, J and L. Record the run UUID, operator, permitted destination, source/build identity, settings snapshot time, expected fixture IDs, creation timestamps and pre/post record hashes. Never put credentials, tokenized links, inbox addresses, private endpoints or raw user rows in reports.

The configured project's dedicated development role is already owner-confirmed. That is not proof it is empty or disposable. Before any test writes, the owner must approve its fixture/data boundary. **If it contains non-test jobs, leases or catalogue data that could be affected, use a separately authorized empty acceptance destination or leave those tests blocked.** Creating another project, provisioning its schema or purchasing services requires separate approval. Never reset the existing project.

Proposed bounded run, subject to owner approval: two new accounts, two controlled inboxes, at most **eight requested Auth emails** (four confirmation, four recovery), at most **120 Auth requests, 200 Data API requests and 80 application API requests**, serial execution, no automatic retries, no paid-provider searches. Mail-provider automatic delivery retries can occur independently and must be recorded; the request cap is not a guarantee of exactly eight delivered messages. Budget exhaustion or rate limiting stops the relevant case; extra attempts need approval. Wait for actual configured expiries and cooldowns rather than changing settings. No broad mailbox search or account enumeration.

### Operation and approval register

Each case below inherits its listed approval(s). Reversible means operational recovery is possible, not that audit events or sent messages can be erased.

| Approval / operation | What it does and hosted resource affected | Read/write | Reversibility | Approval required before execution |
| --- | --- | --- | --- | --- |
| A1: baseline destination/config inventory | Privately compare project identity; inspect catalog definitions/effective privileges through a verified minimum-privilege route; separately review permitted dashboard Auth/email settings. Excludes migration ledger and all row/queue/lease counts. | Metadata read only; dashboard access may leave provider audit logs | No application state change | Baseline design is approved, but access profile is unverified and operational inspection is not yet authorized. Explicit resumption approval is required. |
| A1L: optional migration version inventory — DEFERRED | Read only `supabase_migrations.schema_migrations.version`, if its narrow access is separately verified | Metadata read only; no other ledger columns or application rows | No application state change | Separate capability and execution approval; not included in A1 or the owner-approved baseline design |
| A2: inbox preparation | Create/select A/B mailboxes or aliases, configure rules/retention in the owner's mail system | Read; mailbox/rule creation is a write | Rules/aliases usually removable; delivered mail is not recallable | Owner-approved two inboxes and any mailbox/rule change; no automatic purchase |
| A3: sender configuration, only if necessary | Configure Supabase SMTP, sender identity/templates and provider DNS/authentication | Settings/DNS writes, potentially project-wide | Previous settings may be restored, mail/audit effects cannot | Separate approval of exact SMTP/template/DNS diff; credentials entered privately |
| A4: Auth/URL settings, only if necessary | Signup/confirmation/password/session policies, Site URL and redirect allowlist | Settings writes, potentially all users | Configuration can be restored; issued/revoked sessions and mail are not undone | Separate approval per concrete Auth/redirect/session change; never disable confirmation to pass |
| A5: schema/policy remediation, only if necessary | Migrations, tables/indexes/functions/grants/RLS/extensions | Database DDL/security writes | Not assumed reversible; requires reviewed compatibility/rollback plan | Separate approval of exact SQL/migration; never automatic replay |
| A6: A/B Auth and email tests | Signup, resend, consume links, login, refresh, logout/revoke and update password; `auth.users`, identities/sessions/refresh state, email transport/audit records | Writes, including failed-attempt counters; some token/user checks read | Sessions can be recreated, not restored; old links/sessions/password state not automatically recoverable; email irreversible | Approve two identities/inboxes, email/request caps and password/session changes |
| A7: fixture provisioning and own-data tests | Insert approved C/R if needed; create/read/update/delete H/S and feedback I/J | Database reads/writes | Only run-created fixture rows may be deleted; audit history remains | Approve exact manifest, legitimately verified report source and allowed row counts; no customer data |
| A8: negative authorization tests | Attempt foreign-owner/table/RPC writes against manifest targets; read denials under A/B/anon | Reads plus **attempted writes**; faulty controls could actually mutate | Not guaranteed; constrained fixtures and preimages required | Explicit negative-write approval, not merely read-only permission |
| A9: API/worker/job acceptance | Start/use one normal API instance against the isolated target; submit feedback, claim/finish jobs, exercise lease ownership | Can write J/I, leases and report verification state; worker may fetch official public source | Job/verification effects not assumed undoable | Separate operational approval, exclusive acceptance queue/leases, bounded fixture scope and no paid-provider discovery |
| A10: cleanup | Revoke test sessions, delete exact I/J/H/S/L/C/R run-created rows and optionally A/B Auth users/mailboxes | Destructive writes | Deletion irreversible without a separately verified backup; do not assume account recreation restores UUIDs | Approve final ID manifest, cascades, retention and account deletion separately; retention is allowed instead |
| A11: private evidence collection | Read only run-owned inbox messages, provider event/status metadata, fixture rows and metadata; store sanitized results locally | Hosted reads; local evidence writes | Local artifacts deletable; provider audit remains | Approved inbox/evidence access and retention; no raw credentials/links in traces |

Read-only metadata approval does not approve clicking Auth links: opening a confirmation/recovery link consumes a token and can establish a session. Likewise login/logout/refresh are not read-only connectivity probes.

## 2. Read-only hosted comparison before account creation (A1)

19 November clarification: current development purpose is confirmed, real-user data scope is not. The [owner workflow](phase2-owner-readonly-workflow-2026-11-17.md) supersedes the earlier generic SQL-session examples below: verify an existing narrow role/profile, obtain resumption approval, then run the two reviewed inspection scripts. No ordinary dashboard `postgres`, service-role or administrator shortcut is permitted. Local PGlite script tests are not hosted access evidence. Current permission remains local work only; do not connect or run hosted SQL yet.

1. Verify the approved destination privately against dashboard and local target configuration without printing values. Do not start IDF: `src/api/main.py` starts revalidation in its normal lifespan.
2. Use a read-only transaction in an authorized SQL session. Run the metadata-only SELECT statements in `docs/OPERATIONS.md` under “Establish an isolated acceptance destination,” surrounded by `BEGIN TRANSACTION READ ONLY;` and `ROLLBACK;`. They query ledger, tables, indexes, policies, grants, functions, schemas, columns and constraints. Do not call application RPCs to discover whether they write.
3. Compare all four ledger versions and matching local definitions: `20261014181841`, `20261014182131`, `20261020093819`, `20261021142430`. Identify missing/extra/changed definitions. A ledger match alone is insufficient. Compare semantic SQL definitions; store any raw function bodies only privately after checking for embedded sensitive literals.
4. Add the following metadata comparisons in the same read-only transaction. These are proposed queries, not executed evidence:

```sql
-- Actual vector extension/schema and rendered SQL types (including vector(384)).
select e.extname, e.extversion, n.nspname
from pg_extension e join pg_namespace n on n.oid=e.extnamespace
where e.extname='vector';
select n.nspname, c.relname, a.attname,
       format_type(a.atttypid,a.atttypmod) as sql_type
from pg_attribute a join pg_class c on c.oid=a.attrelid
join pg_namespace n on n.oid=c.relnamespace
where n.nspname='public' and left(c.relname,4)='idf_'
  and a.attnum>0 and not a.attisdropped order by c.relname,a.attnum;
-- Effective ACLs, including inherited/PUBLIC privileges, not only explicit grants.
select r.rolname,c.relname,c.relrowsecurity,c.relforcerowsecurity,
       pg_get_userbyid(c.relowner) as owner,p.privilege,
       has_table_privilege(r.oid,c.oid,p.privilege) as allowed
from pg_roles r cross join pg_class c
join pg_namespace n on n.oid=c.relnamespace
cross join (values ('SELECT'),('INSERT'),('UPDATE'),('DELETE'),('TRUNCATE'),('REFERENCES'),('TRIGGER')) p(privilege)
where r.rolname in ('anon','authenticated','service_role')
  and n.nspname='public' and left(c.relname,4)='idf_' and c.relkind='r'
order by c.relname,r.rolname,p.privilege;
select r.rolname,n.nspname,p.proname,pg_get_function_identity_arguments(p.oid) as arguments,
       pg_get_userbyid(p.proowner) as owner,p.prosecdef,p.proconfig,
       has_function_privilege(r.oid,p.oid,'EXECUTE') as allowed
from pg_roles r cross join pg_proc p join pg_namespace n on n.oid=p.pronamespace
where r.rolname in ('anon','authenticated','service_role')
  and ((n.nspname='public' and left(p.proname,4)='idf_') or n.nspname='idf_private')
order by n.nspname,p.proname,arguments,r.rolname;
select pg_get_userbyid(d.defaclrole) as owner,n.nspname,d.defaclobjtype,d.defaclacl
from pg_default_acl d left join pg_namespace n on n.oid=d.defaclnamespace
where n.nspname in ('public','idf_private','extensions') or d.defaclnamespace=0;
select parent.rolname as granted_role,member.rolname as member,parent.rolbypassrls,
       member.rolinherit,member.rolsuper,member.rolbypassrls as member_bypassrls
from pg_auth_members m join pg_roles parent on parent.oid=m.roleid
join pg_roles member on member.oid=m.member
where member.rolname in ('anon','authenticated','service_role');
```

Also inspect any additional IDF views/sequences/triggers, column-specific grants, role memberships beyond the first hop, schema USAGE/CREATE and exposed Data API schemas. Unexpected objects/privileges are discrepancies requiring review, not permission to change them. SQL/REST schema-cache behavior and function access must later agree.

Expected objects/access:

| Object group | Required comparison |
| --- | --- |
| `idf_companies`, `idf_reports` | Authenticated shared SELECT only; trusted server publication; RLS enabled. Company identity uniqueness, report company FK/exact report identity, SHA-256/evidence constraints, vector(384), exact lookup and HNSW index definitions. |
| `idf_history`, `idf_saved` | Own-row CRUD; `auth.uid()=user_id` on SELECT/DELETE and both USING/WITH CHECK for UPDATE; INSERT WITH CHECK. Unique user/report save and owner indexes. Auth user FK cascades; history report FK SET NULL; saved report FK CASCADE. |
| `idf_report_issues` | Own-row authenticated SELECT only; no direct browser writes. User/report/job FKs and deduplication/indexes. Auth-user deletion cascades issues; deleting jobs/reports is constrained by remaining issues. |
| `idf_search_leases`, `idf_revalidation_jobs` | No browser/anon table access; service-only operations, RLS, bounded status/attempt/lease definitions. |
| Read RPCs | Resolve/match/suggest explicitly available to authenticated roles; anonymous denied. Compare signatures, filters, invoker security and empty search path. |
| Write RPCs | Company/report upsert, acquire/release lease, claim/finish revalidation service-only; all overloads checked. |
| Feedback helpers | Public submission wrapper intentionally authenticated; controlled private definer helper checks user and limits. `idf_private.submit_issue_once` must not be callable by browser roles. Private schema must not be exposed as a Data API schema. |

Record current hosted Auth settings **without changing them**: email provider/signup, confirmation required, anonymous signup, password policy/secure password change, JWT TTL, refresh rotation/reuse interval, session timeout policies, email OTP/link lifetime, rate limits, Site URL, redirects, templates, SMTP enabled/sender status and relevant Auth hooks. Record no SMTP password. Compare local `supabase/config.toml` only as local configuration: email confirmation false, secure password change false, JWT/OTP 3600 seconds, refresh rotation true/reuse 10 seconds, anonymous signup false, local wildcard redirects, no enabled SMTP block. These are not assumed hosted values.

If confirmation is disabled, schema is missing, redirects mismatch or SMTP/inboxes are unavailable, stop dependent cases. Produce a specific A3/A4/A5 change proposal. Do not auto-fix settings, replay migrations, shorten expiries or disable policies.

## 3. Two inboxes and accounts (A2, A6, A11)

1. Owner selects two distinct controlled addresses/mailboxes (aliases are acceptable only if routing remains distinguishable and privately controlled). Record A/B aliases in reports. Confirm both can receive mail from the chosen sender, have no customer forwarding, and that test messages can be retained for the approved window. Do not use disposable third-party/public inboxes.
2. Owner supplies access through an approved private channel, not chat. Store generated unique passwords privately; do not reuse personal passwords. Use separate clean browser profiles for A and B plus one clean signed-out context for expired/reused-link checks. Disable credential-bearing trace/HAR/body capture in the acceptance harness, not browser security. Do not use mock Auth endpoints or local Mailpit as delivered-email evidence.
3. Check effective SMTP sender/domain authorization, TLS, SPF/DKIM/DMARC and provider suppression/bounce/rate limits read-only first. If sender setup is missing, propose the exact provider-issued DNS/settings changes under A3; never invent DNS values or turn off email confirmation. Existing mailbox security/link scanning remains enabled; record if it consumes a link, since that confounds the expiry test.
4. On the approved frontend, use normal **Create account** with A, then B. Each produces one confirmation request. Do not admin-create preconfirmed users, invite instead of signup, disable confirmation or use `admin.generate_link` as a substitute. Record only alias, request/receipt timestamps and expected confirmation-pending state. Register the returned A/B user UUIDs privately in the manifest.
5. For both initial confirmation messages, leave links unused until beyond the observed hosted link lifetime plus clock tolerance. Before confirmation, attempt one password login for each; expect no usable session/protected-data access. At expiry, open each initial delivered link in a clean context: expect safe failure and no session. If a scanner consumed a link earlier, record “expiry cause unproven,” not passed.
6. Resend confirmation once for each still-unconfirmed account using the provider-supported resend flow, respecting current rate limits. That brings confirmation requests to four. Open these actual delivered links promptly in their matching profiles; require the approved frontend origin, confirmation and successful password login. Reopen each consumed link in a clean context and with the other user signed in; no new recovery privilege/session or account change may result.
7. Check both UUIDs belong to the approved project and are distinct. Record confirmed-email state privately. No existing `.local/live-accounts.json` file or populated environment variable substitutes for this binding.

If any step needs additional accounts/emails or a settings change, stop for a revised proposal. No automatic loop to resend mail.

## 4. Concrete fixture manifest and worker boundary (A7–A9)

Default maximum application fixtures: **one company C, one report R, two history records H-A/H-B, two save records S-A/S-B, two feedback records I-A/I-B, one deduplicated job J and one discovery lease key L**. Register every actual created UUID/key, including any unexpected row from a failed denial test. No fake customer query, personal email in query/comment, production export or real customer account is used. History/comment text is a synthetic run marker and A/B alias only.

R must reference an approved public official report with retained bytes/hash and genuine current IDF verification evidence. Do not insert a synthetic/failed report as verified or weaken acceptance rules to seed it. Prefer an isolated acceptance-only copy of an already verified public document and complete compatible metadata/vector evidence. If that cannot be prepared without additional source/provider operations, leave report-dependent tests blocked and request that separate scope. No discovery search or paid-provider allowance is implicit here.

Compare identities/unique constraints before inserting C/R. Do not use a company/report upsert that could merge with an existing non-fixture record. If an approved pre-existing shared record is used read-only, mark it **not owned by this run**, never mutate/delete it, and keep negative catalogue-write and feedback/revalidation tests blocked until a dedicated target exists. Empty catalogue is a failed prerequisite, not skipped save coverage.

Create H-A/H-B with explicit fresh UUIDs through each user's Data API token (`idf_history`: user_id matching that user, synthetic query, allowed status, optional R reference). There is no generic API history-create route; Data API provisioning is intentional. Create saves through `PUT /api/saved/{R}` after API operational approval, capturing resulting IDs through each user's Data API; later delete/recreate only that owner's row to exercise Data API INSERT as well. Feedback is submitted through the authenticated public RPC or API, never by granting browser direct INSERT.

**Worker gate:** do not start or point a normal API instance at the hosted target under read-only approval. Its startup runs revalidation; feedback POST wakes it. For API cases, A9 must cover one normal instance and an exclusively controlled fixture destination. Do not silently disable/rewrite the worker and count that as normal runtime acceptance. If exclusive control cannot be established, perform only separately approved Auth/Data API cases and leave API/worker cases blocked.

`idf_claim_revalidation` can claim any eligible job and update expired exhausted jobs. `idf_acquire_search_lease` deletes expired leases globally. Therefore even negative execution attempts require an acceptance destination with **no non-fixture jobs/leases and no competing workers/clients**: broken grants could let them run. Check this immediately before the cases. A table-ID filter cannot make these RPCs safe on a mixed queue.

## 5. Exact Auth, session and email cases

Every case records alias, browser context, request time/status, actual result, expected result and P2 requirement IDs. Do not record token values or full email URLs. A6 covers Auth state changes; A11 covers evidence; protected API steps additionally need A9.

| Case | Steps and required observation | Hosted effect |
| --- | --- | --- |
| AUTH-01 signup/confirmation | Execute section 3 for A and B: unconfirmed login denied; expired initial link denied; fresh delivered confirmation succeeds; consumed-link reuse cannot create a new session. Preserve same-account and other-account context results separately. | Auth user/identity/token/session writes, four emails; A6 |
| AUTH-02 login/invalid/anonymous | Login A/B separately; `/auth/v1/user` resolves expected UUID in memory. API own history/saves work. Missing bearer, malformed bearer and an actually expired token cannot access protected API. No-token Data API cannot read any of the seven tables. Do not create an anonymous Auth user if anonymous signup is disabled. If hosted anonymous signup is enabled, record policy mismatch and seek separate account/policy scope. | Login/counters write; user/fixture probes read; A6/A7/A8/A9 |
| AUTH-03 logout scopes | A opens two sessions in separate profiles. Normal IDF logout should clear initiating private UI, including reload. Record its scope; check second session and refresh behavior rather than assuming immediate JWT invalidation. Separately test explicit local logout, which must not revoke the other session's refresh token. | Session/refresh revocation writes; A6/A9 |
| AUTH-04 refresh/expiry | Record access expiry and refresh rotation metadata privately. Allow real expiry/refresh boundaries under unchanged settings. Verify SDK refresh produces a usable session and protected API/Data API reads work. Hold one access token in private memory and test rejection after its actual expiry. Test old refresh-token reuse only outside the configured reuse window and as a separately labelled bounded request; it can revoke the session family. | Refresh/token/session writes; fixture reads; A6/A9 |
| AUTH-05 revocation | Preserve one A access token and expiry privately, revoke A's test sessions using approved normal global logout, then probe Auth user/API/Data API immediately and after expiry. Verify refresh cannot renew revoked sessions. Record any still-valid access window and workspace behavior. Do not call a read result after revocation “failure” solely because the token has not expired; compare with the reviewed requirement and actual provider semantics. If immediate revocation is a required product criterion, keep it open until supported, not silently waived. | Session writes, read probes; A6/A9 |
| AUTH-06 delivered recovery | For A then B request Forgot password once. Receive actual email; open A's link while B is signed in, and vice versa in the other profile. Require recovered identity, genuine recovery mode and approved callback. Change only that recovered user's password. Verify new password login succeeds, old password fails, other user's password/account is unchanged. Record other-session effects without assuming them. | Two emails, token/session/password writes; A6/A11 |
| AUTH-07 consumed recovery link | Reopen each successful AUTH-06 link in a clean context and with the other user already signed in. Must not regain recovery permission or change the wrong account. A plain `?auth=recovery` marker is also insufficient. No new mail needed. | Verification attempts/counters/session effects possible; A6 |
| AUTH-08 expired recovery link | Request one further recovery message for each user (four total recovery requests). Leave unused until beyond current link TTL plus clock tolerance, then test signed-out and other-account contexts. Require failure/no recovery privilege. Do not change password on this path. Scanner consumption or uncertain TTL makes expiry evidence inconclusive. | Two emails plus verification/counter writes; A6 |
| AUTH-09 account/workspace isolation | With distinct H/S/I data loaded, switch A→B and B→A, logout, reload and test another tab. Old history/save/report/feedback state must disappear. Hold a fixture API response locally until after switching; late old-token 401 must not clear the new session. A protected 401 must lock the current private workspace. A local simulated logout transport failure must show unconfirmed logout and remain locked after reload; distinguish this fault injection from real hosted revocation. | Auth transitions/write effects, private reads; A6/A9; fault injection separately labelled |

### Delivery evidence for each requested message (A11)

Check the actual designated inbox, including spam, without opening unrelated messages. Record message kind, A/B alias, request and arrival timestamps/delay, intended sender alignment and delivery outcome. Inspect SPF/DKIM/DMARC results and provider sent/delivered/bounce status where available, privately. Provider “accepted/sent” alone is not inbox delivery. Inspect redirect origin/type without copying tokenized URLs. Consume only links assigned to the valid/reused cases; preserve unopened links for expiry. Report non-arrival as failed/blocked at the approved observation deadline (proposed ten minutes, subject to sender limits), never as successful because the Auth API returned 200. Don't resend beyond the approved eight requests. No requirement is closed with admin-generated tokens, mock messages or inbox screenshots containing live links.

## 6. Two-account private-data and privilege matrix (A7, A8, A9)

Use user JWTs plus the publishable key for browser-role/Data API tests; never a service key, which bypasses RLS. Service authority is not permitted for metadata inspection. Any later fixture setup/cleanup/job ownership operation requiring trusted authority needs a separate exact-scope approval; none is implied here. For each direction `(owner=A, attacker=B)` and `(owner=B, attacker=A)`:

1. **History:** owner Data API GET by H-owner ID returns exactly one matching row; owner PATCH synthetic query succeeds. Other user GET returns `[]`; PATCH and DELETE with `Prefer: return=representation` return no affected rows. Owner read-back confirms unchanged value after each negative attempt. Other user INSERT forging owner ID and owner UPDATE reassigning to the other ID are denied. API `GET /api/history` includes only the current owner's fixture; API DELETE of the other's history may be a safe 204/no-op, but owner read-back must prove it survived. No search is needed to seed history.
2. **Saves:** both users save R and receive distinct save IDs. Each Data API list contains only its own row; direct GET of the other's S-ID is empty. Cross-owner PATCH/DELETE must affect zero rows; forged user_id INSERT and owner reassignment are denied. API `GET /api/saved` returns only own saves. API DELETE `/api/saved/{R}` deletes only the caller's save; the other's survives. Recreate the deleted own save once and update the manifest. Then repeat in the reverse direction. An empty list for both accounts cannot pass: positive own-row assertions are mandatory.
3. **Feedback:** each submits one synthetic run-marked issue on R through `/api/reports/{R}/issues` or `idf_submit_report_issue`; record I-A/I-B and J privately. One duplicate submission per account must not create another issue/job. Owner API/Data API reads show only their own comment/status. Other-user reads by issue ID return none. Direct INSERT/PATCH/DELETE of issues by browser roles—including attempts to change owner, job or review status—must be denied. Shared report evidence/hash/verification fields must remain unchanged by submission alone. A legitimately running approved worker may subsequently update status: capture that as worker evidence, not browser permission.
4. **All private/internal objects:** no-token `anon` reads must fail on H/S/I and jobs/leases, as well as shared catalogue where authenticated read is required. Authenticated users must not read jobs/leases directly. Fresh malformed and expired tokens must not retrieve private rows. Missing routes or malformed payload errors alone do not prove RLS denial; distinguish API ownership checks, database RLS empty sets, denied grants and Auth rejection.
5. **Catalogue/verification:** both A/B may read approved C/R and read RPC results. Browser INSERT/UPDATE/DELETE of company/report and changes to verification evidence/hash/date must fail. Target only run-owned C/R, use valid typed payloads that would otherwise execute, and compare pre/post fixture hashes privately. Do not treat a uniqueness/validation error as proof of privilege denial. No service-key call is a browser test.
6. **Restricted RPCs:** test all applicable signatures of `idf_upsert_company`, `idf_upsert_report`, `idf_acquire_search_lease`, `idf_release_search_lease`, `idf_claim_revalidation`, `idf_finish_revalidation`, and `idf_private.submit_issue_once` as authenticated A/B and `anon`. Expected: permission denial/unexposed private route plus matching effective SQL ACL denial, never successful execution. Authenticated public feedback submission is intentionally allowed; anon must be denied. For unexposed private functions, a REST 404 alone does not establish SQL EXECUTE denial—use the metadata comparison.
7. **Worker ownership, separately gated:** only on an exclusively controlled queue, with no live worker racing the operator, service claim uses manifest worker W1 and J. W2 finish must return false and leave J/I unchanged; W1 finish with approved non-verification outcome `needs_review` returns true. Expired-lease finish must fail in a separate explicitly scoped lifecycle test, using actual expiry rather than altering production timeout settings. Any extra requeue/attempt/status manipulation requires a revised exact fixture-write manifest. Do not label a manual job completion `verified` as if a worker inspected a report. Claim/lease global side effects require the section 4 boundary even if permission denial is expected.
8. **Private Auth identity/session data:** `/auth/v1/user` with A's token must identify A, and likewise B. A/B/anon must not use Auth admin `GET /auth/v1/admin/users/{other-test-UUID}` to read the other test identity; use only these two manifest UUIDs, never list all users. Confirm the Auth schema is not exposed through the Data API and browser roles cannot directly read Auth user/identity/session/refresh-token tables. Use effective privilege metadata for those tables, not `SELECT *` from Auth internals. Do not use a service credential for denial checks. Any extra application profile/private table discovered in inventory extends the reviewed matrix before acceptance, rather than being silently omitted.

Stop immediately if a forbidden read exposes a non-fixture row or a negative write succeeds. Do not print the row, continue probing, or “fix” hosted policies. Record sanitized case/status/fixture-ID aliases, preserve only necessary private evidence, and propose the exact repair and cleanup separately. Readiness, one zero-row query or a green existing live helper cannot substitute for this matrix.

The current live pytest helper is not an all-in-one runner for this procedure: it picks a catalogue report and has its own write/cleanup scope. Do not invoke it unchanged as approval for arbitrary existing rows. Before later automation, bind it to the approved manifest, assert both-direction coverage and review its full side effects locally. The workspace helper may create preconfirmed users/use paid searches; the recovery helper generates links rather than delivered mail. Neither is a shortcut for these cases.

## 7. Cleanup manifest and order (A10; separate decision)

Inventory exact run-created IDs first. Prefer retaining failed-case fixtures for review if deletion is not approved. Never delete by email prefix, query text, age, `user_id` alone without reconciling the run manifest, broad table filters, or project reset. Do not restore credentials/passwords from logs. Successful cleanup is measured, not inferred from a DELETE response.

| Resource | Proposed removal/modification | Preconditions and reversibility |
| --- | --- | --- |
| Running acceptance API/worker and in-flight jobs | Stop only the owned acceptance instance normally, drain/cancel owned work within current limits | Separate A9/A10 operational approval. Do not stop unrelated development services; restart is possible, completed side effects remain. |
| A/B sessions/refresh tokens | Sign out/revoke each test user's sessions | A6/A10; irreversible revocation, later login creates new sessions. Access JWT expiry still matters. |
| `idf_report_issues` | Delete I-A/I-B and only any additional IDs proven created by this run | Trusted cleanup permission; removes comments/status permanently. Browser cannot delete these directly. |
| `idf_revalidation_jobs` | Delete J only after issues referencing it are removed and no worker owns/uses it | It may be shared/deduplicated across users; prove no non-run references. Do not remove a pre-existing job. Irreversible row deletion. |
| `idf_search_leases` | Delete/release exact L only if run-owned | No global expired-lease sweep; don't touch unrelated leases. Record ownership and removal. |
| `idf_saved` | Delete current S-A/S-B plus any superseded/recreated run IDs still present | Confirm owner+ID+report match; removal irreversible but new saves can be created later. |
| `idf_history` | Delete H-A/H-B and any explicitly approved run-created task/history IDs | Confirm no associated active task. Irreversible deletion. |
| `idf_reports` | Delete R only if created exclusively for this run, after jobs/issues/history/saves are removed | FKs may cascade saves or null history; first assert no non-run references. Never delete pre-existing verified reports. |
| `idf_companies` | Delete C only if run-created and now unreferenced | Never delete/merge an existing issuer. Irreversible row deletion. |
| `auth.users` A/B | Optional admin deletion of the two exact UUIDs, after row cleanup and owner approval | Cascades private history/saves/issues; provider-managed identity/session cleanup must be verified through supported Auth admin operations. Never directly delete Auth internal SQL rows. UUID/identity deletion not reversible by recreating an account. |
| Inboxes/messages/aliases | Retain sanitized acceptance record; delete exact test messages or dedicated aliases only if owner approves | Delivery cannot be recalled; mailbox deletion may be irreversible. No unrelated mail removed. |
| Config/schema/DNS | **No automatic cleanup rollback** | Any separately approved change has its own reviewed restore procedure. RLS/DDL rollback can lose data; restoring old configuration is not implied by test cleanup. |
| Evidence/provider audit | Remove token-bearing private artifacts under approved retention; keep sanitized results | Provider audit/mail logs may remain by design. Do not claim they were erased. Local screenshots/HAR/storage snapshots must not retain credentials. |

After cleanup, read exact manifest IDs with authorized cleanup authority to confirm absence; user RLS-empty responses alone are insufficient. Verify pre-existing records' checksums unchanged and no run-owned job/lease is still active. Record counts, retained rows, cleanup failures and who approved deletion. Unexpected rows or affected non-run objects need a revised cleanup approval, not expansion of the deletion filter.

## 8. Completion and owner approval checklist

- [ ] A1/A11: authorize read-only hosted metadata/configuration inspection and sanitized evidence retention.
- [ ] Confirm the existing development destination's exact permitted fixture boundary, or separately authorize an isolated destination; no assumption that current data is disposable.
- [ ] A2/A6: approve two controlled inboxes and normal signup/password/session testing, eight requested emails and the proposed finite request budgets/window.
- [ ] A7/A8: approve manifest-bound fixture provisioning, bidirectional private-data checks and negative writes. Include the approved legitimately verified public report; do not use customer data.
- [ ] A9: separately approve one normal API instance, any worker/job/lease operations and an exclusive queue/lease boundary. Otherwise those cases stay blocked.
- [ ] A10: choose retain or delete fixtures/accounts and approve the final exact-ID cleanup manifest and cascades before deletion.
- [ ] A3/A4/A5: **not included in the above**—review any later concrete SMTP/DNS/template, Auth/redirect/session, schema/migration/grant/RLS proposal individually. No such change is currently authorized or performed.

No checklist item is pre-approved by this document. All P2-01–P2-18 hosted acceptance evidence remains pending until executed under the relevant scope, with exact results/failures/skips recorded. Inbox or schema access missing means blocked, not passed. Publication/deployment remains outside this procedure.
