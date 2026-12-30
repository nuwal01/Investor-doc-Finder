// Built static assets + real loopback FastAPI. Only hosted Auth is browser-mocked.
import { createServer } from 'node:http';
import { readFile, writeFile } from 'node:fs/promises';
import { resolve, extname, sep } from 'node:path';
import { spawn } from 'node:child_process';
import { createHash } from 'node:crypto';
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';

const root = resolve(process.env.IDF_ACCEPTANCE_DIST || 'web/dist');
const staticServer = createServer(async (request, response) => {
  try {
    let path = resolve(root, '.' + new URL(request.url, 'http://localhost').pathname);
    if (!path.startsWith(root + sep) && path !== root) { response.writeHead(403).end(); return; }
    let bytes;
    try { bytes = await readFile(path); } catch { path = resolve(root, 'index.html'); bytes = await readFile(path); }
    response.setHeader('Content-Type', ({ '.js': 'text/javascript', '.css': 'text/css', '.html': 'text/html' })[extname(path)] ?? 'application/octet-stream');
    response.end(bytes);
  } catch { response.writeHead(500).end(); }
});
let api, browser;
const checks = [], errors = [], hashes = [], consoleErrors = [];
try {
  await new Promise((ok, fail) => { staticServer.once('error', fail); staticServer.listen(4175, '127.0.0.1', ok); });
  // Refuse a pre-existing listener rather than send fixture writes to another API.
  const portProbe = createServer();
  await new Promise((ok, fail) => { portProbe.once('error', fail); portProbe.listen(8015, '127.0.0.1', ok); });
  await new Promise(ok => portProbe.close(ok));
  api = spawn(resolve(process.env.IDF_ACCEPTANCE_PYTHON || '.venv/Scripts/python.exe'), ['-m', 'uvicorn', 'scripts.batch4_fixture_api:create_fixture_app', '--factory', '--host', '127.0.0.1', '--port', '8015', '--no-access-log'], { stdio: 'ignore', windowsHide: true });
  let startupFailed = false;
  api.on('error', () => { startupFailed = true; });
  browser = await chromium.launch({ channel: 'chromium', headless: true });
  let ready = false;
  for (let i = 0; i < 100; i++) {
    if (startupFailed || api.exitCode !== null) break;
    try { ready = (await fetch('http://127.0.0.1:8015/api/live')).ok; } catch {}
    if (ready) break;
    await new Promise(ok => setTimeout(ok, 100));
  }
  if (!ready) throw new Error('Fixture API failed startup');
  const page = await browser.newPage();
  await page.addInitScript(() => {
    const original = window.fetch.bind(window);
    window.__idfPdfReads = [];
    window.fetch = async (...args) => {
      const response = await original(...args);
      if (response.url.includes('/api/reports/') && response.url.includes('/pdf') && response.ok) {
        window.__idfPdfReads.push(response.clone().arrayBuffer().then(async bytes => ({
          length: bytes.byteLength,
          signature: new TextDecoder().decode(bytes.slice(0, 5)),
          hash: [...new Uint8Array(await crypto.subtle.digest('SHA-256', bytes))].map(x => x.toString(16).padStart(2, '0')).join(''),
        })));
      }
      return response;
    };
  });
  page.on('pageerror', error => errors.push(error.name));
  page.on('console', message => {
    if (message.type() === 'error') consoleErrors.push(message.text());
  });
  let owner = '11111111-1111-4111-8111-111111111111';
  await page.route('https://idf-fixture.supabase.co/auth/v1/**', async route => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith('/token')) {
      const body = route.request().postDataJSON();
      owner = body.email.startsWith('b@') ? '22222222-2222-4222-8222-222222222222' : '11111111-1111-4111-8111-111111111111';
      await route.fulfill({ json: { access_token: owner, refresh_token: 'fixture-refresh', expires_in: 3600, token_type: 'bearer', user: { id: owner, email: body.email, aud: 'authenticated' } } });
    } else await route.fulfill({ json: path.endsWith('/user') ? { id: owner, aud: 'authenticated' } : {} });
  });
  const health = page.waitForResponse(r => r.url() === 'http://127.0.0.1:8015/api/health' && r.status() === 200);
  await page.goto('http://127.0.0.1:4175/recovery');
  await health;
  checks.push('static deep link and explicit cross-origin API health; no proxy');
  const login = async email => {
    await page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true }).click();
    const dialog = page.getByRole('dialog');
    await dialog.getByLabel('Email address').fill(email);
    await dialog.getByLabel('Password', { exact: true }).fill('fixture-password');
    await dialog.getByRole('button', { name: 'Sign in', exact: true }).click();
    await expect(dialog).not.toBeVisible();
  };
  await login('a@example.test');
  await page.reload();
  await expect(page.locator('.account-email')).toContainText('a@example.test');
  checks.push('session restored after reload before protected search');
  await page.getByRole('textbox', { name: 'What annual report are you looking for?' }).fill('Acme 2022 annual report');
  await page.getByRole('button', { name: 'Find report', exact: true }).click();
  await expect(page.getByText('Your report is ready', { exact: true })).toBeVisible();
  checks.push('fixture login; real API search submission, polling and completion');
  const card = page.locator('.report-card').first();
  await card.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(card.getByRole('button', { name: 'Saved', exact: true })).toBeVisible();
  checks.push('real API saved report');
  for (const action of ['Preview PDF', 'Open', 'Download']) {
    const delivered = page.waitForResponse(r => r.request().method() === 'GET' && r.url().includes('/api/reports/') && r.url().includes('/pdf'));
    await card.getByRole('button', { name: action, exact: true }).click();
    const response = await delivered;
    expect(response.status()).toBe(200);
    await page.waitForFunction(count => window.__idfPdfReads.length > count, hashes.length);
    const captured = await page.evaluate(index => window.__idfPdfReads[index], hashes.length);
    expect(captured.signature).toBe('%PDF-');
    expect(captured.length).toBeGreaterThan(5);
    const direct = await fetch(response.url(), { headers: { Authorization: `Bearer ${owner}` } });
    expect(direct.status).toBe(200);
    const content = Buffer.from(await direct.arrayBuffer());
    expect(captured.hash).toBe(createHash('sha256').update(content).digest('hex'));
    hashes.push(captured.hash);
  }
  expect(new Set(hashes).size).toBe(1);
  await expect(card.locator('iframe')).toBeVisible();
  checks.push('Preview/Open/Download real API response SHA-256 equality and iframe');
  const history = await page.evaluate(async token => (await fetch('http://127.0.0.1:8015/api/history', { headers: { Authorization: `Bearer ${token}` } })).json(), owner);
  expect(history.length).toBe(1);
  const anonymous = await fetch('http://127.0.0.1:8015/api/history');
  expect(anonymous.status).toBe(401);
  checks.push('history persisted in fixture store; anonymous protected API denied');
  await card.getByRole('button', { name: /Balance Sheet/ }).click();
  await expect(card.locator('iframe')).toHaveAttribute('src', /#page=2$/);
  await card.getByText('Why this report is verified', { exact: true }).click();
  await expect(card.locator('.evidence')).toBeVisible();
  checks.push('report evidence and physical PDF page destination');
  await page.getByRole('button', { name: /Saved reports/ }).click();
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toBeVisible();
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await expect(page.getByRole('button', { name: /^Acme 2022 annual report/ })).toBeVisible();
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await login('b@example.test');
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await expect(page.getByText('A fresh page for your research')).toBeVisible();
  await expect(page.getByRole('button', { name: /^Acme 2022 annual report/ })).toHaveCount(0);
  checks.push('saved/history UI and account-switch private state reset');
  await page.getByRole('button', { name: 'Find a report', exact: true }).click();
  const search = async query => {
    await page.getByRole('textbox', { name: 'What annual report are you looking for?' }).fill(query);
    await page.getByRole('button', { name: 'Find report', exact: true }).click();
  };
  await search('Acme 2022 unavailable');
  await expect(page.getByRole('heading', { name: 'Source unavailable', exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Preview PDF' })).toHaveCount(0);
  checks.push('source failure is visible and no report is fabricated');
  const submission = page.waitForResponse(r => r.url().endsWith('/api/search') && r.request().method() === 'POST');
  await search('Acme 2022 slow');
  const taskId = (await (await submission).json()).id;
  const removed = await fetch(`http://127.0.0.1:8015/api/history/${taskId}`, { method: 'DELETE', headers: { Authorization: `Bearer ${owner}` } });
  expect(removed.status).toBe(204);
  await expect(page.getByRole('heading', { name: 'Search outcome unknown' })).toBeVisible();
  let submissions = 0;
  page.on('request', request => { if (request.method() === 'POST' && request.url().endsWith('/api/search')) submissions++; });
  await page.getByRole('button', { name: 'Check this search again' }).click();
  await expect(page.getByRole('heading', { name: 'Search outcome unknown' })).toBeVisible();
  expect(submissions).toBe(0);
  checks.push('API cancellation produces honest unknown task; manual polling does not resubmit');
  expect(errors).toEqual([]);
  // Expected 404 resource messages come from the explicitly cancelled task polls.
  const unexpectedConsoleErrors = consoleErrors.filter(message => !message.includes('status of 404'));
  expect(unexpectedConsoleErrors.length).toBe(0);
  await writeFile(process.env.IDF_ACCEPTANCE_OUTPUT || '.local/batch4-built-frontend.json', JSON.stringify({ checks, hashes, pageErrors: errors,
    expectedNotFoundConsoleErrors: consoleErrors.length, unexpectedConsoleErrors: unexpectedConsoleErrors.length,
    boundary: 'Real static build and API HTTP; mocked hosted Auth and fixture stores/discovery/PDF' }, null, 2));
  console.log(JSON.stringify({ passed: checks.length, checks }));
} finally {
  try { await browser?.close(); }
  finally {
    if (api?.pid && api.exitCode === null) {
      const exited = new Promise((ok, fail) => {
        const timer = setTimeout(() => fail(new Error('Owned fixture API cleanup did not complete')), 5000);
        api.once('exit', () => { clearTimeout(timer); ok(); });
      });
      api.kill();
      try { await exited; }
      finally { await new Promise(ok => staticServer.close(ok)); }
    } else await new Promise(ok => staticServer.close(ok));
  }
}
