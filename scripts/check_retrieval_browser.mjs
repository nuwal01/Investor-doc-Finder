// Live Auth/providers/PDF, isolated in-memory catalogue/history on port 8001.
// Start serve_retrieval_evaluation and Vite 5174 with VITE_API_URL=http://127.0.0.1:8001.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const browser = await chromium.launch({ channel: 'chromium', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
const account = JSON.parse(await readFile('.local/live-accounts.json', 'utf8'))[0];
const results = [];
let posts = 0, pageErrors = 0;
page.on('pageerror', () => pageErrors++);
page.on('request', request => { if (request.method() === 'POST' && request.url().endsWith('/api/search')) posts++; });
const artifact = '.local/pdf-retrieval-browser.json';
const hash = data => createHash('sha256').update(data).digest('hex');
async function checkpoint() {
  await writeFile(artifact, JSON.stringify({ conditions: 'live Auth/providers/HTTP/UI; isolated memory catalogue and personal store; no response mocks',
    initial_catalogue: 'empty on evaluation server startup', results, posts, pageErrors }, null, 2));
}
try {
  await page.goto('http://127.0.0.1:5174');
  await page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Email address').fill(account.email);
  await dialog.getByLabel('Password', { exact: true }).fill(account.password);
  await dialog.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(dialog).not.toBeVisible();
  for (const mode of ['empty_catalogue', 'identical_retry', 'subsequent_cache', 'fresh_sources']) {
    await page.getByRole('button', { name: 'Find a report', exact: true }).first().click();
    await page.getByLabel('What annual report are you looking for?').fill('Turkcell 2023 annual report');
    await page.getByLabel('Search live sources again').setChecked(mode === 'fresh_sources');
    const started = Date.now();
    const submitted = page.waitForResponse(r => r.url().endsWith('/api/search') && r.request().method() === 'POST');
    await page.getByRole('button', { name: 'Find report', exact: true }).click();
    const submission = await submitted;
    if (submission.status() !== 202) throw new Error(`Submission HTTP ${submission.status()}; response withheld.`);
    const initial = await submission.json();
    results.push({ mode, id: initial.id, status: 'submitted' });
    await checkpoint();
    let task = initial;
    while (!task.diagnostics_complete) {
      if (Date.now() - started > 160000) throw new Error('Evaluation task exceeded harness deadline.');
      const response = await page.waitForResponse(r => r.url().endsWith(`/api/tasks/${initial.id}`), { timeout: 150000 });
      if (response.ok()) task = await response.json();
      // The UI stops polling at terminal status. Fetch final diagnostics via the
      // same authenticated API helper; this GET never starts another search.
      if (!['pending', 'running'].includes(task.status) && !task.diagnostics_complete) {
        for (let i = 0; i < 30 && !task.diagnostics_complete; i++) {
          await page.waitForTimeout(200);
          task = await page.evaluate(async id => {
            const { api } = await import('/src/api.ts');
            return api(`/tasks/${id}`);
          }, initial.id);
        }
        break;
      }
    }
    results[results.length - 1] = { mode, elapsed_ms: Date.now() - started, task };
    await checkpoint();
    console.log(JSON.stringify({ mode, id: task.id, status: task.status, cache_hit: task.cache_hit,
      elapsed_ms: task.elapsed_ms, provider_usage: task.provider_usage }));
  }
  const task = results.at(-1).task;
  if (!task?.report) throw new Error('Final live search did not verify a PDF; delivery checks unavailable.');
  const evidence = { destinations: [] };
  results.at(-1).delivery = evidence;
  const navigation = page.getByRole('navigation', { name: 'Financial statement pages' });
  for (const [index, key] of ['balance_sheet', 'income_statement', 'cash_flows', 'notes', 'audit_opinion'].entries()) {
    const destination = task.report.evidence.navigation[key];
    await navigation.getByRole('button').nth(index).click();
    await expect(page.locator('.pdf-preview iframe')).toHaveAttribute('src', new RegExp(`#page=${destination.physical_page}$`), { timeout: 60000 });
    await expect(page.locator('.navigation-status')).toBeFocused();
    evidence.destinations.push({ key, physical_page: destination.physical_page, matches: true });
  }
  const browserHash = async url => page.evaluate(async value => {
    const bytes = await (await fetch(value.split('#')[0])).arrayBuffer();
    return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))).map(b => b.toString(16).padStart(2, '0')).join('');
  }, url);
  evidence.preview_sha256 = await browserHash(await page.locator('.pdf-preview iframe').getAttribute('src'));
  const popupPromise = page.waitForEvent('popup');
  await page.getByRole('button', { name: 'Open', exact: true }).click();
  const popup = await popupPromise;
  await expect.poll(() => popup.url(), { timeout: 60000 }).toContain('blob:');
  evidence.open_sha256 = await browserHash(popup.url());
  await popup.close();
  const downloaded = page.waitForEvent('download', { timeout: 60000 });
  await page.getByRole('button', { name: 'Download', exact: true }).click();
  await (await downloaded).saveAs('.local/pdf-retrieval-browser.pdf');
  evidence.download_sha256 = hash(await readFile('.local/pdf-retrieval-browser.pdf'));
  evidence.equal_verified_bytes = [evidence.preview_sha256, evidence.open_sha256, evidence.download_sha256].every(v => v === task.report.sha256);
  expect(evidence.equal_verified_bytes).toBe(true);
  expect(posts).toBe(4);
  console.log(JSON.stringify({ delivery: evidence, posts, pageErrors }));
} finally {
  await checkpoint();
  await browser.close();
}
