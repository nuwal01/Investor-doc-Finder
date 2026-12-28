-- PostgreSQL 17. Only after separate owner approval of the matched narrow login.
-- Requires ordinary catalog visibility and built-in privilege inquiries only.
-- Never run as an admin, API role or via SET ROLE. An empty result is incomplete.
-- Returns counts of catalog objects, no relation contents, names or definitions.
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL search_path = pg_catalog, pg_temp;
SET LOCAL statement_timeout = '30s';
SET LOCAL lock_timeout = '3s';
SET LOCAL idle_in_transaction_session_timeout = '60s';

WITH principals AS (
  SELECT oid, rolname = current_user AS is_inspector
  FROM pg_catalog.pg_roles
  WHERE rolname = current_user OR pg_has_role(current_user, oid, 'SET')
), relations AS (
  SELECT c.oid
  FROM pg_catalog.pg_class c
  JOIN pg_catalog.pg_namespace n ON n.oid = c.relnamespace
  WHERE c.relkind IN ('r','p','v','m','f')
    AND n.nspname NOT IN ('pg_catalog','information_schema')
    AND n.nspname !~ '^pg_(toast|temp_)'
)
SELECT p.oid AS role_oid, p.is_inspector, session_user = current_user AS login_matches,
       current_setting('transaction_read_only') AS read_only,
       count(r.oid)::integer AS relations_checked,
       count(r.oid) FILTER (WHERE has_table_privilege(p.oid, r.oid, 'SELECT'))::integer
         AS table_read_grants,
       count(r.oid) FILTER (WHERE has_any_column_privilege(p.oid, r.oid, 'SELECT'))::integer
         AS relations_with_readable_columns
FROM principals p LEFT JOIN relations r ON true
GROUP BY p.oid, p.is_inspector
ORDER BY p.is_inspector DESC, p.oid;

ROLLBACK;
