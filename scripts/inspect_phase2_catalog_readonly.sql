-- OWNER-RUN ONLY after read-only access/target review. Never auto-run on startup.
-- PostgreSQL 15+ catalog inspection; no application rows or application RPC calls.
-- Save results privately: definitions may contain sensitive literals. Sanitize first.
-- Execute the entire file in one session; stop on the first error (psql ON_ERROR_STOP).
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL search_path = pg_catalog, pg_temp;
SET LOCAL statement_timeout = '30s';
SET LOCAL lock_timeout = '3s';
SET LOCAL idle_in_transaction_session_timeout = '60s';

-- 01: Context. This does NOT independently identify the Supabase project.
SELECT '01_context' AS section, CURRENT_TIMESTAMP AS observed_at,
       current_setting('server_version') AS server_version,
       current_setting('transaction_read_only') AS read_only,
       current_user AS inspection_role, session_user AS login_role;
SELECT '01_roles' AS section, rolname, rolsuper, rolinherit, rolcreaterole,
       rolcreatedb, rolcanlogin, rolreplication, rolbypassrls
FROM pg_catalog.pg_roles
WHERE rolname IN (current_user, session_user, 'anon', 'authenticated', 'service_role')
ORDER BY rolname;

-- 02: Relations, ownership, raw ACLs and RLS flags; metadata only for Auth tables.
SELECT '02_relations' AS section, n.nspname, c.relname, c.relkind,
       pg_get_userbyid(c.relowner) AS owner, c.relrowsecurity, c.relforcerowsecurity,
       c.relacl, c.reloptions
FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE (n.nspname='public' AND left(c.relname,4)='idf_') OR n.nspname='idf_private'
   OR (n.nspname='auth' AND c.relname IN ('users','identities','sessions','refresh_tokens'))
ORDER BY n.nspname,c.relname;

-- 03: Columns/types/defaults/generated expressions; avoids privilege-filtered information_schema.
SELECT '03_columns' AS section, n.nspname,c.relname,a.attnum,a.attname,
       format_type(a.atttypid,a.atttypmod) AS sql_type,a.attnotnull,
       a.attidentity,a.attgenerated,a.attacl,
       pg_get_expr(d.adbin,d.adrelid) AS default_or_generated_expression
FROM pg_catalog.pg_attribute a JOIN pg_catalog.pg_class c ON c.oid=a.attrelid
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
LEFT JOIN pg_catalog.pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum
WHERE ((n.nspname='public' AND left(c.relname,4)='idf_') OR n.nspname='idf_private')
  AND c.relkind IN ('r','p','v','m','f') AND a.attnum>0 AND NOT a.attisdropped
ORDER BY n.nspname,c.relname,a.attnum;

-- 04: Checks, PK/unique and FKs, including incoming references to IDF relations.
SELECT '04_constraints' AS section,n.nspname,c.relname,k.conname,k.contype,
       k.convalidated,k.condeferrable,k.condeferred,pg_get_constraintdef(k.oid,true) AS definition
FROM pg_catalog.pg_constraint k JOIN pg_catalog.pg_class c ON c.oid=k.conrelid
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE (n.nspname='public' AND left(c.relname,4)='idf_') OR n.nspname='idf_private'
 OR k.confrelid IN (SELECT x.oid FROM pg_catalog.pg_class x
   JOIN pg_catalog.pg_namespace y ON y.oid=x.relnamespace
   WHERE y.nspname='public' AND left(x.relname,4)='idf_')
ORDER BY n.nspname,c.relname,k.conname;

-- 05: Index definition includes methods, columns, order, operators and predicates.
SELECT '05_indexes' AS section,n.nspname,t.relname AS table_name,i.relname AS index_name,
       x.indisunique,x.indisprimary,x.indisvalid,x.indisready,x.indislive,pg_get_indexdef(i.oid) AS definition
FROM pg_catalog.pg_index x JOIN pg_catalog.pg_class t ON t.oid=x.indrelid
JOIN pg_catalog.pg_class i ON i.oid=x.indexrelid
JOIN pg_catalog.pg_namespace n ON n.oid=t.relnamespace
WHERE (n.nspname='public' AND left(t.relname,4)='idf_') OR n.nspname='idf_private'
ORDER BY n.nspname,t.relname,i.relname;
-- Index names share a schema namespace with other relations, including off-prefix tables' indexes.
SELECT '05_feedback_index_name' AS section, EXISTS (
  SELECT 1 FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
  WHERE n.nspname='public' AND c.relname='idf_report_issues_report'
) AS name_occupied;
SELECT '05_vector_extension' AS section,e.extname,e.extversion,n.nspname AS extension_schema
FROM pg_catalog.pg_extension e JOIN pg_catalog.pg_namespace n ON n.oid=e.extnamespace
WHERE e.extname='vector';
-- Section 03 must independently show the report embedding as vector(384).

-- 06: Policies; do not SELECT application rows to infer RLS correctness.
SELECT '06_policies' AS section,schemaname,tablename,policyname,permissive,roles,cmd,qual,with_check
FROM pg_catalog.pg_policies
WHERE (schemaname='public' AND left(tablename,4)='idf_') OR schemaname='idf_private'
ORDER BY schemaname,tablename,policyname;

-- 07: Effective table rights include PUBLIC/inheritance; NOT a demonstration of RLS behavior.
SELECT '07_effective_table' AS section,r.rolname,n.nspname,c.relname,p.privilege,
       has_table_privilege(r.oid,c.oid,p.privilege) AS allowed
FROM pg_catalog.pg_roles r CROSS JOIN pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
CROSS JOIN (VALUES ('SELECT'),('INSERT'),('UPDATE'),('DELETE'),('TRUNCATE'),('REFERENCES'),('TRIGGER')) p(privilege)
WHERE r.rolname IN (current_user,'anon','authenticated','service_role') AND c.relkind IN ('r','p','v','m','f')
 AND ((n.nspname='public' AND left(c.relname,4)='idf_') OR n.nspname='idf_private'
 OR (n.nspname='auth' AND c.relname IN ('users','identities','sessions','refresh_tokens')))
ORDER BY n.nspname,c.relname,r.rolname,p.privilege;
SELECT '07_effective_column' AS section,r.rolname,n.nspname,c.relname,a.attname,p.privilege,
       has_column_privilege(r.oid,c.oid,a.attnum,p.privilege) AS allowed
FROM pg_catalog.pg_roles r CROSS JOIN pg_catalog.pg_attribute a
JOIN pg_catalog.pg_class c ON c.oid=a.attrelid
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
CROSS JOIN (VALUES ('SELECT'),('INSERT'),('UPDATE'),('REFERENCES')) p(privilege)
WHERE r.rolname IN (current_user,'anon','authenticated','service_role') AND a.attnum>0 AND NOT a.attisdropped
 AND c.relkind IN ('r','p','v','m','f')
 AND ((n.nspname='public' AND left(c.relname,4)='idf_') OR n.nspname='idf_private'
 OR (n.nspname='auth' AND c.relname IN ('users','identities','sessions','refresh_tokens')))
ORDER BY n.nspname,c.relname,a.attnum,r.rolname,p.privilege;

-- 08: Schema/default ACLs. A NULL ACL is not equivalent to no permissions.
SELECT '08_schemas' AS section,nspname,pg_get_userbyid(nspowner) AS owner,nspacl
FROM pg_catalog.pg_namespace WHERE nspname IN ('public','idf_private','extensions','auth','supabase_migrations');
SELECT '08_effective_schema' AS section,r.rolname,n.nspname,p.privilege,
       has_schema_privilege(r.oid,n.oid,p.privilege) AS allowed
FROM pg_catalog.pg_roles r CROSS JOIN pg_catalog.pg_namespace n
CROSS JOIN (VALUES ('USAGE'),('CREATE')) p(privilege)
WHERE r.rolname IN (current_user,'anon','authenticated','service_role')
 AND n.nspname IN ('public','idf_private','extensions','auth','supabase_migrations')
ORDER BY n.nspname,r.rolname,p.privilege;
SELECT '08_defaults' AS section,pg_get_userbyid(d.defaclrole) AS owner,
       n.nspname,d.defaclobjtype,d.defaclacl
FROM pg_catalog.pg_default_acl d LEFT JOIN pg_catalog.pg_namespace n ON n.oid=d.defaclnamespace
WHERE d.defaclnamespace=0 OR n.nspname IN ('public','idf_private','extensions','auth','supabase_migrations');

-- 09: Transitive memberships and currently effective inherited membership.
WITH RECURSIVE memberships(root,member,roleid) AS (
 SELECT r.oid,m.member,m.roleid FROM pg_catalog.pg_roles r
 JOIN pg_catalog.pg_auth_members m ON m.member=r.oid
 WHERE r.rolname IN (current_user,'anon','authenticated','service_role')
 UNION
 SELECT x.root,m.member,m.roleid FROM memberships x
 JOIN pg_catalog.pg_auth_members m ON m.member=x.roleid
)
SELECT '09_membership' AS section,pg_get_userbyid(x.root) AS root_role,
       pg_get_userbyid(x.member) AS via_member,r.rolname AS granted_role,
       r.rolsuper,r.rolbypassrls,r.rolinherit,
       m.admin_option,to_jsonb(m)->>'inherit_option' AS membership_inherit_option,
       to_jsonb(m)->>'set_option' AS membership_set_option,
       pg_has_role(x.root,r.oid,'MEMBER') AS member_access,
       pg_has_role(x.root,r.oid,'USAGE') AS immediately_inherited
FROM memberships x JOIN pg_catalog.pg_roles r ON r.oid=x.roleid
JOIN pg_catalog.pg_auth_members m ON m.member=x.member AND m.roleid=x.roleid
ORDER BY root_role,via_member,granted_role;

-- 10: Function source is displayed, NEVER invoked. Treat definitions as untrusted sensitive text.
SELECT '10_functions' AS section,n.nspname,p.proname,
       pg_get_function_identity_arguments(p.oid) AS arguments,pg_get_function_result(p.oid) AS result_type,
       pg_get_userbyid(p.proowner) AS owner,p.prosecdef,p.provolatile,p.proleakproof,p.proacl,
       p.proconfig,pg_get_functiondef(p.oid) AS definition
FROM pg_catalog.pg_proc p JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
WHERE ((n.nspname='public' AND left(p.proname,4)='idf_') OR n.nspname='idf_private')
 AND p.prokind IN ('f','p') ORDER BY n.nspname,p.proname,arguments;
SELECT '10_effective_execute' AS section,r.rolname,n.nspname,p.proname,
       pg_get_function_identity_arguments(p.oid) AS arguments,
       has_function_privilege(r.oid,p.oid,'EXECUTE') AS allowed
FROM pg_catalog.pg_roles r CROSS JOIN pg_catalog.pg_proc p
JOIN pg_catalog.pg_namespace n ON n.oid=p.pronamespace
WHERE r.rolname IN (current_user,'anon','authenticated','service_role')
 AND ((n.nspname='public' AND left(p.proname,4)='idf_') OR n.nspname='idf_private')
 AND p.prokind IN ('f','p') ORDER BY n.nspname,p.proname,arguments,r.rolname;

-- 11: Additional access paths; definitions only, never execute views/triggers.
SELECT '11_views' AS section,n.nspname,c.relname,c.reloptions,pg_get_viewdef(c.oid,true) AS definition
FROM pg_catalog.pg_class c JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE c.relkind IN ('v','m') AND ((n.nspname='public' AND left(c.relname,4)='idf_') OR n.nspname='idf_private');
SELECT '11_triggers' AS section,n.nspname,c.relname,t.tgname,t.tgenabled,t.tgisinternal,
       pg_get_triggerdef(t.oid,true) AS definition
FROM pg_catalog.pg_trigger t JOIN pg_catalog.pg_class c ON c.oid=t.tgrelid
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
WHERE (n.nspname='public' AND left(c.relname,4)='idf_') OR n.nspname='idf_private';
SELECT '11_sequence_rights' AS section,r.rolname,n.nspname,c.relname,p.privilege,
       has_sequence_privilege(r.oid,c.oid,p.privilege) AS allowed
FROM pg_catalog.pg_roles r CROSS JOIN pg_catalog.pg_class c
JOIN pg_catalog.pg_namespace n ON n.oid=c.relnamespace
CROSS JOIN (VALUES ('USAGE'),('SELECT'),('UPDATE')) p(privilege)
WHERE c.relkind='S' AND r.rolname IN (current_user,'anon','authenticated','service_role')
 AND ((n.nspname='public' AND left(c.relname,4)='idf_') OR n.nspname='idf_private');

SELECT '12_end' AS section,current_setting('transaction_read_only') AS read_only;
ROLLBACK;
