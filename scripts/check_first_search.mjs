// Live local API matrix; existing isolated account, no mocks or catalogue deletion.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { readFile, writeFile } from 'node:fs/promises';

const prefix = process.argv[2] ?? 'idf22-before';
const cases = JSON.parse(await readFile('docs/evaluations/first-search-2026-10-25.json', 'utf8'))
  .cases.map(item => [item.query, item.filters]);
const account = JSON.parse(await readFile('.local/live-accounts.json', 'utf8'))[0];
const browser = await chromium.launch({ channel: 'chromium', headless: true });
const page = await browser.newPage();
const results = JSON.parse(await readFile(`.local/${prefix}-summary.json`, 'utf8').catch(() => '[]'));
let active;
try {
  await page.goto('http://127.0.0.1:5173');
  await page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Email address').fill(account.email);
  await dialog.getByLabel('Password', { exact: true }).fill(account.password);
  await dialog.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(dialog).not.toBeVisible();
  const token = await page.evaluate(async () => {
    const { supabase } = await import('/src/api.ts');
    return (await supabase.auth.getSession()).data.session.access_token;
  });
  const headers = { Authorization: `Bearer ${token}` };
  async function api(path, data) {
    let response;
    try {
      response = await page.context().request.fetch(`http://127.0.0.1:5173/api${path}`,
        { method: data ? 'POST' : 'GET', headers, data });
    } catch {
      // Playwright exceptions include request headers. Never print those exceptions.
      throw new Error('Local API transport failed; authenticated request details withheld.');
    }
    if (!response.ok()) {
      const payload = await response.json().catch(() => ({}));
      const known = ['Authentication is temporarily unavailable.', 'The catalogue service is temporarily unavailable.'];
      const failure = { ...active, http_status: response.status(),
        message: known.includes(payload.detail) ? payload.detail : 'Local API request failed before a task result was captured.' };
      await writeFile(`.local/${prefix}-${active.index}-${active.mode}-submission.json`, JSON.stringify(failure, null, 2));
      throw new Error(`Local API returned HTTP ${response.status()}`);
    }
    return response.json();
  }
  if (process.env.IDF_CAPTURE_TASK_IDS) {
    for (const id of process.env.IDF_CAPTURE_TASK_IDS.split(',')) {
      if (!/^[0-9a-f-]{36}$/.test(id)) throw new Error('Invalid task ID');
      const response = await page.context().request.get(`http://127.0.0.1:5173/api/tasks/${id}`, { headers })
        .catch(() => null);
      const task = response?.ok() ? await response.json() : null;
      if (task?.query === 'Turkcell 2023 annual report') {
        await writeFile(`.local/${prefix}-recovered-${id}.json`, JSON.stringify(task, null, 2));
      }
      console.log(JSON.stringify({ id, http_status: response?.status(), captured: Boolean(task?.query === 'Turkcell 2023 annual report') }));
    }
  }
  for (const [index, [query, filters]] of cases.entries()) {
    if (process.env.IDF_QUERY_INDICES && !process.env.IDF_QUERY_INDICES.split(',').map(Number).includes(index)) continue;
    // Fresh bypass is not an empty company catalogue; retain and label that distinction.
    for (const mode of (process.env.IDF_MODES?.split(',') ?? ['fresh_first', 'immediate_retry', 'subsequent_cache', 'fresh_repeat'])) {
        active = { index, query, filters, mode };
        const start = performance.now();
        let task = await api('/search', { query, filters, bypass_report_cache: mode.startsWith('fresh') });
        await writeFile(`.local/${prefix}-${index}-${mode}-submitted.json`, JSON.stringify({
          request_id: task.id, created_at: task.created_at, mode, filters,
        }, null, 2));
        const submit_ms = performance.now() - start;
        let result_elapsed_ms;
        while (['pending', 'running'].includes(task.status) || task.diagnostics_complete === false) {
          if (!['pending', 'running'].includes(task.status) && result_elapsed_ms == null) result_elapsed_ms = performance.now() - start;
          if (performance.now() - start > 155000) throw new Error('Local task exceeded harness deadline');
          await new Promise(resolve => setTimeout(resolve, 300));
          task = await api(`/tasks/${task.id}`);
        }
        const result = { mode, elapsed_ms: Math.round(result_elapsed_ms ?? performance.now() - start),
          diagnostics_ready_ms: Math.round(performance.now() - start), submit_ms: Math.round(submit_ms), task };
      await writeFile(`.local/${prefix}-${index}-${mode}.json`, JSON.stringify(result, null, 2));
      const summary = { index, query, mode, elapsed_ms: result.elapsed_ms, status: result.task.status,
        cache_hit: result.task.cache_hit, recent_outcome_hit: result.task.recent_outcome_hit,
        provider_usage: result.task.provider_usage, message: result.task.message };
      results.push(summary);
      await writeFile(`.local/${prefix}-summary.json`, JSON.stringify(results, null, 2));
      console.log(JSON.stringify(summary));
    }
  }
} catch {
  // Login and polling failures can also carry authenticated browser request logs.
  console.error('Investigation harness interrupted. Inspect safe local task artifacts and server diagnostics.');
  process.exitCode = 1;
} finally { await browser.close(); }
