# Phase 2 Stage 1 — partial read-only hosted inspection

> Dated Supabase record. Hosted access and writes require separate authorization. See [current status](../IDF-2.1-STATUS.md) and [database boundaries](../../supabase/README.md).

20 November update: the owner confirms the intended development project contains **only synthetic/test data**. This supersedes the unknown-data question below, not the access/authorization gate. Owner does not know of an existing sanitized permission export; no suitable role/profile has been verified. No hosted connection or SQL occurred. Local PGlite now executes the inventory scripts against synthetic roles and tests current-role column/sequence coverage; **15 combined SQL tests pass**, not hosted inspection. [Current evidence](autonomous-acceptance-2026-11-19.md). Stage 1 remains partial/access-blocked; no hosted acceptance pass.

17 November 2026. **PARTIAL — full inventory blocked by missing suitable read-only access. No hosted acceptance requirement is declared passed.**

## Owner environment clarification — 19 November 2026

The owner confirms the current project is the intended **development/testing environment**, with a separate production setup planned after testing and acceptance. The dashboard's `main — PRODUCTION` branch label does not override that stated purpose. Do not request the same purpose confirmation again.

The 18 November local-only comparison matched the backend and both frontend Vite modes privately to the dashboard reference. Backend configuration was development/configured. Both supplied Roles screenshots were inspected: `postgres` is shown as administrator and `supabase_read_only_user` is listed, without effective permissions. No identifiers, URLs or credentials are reproduced here. These are dated local/screenshot observations, not a fresh hosted inspection or proof of a future database connection's target.

**Presence of real user/customer data remains UNKNOWN and requires explicit owner confirmation.** Development purpose does not make existing accounts/records synthetic or disposable. Do not query user rows to resolve this question. If real data exists, keep it outside this inspection and review the data boundary before later acceptance writes.

Stage 1 remains **PARTIAL / ACCESS BLOCKED**. Current authorization prohibits a new connection or SQL execution. No suitable metadata-only role/profile has been established. Before resuming, require data classification, sanitized existing-role permission evidence, private connection-target/TLS verification and explicit permission to resume bounded read-only inspection. See the [existing-role evidence gate](phase2-owner-readonly-workflow-2026-11-17.md#existing-role-evidence-gate--19-november-2026). No administrator/service-role fallback, role creation or grants are authorized. Dashboard Auth/session/email/redirect evidence remains incomplete; SQL cannot replace it.

This update is documentation only: no hosted connection, SQL, account/email/record activity, service/worker startup or settings/credential/permission change. No hosted acceptance pass is added. Phase 1 revocation remains owner-confirmed; exact historical-secret absence remains unprovable and hosted Auth acceptance remains pending. Earlier observations below remain historical.

## Authorization and access boundary

The owner approved inspection of the identified development Supabase project's migration/schema, grants/effective permissions, RLS, Auth, email and redirect configuration only. No account/login/session changes, mail, application data writes, SQL migrations, settings/policy changes, workers or cleanup were authorized or performed.

Reviewed the current Phase 2 plan, hosted procedure, local implementation report, acceptance roadmap, project instructions, four local migrations and local configuration. An independent local-only review checked the schema/access baseline. No agent other than the main inspection performed hosted calls.

Available local application configuration contains `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` and `SUPABASE_SECRET_KEY`; frontend contains the corresponding public settings. Presence and equality were checked in memory, without exposing values. No read-only database URL/profile or management token was found in the inspected project configuration/standard process settings. No Supabase connector is available in this session. No dashboard session has been inspected or supplied, and no dashboard login was performed. An asynchronous request for an existing read-only access method/profile is pending; this is not a request to paste secrets or broaden privileges.

Only the publishable key was used for hosted requests. The server secret was **not** used to work around denied metadata access. No user tokens were obtained. No credentials were extracted from browser/session stores, no roles created/granted, and no new credentials generated. Database catalog inspection was not attempted through an arbitrary write-capable RPC or SQL management endpoint.

The target matches the backend/frontend local configuration and relies on the owner's existing development-project identification. There is no cached CLI project reference for an independent comparison, and dashboard project identity/organization could not be independently inspected. No private endpoint or project identifier is included in evidence.

## Exact request evidence

Ignored evidence directory: `.local/phase2-stage1-2026-11-17/`.

Command:

```text
.local/batch4a-python/Scripts/python.exe -X utf8 .local/phase2-stage1-2026-11-17/inspect_public_metadata.py
```

Helper constraints: two fixed metadata GET routes; publishable-key header only; no automatic retry, redirects, environment proxy or source/application service startup; 12-second HTTP timeout, 15-second operation cap, two-megabyte response cap. Only allowlisted configuration booleans and known schema metadata names can be retained. No raw response body, request headers, credentials, endpoint hostname, row data or personal information is logged.

| Attempt | Operation | Result | Duration | Meaning |
| --- | --- | --- | --- | --- |
| Initial sandbox | GET Auth `/settings` | `ConnectError`; no HTTP status received | 0.141 s | Transport unavailable in sandbox; no configuration conclusion |
| Initial sandbox | GET Data API OpenAPI root | `ConnectError`; no HTTP status received | 0.015 s | Transport unavailable in sandbox; no schema conclusion |
| Authorized network access outside sandbox | GET Auth `/settings` | **HTTP 200**, allowlisted flags read | 1.468 s | Partial current hosted Auth metadata observed |
| Authorized network access outside sandbox | GET Data API OpenAPI root | **HTTP 401** | 0.062 s | Metadata unavailable under publishable-only access; method stopped without credential/role escalation |

Successful network observation began **2026-11-17 07:46:51 UTC / 13:16:51 IST**. Four request attempts total, two actual HTTP responses, no automatic retries. The bounded second invocation changed local network access only, not Supabase permissions. The earlier transport failures are retained in `sandbox-attempt.json`; final sanitized responses are in `public-metadata-results.json`. The helper and local migration SHA-256 identities are retained alongside them. No SQL statement, application-table query, RPC, provider search, authenticated user request or local API endpoint was executed. Provider access/audit logging may occur independently; no assertion of zero provider-internal telemetry writes is made.

The 401 alone does not establish why the endpoint requires different access, whether a particular table exists, or whether its RLS/grants are correct. It is not a failed RLS acceptance test. No follow-up with the server secret, login or broader management permission was attempted.

## Current hosted observations compared with local source

| Setting | Fresh hosted observation | Local reference | Assessment |
| --- | --- | --- | --- |
| Signup globally disabled | `disable_signup=false` | `auth.enable_signup=true` | Consistent signup-enabled configuration; no signup attempted |
| Email provider enabled | `external.email=true` | Local email signup enabled and frontend email/password flow | Consistent with intended flow; delivery and account creation untested |
| Email auto-confirm | `mailer_autoconfirm=false` | `auth.email.enable_confirmations=false` locally | **Known local/hosted difference:** hosted reports auto-confirm disabled; local CLI confirmation is disabled. Preserve hosted protection; do not copy local defaults into hosted settings. Actual confirmation enforcement still needs approved accounts/emails |
| Anonymous signup | `external.anonymous_users=false` | `auth.enable_anonymous_sign_ins=false`; API rejects anonymous Auth users | Consistent flag; no anonymous account or direct Data API ownership test attempted |
| Phone provider enabled | `external.phone=false` | Local SMS signup disabled | Consistent with email-only scope; no phone/SMS test |
| Phone auto-confirm | `phone_autoconfirm=false` | Local SMS confirmation disabled, with SMS signup disabled | Inactive-path configuration difference; phone flow is disabled in the hosted observation. No change proposed |
| SAML enabled | `saml_enabled=false` | No active local SAML block; app uses email/password | Observed hosted flag only; no claim that omitted local settings prove equality |

The public endpoint exposes a limited settings projection. Its boolean meanings were checked against the [official Supabase Auth settings implementation](https://github.com/supabase/auth/blob/master/internal/api/settings.go); that source does not establish the deployed server version or expose full hosted Auth/SMTP settings. `mailer_autoconfirm=false` does not prove message delivery, valid redirects, a configured SMTP sender or successful signup/recovery.

## Items not inspected, and why

| Item / acceptance area | What remains unknown | Why unavailable / required evidence |
| --- | --- | --- |
| Project identity and isolation metadata — P2-01 | Dashboard identity/organization, permitted disposable-data boundary, concurrent clients/jobs | Owner identification is available, but no independent project-management read access; no user/job records requested |
| Hosted migration ledger — P2-02 | Presence/order/content of all four versions and any extra migrations | No read-only SQL/catalog connection; OpenAPI request denied and would not itself establish ledger correctness |
| Hosted tables/columns/defaults/checks/generated fields — P2-03 | Actual seven-table definitions and unexpected objects | No catalog access; do not infer from local migration files |
| Indexes/vector/FKs — P2-03 | Actual vector extension version/schema, vector(384), exact/HNSW indexes, unique constraints and FK/delete actions | SQL metadata not available; no extension query or schema comparison executed |
| Table/schema/column/default/PUBLIC/inherited grants — P2-04 | Effective permissions for anon/authenticated/service roles, schema USAGE/CREATE, owner/BYPASSRLS/superuser attributes | Publishable-only endpoint did not expose required metadata; no role changes attempted |
| RLS policies — P2-04, P2-11–P2-14 | Enabled/force flags, actual policy roles/commands/USING/WITH CHECK expressions | No `pg_policies`/table catalog access; no owner/user rows queried |
| RPC definitions and access — P2-04/P2-15 | All overloads, effective EXECUTE, security modes, owners/search paths, private helper restrictions | No function metadata access; no RPC called, especially write-capable lease/job helpers |
| Exposed schemas, views/triggers/sequences, Auth internals grants | Hosted Data API exposure and additional access paths | No management/catalog metadata; no Auth user/identity/session/refresh-token rows read |
| Password policy and secure password change — P2-05/P2-07 | Effective minimum length/complexity, secure-password-change behavior and email-change protection | Not present in retained public projection; full read-only Auth configuration needed |
| Token/session configuration — P2-06 | JWT TTL, refresh rotation/reuse, session limits/timeouts, revocation window | Full configuration unavailable; no login/refresh/logout/revocation performed |
| Confirmation/recovery link settings — P2-08 | OTP/link lifetime, templates, hooks and effective callback processing | Not exposed by inspected metadata; no verification link generated/opened |
| Site URL and redirects — P2-08 | Current Site URL, allowlist, wildcard entries and exact recovery callback permission | No full Auth configuration/dashboard read access; no redirect flow attempted |
| SMTP/sender/email configuration — P2-16/P2-17 | Custom SMTP enabled, host/TLS/port, sender verification, templates, suppressions, rate limits and relevant Auth hooks | Publishable settings do not disclose these; no SMTP/management credentials used. SMTP secrets are neither requested nor required in a report |
| Sender DNS and delivery evidence | SPF/DKIM/DMARC, actual controlled inbox delivery, bounce/provider records | Sender configuration not available; no DNS/mailbox/provider inspection or email request performed |
| Actual authorization/session/account/email behavior — P2-05–P2-18 | Signup, confirmation, login/logout, refresh/expiry/revocation, password update, expired/reused links, A/B privacy, UI switching and cleanup | Deliberately outside Stage 1 approval; require later approved test accounts, controlled inboxes, fixture scope and writes |

## Local baseline, not hosted proof

Four expected ledger IDs: `20261014181841`, `20261014182131`, `20261020093819`, `20261021142430`. Local source defines seven public tables, 11 RLS policies, 10 named secondary indexes (additional PK/unique indexes), 10 public IDF functions and two private helpers after the rename. No hosted count is inferred from these numbers.

Review priorities once read-only metadata is available:

- First migration revokes table privileges from anon/authenticated but does not explicitly revoke PUBLIC. Inspect actual PUBLIC/default/inherited privileges instead of declaring either a defect or safety from the local text alone.
- Verify private feedback wrapper/helper privileges, including `submit_issue_once` denial. Do not infer explicit service-role grants to private helpers from unrelated service-role table grants.
- Verify exact owner checks on both sides of history/save UPDATE and INSERT, own feedback SELECT, and no browser catalogue/job mutation privilege.
- Never invoke `idf_claim_revalidation` or `idf_acquire_search_lease` as an inspection probe: they can modify multiple jobs/expired leases. Normal API lifespan starts the revalidation worker; no service was started or restarted here.
- Local JWT/OTP 3600-second defaults, refresh reuse interval, password settings, no active local SMTP block and local redirect wildcards remain local facts only; all corresponding hosted values are unknown.

## Gap disposition and next safe step

Stage 1 is **partial and access-blocked**, not complete. Fresh public flags are inspection evidence only. No missing/extra hosted migration, broken hosted RLS policy or SMTP misconfiguration has been demonstrated; those categories are **uninspected**.

To continue without broader privileges, use an already-authorized read-only database/catalog connection plus existing scoped Auth-configuration read access, or an owner-provided sanitized metadata/settings export from the proposed read-only inventory. A profile may be identified by local path/status only; never paste secrets or private URLs into chat. Do not create/grant a new role, generate an unrestricted management token, use a write-capable server secret to evade the boundary or modify settings in this Stage 1. If the only available method requires such permissions/actions, stop that method and obtain a separate reviewed access proposal. Read-only database access alone will not expose complete Auth/SMTP/redirect settings.

Changed only this report, Phase 2 plan and acceptance roadmap, plus ignored local inspection helper/evidence. No application/test/configuration/dependency changes; no test suite rerun or fresh regression counts because this was metadata inspection. No staging, commit, push, workflow dispatch, deployment, credential change, account/email operation, hosted SQL/write, worker start or cleanup. Previously running services were not controlled; their independently authorized activity is not counted as part of these probes. Phase 1 evidence limitations and all subsequent acceptance gates remain visible. **IDF is not declared production-ready.**
