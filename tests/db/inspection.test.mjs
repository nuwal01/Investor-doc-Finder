// Local PGlite only. These roles/grants are disposable fixtures, never hosted SQL.
import { PGlite } from '@electric-sql/pglite';
import { vector } from '@electric-sql/pglite-pgvector';
import { readFile, readdir } from 'node:fs/promises';
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';

let db;
const catalog = await readFile(new URL('../../scripts/inspect_phase2_catalog_readonly.sql', import.meta.url), 'utf8');
const ledger = await readFile(new URL('../../scripts/inspect_phase2_migrations_readonly.sql', import.meta.url), 'utf8');
const recordAccess = await readFile(new URL('../../scripts/inspect_phase2_record_access_readonly.sql', import.meta.url), 'utf8');
before(async () => {
  db = await PGlite.create({ extensions: { vector } });
  await db.exec(`
    create role anon nologin;
    create role authenticated nologin;
    create role service_role nologin bypassrls;
    create role metadata_fixture nologin;
    create schema auth;
    create table auth.users (id uuid primary key);
    create function auth.uid() returns uuid language sql stable as
      $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
    grant usage on schema public, auth to anon, authenticated, service_role;
    grant execute on function auth.uid() to authenticated;
    create schema supabase_migrations;
    create table supabase_migrations.schema_migrations(version text primary key, statements text[]);
    insert into supabase_migrations.schema_migrations values ('20261014181841', array['private fixture statement']);
    create sequence public.idf_inspection_fixture_seq;
  `);
  const directory = new URL('../../supabase/migrations/', import.meta.url);
  for (const name of (await readdir(directory)).filter(name => name.endsWith('.sql')).sort()) {
    await db.exec(await readFile(new URL(name, directory), 'utf8'));
  }
});
after(async () => { await db?.close(); });

async function inspect(sql) {
  await db.exec('set role metadata_fixture');
  try { return (await db.exec(sql)).flatMap(result => result.rows); }
  finally { await db.exec('rollback; reset role'); }
}

test('catalog inspection works without application-row privileges and remains read only', async () => {
  const rows = await inspect(catalog);
  assert.equal(rows.find(row => row.section === '01_context').inspection_role, 'metadata_fixture');
  assert.equal(rows.find(row => row.section === '01_context').read_only, 'on');
  assert.equal(rows.find(row => row.section === '12_end').read_only, 'on');
  assert.equal(rows.filter(row => row.section === '06_policies').length, 11);
  // The script intentionally excludes extensions from search_path, so format_type qualifies it.
  assert.ok(rows.some(row => row.section === '03_columns' && row.sql_type === 'extensions.vector(384)'));
  await assert.rejects(inspect('select * from public.idf_reports'), /permission denied/);
  await assert.rejects(inspect('select * from auth.users'), /permission denied/);
});

test('migration ledger requires only existing version-column access and does not export statements', async () => {
  await assert.rejects(inspect(ledger), /permission denied/);
  // Fixture-only privilege provisioning demonstrates the minimum; never run on hosted targets.
  await db.exec('grant usage on schema supabase_migrations to metadata_fixture; grant select(version) on supabase_migrations.schema_migrations to metadata_fixture');
  const rows = await inspect(ledger);
  assert.deepEqual(rows, [{ section: 'migration_versions', version: '20261014181841' }]);
  await assert.rejects(inspect('select statements from supabase_migrations.schema_migrations'), /permission denied/);
});

test('internal jobs and leases have RLS, zero policies and no effective client privileges', async () => {
  const rows = await inspect(catalog);
  for (const table of ['idf_revalidation_jobs', 'idf_search_leases']) {
    const relation = rows.find(row => row.section === '02_relations' && row.relname === table);
    assert.equal(relation?.relrowsecurity, true, table);
    assert.deepEqual(rows.filter(row => row.section === '06_policies' && row.tablename === table), []);
    for (const role of ['anon', 'authenticated', 'service_role']) {
      for (const section of ['07_effective_table', '07_effective_column']) {
        const rights = rows.filter(row => row.section === section && row.relname === table && row.rolname === role);
        assert.ok(rights.length > 0);
        for (const row of rights) assert.equal(row.allowed, role === 'service_role',
          [role, table, row.attname, row.privilege].filter(Boolean).join(' '));
      }
    }
  }
});

test('feedback report foreign key has a valid unconditional B-tree on report_id', async () => {
  const rows = await inspect(catalog);
  const foreignKey = rows.find(row => row.section === '04_constraints' && row.relname === 'idf_report_issues'
    && row.conname === 'idf_report_issues_report_id_fkey');
  assert.match(foreignKey.definition, /^FOREIGN KEY \(report_id\) REFERENCES (?:public\.)?idf_reports\(id\)$/);
  const index = rows.find(row => row.section === '05_indexes' && row.table_name === 'idf_report_issues'
    && row.index_name === 'idf_report_issues_report');
  assert.ok(index?.indisvalid && index.indisready && index.indislive);
  assert.equal(rows.find(row => row.section === '05_feedback_index_name').name_occupied, true);
  assert.equal(index.definition, 'CREATE INDEX idf_report_issues_report ON public.idf_report_issues USING btree (report_id)');
});

test('inventory exposes inspection-role column-only and sequence rights', async () => {
  await db.exec('grant select(company_name) on public.idf_reports to metadata_fixture; grant usage on sequence public.idf_inspection_fixture_seq to metadata_fixture');
  const rows = await inspect(catalog);
  assert.ok(rows.some(row => row.section === '07_effective_column' && row.rolname === 'metadata_fixture'
    && row.relname === 'idf_reports' && row.attname === 'company_name' && row.privilege === 'SELECT' && row.allowed));
  assert.ok(rows.some(row => row.section === '11_sequence_rights' && row.rolname === 'metadata_fixture'
    && row.relname === 'idf_inspection_fixture_seq' && row.privilege === 'USAGE' && row.allowed));
  assert.ok(rows.some(row => row.section === '07_effective_table' && row.rolname === 'metadata_fixture'
    && row.relname === 'idf_reports' && row.privilege === 'SELECT' && !row.allowed));
});

test('NOINHERIT and a version-only grant cannot subtract PUBLIC table access', async () => {
  const isolated = await PGlite.create();
  try {
    await isolated.exec(`
      create role narrow_fixture nologin noinherit;
      create schema ledger_fixture;
      create table ledger_fixture.versions(version text, statements text[]);
      grant usage on schema ledger_fixture to narrow_fixture;
      grant select(version) on ledger_fixture.versions to narrow_fixture;
      set role narrow_fixture;
    `);
    const rights = async () => (await isolated.query(`select
      has_table_privilege(current_user, 'ledger_fixture.versions', 'SELECT') as table_read,
      has_column_privilege(current_user, 'ledger_fixture.versions', 'version', 'SELECT') as version_read,
      has_column_privilege(current_user, 'ledger_fixture.versions', 'statements', 'SELECT') as statements_read
    `)).rows[0];
    assert.deepEqual(await rights(), { table_read: false, version_read: true, statements_read: false });
    await isolated.exec(`reset role;
      grant select on ledger_fixture.versions to public;
      revoke select on ledger_fixture.versions from narrow_fixture;
      set role narrow_fixture;`);
    assert.deepEqual(await rights(), { table_read: true, version_read: true, statements_read: true });
    await isolated.exec(`reset role; revoke select on ledger_fixture.versions from public;
      grant select(version) on ledger_fixture.versions to narrow_fixture;
      set role narrow_fixture;`);
    assert.deepEqual(await rights(), { table_read: false, version_read: true, statements_read: false });
  } finally {
    await isolated.close();
  }
});

test('record-access inventory catches off-prefix PUBLIC and SET-only column grants without reading rows', async () => {
  await db.exec(`
    create schema access_fixture;
    create table access_fixture.sample (id integer, detail text);
    create role set_only_fixture nologin;
    grant set_only_fixture to metadata_fixture with inherit false, set true;
  `);
  const before = await inspect(recordAccess);
  const own = before.find(row => row.is_inspector);
  const other = before.find(row => !row.is_inspector);
  assert.equal(before.length, 2);
  assert.ok(own.relations_checked >= 7);
  assert.equal(own.read_only, 'on');
  assert.equal(own.login_matches, false); // This embedded harness simulates roles.
  await db.exec('grant select(detail) on access_fixture.sample to set_only_fixture');
  const indirect = await inspect(recordAccess);
  assert.deepEqual(indirect.find(row => row.is_inspector), own);
  assert.deepEqual(indirect.find(row => !row.is_inspector), {
    ...other, relations_with_readable_columns: other.relations_with_readable_columns + 1,
  });
  await db.exec('grant select on access_fixture.sample to public');
  const publicAccess = (await inspect(recordAccess)).find(row => row.is_inspector);
  assert.deepEqual(publicAccess, { ...own, table_read_grants: own.table_read_grants + 1,
    relations_with_readable_columns: own.relations_with_readable_columns + 1 });
});
