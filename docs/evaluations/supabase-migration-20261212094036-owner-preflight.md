# Owner preflight for migration 20261212094036

> Dated Supabase record. Hosted access and writes require separate authorization. See [current status](../IDF-2.1-STATUS.md) and [database boundaries](../../supabase/README.md).

**Decision on 12 December 2026 — HOLD.** The local replay proves that migration `20261212094036` adds one B-tree on `public.idf_report_issues(report_id)`. The hosted advisor reported a missing FK index. A complete hosted index inventory and a tolerable write window are still unverified. [Migration](../../supabase/migrations/20261212094036_report_issues_report_id_index.sql) · [Local replay and assessment](supabase-findings-assessment-2026-12-12.md)

### 1. Establish what exists on the target

Use dated, sanitized, read-only evidence from the **Investor Document Finder development project**. Record the project reference or approved identifier, environment, database, capture time with timezone, and source. The historical region is `ap-northeast-1`. Obtain the following through an approved metadata export or separately authorized narrow collection. The existing catalog-only design has no verified hosted access path. Operational metrics may require a separately scoped source. Ledger access remains deferred. Application records, SQL query text, secrets and elevated credentials are unnecessary. [Existing access boundaries](supabase-inspection-evidence-checklist-2026-11-20.md)

| Evidence to capture | How to interpret it |
| --- | --- |
| Child and parent schema/table identity, relation kind, FK name, ordered referencing/referenced columns, type, nullability, validation and actions | Expect an ordinary child table, validated `idf_report_issues_report_id_fkey`, child `report_id uuid NOT NULL` → `public.idf_reports(id)`, default NO ACTION on delete/update. Resolve the attribute by name. The advisor's position 2 is a cross-check. |
| **Every index on the child**, including PK/constraint indexes and indexes with different names. Capture full definitions, access methods, ordered search keys and operator classes, included columns, expressions, predicates and valid/ready/live flags. Check separately whether any relation in `public` already occupies the proposed name `idf_report_issues_report`. | A live, ready, valid, unconditional B-tree with the plain `report_id` as its first search key and a UUID equality-compatible operator class covers the FK lookup. Unique, descending, additional trailing keys or included columns can still qualify. Example: `(report_id, user_id)` covers the lookup. `(user_id, report_id)` and `(job_id) INCLUDE (report_id)` lack a report-leading search key. |
| Any partial, expression, alternative-method, invalid or in-progress index, or partitioned relation | Review whether the index supports the actual UUID equality lookup for every referencing row. For example, a predicate on non-null report IDs could cover all rows here. An invalid or unfinished index cannot establish usable coverage and may signal an interrupted or overlapping build. Resolve ambiguous cases before approving a duplicate. |

Sections 02–05 of the catalog inspection script cover the FK, index definitions and valid/ready/live flags. Section `05_feedback_index_name` checks the entire public relation namespace for the proposed name. Compare an occupied name with the index definitions to establish which object holds it. A name search alone cannot establish absence of equivalent coverage. [Catalog inspection reference](../../scripts/inspect_phase2_catalog_readonly.sql) · [PostgreSQL index catalog](https://www.postgresql.org/docs/17/catalog-pg-index.html)

### 2. Establish the cost of the write window

The prepared ordinary build requests a **SHARE lock on the child table**. Existing writers can delay lock acquisition. Later writers can queue behind the waiting build, and writers remain blocked while the build holds the lock through transaction completion. Ordinary reads can continue. IDF feedback submissions insert issue rows. Worker claim, finish and cooldown paths update issue statuses. A delayed status update can therefore hold up the entire job transaction. The pinned CLI batches migration SQL and ledger recording in one transaction. A concurrent build would require a separately reviewed rollout. [PostgreSQL lock modes](https://www.postgresql.org/docs/17/explicit-locking.html#LOCKING-TABLES) · [Runner and migration strategy](supabase-findings-assessment-2026-12-12.md)

| Read-only evidence | Owner decision it supports |
| --- | --- |
| Child heap and index sizes in bytes, estimated live rows, available disk and recent I/O load | Estimate scan/build work and space headroom. Record an expected build-time range and its basis, such as a comparable build on similar storage. Row estimates alone give no reliable duration. |
| Two or more dated snapshots of child inserts, updates and deletes across representative traffic and the proposed quiet period. Record elapsed time and any counter reset. Include expected worker runs and maintenance. | Use counter **deltas** to estimate how many feedback requests or worker updates could queue. Use known request or worker deadlines to judge whether the interruption is acceptable. A single quiet instant is insufficient. |
| Fresh table-specific granted/waiting lock modes, oldest relevant transaction and wait ages, and overlapping DDL, index builds or maintenance. Aggregate counts/ages suffice. | Recheck just before any separately approved release. Defer for a conflicting long transaction, growing queue, concurrent schema change or unexpected write burst. A point-in-time snapshot cannot guarantee future availability. |

Record the window with timezone, maximum acceptable lock-acquisition wait, maximum total elapsed time, expected write delay, monitoring owner and stop condition. Include acquisition and build time in the user-facing delay estimate. The migration itself sets no timeout. Before a release, confirm the chosen runner/session can enforce the agreed bounds; an acquisition timeout alone cannot bound a build already holding the lock. If the operator cannot bound or tolerate that delay, defer.

### 3. Record the decision

| Outcome | Decision rule |
| --- | --- |
| **Skip the index build** | An equivalent usable index exists under any name. Record its definition and retain it. Review any migration-history discrepancy separately. |
| **Hold or redesign** | Evidence is missing, stale or ambiguous; the FK or target differs; the proposed name is occupied by a different object; a build is unfinished; or the write delay, disk headroom or competing activity falls outside the approved window. |
| **Proceed to separate release approval** | Target and FK match, complete fresh inventory rules out equivalent coverage and name collisions, the intended release contains only the reviewed change, and the operator and owner accept the bounded impact. Preflight sign-off alone does not apply the migration. |

**Decision record to complete:** target ___ · evidence source and capture time ___ · FK/index conclusion and supporting definitions ___ · size/write rate/blockers ___ · window and estimated delay ___ · wait/total limits and stop condition ___ · operator ___ · owner, decision, timestamp and reason ___.

If a later, separately authorized rollout times out or fails, recheck the actual catalog and release result before any retry. After a successful rollout, request read-only confirmation of the valid, ready report-leading index, refresh the FK advisor and confirm feedback and worker write latency has recovered.
