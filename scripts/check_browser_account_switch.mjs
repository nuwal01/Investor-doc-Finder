// Live, read-only workspace acceptance. Credentials and row identifiers stay in memory.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { readFile, writeFile } from 'node:fs/promises';

const marker = 'Find the 2024 annual report for the company called Tullow Oil';
const accounts = JSON.parse(await readFile('.local/live-accounts.json', 'utf8'));
const browser = await chromium.launch({ channel: 'chromium', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
const evidence = {
  checked_at: new Date().toISOString(),
  mocked: false,
  account_a: {},
  account_b: {},
  forms: {},
  logout: {},
  requests: { report_searches: 0, signup_submissions: 0, recovery_submissions: 0, workspace_writes: 0 },
  browser_page_errors: 0,
};
page.on('pageerror', () => evidence.browser_page_errors++);
page.on('request', request => {
  const path = new URL(request.url()).pathname;
  if (request.method() === 'POST' && /\/api\/(search|tasks)$/.test(path)) evidence.requests.report_searches++;
  if (request.method() === 'POST' && path.endsWith('/auth/v1/signup')) evidence.requests.signup_submissions++;
  if (request.method() === 'POST' && path.endsWith('/auth/v1/recover')) evidence.requests.recovery_submissions++;
  if (request.method() !== 'GET' && /^\/api\/(history|saved)(\/|$)/.test(path)) evidence.requests.workspace_writes++;
});

async function signIn(label) {
  const account = accounts.find(item => item.label.toLowerCase() === label);
  if (!account) throw new Error('Missing isolated acceptance account.');
  await page.getByRole('button', { name: 'Sign in', exact: true }).first().click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Email address', { exact: true }).fill(account.email);
  await dialog.getByLabel('Password', { exact: true }).fill(account.password);
  const historyResponse = page.waitForResponse(response => new URL(response.url()).pathname === '/api/history' && response.status() === 200);
  const savedResponse = page.waitForResponse(response => new URL(response.url()).pathname === '/api/saved' && response.status() === 200);
  await dialog.getByRole('button', { name: 'Sign in', exact: true }).click();
  const [history, saved] = await Promise.all([historyResponse.then(response => response.json()), savedResponse.then(response => response.json())]);
  await expect(dialog).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Sign out', exact: true }).first()).toBeVisible();
  return { history, saved };
}

async function inspectWorkspace(rows, label) {
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await expect(page.locator('.history-item')).toHaveCount(rows.history.length);
  const markerInApi = rows.history.some(item => item.query === marker);
  const markerInUi = await page.locator('.history-open').filter({ hasText: marker }).count() > 0;
  await page.getByRole('button', { name: /^Saved reports/ }).click();
  await expect(page.locator('.saved-list > *')).toHaveCount(rows.saved.length);
  evidence[`account_${label}`] = {
    history_api_count: rows.history.length,
    history_ui_count_matches: true,
    saved_api_count: rows.saved.length,
    saved_ui_count_matches: true,
    acceptance_marker_in_api: markerInApi,
    acceptance_marker_in_ui: markerInUi,
  };
}

try {
  await page.goto('http://127.0.0.1:5173/');
  await expect(page.getByRole('button', { name: 'Sign in', exact: true }).first()).toBeVisible();

  await page.getByRole('button', { name: 'Sign in', exact: true }).first().click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', { name: 'Create an account', exact: true }).click();
  await expect(dialog.getByRole('heading', { name: 'Make room for better research.' })).toBeVisible();
  await expect(dialog.getByLabel('Email address', { exact: true })).toBeVisible();
  await expect(dialog.getByLabel('Password', { exact: true })).toHaveAttribute('minlength', '8');
  evidence.forms.signup_reachable_without_submission = true;
  await dialog.getByRole('button', { name: 'Back to sign in', exact: true }).click();
  await dialog.getByRole('button', { name: 'Forgot password?', exact: true }).click();
  await expect(dialog.getByRole('heading', { name: 'Reset your password.' })).toBeVisible();
  await expect(dialog.getByLabel('Email address', { exact: true })).toBeVisible();
  await expect(dialog.getByRole('button', { name: 'Send reset link', exact: true })).toBeVisible();
  await expect(dialog.locator('input[type=password]')).toHaveCount(0);
  evidence.forms.password_recovery_reachable_without_submission = true;
  await dialog.getByRole('button', { name: 'Close account dialog', exact: true }).click();

  const accountA = await signIn('a');
  await inspectWorkspace(accountA, 'a');
  if (!evidence.account_a.acceptance_marker_in_api || !evidence.account_a.acceptance_marker_in_ui) {
    throw new Error('Existing acceptance history marker is not available in account A API and UI.');
  }
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await page.locator('.history-open').filter({ hasText: marker }).first().click();
  await expect(page.getByLabel('What annual report are you looking for?')).toHaveValue(marker);
  evidence.account_a.existing_history_opened_without_search = true;

  await page.getByRole('button', { name: 'Sign out', exact: true }).first().click();
  await expect(page.getByRole('button', { name: 'Sign in', exact: true }).first()).toBeVisible();
  await expect(page.getByLabel('What annual report are you looking for?')).toHaveValue('');
  await expect(page.locator('.report-card')).toHaveCount(0);
  evidence.logout.search_query_cleared = true;
  evidence.logout.result_card_cleared = true;
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await expect(page.locator('.history-item')).toHaveCount(0);
  await expect(page.getByText('Your research trail starts here', { exact: true })).toBeVisible();
  evidence.logout.history_cleared = true;
  await page.getByRole('button', { name: /^Saved reports/ }).click();
  await expect(page.locator('.saved-list > *')).toHaveCount(0);
  await expect(page.getByText('A home for your reports', { exact: true })).toBeVisible();
  evidence.logout.saved_cleared = true;

  const accountB = await signIn('b');
  await expect(page.getByLabel('What annual report are you looking for?')).toHaveValue('');
  await inspectWorkspace(accountB, 'b');
  if (evidence.account_b.acceptance_marker_in_api || evidence.account_b.acceptance_marker_in_ui) {
    throw new Error('Account A acceptance marker appeared in account B.');
  }
  const historyA = new Set(accountA.history.map(item => item.id));
  const savedA = new Set(accountA.saved.map(item => item.id));
  evidence.history_row_identifier_overlap = accountB.history.filter(item => historyA.has(item.id)).length;
  evidence.saved_relationship_identifier_overlap = accountB.saved.filter(item => savedA.has(item.id)).length;
  evidence.shared_report_reference_overlap = accountB.saved.filter(item => accountA.saved.some(other => other.report.id === item.report.id)).length;
  if (evidence.history_row_identifier_overlap || evidence.saved_relationship_identifier_overlap) {
    throw new Error('Private row identifier overlap across acceptance accounts.');
  }
  if (Object.values(evidence.requests).some(count => count !== 0) || evidence.browser_page_errors) {
    throw new Error('Unexpected workspace mutation, search, email submission, or browser page error.');
  }
  await page.getByRole('button', { name: 'Sign out', exact: true }).first().click();
  await expect(page.getByRole('button', { name: 'Sign in', exact: true }).first()).toBeVisible();
  evidence.completed = true;
} catch {
  evidence.completed = false;
  evidence.failure = 'Browser account-switch acceptance did not complete; inspect recorded booleans, no credentials logged.';
  process.exitCode = 1;
} finally {
  await writeFile('.local/final-acceptance-account-switch.json', JSON.stringify(evidence, null, 2));
  console.log(JSON.stringify(evidence, null, 2));
  await browser.close();
}
