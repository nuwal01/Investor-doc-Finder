-- Separate because this ledger is not a public PostgreSQL catalog.
-- Requires existing CONNECT, schema USAGE and SELECT(version) only.
-- Do not grant privileges or switch to an administrator if access is denied.
BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY;
SET LOCAL search_path = pg_catalog, pg_temp;
SET LOCAL statement_timeout = '30s';
SET LOCAL lock_timeout = '3s';
SET LOCAL idle_in_transaction_session_timeout = '60s';
SELECT 'migration_versions' AS section,version
FROM supabase_migrations.schema_migrations ORDER BY version;
-- October comparison baseline: 20261014181841, 20261014182131, 20261020093819, 20261021142430.
-- 20261212094036 is prepared locally and has no approved hosted application.
-- Names/statements are deliberately not exported; compare actual definitions separately.
ROLLBACK;
