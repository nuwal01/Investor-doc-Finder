// Opt-in acceptance against the running local app and the real hosted project.
// No HTTP mocks. Credentials/tokens stay in process or the ignored .local folder.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { randomBytes, createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';

if (process.env.IDF_RUN_LIVE_BROWSER !== '1') throw new Error('Set IDF_RUN_LIVE_BROWSER=1 to allow real provider calls and isolated test accounts.');
process.loadEnvFile('.env');
const origin = 'http://127.0.0.1:5173';
const project = process.env.SUPABASE_URL;
const secret = process.env.SUPABASE_SECRET_KEY;
const publicKey = process.env.SUPABASE_PUBLISHABLE_KEY;
const mode = process.argv[2] ?? 'discovery';
await mkdir('.local', { recursive: true });
const evidencePath = '.local/live-browser-evidence.json';
let evidence = { mocked: false, account_provisioning: 'isolated admin-created accounts; does not prove public signup or email delivery' };
try { evidence = JSON.parse(await readFile(evidencePath, 'utf8')); } catch { /* First run. */ }
async function record(name, result) {
  evidence[name] = result;
  evidence.checked_at = new Date().toISOString();
  await writeFile(evidencePath, JSON.stringify(evidence, null, 2));
  console.log(JSON.stringify({ check: name, result }));
}
async function admin(path, method = 'GET', body) {
  const headers = { apikey: secret, 'Content-Type': 'application/json' };
  if (!secret.startsWith('sb_secret_')) headers.Authorization = `Bearer ${secret}`;
  const response = await fetch(`${project}${path}`, { method, headers, body: body ? JSON.stringify(body) : undefined });
  if (!response.ok) {
    let code = 'unknown';
    try { const data = await response.json(); code = data.code ?? data.error_code ?? 'unknown'; } catch { /* No response details logged. */ }
    throw new Error(`Hosted admin operation failed: HTTP ${response.status}, code ${String(code).replace(/[^a-zA-Z0-9_]/g, '').slice(0, 60)}`);
  }
  return response.status === 204 ? null : response.json();
}
let accounts;
try { accounts = JSON.parse(await readFile('.local/live-accounts.json', 'utf8')); } catch {
  accounts = [];
  for (const label of ['a', 'b']) {
    const account = { label, email: `idf-check-${Date.now()}-${label}@example.com`, password: `${randomBytes(24).toString('base64url')}aA1!` };
    const user = await admin('/auth/v1/admin/users', 'POST', { email: account.email, password: account.password, email_confirm: true, app_metadata: { idf_acceptance_test: true } });
    account.id = user.id;
    accounts.push(account);
    await writeFile('.local/live-accounts.json', JSON.stringify(accounts, null, 2));
  }
}
if (accounts.length !== 2) throw new Error('Incomplete test-account setup; inspect account state locally before continuing.');
const browser = await chromium.launch({ channel: 'chromium', headless: true });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
const page = await context.newPage();
page.setDefaultTimeout(30000);
async function login(account) {
  await page.goto(origin);
  await page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Email address').fill(account.email);
  await dialog.getByLabel('Password', { exact: true }).fill(account.password);
  const response = page.waitForResponse(r => r.url().includes('/auth/v1/token?') && r.request().method() === 'POST');
  await dialog.getByRole('button', { name: 'Sign in', exact: true }).click();
  const status = (await response).status();
  if (status !== 200) throw new Error(`Live login failed: HTTP ${status}`);
  await expect(dialog).not.toBeVisible();
  await expect(page.locator('.account-email')).toContainText(account.email);
}
async function logout() {
  const response = page.waitForResponse(r => r.url().includes('/auth/v1/logout') && r.request().method() === 'POST');
  await page.getByRole('complementary').getByRole('button', { name: 'Sign out', exact: true }).click();
  const status = (await response).status();
  if (status !== 204 && status !== 200) throw new Error(`Live logout failed: HTTP ${status}`);
  await expect(page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true })).toBeVisible();
}
async function search(query, file) {
  await page.getByRole('navigation').getByRole('button', { name: 'Find a report' }).click();
  await page.getByLabel('What annual report are you looking for?').fill(query);
  const finished = new Promise((resolve, reject) => {
    const timer = setTimeout(() => { page.off('response', listener); reject(new Error('Search did not complete within 180 seconds')); }, 180000);
    const listener = async response => {
      if (!response.url().includes('/api/tasks/') || response.status() !== 200) return;
      const task = await response.json().catch(() => null);
      if (task && !['queued', 'running'].includes(task.status)) { clearTimeout(timer); page.off('response', listener); resolve(task); }
    };
    page.on('response', listener);
  });
  await page.getByRole('button', { name: 'Find report', exact: true }).click();
  const task = await finished;
  await writeFile(`.local/${file}.json`, JSON.stringify(task, null, 2));
  await record(file, { status: task.status, cache_hit: task.cache_hit, provider_usage: task.provider_usage, period: task.report?.period, report_id: task.report?.id, sha256: task.report?.sha256, clarification: task.clarification });
  return task;
}
try {
  await login(accounts[0]);
  await record('real_login', { passed: true, account: 'A' });
  if (mode === 'discovery') {
    const reports = await admin('/rest/v1/idf_reports?select=id');
    const companies = await admin('/rest/v1/idf_companies?select=id');
    if (reports.length || companies.length) throw new Error('Catalogue is not empty; refusing to delete data or claim empty-catalogue evidence.');
    await record('empty_catalogue_before_discovery', { reports: reports.length, companies: companies.length });
    const task = await search('RR Kabel 2022 annual report', 'live-discovery');
    if (task.status !== 'completed') throw new Error(`Live discovery ended with ${task.status}; inspect .local/live-discovery.json`);
    if (!task.provider_usage.exa) throw new Error('Expected a live Exa call from the empty catalogue.');
    await page.screenshot({ path: '.local/live-report.png', fullPage: true });
  } else if (mode === 'workspace') {
    const task = await search('RR Kabel 2022 annual report', 'account-a-catalogue');
    if (task.status !== 'completed') throw new Error(`Catalogue search ended with ${task.status}`);
    const pdfResponse = page.waitForResponse(r => r.url().includes(`/api/reports/${task.report.id}/pdf`) && r.status() === 200);
    await page.getByRole('button', { name: 'Preview PDF', exact: true }).click();
    await pdfResponse;
    const preview = page.getByTitle(/annual report PDF preview/);
    await expect(preview).toBeVisible();
    // Chrome's PDF instrumentation can expose an empty Network response body.
    // Hash the actual Blob the application rendered, inside the browser instead.
    const previewBytes = await page.evaluate(async url => {
      const bytes = await (await fetch(url)).arrayBuffer();
      const digest = await crypto.subtle.digest('SHA-256', bytes);
      return { bytes: bytes.byteLength, sha256: Array.from(new Uint8Array(digest), n => n.toString(16).padStart(2, '0')).join('') };
    }, await preview.getAttribute('src'));
    if (previewBytes.sha256 !== task.report.sha256) throw new Error('The preview Blob hash does not match the verified PDF.');
    await record('pdf_preview', { passed: true, ...previewBytes });
    const popupPromise = page.waitForEvent('popup');
    await page.getByRole('button', { name: 'Open', exact: true }).click();
    const popup = await popupPromise;
    await popup.waitForURL('blob:**', { timeout: 60000 });
    await record('pdf_open', { passed: true, blob_tab: true });
    await popup.close();
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: 'Download', exact: true }).click();
    const download = await downloadPromise;
    if (await download.failure()) throw new Error('Live PDF download failed.');
    const downloadedBytes = await readFile(await download.path());
    const downloadedHash = createHash('sha256').update(downloadedBytes).digest('hex');
    if (downloadedHash !== task.report.sha256) throw new Error('Downloaded file hash does not match the verified PDF.');
    await record('pdf_download', { passed: true, filename: download.suggestedFilename(), bytes: downloadedBytes.length, sha256: downloadedHash });
    if (await page.getByRole('button', { name: 'Save', exact: true }).isVisible()) await page.getByRole('button', { name: 'Save', exact: true }).click();
    await expect(page.getByRole('button', { name: 'Saved', exact: true })).toHaveAttribute('aria-pressed', 'true');
    await record('account_a_save', { passed: true });
    await logout();
    await record('real_logout', { passed: true });
    await login(accounts[1]);
    await page.getByRole('navigation').getByRole('button', { name: 'Saved reports' }).click();
    await expect(page.getByRole('heading', { name: 'Your next good find belongs here' })).toBeVisible();
    await page.getByRole('navigation').getByRole('button', { name: 'Search history' }).click();
    await expect(page.getByRole('heading', { name: 'A fresh page for your research' })).toBeVisible();
    await record('account_b_private_lists_initially_empty', { passed: true });
    const second = await search('RR Kabel 2022 annual report', 'account-b-catalogue');
    if (!second.cache_hit || second.provider_usage.exa !== 0 || second.report.id !== task.report.id) throw new Error('Cross-account shared catalogue reuse failed.');
    await page.getByRole('button', { name: 'Save', exact: true }).click();
    await expect(page.getByRole('button', { name: 'Saved', exact: true })).toHaveAttribute('aria-pressed', 'true');
    await page.getByRole('button', { name: 'Saved', exact: true }).click();
    await expect(page.getByRole('button', { name: 'Save', exact: true })).toHaveAttribute('aria-pressed', 'false');
    await logout();
    await login(accounts[0]);
    await page.getByRole('navigation').getByRole('button', { name: 'Saved reports' }).click();
    await expect(page.getByRole('button', { name: 'Saved', exact: true })).toBeVisible();
    await record('independent_saved_reports', { passed: true, account_a_retained_save_after_b_removed_own: true });
  }
  if (mode === 'workspace' || mode === 'models') {
    const baseline = JSON.parse(await readFile('.local/live-discovery.json', 'utf8'));
    const interpreted = await search('Find the 2022 annual report for the company called RR Kabel', 'groq-interpretation');
    if (interpreted.status !== 'completed' || interpreted.provider_usage.groq < 1) throw new Error('Groq interpretation did not complete.');
    const semantic = await search('RR cable 2022 annual report', 'semantic-wording');
    if (semantic.status !== 'clarification' || !semantic.clarification?.choices?.length || semantic.provider_usage.exa !== 0) throw new Error('Semantic suggestion did not avoid discovery.');
    const confirmed = await search(semantic.clarification.choices[0], 'semantic-confirmed');
    if (!confirmed.cache_hit || confirmed.report?.id !== baseline.report.id || confirmed.provider_usage.exa !== 0) throw new Error('Confirmed semantic catalogue result mismatch.');
    await record('models_and_semantic_complete', { passed: true });
    await logout();
  }
} catch (error) {
  // Never serialize request headers, account objects, browser state, or arbitrary provider bodies.
  const safeMessage = error instanceof Error && !/token|password|secret|apikey/i.test(error.message) ? error.message.slice(0, 500) : 'Live check failed; inspect locally without sharing secrets.';
  await record('last_failure', { mode, message: safeMessage });
  process.exitCode = 1;
} finally { await browser.close(); }
