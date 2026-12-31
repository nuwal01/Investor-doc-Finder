# Supabase minimum-privilege inspection access proposal — 20 November 2026

> Dated Supabase record. Hosted access and writes require separate authorization. See [current status](../IDF-2.1-STATUS.md) and [database boundaries](../../supabase/README.md).

**14 December update.** The owner reports the Support inquiry has been sent. The response and minimum-privilege access evidence are pending. The baseline excludes the ledger and all application-row queries, including zero-row probes. Use the [current inspection handoff](supabase-hosted-inspection-handoff-2026-12-14.md) for the collection scope and decision after Support replies.

## Owner custodian clarification — 21 November 2026

The owner manages database access personally and knows of no existing access records. Custodian identity is resolved; role-permission evidence is **UNAVAILABLE**, not verified safe or verified absent. Do not request an export path again or assume the owner can produce one. Baseline catalog-only design remains approved, ledger deferred; all hosted access and permission changes remain unauthorized.

Next proposed action is an owner-reviewed provider-support feasibility inquiry, not SQL or provisioning. Ask whether an existing provider-supported, restricted metadata export/access route can meet the documented baseline without administrator/service-role credentials, broad row access or shared PUBLIC privilege changes. No message has been sent. If none is available, keep direct inspection blocked and request a concrete alternative for separate review. Any support-request submission, provider collection, account/role creation or grant change must be scoped separately; a feasibility answer is not permission evidence.

## Owner design decision — 21 November 2026

**Baseline catalog metadata only approved for custodian feasibility review; migration-ledger access deferred.** This is design approval only. No Supabase connection, SQL execution, account/role creation, grants, settings changes or record access is authorized. Proposal status remains **PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED** pending review of the concrete access evidence and any later operational request.

The baseline must not add USAGE on `supabase_migrations` or SELECT on `schema_migrations.version`; do not run the migration inspection script. Its optional design remains documented for a separate future decision. No existing hosted role is verified.

Next handoff: a custodian should assess the baseline from already-available sanitized access records, including PUBLIC/inherited rights, ownership, target equality and TLS profile. Return feasible / infeasible / insufficient evidence with reasons; do not create a role or collect new hosted SQL evidence under this approval. The owner is the custodian; no existing access records are known (21 November clarification). If evidence is unavailable, record that limitation and prepare a separately reviewed action proposal; no administrator/service-role shortcut. This entry supersedes earlier statements that the design selection itself was pending.

21 November local evidence update: added an isolated PGlite regression proving that NOINHERIT and revoking direct table SELECT do not subtract PUBLIC table SELECT. The test checks effective table/version/other-column rights before exposure, during exposure and after fixture-only removal; no rows or hosted resources are accessed. `node --test tests/db/policies.test.mjs tests/db/inspection.test.mjs`: **16 passed, zero failed/skipped, 3898.401 ms**. Evidence: `.local/minimum-privilege-proposal-tests-2026-11-21.log`. This supports the proposal warning, not hosted-role certification. Application, migrations and inspection SQL unchanged. **PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED**. The baseline design is now approved; access-evidence review remains pending; resuming the goal does not authorize a connection.

**PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED**

## Decision and scope

No existing role is verified or recommended for use. Prefer reusing an existing identity ONLY if evidence establishes the profile below. Otherwise propose a dedicated `idf_metadata_inspector` identity, conditional on a custodian proving it can meet the effective restrictions. This is a design alias, not an account created here. Baseline catalog inspection excludes the migration ledger; ledger access is a separate optional approval. No provisioning SQL is supplied for accidental execution.

The owner confirms development/testing and only synthetic/test data; separate production is planned. The branch label is not a data classification. November 18 target equality is historical supporting evidence, not proof of a future connection. No credentials or environment values were read for this proposal. Phase 1 owner-attested revocation and unprovable unknown historical-value absence remain unchanged.

## Inspected implementation and discrepancies

Reviewed both inspection SQL files, inspection tests, four migrations, local config, owner workflow, hosted procedure, Stage 1 report, OPERATIONS, GUARDRAILS, DECISIONS, project instructions and current autonomous acceptance ledger. Current catalog SQL includes the inspection role in column/sequence rights; older omission statements are superseded. Historical unknown-data statements are superseded by November 20 owner confirmation. The hosted procedure's A1 queue/lease counts are row-derived data and are explicitly OUTSIDE this metadata-only proposal. Local config PostgreSQL 17, local confirmation-disabled and local redirect defaults establish neither hosted version nor hosted Auth settings.

The existing script is a schema inventory, NOT a complete role certification: IDF/Auth filters omit unrelated objects; database/tablespace/parameter/foreign-server/large-object privileges, complete ownership, PUBLIC capabilities and all function paths are not inventoried comprehensively. PGlite fixture `SET ROLE` under a local test administrator is not a hosted login or TLS test and must not become the hosted execution method.

## Exact metadata and catalog contract

| SQL sections | Required metadata | Catalogs/views read |
| --- | --- | --- |
| 01,09 | Identity, role attributes, transitive membership and inheritance | `pg_roles`, `pg_auth_members` |
| 02–04 | Relation ownership/ACL/RLS flags, columns/types/defaults, PK/unique/check/FK definitions including incoming FKs | `pg_class`, `pg_namespace`, `pg_attribute`, `pg_attrdef`, `pg_constraint` |
| 05 | Index methods/operator classes/predicates/validity; vector extension/version/schema and `vector(384)` column type | `pg_index`, `pg_class`, `pg_namespace`, `pg_extension`; section 03 type rendering |
| 06–08 | Policies, roles/commands/USING/WITH CHECK, raw/default/effective table/column/schema privileges | `pg_policies`, `pg_default_acl` and catalogs above |
| 10–11 | RPC overloads/source/result, definer/invoker, owner/search path/ACL/EXECUTE; views/triggers/sequences | `pg_proc`, `pg_trigger`, `pg_class`, `pg_namespace` |

All listed objects are in `pg_catalog`; explicit direct SELECT is not normally necessary where existing ordinary catalog access permits the query. Do not grant SELECT on ALL catalogs. The script deliberately avoids privilege-filtered information_schema views which can hide objects from a narrow role. No SELECT on `pg_authid`, password-bearing role views, Vault, user rows or runtime query text is required.

Required built-in inquiry/deparser operations: `current_setting`, `pg_get_userbyid`, `format_type`, `pg_get_expr`, `pg_get_constraintdef`, `pg_get_indexdef`, `pg_get_function_identity_arguments`, `pg_get_function_result`, `pg_get_functiondef`, `pg_get_viewdef`, `pg_get_triggerdef`, `has_table_privilege`, `has_column_privilege`, `has_schema_privilege`, `has_function_privilege`, `has_sequence_privilege`, `pg_has_role`, plus ordinary text/JSON conversion, operators and aggregates. Definitions are read, never invoked. Inspect actual overloads/permissions on the hosted version before proposing any missing individual grant; denial is not grounds for broad EXECUTE or administrator fallback.

Compare seven public tables (companies, reports, history, saved, search_leases, report_issues, revalidation_jobs, all `idf_` prefixed), eleven policies, exact constraints/indexes and current public/private functions against all four migrations. Counts alone do not prove equivalence. Auth metadata covers users/identities/sessions/refresh_tokens permissions, not records. Actual email/session/SMTP/redirect configuration must come from dashboard evidence, not these catalogs.

## Minimum profile and forbidden capabilities

| Capability | Required profile |
| --- | --- |
| Authentication | Dedicated ordinary LOGIN, private credential entry/storage, no credential in command arguments/logs; no shared API key or JWT. No group membership preferred; NOINHERIT is only defense in depth. |
| Connection | CONNECT to the privately matched intended database; audit access to other databases too. No database CREATE or TEMPORARY. |
| Schema | Ordinary `pg_catalog` lookup/access. No additional USAGE on public, auth, idf_private or extensions needed to inspect OIDs/definitions. Existing PUBLIC schema USAGE must be inventoried, not silently described as absent. |
| Data | SELECT on the enumerated metadata objects through ordinary existing catalog visibility; no application/Auth/Storage rows, broad table SELECT or column-level row access. |
| Roles | No SUPERUSER, BYPASSRLS, CREATEROLE, CREATEDB, REPLICATION, admin/grant option, privileged SET ROLE path, or inherited ownership. No anon/authenticated/service_role membership. No pg_read_all_data, pg_write_all_data, pg_monitor/read_all_settings/read_all_stats, server-file/program-execution or signaling privileges. |
| Objects | Own no database/schema/application relation/function/type/sequence or other user objects; no DML, TRUNCATE, REFERENCES, TRIGGER, MAINTAIN, schema/tablespace CREATE, sequence rights, foreign-server/FDW access, application RPC EXECUTE, parameter privilege-management or ALTER SYSTEM. Inspect large-object access too. |
| Session protections | Reviewed fixed scripts only; READ ONLY/REPEATABLE READ, 30 s statement/3 s lock limits and rollback. Catalog script also has 60 s idle-transaction timeout. Use a client-side finite session cap and stop on first error. These settings restrict the operation, not the identity's underlying authority. |

**Feasibility gate:** PostgreSQL privileges are additive. PUBLIC commonly supplies database TEMP and routine EXECUTE; revoking a direct grant from one role or setting NOINHERIT does not subtract PUBLIC access. Ownership is also independent authority. A role with read-only defaults can change session defaults; ordinary built-ins can have side effects. Therefore a stock new LOGIN cannot be certified as literally incapable of every write/DDL merely from its attributes. Even innocuous inherited schema USAGE must be documented as a deviation if the strict profile requires its absence. No global PUBLIC revoke or shared policy hardening is authorized or proposed as an automatic remedy. [PostgreSQL privilege model](https://www.postgresql.org/docs/17/ddl-priv.html).

If strict zero-unnecessary-capability access cannot be achieved without shared changes, reject direct unrestricted SQL access. Narrow alternative: a separately authorized custodian/provider produces a fixed, sanitized catalog-only export through an already governed reporting mechanism; IDF receives artifacts only. Do not hand IDF administrator credentials or run a dashboard-admin export as a workaround. Any new restricted reporting mechanism or shared privilege change requires its own design, dependency-impact review and explicit approval. If no compliant mechanism exists, remain blocked. Ordinary catalog visibility itself may expose unrelated object names/definitions; a role is not a per-query metadata firewall.

## Existing roles

`postgres`, service_role and broad administrators are rejected. Supabase documents its dashboard read-only SQL role as having `pg_read_all_data`; that is broader than metadata-only access. The pictured `supabase_read_only_user` remains unverified locally; if it has that documented membership it fails this profile. Neither dashboard badge nor name proves safety. Ordinary anon/authenticated roles have application permissions and are inappropriate. [Supabase access control](https://supabase.com/docs/guides/platform/access-control).

## Optional migration ledger

Immediate catalog comparison does not need ledger access. Full Stage 1 eventually needs provenance/version evidence, obtainable separately. Optional capability: USAGE on `supabase_migrations` and **SELECT(version)** on `supabase_migrations.schema_migrations`; no table-level SELECT, no names/statements or unrelated columns, no other ledger objects. Expected versions: 20261014181841, 20261014182131, 20261020093819, 20261021142430. Matching versions cannot prove schema equivalence or authenticity of historical application.

Before running the ledger script, inspect effective table SELECT (must be false), effective version SELECT (true), every other live column SELECT (false), PUBLIC ACLs, memberships and ownership. Column-only grants do not override inherited table SELECT. Baseline role should have no ledger capability at all. Future separately authorized denial checks may use `SELECT statements FROM supabase_migrations.schema_migrations WHERE false` or another actual unrelated column, and similarly zero-row plain-table queries: expected SQLSTATE 42501. Unexpected success is a failed privilege gate even with zero returned rows. Use separate read-only transactions after errors; never invoke a view/RPC for denial testing, never attempt writes, never use LIMIT 1 or COUNT to sample records. Catalog checks of all columns remain necessary; one negative query is insufficient. Local tests demonstrate version-only success and statements denial but do not certify hosted inheritance.

## Approval and implementation separation

Owner's next decision: accept or revise this baseline-first, optional-ledger design and nominate a database custodian to assess feasibility from existing sanitized records. That decision grants NO connection or role creation. A later provisioning request must identify the private matched target, exact role/ACL changes, PUBLIC dependencies, affected resources, risk, rollback and credential lifecycle. Creation/grants are security writes; retiring access requires separately approved revocation/drop and cannot erase audit history. Do not execute them now.

After access evidence review, request separate bounded bootstrap connection approval to verify target/TLS/identity/effective rights. Only after it passes obtain inventory execution approval. If no trustworthy pre-connection permission evidence exists, bootstrap approval cannot be presumed; use the constrained export route or remain blocked. See the [evidence checklist](supabase-inspection-evidence-checklist-2026-11-20.md).

## Local validation

Documentation only; SQL, application and migrations unchanged. `node --test tests/db/policies.test.mjs tests/db/inspection.test.mjs`: **15 passed, 0 failed, 0 skipped, 3104.7135 ms**, November 20. Log: `.local/minimum-privilege-proposal-tests-2026-11-20.log`. No backend/build rerun needed for documentation changes. No hosted connection/SQL, role/grant change, record access, email, worker, Git publication or release build. Stage 1, hosted Phase 2 and production readiness remain incomplete.
