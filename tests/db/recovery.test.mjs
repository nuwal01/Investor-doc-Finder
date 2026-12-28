// Disposable, in-memory PostgreSQL only. No connection strings, real users or
// hosted exports. A PGlite archive cannot certify a Supabase backup or PITR.
import { PGlite } from '@electric-sql/pglite';
import { vector } from '@electric-sql/pglite-pgvector';
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';

const baseline = [
  '20261014181841_idf_catalogue_privacy_leases.sql',
  '20261014182131_semantic_company_suggestions.sql',
  '20261020093819_report_issues_revalidation.sql',
  '20261021142430_revalidation_review_cooldown.sql',
];
const upgrade = '20261212094036_report_issues_report_id_index.sql';
const migration = name => readFile(new URL('../../supabase/migrations/' + name, import.meta.url), 'utf8');
const sha256 = bytes => createHash('sha256').update(bytes).digest('hex');
const owners = ['11111111-1111-4111-8111-111111111111', '22222222-2222-4222-8222-222222222222'];
const company = '33333333-3333-4333-8333-333333333333';
const report = '44444444-4444-4444-8444-444444444444';
const hash = sha256('%PDF-1.7\nsynthetic recovery fixture only\n%%EOF');
const lease = sha256('fixture search lease');
const embedding = JSON.stringify(Array(384).fill(0.1));
const tables = { 'auth.users': 2, idf_companies: 1, idf_reports: 1, idf_history: 2,
  idf_saved: 2, idf_report_issues: 2, idf_revalidation_jobs: 1, idf_search_leases: 1 };

async function asUser(db, owner, sql, args = []) {
  return db.transaction(async tx => {
    await tx.exec('set local role authenticated');
    await tx.query("select set_config('request.jwt.claim.sub', $1, true)", [owner]);
    return (await tx.query(sql, args)).rows;
  });
}

async function seed(db) {
  await db.exec(`
    create role anon nologin;
    create role authenticated nologin;
    create role service_role nologin bypassrls;
    create schema auth;
    create table auth.users (id uuid primary key);
    create function auth.uid() returns uuid language sql stable as
      $$ select nullif(current_setting('request.jwt.claim.sub', true), '')::uuid $$;
    grant usage on schema public, auth to anon, authenticated, service_role;
    grant execute on function auth.uid() to authenticated;
  `);
  for (const name of baseline) await db.exec(await migration(name));
  await db.query('insert into auth.users values ($1), ($2)', owners);
  await db.query("insert into idf_companies(id,name,official_domains) values ($1,'Acme',array['acme.example'])", [company]);
  await db.query(`insert into idf_reports(id,company_id,company_name,report_type,period,period_end_year,
      language,pdf_url,verified_at,evidence,sha256,embedding) values ($1,$2,'Acme','annual_report','2022',
      2022,'en','https://acme.example/report.pdf',now(),'{"fixture":true,"verification_version":"synthetic"}',$3,$4)`,
    [report, company, hash, embedding]);
  for (const owner of owners) {
    await asUser(db, owner, `insert into idf_history(id,user_id,query,status,report_id)
      values (gen_random_uuid(),$1,'Synthetic search','completed',$2)`, [owner, report]);
    await asUser(db, owner, 'insert into idf_saved(user_id,report_id) values ($1,$2)', [owner, report]);
    await asUser(db, owner, "select idf_submit_report_issue($1,'broken_pdf','Synthetic issue')", [report]);
  }
  await db.transaction(async tx => {
    await tx.exec('set local role service_role');
    assert.equal((await tx.query('select idf_acquire_search_lease($1,$2,900) as ok', [lease, owners[0]])).rows[0].ok, true);
    assert.equal((await tx.query('select id from idf_claim_revalidation($1)', [owners[0]])).rows.length, 1);
  });
}

async function manifest(db) {
  const state = (await db.query(`select current_setting('server_version_num') as postgres,
    extversion as vector from pg_extension where extname='vector'`)).rows[0];
  assert.ok(state?.postgres && state.vector);
  for (const [table, count] of Object.entries(tables)) {
    const { rows } = await db.query(`select to_jsonb(t)::text as item from ${table} t order by 1`);
    assert.equal(rows.length, count, table);
    state[table] = sha256(JSON.stringify(rows));
  }
  return state;
}

async function verify(db, expected, upgraded) {
  assert.deepEqual(await manifest(db), expected);
  const index = (await db.query(`select indexdef from pg_indexes where schemaname='public'
    and indexname='idf_report_issues_report'`)).rows;
  assert.deepEqual(index, upgraded ? [{
    indexdef: 'CREATE INDEX idf_report_issues_report ON public.idf_report_issues USING btree (report_id)',
  }] : []);
  for (const owner of owners) {
    const visible = await asUser(db, owner, `select h.user_id, r.sha256, i.review_status
      from idf_history h join idf_saved s using(user_id,report_id)
      join idf_report_issues i using(user_id,report_id)
      join idf_reports r on r.id=h.report_id join idf_companies c on c.id=r.company_id`);
    assert.deepEqual(visible, [{ user_id: owner, sha256: hash, review_status: 'processing' }]);
    for (const table of ['idf_history', 'idf_saved', 'idf_report_issues']) {
      assert.deepEqual(await asUser(db, owner, `select user_id from ${table}`), [{ user_id: owner }]);
    }
    for (const table of ['idf_revalidation_jobs', 'idf_search_leases']) {
      await assert.rejects(asUser(db, owner, `select * from ${table}`), { code: '42501' });
    }
    await assert.rejects(asUser(db, owner, `update idf_reports set sha256=sha256`), { code: '42501' });
    assert.deepEqual(await asUser(db, owner, `select id from idf_match_reports($1,$2,'annual_report',2022,'en',1)`,
      [embedding, company]), [{ id: report }]);
  }
  await assert.rejects(db.transaction(async tx => {
    await tx.exec('set local role anon');
    await tx.query('select * from idf_reports');
  }), { code: '42501' });
  const { rows } = await db.query(`select j.lease_owner, j.attempts, l.owner from idf_revalidation_jobs j
    join idf_report_issues i on i.job_id=j.id and i.report_id=j.report_id
    join idf_search_leases l on l.key=$1 where j.status='processing' and i.user_id=$2`, [lease, owners[0]]);
  assert.deepEqual(rows, [{ lease_owner: owners[0], attempts: 1, owner: owners[0] }]);
}

async function snapshot(db) {
  const blob = await db.dumpDataDir('gzip');
  assert.ok(blob.size > 0);
  return { blob, digest: sha256(new Uint8Array(await blob.arrayBuffer())) };
}

async function restored(backup, check) {
  const bytes = new Uint8Array(await backup.blob.arrayBuffer());
  assert.equal(sha256(bytes), backup.digest, 'archive checksum mismatch');
  const db = await PGlite.create({ extensions: { vector }, loadDataDir: new Blob([bytes]) });
  try { return await check(db); } finally { await db.close(); }
}

test('isolated snapshot, index upgrade, candidate restore and rollback into fresh PGlite instances', async t => {
  const source = await PGlite.create({ extensions: { vector } });
  let expected, original;
  try {
    await seed(source);
    expected = await manifest(source);
    original = await snapshot(source);
  } finally { await source.close(); }

  await assert.rejects(restored({ ...original, blob: original.blob.slice(0, -1) }, () => assert.fail('loaded corrupt archive')),
    /archive checksum mismatch/);
  const candidate = await restored(original, async db => {
    await verify(db, expected, false);
    await db.exec(await migration(upgrade));
    await verify(db, expected, true);
    return snapshot(db);
  });
  await restored(candidate, async db => {
    await verify(db, expected, true);
    // Simulate post-backup work. Rollback must exclude it, exposing potential data loss.
    await asUser(db, owners[0], `insert into idf_history(id,user_id,query,status)
      values (gen_random_uuid(),$1,'Post-snapshot marker','pending')`, [owners[0]]);
    assert.equal((await asUser(db, owners[0], 'select id from idf_history')).length, 2);
  });
  await restored(original, db => verify(db, expected, false));
  t.diagnostic(`Synthetic PostgreSQL ${expected.postgres}, vector ${expected.vector}. Baseline ${original.blob.size} B, candidate ${candidate.blob.size} B. Three fresh restores, one post-snapshot marker excluded.`);
});
