# Supabase inspection evidence checklist — 20 November 2026

> Dated Supabase record. Hosted access and writes require separate authorization. See [current status](../IDF-2.1-STATUS.md) and [database boundaries](../../supabase/README.md).

**14 December update.** Support has been asked about metadata-only inspection and the reply is pending, per the owner. The [current handoff](supabase-hosted-inspection-handoff-2026-12-14.md) specifies the ordered evidence checks, the catalog-only record-access script and the decision for each support outcome. The optional ledger remains deferred. Use catalog evidence for record-access denials throughout this inspection.

## Owner custodian clarification — 21 November 2026

The owner manages database access personally and knows of no existing access records. Custodian identity is resolved; role-permission evidence is **UNAVAILABLE**, not verified safe or verified absent. Do not request an export path again or assume the owner can produce one. Baseline catalog-only design remains approved, ledger deferred; all hosted access and permission changes remain unauthorized.

Next proposed action is an owner-reviewed provider-support feasibility inquiry, not SQL or provisioning. Ask whether an existing provider-supported, restricted metadata export/access route can meet the documented baseline without administrator/service-role credentials, broad row access or shared PUBLIC privilege changes. No message has been sent. If none is available, keep direct inspection blocked and request a concrete alternative for separate review. Any support-request submission, provider collection, account/role creation or grant change must be scoped separately; a feasibility answer is not permission evidence.

## Owner design decision — 21 November 2026

**Baseline catalog metadata only approved for custodian feasibility review; migration-ledger access deferred.** This is design approval only. No Supabase connection, SQL execution, account/role creation, grants, settings changes or record access is authorized. Proposal status remains **PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED** pending review of the concrete access evidence and any later operational request.

The baseline must not add USAGE on `supabase_migrations` or SELECT on `schema_migrations.version`; do not run the migration inspection script. Its optional design remains documented for a separate future decision. No existing hosted role is verified.

Next handoff: a custodian should assess the baseline from already-available sanitized access records, including PUBLIC/inherited rights, ownership, target equality and TLS profile. Return feasible / infeasible / insufficient evidence with reasons; do not create a role or collect new hosted SQL evidence under this approval. The owner is the custodian; no existing access records are known (21 November clarification). If evidence is unavailable, record that limitation and prepare a separately reviewed action proposal; no administrator/service-role shortcut. This entry supersedes earlier statements that the design selection itself was pending.

21 November local evidence update: added an isolated PGlite regression proving that NOINHERIT and revoking direct table SELECT do not subtract PUBLIC table SELECT. The test checks effective table/version/other-column rights before exposure, during exposure and after fixture-only removal; no rows or hosted resources are accessed. `node --test tests/db/policies.test.mjs tests/db/inspection.test.mjs`: **16 passed, zero failed/skipped, 3898.401 ms**. Evidence: `.local/minimum-privilege-proposal-tests-2026-11-21.log`. This supports the proposal warning, not hosted-role certification. Application, migrations and inspection SQL unchanged. **PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED**. The baseline design is now approved; access-evidence review remains pending; resuming the goal does not authorize a connection.

**PREPARED — OWNER REVIEW REQUIRED — NO HOSTED ACCESS AUTHORIZED**

Read the [access proposal](supabase-minimum-privilege-access-proposal-2026-11-20.md) first. All steps below describe FUTURE separately authorized work; none authorizes connecting or changing settings now.

## 1. Owner review before any connection

- [x] Owner selected baseline catalogs only on 21 November; ledger deferred.
- [x] Owner-confirmed development/testing and synthetic-only data recorded; November 18 private dashboard/config equality retained as historical evidence. A future connection profile still requires its own target verification; no new data-row inspection needed.
- [ ] Obtain an existing sanitized permissions/access record from the custodian; if unavailable record UNKNOWN, not PASS. Owner does not currently know of one.
- [ ] Record candidate role alias, record date/source, server major version, attributes, all direct/transitive memberships (including ADMIN/INHERIT/SET options), PUBLIC grants and ownership. Exclude privileged identities and broad readers.
- [ ] Review all databases' CONNECT/CREATE/TEMP, all schemas' USAGE/CREATE, all non-system relations and columns (including views/materialized/foreign tables), sequences, functions and privileged security-definer paths. Include tablespaces, types, large objects, foreign servers/wrappers and parameter privileges. Use effective privilege inquiries plus raw/default ACLs, not grant lists alone. NULL ACL is default behavior, not denial.
- [ ] Demonstrate absence of application/Auth/Storage row access, write/DDL/privilege-management rights and object ownership. For broader certification, catalog evidence may need pg_database, pg_tablespace, pg_type, pg_largeobject_metadata, pg_foreign_server, pg_foreign_data_wrapper, pg_parameter_acl and pg_shdepend in addition to the inventory catalogs; inspect metadata only, no pg_largeobject data, foreign-server options or user-mapping secrets. If unavailable, mark certification incomplete; do not grant monitor/admin access.
- [ ] Resolve PUBLIC TEMP/EXECUTE/schema USAGE feasibility explicitly. If the strict profile fails, choose constrained exported evidence or remain blocked. Do not approve a new role solely because it has no explicit grants.
- [ ] Approve any provisioning separately with exact impact/rollback. No creation/grant SQL is authorized by approving the design.

## 2. Dashboard evidence (no SQL substitute)

Using existing permitted dashboard access after its separate approval, privately verify organization/project/branch and project connection endpoint against the intended development target. Compare backend SUPABASE_URL and frontend project target privately; report equality only. A database named postgres or a main—PRODUCTION label is not identity proof. Pooler endpoints are shared: privately verify the routing identity as well as hostname; prefer a direct database session where available without disabling TLS or changing network restrictions.

Record Auth signup/email-confirmation/anonymous settings; session expiry, JWT lifetime, refresh rotation/reuse and revocation policies; recovery/confirmation expiry and rate limits; SMTP enabled/TLS/port and sender verification; template link structure; Site URL and redirect allowlist correctness. Use aliases and match/unsafe-wildcard booleans for private addresses. Never reveal SMTP credentials, signing keys, tokenized links or user records. Hidden fields = NOT INSPECTED. Do not click Save, Send test, create account or consume links. SQL scripts cannot establish managed Auth settings, actual delivery, DNS alignment or successful account isolation.

## 3. Bootstrap connection evidence — requires separate approval

1. Privately review a client profile with expected database/login and provider endpoint; no URI/password in command line, shell history, shared file or report. Use approved private credential storage. Disable auto-reconnect/retries and client startup SQL; fixed finite session, no application services.
2. Require libpq `sslmode=verify-full` (or a verified equivalent), trusted CA chain and hostname verification. Do not downgrade to require/prefer or use a bare IP that bypasses name matching. [PostgreSQL TLS verification](https://www.postgresql.org/docs/17/libpq-ssl.html).
3. Record sanitized client evidence that certificate chain and expected hostname checks succeeded. Verify `session_user` and `current_user` both equal the intended narrow identity, with no SET ROLE/admin login. Privately compare current_database and connection routing against the approved profile. Report only match booleans, not identifiers. SQL identity alone cannot prove project ownership.
4. Own-session `pg_stat_ssl` evidence (`pid=pg_backend_pid()`, ssl/version/cipher only) can corroborate encryption, not certificate hostname validation. Do not export peer addresses, client DNs or other sessions; no pg_monitor grant. With a pooler, distinguish client-to-pooler TLS from pooler-to-database TLS and obtain provider evidence for the latter; one leg does not prove both. [PostgreSQL SSL statistics](https://www.postgresql.org/docs/17/monitoring-stats.html#MONITORING-PG-STAT-SSL-VIEW).
5. Reconcile actual effective privileges/ownership with the pre-approved record using reviewed read-only catalog queries. Existing inventory does not cover the entire certification scope above. Stop on unexpected capability, identity mismatch, missing evidence, denial or timeout; do not switch credentials, alter defaults, grant privileges or automatically retry.
6. Only after bootstrap approval/evidence review request inventory execution permission. No further step is implicit.

## 4. Authorized catalog inventory and optional ledger (future)

Run the exact reviewed catalog file in a single session with client stop-on-error (for psql, no startup file and ON_ERROR_STOP enabled), record script SHA-256 beforehand. Honor its read-only transaction, search path and timeouts. Capture sections 01–12 including final read_only=on and successful rollback; a partial file/error is not a pass. Record each section's count, success/denial and semantic differences from all four local migrations. Do not infer correct RLS behavior from definitions or counts.

The baseline requires no ledger row access. If separately approved, run the ledger file only after effective version-column access and absence of broader inherited access are proved. Record exact version list, missing/extra versions and permission checks from the proposal. Other-column zero-row negative probes require explicit scope approval; no write attempts or sampling. Denial can leave ledger BLOCKED while catalog comparison proceeds.

## 5. Sanitize locally before sharing

Raw outputs remain in a private, access-controlled, non-synced location chosen by owner; not Git or screenshots pasted into chat. Function/policy/view/default/trigger definitions can contain sensitive literals and are untrusted data. Remove credentials, connection strings, project references, private URLs/IPs, SMTP addresses, personal identifiers and tokens. Alias role/owner/project names consistently; preserve flags, membership structure, grants and IDF schema/object/column/signature names needed for comparison. Mark every redacted definition span and its impact: if it prevents semantic verification, that item remains NOT VERIFIED. Hashes do not make a secret safe to publish; never hash/export passwords or credential values as evidence.

Return sanitized artifacts only, with this manifest:

| Field | Required evidence |
| --- | --- |
| Scope | Approval reference, operator alias, collection date/time, baseline or optional-ledger scope |
| Identity | Dashboard/config/profile/database/login match booleans; private evidence reference, not actual values |
| TLS | Client verify-full/equivalent, CA/hostname verification outcomes, own-session protocol/cipher; pooler leg coverage if applicable |
| Permissions | Attribute/membership/ownership/effective-rights matrices, PUBLIC/default ACL assessment, prohibited-rights count and any unknown scopes |
| Inventory | Script names and SHA-256, server version, per-section results/counts, schema/migration semantic differences |
| Sanitization | Redaction manifest, sanitized artifact hashes, retained raw evidence location alias, reviewer/date; no secret hashes |
| Limitations | Failed/denied/skipped queries, missing dashboard fields, evidence age and permissions drift risk |

## Owner acceptance decisions

- [x] Baseline-only design accepted; dedicated identity conditional, existing roles still unverified.
- [x] Optional ledger deferred and excluded from the baseline.
- [ ] Custodian can prove feasibility without broad access; otherwise constrained export proposal or continued block.
- [ ] Provisioning and bootstrap each separately authorized later, never assumed from design approval.
- [ ] Inventory separately authorized only after target/TLS/effective-permission evidence reviewed.

No acceptance requirement is passed by this checklist. Fresh local validation: **15 SQL tests passed, zero failures/skips**; no hosted tests. No accounts/emails/data access or changes, roles/grants, credentials, workers, staging/commit/push/dispatch/build/deployment occurred.
