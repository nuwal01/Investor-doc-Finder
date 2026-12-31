// Executes the real migration in embedded PostgreSQL. The auth schema is a test shim,
// so these are database-policy checks, not proof of hosted Supabase Auth integration.
import { PGlite } from '@electric-sql/pglite';
import { vector } from '@electric-sql/pglite-pgvector';
import { readFile, readdir } from 'node:fs/promises';
import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';

const A = '11111111-1111-4111-8111-111111111111';
const B = '22222222-2222-4222-8222-222222222222';
const C = '33333333-3333-4333-8333-333333333333';
const R = '44444444-4444-4444-8444-444444444444';
const H = '55555555-5555-4555-8555-555555555555';
let db;
before(async () => {
  db = await PGlite.create({ extensions: { vector } });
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
    insert into auth.users values ('${A}'), ('${B}');
  `);
  const directory = new URL('../../supabase/migrations/', import.meta.url);
  for (const name of (await readdir(directory)).filter(name => name.endsWith('.sql')).sort()) {
    await db.exec(await readFile(new URL(name, directory), 'utf8'));
  }
  await db.query(`insert into idf_companies(id,name,aliases,official_domains) values ($1,'Acme Inc',array['Acme'],array['acme.example'])`, [C]);
  await db.query(`insert into idf_reports(id,company_id,company_name,report_type,period,period_end_year,language,pdf_url,verified_at,evidence,sha256,embedding)
    values ($1,$2,'Acme','annual_report','FY 2021–2022',2022,'en','https://acme.example/report.pdf',now(),'{}',$3,$4)`,
    [R, C, 'a'.repeat(64), JSON.stringify(Array(384).fill(0.1))]);
});
after(async () => { await db?.close(); });

test('feedback is private, deduplicated, and cannot alter catalogue decisions', async () => {
  const before = (await db.query('select evidence,sha256 from idf_reports where id=$1', [R])).rows[0];
  const submit = id => asUser(id, tx => tx.query('select idf_submit_report_issue($1,$2,$3) as item', [R, 'wrong_type', '<script>untrusted</script>']));
  const first = (await submit(A)).rows[0].item;
  const again = (await submit(A)).rows[0].item;
  assert.equal(first.duplicate, false); assert.equal(again.duplicate, true);
  assert.equal(first.id, again.id);
  assert.equal(first.comment, '<script>untrusted</script>');
  assert.equal((await asUser(B, tx => tx.query('select * from idf_report_issues'))).rows.length, 0);
  await submit(B);
  assert.equal((await asUser(A, tx => tx.query('select * from idf_report_issues'))).rows.length, 1);
  assert.equal((await db.query('select * from idf_revalidation_jobs')).rows.length, 1);
  assert.deepEqual((await db.query('select evidence,sha256 from idf_reports where id=$1', [R])).rows[0], before);
  for (const statement of ['select * from idf_revalidation_jobs', "update idf_report_issues set review_status='verified'", "update idf_reports set evidence='{}'", 'select idf_claim_revalidation(gen_random_uuid())']) {
    await assert.rejects(asUser(A, tx => tx.query(statement)), /permission denied/);
  }
  await assert.rejects(asUser(A, tx => tx.query('select idf_submit_report_issue($1,$2,$3)', [R,'wrong_type','x'.repeat(2001)])), /Invalid issue/);
});

test('durable jobs recover expired worker leases, bound attempts, and propagate own status', async () => {
  const claim = async worker => (await serviceQuery('select * from idf_claim_revalidation($1)', [worker])).rows;
  const first = (await claim(A))[0]; assert.equal(first.attempts, 1);
  assert.equal((await claim(B)).length, 0);
  assert.equal((await serviceQuery('select idf_finish_revalidation($1,$2,$3,$4) as ok', [first.id,B,'verified','forged owner'])).rows[0].ok, false);
  await db.query("update idf_revalidation_jobs set lease_expires_at=now()-interval '1 second' where id=$1", [first.id]);
  const second = (await claim(B))[0]; assert.equal(second.id, first.id); assert.equal(second.attempts, 2);
  await db.query("update idf_revalidation_jobs set lease_expires_at=now()-interval '1 second' where id=$1", [first.id]);
  assert.equal((await claim(A))[0].attempts, 3);
  await serviceQuery('select idf_finish_revalidation($1,$2,$3,$4)', [first.id,A,'queued','source unavailable']);
  assert.equal((await claim(B)).length, 0);
  assert.equal((await asUser(A, tx => tx.query('select review_status from idf_report_issues'))).rows[0].review_status, 'source_unavailable');
  const result = (await asUser(A, tx => tx.query('select idf_submit_report_issue($1,$2,$3) as item', [R,'broken_pdf','new category']))).rows[0].item;
  assert.equal(result.review_status, 'source_unavailable');
  assert.equal((await claim(B)).length, 0);
});

async function asUser(id, fn) {
  return db.transaction(async tx => {
    await tx.exec('set local role authenticated');
    await tx.query("select set_config('request.jwt.claim.sub', $1, true)", [id]);
    return fn(tx);
  });
}

async function serviceQuery(statement, args) {
  return db.transaction(async tx => {
    await tx.exec('set local role service_role');
    return tx.query(statement, args);
  });
}

test('two users can read shared reports but cannot publish or call write RPCs', async () => {
  for (const user of [A, B]) {
    assert.equal((await asUser(user, tx => tx.query('select id from idf_reports'))).rows.length, 1);
    await assert.rejects(asUser(user, tx => tx.query("update idf_reports set company_name='spoof'")), /permission denied/);
    await assert.rejects(asUser(user, tx => tx.query("select idf_upsert_company('{}'::jsonb)")), /permission denied/);
    await assert.rejects(asUser(user, tx => tx.query("select idf_acquire_search_lease($1,$2,30)", ['a'.repeat(64), A])), /permission denied/);
  }
});

test('completed feedback reviews can reopen only after the 24-hour cooldown', async () => {
  await db.query("update idf_revalidation_jobs set updated_at=now()-interval '25 hours' where report_id=$1", [R]);
  await asUser(A, tx => tx.query('select idf_submit_report_issue($1,$2,$3)', [R,'wrong_type','Recheck after cooldown']));
  const job = (await db.query('select status,attempts from idf_revalidation_jobs where report_id=$1', [R])).rows[0];
  assert.deepEqual(job, {status:'queued',attempts:0});
  await assert.rejects(asUser(A, tx => tx.query('select idf_private.submit_issue_once($1,$2,$3)', [R,'wrong_type','bypass'])), /permission denied/);
});

test('history read/write/delete and ownership reassignment are isolated', async () => {
  await asUser(A, tx => tx.query(`insert into idf_history(id,user_id,query,status,report_id) values ($1,$2,'Private query','completed',$3)`, [H, A, R]));
  assert.equal((await asUser(A, tx => tx.query('select * from idf_history'))).rows.length, 1);
  assert.equal((await asUser(B, tx => tx.query('select * from idf_history'))).rows.length, 0);
  assert.equal((await asUser(B, tx => tx.query('delete from idf_history where id=$1 returning id', [H]))).rows.length, 0);
  assert.equal((await asUser(B, tx => tx.query("update idf_history set query='stolen' where id=$1 returning id", [H]))).rows.length, 0);
  await assert.rejects(asUser(A, tx => tx.query('update idf_history set user_id=$1 where id=$2', [B, H])), /row-level security/);
  await assert.rejects(asUser(B, tx => tx.query(`insert into idf_history(id,user_id,query,status) values (gen_random_uuid(),$1,'forged','completed')`, [A])), /row-level security/);
});

test('saved reports isolate owners, allow own deletion, and prevent ownership forgery', async () => {
  // R is an explicit synthetic report created in this embedded database only.
  const saves = new Map();
  for (const owner of [A, B]) {
    const result = await asUser(owner, tx => tx.query('insert into idf_saved(user_id,report_id) values ($1,$2) returning id', [owner, R]));
    saves.set(owner, result.rows[0].id);
  }
  for (const [owner, other] of [[A, B], [B, A]]) {
    const own = await asUser(owner, tx => tx.query('select id,user_id from idf_saved'));
    assert.deepEqual(own.rows, [{ id: saves.get(owner), user_id: owner }]);
    assert.equal((await asUser(other, tx => tx.query('select id from idf_saved where id=$1', [saves.get(owner)]))).rows.length, 0);
    for (const statement of ['delete from idf_saved where id=$1 returning id', 'update idf_saved set created_at=now() where id=$1 returning id']) {
      assert.equal((await asUser(other, tx => tx.query(statement, [saves.get(owner)]))).rows.length, 0);
    }
    await assert.rejects(asUser(other, tx => tx.query('insert into idf_saved(user_id,report_id) values ($1,$2)', [owner, R])), /row-level security/);
    await assert.rejects(asUser(owner, tx => tx.query('update idf_saved set user_id=$1', [other])), /row-level security/);
    assert.equal((await asUser(owner, tx => tx.query('select id from idf_saved where id=$1', [saves.get(owner)]))).rows.length, 1);
  }
  for (const owner of [A, B]) assert.equal((await asUser(owner, tx => tx.query('delete from idf_saved returning id'))).rows.length, 1);
});

test('vector matches preserve exact company, period and language', async () => {
  const query = 'select * from idf_match_reports($1,$2,$3,$4,$5,5)';
  const embedding = JSON.stringify(Array(384).fill(0.1));
  assert.equal((await asUser(A, tx => tx.query(query, [embedding, C, 'annual_report', 2022, 'en']))).rows.length, 1);
  assert.equal((await asUser(A, tx => tx.query(query, [embedding, C, 'annual_report', 2023, 'en']))).rows.length, 0);
  assert.equal((await asUser(A, tx => tx.query(query, [embedding, C, 'annual_report', 2022, 'fr']))).rows.length, 0);
  assert.equal((await asUser(A, tx => tx.query(query, [embedding, B, 'annual_report', 2022, 'en']))).rows.length, 0);
});

test('database leases exclude concurrent owners and enforce release ownership', async () => {
  const key = 'b'.repeat(64);
  const acquire = async owner => (await serviceQuery('select idf_acquire_search_lease($1,$2,30) as ok', [key, owner])).rows[0].ok;
  assert.equal(await acquire(A), true);
  assert.equal(await acquire(B), false);
  await serviceQuery('select idf_release_search_lease($1,$2)', [key, B]);
  assert.equal(await acquire(B), false);
  await serviceQuery('select idf_release_search_lease($1,$2)', [key, A]);
  assert.equal(await acquire(B), true);
});

test('anonymous role has no catalogue or private data access', async () => {
  for (const table of ['idf_companies', 'idf_reports', 'idf_history', 'idf_saved', 'idf_report_issues', 'idf_search_leases', 'idf_revalidation_jobs']) {
    await assert.rejects(db.transaction(async tx => {
      await tx.exec('set local role anon');
      return tx.query(`select * from ${table}`);
    }), /permission denied/);
  }
});

test('all privileged RPCs deny browser and anonymous roles', async () => {
  const calls = ["idf_upsert_company('{}'::jsonb)", "idf_upsert_report('{}'::jsonb)",
    `idf_acquire_search_lease('denied','${A}',30)`, `idf_release_search_lease('denied','${A}')`,
    `idf_claim_revalidation('${A}')`, `idf_finish_revalidation('${R}','${A}','verified','denied')`,
    `idf_private.submit_issue_once('${R}','wrong_type','denied')`];
  for (const role of ['anon', 'authenticated']) for (const call of calls) {
    await assert.rejects(db.transaction(async tx => {
      await tx.exec(`set local role ${role}`);
      await tx.query("select set_config('request.jwt.claim.sub',$1,true)", [A]);
      return tx.query(`select ${call}`);
    }), /permission denied/);
  }
  await assert.rejects(db.transaction(async tx => {
    await tx.exec('set local role anon');
    return tx.query('select idf_submit_report_issue($1,$2,$3)', [R, 'wrong_type', 'denied']);
  }), /permission denied/);
});

test('signed-in clients cannot read or modify jobs and leases directly', async () => {
  for (const [table, column] of [['idf_revalidation_jobs', 'status'], ['idf_search_leases', 'expires_at']]) {
    for (const statement of [
      `select ${column} from public.${table}`,
      `insert into public.${table} default values`,
      `update public.${table} set ${column} = default where false`,
      `delete from public.${table} where false`,
    ]) {
      await assert.rejects(asUser(A, tx => tx.query(statement)), { code: '42501' });
    }
  }
});

test('trusted company/report upserts keep identity and exact lookup stable', async () => {
  const company = {id:'66666666-6666-4666-8666-666666666666',name:'Acme Limited',aliases:['Acme Corporation'],official_domains:['acme.example'],identity_evidence:{method:'fixture'}};
  const result = await db.transaction(async tx => {
    await tx.exec('set local role service_role');
    return tx.query('select * from idf_upsert_company($1)', [JSON.stringify(company)]);
  });
  assert.equal(result.rows[0].id, C);
  const matches = await asUser(A, tx => tx.query('select * from idf_resolve_company($1)', ['acme']));
  assert.equal(matches.rows.length, 1);
  assert.equal(matches.rows[0].id, C);
  const report = { id: '77777777-7777-4777-8777-777777777777', company_id:C, company_name:'Acme',
    report_type:'annual_report',period:'FY 2021–2022',period_end_year:2022,language:'en',
    pdf_url:'https://acme.example/report-new.pdf',source_page:null,verified_at:new Date().toISOString(),
    evidence:{company:'Acme'},sha256:'b'.repeat(64),embedding:Array(384).fill(0.2)};
  const saved = await db.transaction(async tx => {
    await tx.exec('set local role service_role');
    return tx.query('select * from idf_upsert_report($1)', [JSON.stringify(report)]);
  });
  assert.equal(saved.rows[0].id, R);
  assert.equal(saved.rows[0].pdf_url, report.pdf_url);
});

test('semantic company suggestions use shared metadata and preserve requested year/language', async () => {
  const query = 'select * from idf_suggest_companies($1,$2,$3,5)';
  const embedding = JSON.stringify(Array(384).fill(0.2));
  const suggestions = await asUser(B, tx => tx.query(query, [embedding, 2022, 'en']));
  assert.equal(suggestions.rows.length, 1);
  assert.equal(suggestions.rows[0].id, C);
  assert.equal((await asUser(B, tx => tx.query(query, [embedding, 2023, 'en']))).rows.length, 0);
  assert.equal((await asUser(B, tx => tx.query(query, [embedding, 2022, 'fr']))).rows.length, 0);
});

test('Clerk owner migration rolls back cleanly before enrollment and preserves legacy rows', async () => {
  const prior = (await db.query('select id,user_id from idf_report_issues order by id')).rows;
  assert.ok(prior.length);
  for (const folder of ['rollback', 'migrations']) {
    await db.exec(await readFile(new URL('../../supabase/' + folder + '/20261231000100_clerk_owners.sql', import.meta.url), 'utf8'));
    assert.deepEqual((await db.query('select id,user_id from idf_report_issues order by id')).rows, prior);
  }
});

test('native claims isolate Clerk users, legacy users and anonymous callers', async () => {
  const iss = 'https://accounts.example.org', azp = 'https://preview.example.org';
  await db.query('insert into idf_private.clerk_config(issuer,supabase_issuer,origins) values ($1,$2,$3)',
    [iss, 'https://db.example.org/auth/v1', [azp]]);
  const run = (sub, operation, overrides = {}) => db.transaction(async tx => {
    await tx.exec('set local role authenticated');
    const claims = { iss, azp, sub, sid: 'sess_one', role: 'authenticated', ...overrides };
    await tx.query("select set_config('request.jwt.claims',$1,true),set_config('request.jwt.claim.sub',$2,true)", [JSON.stringify(claims),sub]);
    const owner = (await tx.query('select idf_current_owner() as id')).rows[0].id;
    return operation(tx, owner);
  });
  const identify = (_, id) => id;
  const a = await run('user_A', identify);
  assert.ok(a);
  assert.equal(await run('user_A', identify), a);
  assert.notEqual(await run('user_B', identify), a);
  assert.equal(await run(A, identify, {iss:'https://db.example.org/auth/v1'}), A);
  assert.equal(await run(A, identify), null);
  for (const mismatch of [{iss:'https://elsewhere.example.org'}, {azp:'https://other.example.org'}, {sts:'pending'}, {role:'anon'}]) {
    assert.equal(await run('user_A', identify, mismatch), null);
  }
  await run('user_A', async tx => {
    await tx.query('insert into idf_saved(user_id,report_id) values ($1,$2)', [a,R]);
    await tx.query("insert into idf_history(id,user_id,query,status) values (gen_random_uuid(),$1,'private','completed')", [a]);
    await tx.query("select idf_submit_report_issue($1,'wrong_period','')", [R]);
    for (const name of ['idf_history','idf_saved','idf_report_issues']) {
      assert.deepEqual((await tx.query('select user_id from '+name)).rows, [{user_id:a}]);
    }
  });
  await run('user_B', async tx => {
    for (const name of ['idf_history','idf_saved','idf_report_issues']) {
      assert.equal((await tx.query('select * from '+name)).rows.length,0);
    }
    assert.equal((await tx.query('delete from idf_saved where user_id=$1 returning id',[a])).rows.length,0);
  });
  await assert.rejects(run('user_B', tx => tx.query('insert into idf_saved(user_id,report_id) values ($1,$2)',[a,R])), /row-level security/);
  await assert.rejects(run('user_A', tx => tx.query('select * from idf_private.owners')), /permission denied/);
  await assert.rejects(db.transaction(tx => tx.exec('set local role anon; select idf_current_owner()')), /permission denied/);
  await assert.rejects(db.exec(await readFile(new URL('../../supabase/rollback/20261231000100_clerk_owners.sql', import.meta.url), 'utf8')), /Clerk owners exist/);
  await db.exec('rollback');
});
