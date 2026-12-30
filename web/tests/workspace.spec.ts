// Real browser + real Supabase JS client, with explicitly mocked Auth/API HTTP.
// These checks do not certify live Exa discovery or hosted Supabase authentication.
import { test, expect } from '@playwright/test';
import type { Page } from '@playwright/test';
import { createHash } from 'node:crypto';

const ids = { a: '11111111-1111-4111-8111-111111111111', b: '22222222-2222-4222-8222-222222222222', report: '33333333-3333-4333-8333-333333333333' };
const report = { id: ids.report, sha256: createHash('sha256').update(pdfBytes()).digest('hex'), company_id: ids.a, company_name: 'Acme Corporation', report_type: 'annual_report', period: 'FY 2021–2022', period_end_year: 2022, language: 'en', pdf_url: 'https://acme.example/report.pdf', source_page: 'https://acme.example/investors', verified_at: '2026-10-14T10:00:00Z', evidence: { company: 'Acme', period: '2021–2022', fixture: true, verification_version: 'idf-pdf-v9', detected_document_type: 'annual_report', full_report: true, complete_financial_statements: true, financial_statement_scope: "consolidated" } };
function jwt(id: string) { return [Buffer.from('{"alg":"HS256","typ":"JWT"}').toString('base64url'), Buffer.from(JSON.stringify({ sub: id, aud: 'authenticated', role: 'authenticated', exp: Math.floor(Date.now() / 1000) + 3600 })).toString('base64url'), 'fixture'].join('.'); }
function pdfBytes(pageCount = 1) {
  const fontId = 3 + pageCount * 2;
  const objects = ['<< /Type /Catalog /Pages 2 0 R >>', `<< /Type /Pages /Kids [${Array.from({ length: pageCount }, (_, index) => `${3 + index * 2} 0 R`).join(' ')}] /Count ${pageCount} >>`];
  for (let page = 1; page <= pageCount; page += 1) {
    const stream = `BT /F1 16 Tf 50 700 Td (Acme Annual Report - Browser Fixture - Physical Page ${page}) Tj ET`;
    objects.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 ${fontId} 0 R >> >> /Contents ${4 + (page - 1) * 2} 0 R >>`, `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`);
  }
  objects.push('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>');
  let output = '%PDF-1.4\n'; const offsets = [0];
  objects.forEach((object, index) => { offsets.push(output.length); output += `${index + 1} 0 obj\n${object}\nendobj\n`; });
  const xref = output.length;
  output += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n${offsets.slice(1).map(offset => `${offset.toString().padStart(10, '0')} 00000 n \n`).join('')}trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return output;
}

async function fixture(page: Page) {
  const history: Record<string, unknown[]> = { [ids.a]: [], [ids.b]: [] };
  const saved: Record<string, unknown[]> = { [ids.a]: [], [ids.b]: [] };
  const tasks = new Map<string, { owner: string; query: string; polls: number }>();
  const requests: string[] = [];
  let failPdf = false;
  let activeUser = ids.a;
  await page.route('https://idf-fixture.supabase.co/auth/v1/**', async route => {
    const request = route.request(); const path = new URL(request.url()).pathname;
    if (request.method() === 'OPTIONS') { await route.fulfill({ status: 204 }); return; }
    const payload = request.postDataJSON() ?? {};
    if (path.endsWith('/token')) {
      if (payload.password === 'wrong-password') { await route.fulfill({ status: 400, json: { error: 'invalid_grant', error_description: 'Invalid login credentials' } }); return; }
      activeUser = payload.email === 'b@example.test' ? ids.b : ids.a;
      await route.fulfill({ json: { access_token: jwt(activeUser), refresh_token: 'refresh-fixture', expires_in: 3600, expires_at: Math.floor(Date.now() / 1000) + 3600, token_type: 'bearer', user: { id: activeUser, email: payload.email, aud: 'authenticated', role: 'authenticated', created_at: '2026-01-01T00:00:00Z' } } });
    } else if (path.endsWith('/signup')) {
      await route.fulfill({ json: { id: ids.a, email: payload.email, aud: 'authenticated', created_at: '2026-01-01T00:00:00Z' } });
    } else if (path.endsWith('/logout') || path.endsWith('/recover')) {
      await route.fulfill({ status: 200, json: {} });
    } else if (path.endsWith('/user')) {
      const token = request.headers().authorization?.slice(7);
      const user = token ? JSON.parse(Buffer.from(token.split('.')[1], 'base64url').toString()).sub : activeUser;
      await route.fulfill({ json: { id: user, email: user === ids.a ? 'a@example.test' : 'b@example.test', aud: 'authenticated' } });
    } else { await route.fulfill({ status: 404, json: { message: 'Unexpected fixture auth call' } }); }
  });
  await page.route('**/api/**', async route => {
    const request = route.request(); const path = new URL(request.url()).pathname; const method = request.method();
    if (path === '/api/health') { await route.fulfill({ json: { status: 'ok', mode: 'fixture', configured: { exa: true, groq: true, supabase: true, embeddings: false } } }); return; }
    const authorization = request.headers().authorization ?? '';
    expect(authorization).toMatch(/^Bearer /);
    requests.push(`${method} ${path}`);
    const owner = JSON.parse(Buffer.from(authorization.slice(7).split('.')[1], 'base64url').toString()).sub as string;
    const base = { id: '44444444-4444-4444-8444-444444444444', query: '', status: 'completed', progress: [{ message: 'Verified fixture report.', at: '2026-10-14T10:00:00Z' }], report, clarification: null, message: 'Verified fixture report.', cache_hit: false };
    if (path === '/api/search') {
      const { query } = request.postDataJSON();
      if (query.includes('nochoices')) { await route.fulfill({ json: { ...base, query, status: 'clarification', report: null, clarification: { question: 'Which company do you mean?', choices: [] } } }); return; }
      if (query.includes('ambiguous')) { await route.fulfill({ json: { ...base, query, status: 'clarification', report: null, clarification: { question: 'Which reporting year do you need?', choices: ['Acme 2022 annual report'] } } }); return; }
      const statuses = ['not_found', 'could_not_verify', 'source_unavailable', 'provider_limit', 'limit_reached', 'configuration_error'];
      const status = statuses.find(value => query.includes(value));
      if (status) { await route.fulfill({ json: { ...base, query, status, report: null, message: `Fixture outcome: ${status}` } }); return; }
      const id = crypto.randomUUID(); tasks.set(id, { owner, query, polls: 0 });
      await route.fulfill({ status: 202, json: { ...base, id, query, status: 'pending', report: null, progress: [{ message: 'Your search is queued.', at: '2026-10-14T10:00:00Z' }] } });
    } else if (path.endsWith('/clarify')) {
      await route.fulfill({ status: 202, json: { ...base, query: request.postDataJSON().answer } });
    } else if (path.startsWith('/api/tasks/')) {
      const id = path.split('/').at(-1)!; const task = tasks.get(id)!; task.polls += 1;
      if (task.polls === 1) { await route.fulfill({ json: { ...base, id, query: task.query, status: 'running', report: null, progress: [{ message: 'Checking official company pages.', at: '2026-10-14T10:00:01Z' }] } }); }
      else { history[owner] = [{ id, query: task.query, status: 'completed', created_at: '2026-10-14T10:00:00Z', report }]; await route.fulfill({ json: { ...base, id, query: task.query } }); }
    } else if (path === '/api/history') { await route.fulfill({ json: history[owner] }); }
    else if (path.startsWith('/api/history/')) { history[owner] = []; await route.fulfill({ status: 204 }); }
    else if (path === '/api/saved') { await route.fulfill({ json: saved[owner] }); }
    else if (path.startsWith('/api/saved/')) { saved[owner] = method === 'PUT' ? [{ id: ids.report, report, created_at: '2026-10-14T10:00:00Z' }] : []; await route.fulfill({ status: 204 }); }
    else if (path.endsWith('/pdf')) {
      if (failPdf) await route.fulfill({ status: 502, json: { detail: { code: 'download_failure', message: 'The verified PDF has changed. Run the search again.' } } });
      else await route.fulfill({ contentType: 'application/pdf', body: pdfBytes() });
    } else { await route.fulfill({ status: 404 }); }
  });
  return { requests, failPdf: () => { failPdf = true; } };
}
async function login(page: Page, email = 'a@example.test') {
  await page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Email address').fill(email);
  await dialog.getByLabel('Password', { exact: true }).fill('fixture-password');
  await dialog.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(dialog).not.toBeVisible();
}

// Force the provider response with an invented input. No breach lookup is involved.
async function checkRejectedPassword(page: Page, endpoint: 'signup' | 'user', label: string, action: string) {
  const sentinel = 'IDF-synthetic-rejection-fixture';
  const message = 'Password is known to be weak and easy to guess, please choose a different one.';
  await page.route(`https://idf-fixture.supabase.co/auth/v1/${endpoint}*`, async route => {
    if (route.request().postDataJSON()?.password !== sentinel) {
      await route.fallback();
      return;
    }
    await route.fulfill({ status: 422, headers: { 'x-supabase-api-version': '2024-01-01', 'access-control-expose-headers': 'x-supabase-api-version' },
      json: { code: 'weak_password', message, weak_password: { reasons: ['pwned'] } } });
  });
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel(label, { exact: true }).fill(sentinel);
  await dialog.getByRole('button', { name: action, exact: true }).click();
  await expect(dialog.getByRole('alert')).toHaveText(message);
  await expect(dialog.getByRole('status')).toHaveCount(0);
}
async function search(page: Page, query = 'Acme 2022 annual report') {
  await page.getByRole('textbox', { name: 'What annual report are you looking for?' }).fill(query);
  await page.getByRole('button', { name: 'Find report', exact: true }).click();
}

test('temporary polling failure resumes the same task and displays backend success', async ({ page }) => {
  const { requests } = await fixture(page);
  let polls = 0;
  await page.route('**/api/tasks/*', async route => {
    if (++polls === 1) {
      await route.fulfill({ status: 503, json: { detail: 'Authentication is temporarily unavailable.' } });
    } else await route.fallback();
  });
  await page.goto('/'); await login(page); await search(page);
  await expect(page.getByText('Your report is ready', { exact: true })).toBeVisible({ timeout: 15000 });
  expect(requests.filter(value => value === 'POST /api/search')).toHaveLength(1);
  await expect(page.getByText('Connection interrupted.', { exact: false })).toHaveCount(0);
});

test('polling retries are bounded and a manual status check preserves backend rejection', async ({ page }) => {
  const { requests } = await fixture(page);
  let polls = 0;
  let recover = false;
  await page.route('**/api/tasks/*', async route => {
    polls += 1;
    if (!recover) await route.fulfill({ status: 503, json: { detail: 'Temporarily unavailable.' } });
    else await route.fulfill({ json: { id: route.request().url().split('/').at(-1),
      query: 'Acme 2022 annual report', status: 'source_unavailable', report: null,
      progress: [], message: 'Some PDF downloads timed out.' } });
  });
  await page.goto('/'); await login(page); await search(page);
  await expect(page.getByRole('heading', { name: 'Search outcome unknown' })).toBeVisible({ timeout: 15000 });
  expect(polls).toBe(4);
  await expect(page.getByText('Finding the right source', { exact: true })).toHaveCount(0);
  recover = true;
  await page.getByRole('button', { name: 'Check this search again' }).click();
  await expect(page.getByText('Some PDF downloads timed out.', { exact: true })).toBeVisible();
  expect(requests.filter(value => value === 'POST /api/search')).toHaveLength(1);
  await expect(page.getByRole('button', { name: 'Preview PDF' })).toHaveCount(0);
});

test('non-PDF download explains the limitation and offers the official page separately', async ({ page }) => {
  await fixture(page);
  await page.route('**/api/search', route => route.fulfill({ json: {
    id: ids.report, query: 'Acme 2022 annual report', status: 'could_not_verify', report: null,
    message: 'The official download is Word (DOCX). No PDF has been verified.', progress: [],
    official_report_pages: [{ url: 'https://acme.example/annual-report-2022/', title: 'Acme Annual Report 2022' }],
  } }));
  await page.goto('/'); await login(page); await search(page);
  const official = page.getByRole('link', { name: 'Open official report page: Acme Annual Report 2022' });
  await expect(official).toHaveAttribute('href', 'https://acme.example/annual-report-2022/');
  await expect(page.getByText('A downloadable annual-report PDF has not been verified.')).toBeVisible();
  await expect(page.getByText('Verified official PDF', { exact: true })).toHaveCount(0);
  for (const name of ['Preview PDF', 'Open', 'Download']) {
    await expect(page.getByRole('button', { name, exact: true })).toHaveCount(0);
  }
});

test('finished searches group repeated stages and freeze elapsed time with attempts collapsed', async ({ page }) => {
  await fixture(page);
  await page.route('**/api/search', route => route.fulfill({ json: {
    id: ids.report, query: 'Acme 2022 annual report', status: 'could_not_verify', report: null,
    message: 'The downloaded PDF is incomplete.', elapsed_ms: 12340,
    created_at: '2026-10-14T10:00:00Z', finished_at: '2026-10-14T10:00:12.340Z',
    progress: ['Your search is queued.', 'Interpreting the request.',
      'Checking company identity and links on an official page.',
      'Checking company identity and links on an official page.',
      'Checking PDF contents.', 'Checking PDF contents.',
      'The downloaded PDF is incomplete.'].map(message => ({ message, at: '2026-10-14T10:00:00Z' })),
  } }));
  await page.goto('/'); await login(page); await search(page);
  const panel = page.locator('.progress-panel');
  await expect(panel.getByText('12.3s elapsed')).toBeVisible();
  await expect(panel.getByLabel('Search stages').locator('li')).toHaveCount(3);
  await expect(panel.getByText('Your search is queued.')).not.toBeVisible();
  await expect(panel.locator('.spin')).toHaveCount(0);
  await page.waitForTimeout(1100);
  await expect(panel.getByText('12.3s elapsed')).toBeVisible();
  await panel.getByText('Search details (7 events)').click();
  await expect(panel.getByText('Your search is queued.')).toBeVisible();
});

test('history preserves quarantined reports without presenting them as verified', async ({ page }) => {
  await fixture(page);
  await page.route('**/api/history', route => route.fulfill({ json: [{
    id: ids.report, query: 'Acme 2022 annual report', status: 'completed', created_at: report.verified_at,
    report: { ...report, evidence: { ...report.evidence, verification_version: 'idf-pdf-v1', quarantined: true } },
  }] }));
  await page.goto('/'); await login(page);
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await expect(page.locator('.history-open')).toContainText('Revalidation required');
  await page.getByRole('button', { name: /Acme 2022 annual report/ }).first().click();
  await expect(page.getByRole('heading', { name: 'Could not verify', exact: true })).toBeVisible();
  await expect(page.getByText('From verified catalogue', { exact: true })).toHaveCount(0);
  await expect(page.getByText('Verified official PDF', { exact: true })).toHaveCount(0);
  for (const name of ['Preview PDF', 'Open', 'Download']) {
    await expect(page.getByRole('button', { name, exact: true })).toBeDisabled();
  }
  await expect(page.getByRole('button', { name: 'Save', exact: true })).toBeVisible();
});

test('a server verification veto overrides a completed result and saved report', async ({ page }) => {
  await fixture(page);
  const blocked = { ...report, verification_current: false };
  await page.route('**/api/saved', route => route.fulfill({ json: [{ id: ids.report, report: blocked, created_at: report.verified_at }] }));
  await page.route('**/api/search', route => route.fulfill({ json: { ...readyTask(), report: blocked } }));
  await page.goto('/'); await login(page); await search(page);
  await expect(page.getByRole('heading', { name: 'Could not verify' })).toBeVisible();
  await expect(page.getByText('From verified catalogue', { exact: true })).toHaveCount(0);
  await expect(page.getByRole('button', { name: 'Preview PDF' })).toBeDisabled();
  await page.getByRole('button', { name: /Saved reports/ }).click();
  await expect(page.getByText('Revalidation required', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Download', exact: true })).toBeDisabled();
});

test('workspace is responsive, keyboard accessible, and does not show fabricated reports', async ({ page }, testInfo) => {
  await fixture(page); await page.goto('/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Your next report');
  await expect(page.getByText('Verified official PDF', { exact: true })).toHaveCount(0);
  await page.keyboard.press('Tab'); await expect(page.getByRole('link', { name: 'Skip to workspace' })).toBeFocused();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
  await page.screenshot({ path: testInfo.outputPath('workspace.png'), fullPage: true });
});

test('search progress, PDF preview/open/download, save, history and account isolation', async ({ page }) => {
  const mock = await fixture(page); await page.goto('/'); await login(page); await search(page);
  const revisions: (string | null)[] = [];
  page.on('request', request => {
    const url = new URL(request.url());
    if (url.pathname === `/api/reports/${report.id}/pdf`) revisions.push(url.searchParams.get('expected_sha256'));
  });
  await expect(page.locator('.progress-panel > [role="status"]')).toHaveText('Checking official company pages.');
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toBeVisible();
  await page.getByRole('button', { name: 'Preview PDF' }).click();
  await expect(page.getByTitle('Acme Corporation annual report PDF preview')).toBeVisible();
  await page.getByRole('button', { name: 'Hide preview' }).click();
  const popupPromise = page.waitForEvent('popup'); await page.getByRole('button', { name: 'Open', exact: true }).click();
  const popup = await popupPromise; await expect.poll(() => popup.url()).toContain('blob:'); await popup.close();
  const downloadPromise = page.waitForEvent('download'); await page.getByRole('button', { name: 'Download', exact: true }).click();
  const download = await downloadPromise; expect(download.suggestedFilename()).toContain('annual-report.pdf');
  expect(revisions).toEqual([report.sha256, report.sha256, report.sha256]);
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Saved', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await page.getByRole('button', { name: /Saved reports/ }).click();
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toBeVisible();
  await page.getByRole('button', { name: 'Saved', exact: true }).click();
  await expect(page.getByText('Your next good find belongs here')).toBeVisible();
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await expect(page.getByRole('button', { name: /^Acme 2022 annual report/ })).toBeVisible();
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await expect(page.getByText('Your research trail starts here')).toBeVisible();
  await login(page, 'b@example.test');
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await expect(page.getByText('A fresh page for your research')).toBeVisible();
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await login(page);
  await page.getByRole('button', { name: 'Search history', exact: true }).click();
  await page.getByRole('button', { name: 'Delete search: Acme 2022 annual report', exact: true }).click();
  await expect(page.getByText('A fresh page for your research')).toBeVisible();
  expect(mock.requests).toContain(`GET /api/reports/${ids.report}/pdf`);
});

test('PDF preview refuses changed response bytes and an incorrect media type', async ({ page }) => {
  await fixture(page);
  await page.route('**/api/search', route => route.fulfill({ json: { ...readyTask(), report } }));
  await page.goto('/'); await login(page); await search(page);
  for (const [contentType, body, message] of [
    ['application/pdf', pdfBytes(2), 'does not match the verified report'],
    ['application/pdf-extra', pdfBytes(), 'did not return a PDF'],
  ]) {
    await page.route('**/api/reports/*/pdf?*', route => route.fulfill({ contentType, body }), { times: 1 });
    await page.getByRole('button', { name: 'Preview PDF' }).click();
    await expect(page.getByRole('alert')).toContainText(message);
    await expect(page.locator('.pdf-preview iframe')).toHaveCount(0);
  }
});

test('clarification choices resubmit and PDF failures show the server message', async ({ page }) => {
  const mock = await fixture(page); await page.goto('/'); await login(page); await search(page, 'Acme ambiguous annual report');
  await expect(page.getByRole('heading', { name: 'Which reporting year do you need?' })).toBeVisible();
  await page.getByRole('button', { name: 'Acme 2022 annual report', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toBeVisible();
  mock.failPdf(); await page.getByRole('button', { name: 'Download', exact: true }).click();
  await expect(page.getByRole('alert')).toContainText('The verified PDF has changed');
});

test('clarification without choices accepts a visible text reply', async ({ page }) => {
  const mock = await fixture(page); await page.goto('/'); await login(page); await search(page, 'Hikma nochoices 2022 annual report');
  await expect(page.getByLabel('Your answer')).toBeVisible();
  await page.getByLabel('Your answer').fill('Hikma Pharmaceuticals');
  await page.getByRole('button', { name: 'Continue search', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toBeVisible();
  expect(mock.requests.some(value => value.endsWith('/clarify'))).toBeTruthy();
});

test('provider/source/verification outcomes stay distinct', async ({ page }) => {
  await fixture(page); await page.goto('/'); await login(page);
  for (const [status, heading] of [['not_found', 'No report found'], ['could_not_verify', 'Could not verify'], ['source_unavailable', 'Source unavailable'], ['provider_limit', 'Search provider limit'], ['limit_reached', 'Research limit reached'], ['configuration_error', 'Search is not configured']]) {
    await search(page, `Acme 2022 ${status}`);
    await expect(page.getByRole('heading', { name: heading, exact: true })).toBeVisible();
    await expect(page.getByText('Verified official PDF', { exact: true })).toHaveCount(0);
  }
});

test('signup, recovery and invalid login show appropriate account states', async ({ page }) => {
  await fixture(page); await page.goto('/'); await page.getByRole('button', { name: 'Sign in', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByRole('button', { name: 'Create an account' }).click();
  await dialog.getByLabel('Email address').fill('new@example.test');
  await checkRejectedPassword(page, 'signup', 'Password', 'Create account');
  await dialog.getByLabel('Password', { exact: true }).fill('fixture-password');
  await dialog.getByRole('button', { name: 'Create account', exact: true }).click();
  await expect(dialog.getByRole('status')).toContainText('Check your email');
  await dialog.getByRole('button', { name: 'Back to sign in' }).click();
  await dialog.getByRole('button', { name: 'Forgot password?' }).click();
  await dialog.getByRole('button', { name: 'Send reset link' }).click();
  await expect(dialog.getByRole('status')).toContainText('password reset link');
  await dialog.getByRole('button', { name: 'Back to sign in' }).click();
  await dialog.getByLabel('Password', { exact: true }).fill('wrong-password');
  await dialog.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(dialog.getByRole('alert')).toContainText('Invalid email or password');
});

test('a recovery session can update the password', async ({ page }) => {
  await fixture(page); await page.goto('/'); await login(page);
  let updatedOwner = '';
  await page.route('https://idf-fixture.supabase.co/auth/v1/user', async route => {
    if (route.request().method() !== 'PUT') { await route.fallback(); return; }
    updatedOwner = JSON.parse(Buffer.from(route.request().headers().authorization.slice(7).split('.')[1], 'base64url').toString()).sub;
    await route.fulfill({ json: { id: ids.b, email: 'b@example.test', aud: 'authenticated' } });
  });
  await page.goto(`/?auth=recovery#access_token=${jwt(ids.b)}&refresh_token=recovery-fixture&expires_in=3600&token_type=bearer&type=recovery`);
  const dialog = page.getByRole('dialog');
  await expect(dialog.getByRole('heading', { name: 'Choose a new password.' })).toBeVisible();
  await checkRejectedPassword(page, 'user', 'New password', 'Update password');
  expect(updatedOwner).toBe('');
  await page.route('**/auth/v1/user*', route => route.fulfill({ status: 422,
    headers: { 'x-supabase-api-version': '2024-01-01', 'access-control-expose-headers': 'x-supabase-api-version' },
    json: { code: 'same_password', message: 'fixture' } }), { times: 1 });
  await dialog.getByLabel('New password').fill('same-fixture-password');
  await dialog.getByRole('button', { name: 'Update password' }).click();
  await expect(dialog.getByRole('alert')).toContainText('different from your current password');
  await dialog.getByLabel('New password').fill('updated-fixture-password');
  await dialog.getByRole('button', { name: 'Update password' }).click();
  await expect(dialog.getByRole('status')).toContainText('Your password has been updated');
  expect(updatedOwner).toBe(ids.b);
});

test('recovery marker and expired link cannot authorize an existing different session', async ({ page }) => {
  await fixture(page); await page.goto('/'); await login(page);
  let updates = 0;
  page.on('request', request => { if (request.method() === 'PUT' && request.url().includes('/auth/v1/user')) updates += 1; });
  for (const suffix of ['?auth=recovery', '?auth=recovery#error=access_denied&error_code=otp_expired&error_description=Link_expired']) {
    await page.goto(`/${suffix}`);
    await expect(page.locator('.account-email')).toContainText('a@example.test');
    await expect(page.getByLabel('New password')).toHaveCount(0);
  }
  expect(updates).toBe(0);
});

for (const existingSession of [false, true]) {
  test(`expired or reused email link gives a safe next step (${existingSession ? 'signed in' : 'signed out'})`, async ({ page }) => {
    await fixture(page); await page.goto('/');
    if (existingSession) await login(page);
    let updates = 0;
    page.on('request', request => { if (request.method() === 'PUT' && request.url().includes('/auth/v1/user')) updates += 1; });
    // The provider uses the same invalid/expired outcome for consumed links. This
    // validates SDK callback/UI handling, not actual hosted token expiry or reuse.
    await page.goto('/?auth=recovery#error=access_denied&error_code=otp_expired&error_description=untrusted_fixture_description');
    await expect(page.getByRole('alert')).toContainText('This email link is invalid or has expired. Request a new link and try again.');
    await expect(page.getByText('untrusted_fixture_description')).toHaveCount(0);
    await expect(page.getByLabel('New password')).toHaveCount(0);
    expect(updates).toBe(0);
    if (existingSession) await expect(page.locator('.account-email')).toContainText('a@example.test');
    else await expect(page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true })).toBeVisible();
  });
}

test('API authentication rejection removes private report and workspace state', async ({ page }) => {
  await fixture(page); await page.goto('/'); await login(page); await search(page);
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toBeVisible();
  await page.route('**/api/saved/*', route => route.fulfill({ status: 401, json: { detail: 'expired' } }));
  await page.getByRole('button', { name: 'Save', exact: true }).click();
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toHaveCount(0);
  await expect(page.locator('.account-email')).toHaveCount(0);
  await expect(page.getByText('Your session has ended. Please sign in again.', { exact: true })).toBeVisible();
});

test('failed remote logout still hides private workspace', async ({ page }) => {
  await fixture(page); await page.goto('/'); await login(page); await search(page);
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toBeVisible();
  await page.route('https://idf-fixture.supabase.co/auth/v1/logout**', route => route.fulfill({ status: 503, json: { message: 'Unavailable' } }));
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await expect(page.locator('.account-email')).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toHaveCount(0);
  await expect(page.getByText(/Sign out could not be confirmed/)).toBeVisible();
  await page.reload();
  await expect(page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true })).toBeVisible();
  await expect(page.locator('.account-email')).toHaveCount(0);
});

test('expired stored session refreshes through the SDK before private API access', async ({ page }) => {
  await fixture(page); await page.goto('/'); await login(page);
  let refreshes = 0;
  await page.route('https://idf-fixture.supabase.co/auth/v1/token**', async route => {
    if (new URL(route.request().url()).searchParams.get('grant_type') === 'refresh_token') refreshes += 1;
    await route.fallback();
  });
  await page.evaluate(() => {
    const key = Object.keys(localStorage).find(key => key.endsWith('-auth-token'))!;
    const session = JSON.parse(localStorage.getItem(key)!);
    session.expires_at = Math.floor(Date.now() / 1000) - 60;
    localStorage.setItem(key, JSON.stringify(session));
  });
  await page.reload();
  await expect(page.locator('.account-email')).toHaveCount(1);
  expect(refreshes).toBe(1);
});

test('revoked refresh token preserves valid access then clears the expired session', async ({ page }) => {
  await fixture(page); await page.goto('/'); await login(page); await search(page);
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toBeVisible();
  await page.route('https://idf-fixture.supabase.co/auth/v1/token**', route => route.fulfill({ status: 400, json: { code: 'refresh_token_not_found', message: 'Invalid Refresh Token' } }));
  await page.evaluate(async () => {
    const path = '/src/api.ts';
    const { supabase } = await import(path);
    await supabase.auth.refreshSession();
  });
  // Installed SDK preserves a still-valid access token after proactive refresh rejection.
  await expect(page.locator('.account-email')).toHaveCount(1);
  await page.clock.setFixedTime(new Date(Date.now() + 3_700_000));
  await page.evaluate(async () => {
    const path = '/src/api.ts';
    const { supabase } = await import(path);
    await supabase.auth.refreshSession();
  });
  await expect(page.locator('.account-email')).toHaveCount(0);
  await expect(page.getByRole('heading', { name: 'Acme Corporation' })).toHaveCount(0);
});

async function replaceStoredAccount(page: Page, owner: string) {
  // Simulate another tab writing the SDK session before its Auth event arrives.
  await page.evaluate(({ owner, token }) => {
    const key = Object.keys(localStorage).find(key => key.endsWith('-auth-token'))!;
    const session = JSON.parse(localStorage.getItem(key)!);
    session.access_token = token;
    session.user = { ...session.user, id: owner, email: 'other@example.test' };
    localStorage.setItem(key, JSON.stringify(session));
  }, { owner, token: jwt(owner) });
}

test('a stale workspace cannot submit a private search as a different stored account', async ({ page }) => {
  const mock = await fixture(page);
  await page.goto('/'); await login(page);
  await expect.poll(() => mock.requests.includes('GET /api/saved')).toBe(true);
  await replaceStoredAccount(page, ids.b);
  await search(page, 'Private fixture request');
  await expect(page.getByRole('alert')).toContainText('Your session has ended.');
  await expect(page.locator('.account-email')).toHaveCount(0);
  expect(mock.requests).not.toContain('POST /api/search');
});

for (const timing of ['before submission', 'during SDK update']) {
test(`a recovery dialog refuses a password change when the stored account switches ${timing}`, async ({ page }) => {
  await fixture(page);
  let updates = 0;
  page.on('request', request => { if (request.method() === 'PUT' && request.url().includes('/auth/v1/user')) updates += 1; });
  await page.goto(`/?auth=recovery#access_token=${jwt(ids.a)}&refresh_token=recovery-fixture&expires_in=3600&token_type=bearer&type=recovery`);
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('New password').fill('updated-fixture-password');
  if (timing === 'before submission') await replaceStoredAccount(page, ids.b);
  else await page.evaluate(async ({ owner, token }) => {
    const path = '/src/api.ts';
    const { supabase } = await import(path);
    const update = supabase.auth.updateUser.bind(supabase.auth);
    supabase.auth.updateUser = (attributes: unknown) => {
      const key = Object.keys(localStorage).find(key => key.endsWith('-auth-token'))!;
      const session = JSON.parse(localStorage.getItem(key)!);
      session.access_token = token;
      session.user = { ...session.user, id: owner, email: 'other@example.test' };
      localStorage.setItem(key, JSON.stringify(session));
      return update(attributes);
    };
  }, { owner: ids.b, token: jwt(ids.b) });
  await dialog.getByRole('button', { name: 'Update password' }).click();
  await expect(page.getByRole('alert')).toContainText('Your session has ended.');
  await expect(dialog).toHaveCount(0);
  expect(updates).toBe(0);
});
}

test('a redirect cannot forward a private search body to a second endpoint', async ({ page }) => {
  const mock = await fixture(page);
  await page.route('**/api/search', route => route.fulfill({ status: 307, headers: { location: '/api/unexpected' } }));
  await page.goto('/'); await login(page); await search(page);
  await expect(page.getByRole('alert')).toContainText('Unable to reach the search service');
  expect(mock.requests).not.toContain('POST /api/unexpected');
});

test('late rejected request from A does not sign out account B', async ({ page }) => {
  await fixture(page); await page.goto('/'); await login(page);
  let release!: () => void;
  const gate = new Promise<void>(resolve => { release = resolve; });
  let started = false;
  await page.route('**/api/late-auth-fixture', async route => { started = true; await gate; await route.fulfill({ status: 401, json: {} }); });
  await page.evaluate(() => {
    const path = '/src/api.ts';
    void import(path).then(({ api }) => api('/late-auth-fixture').catch(() => {}));
  });
  await expect.poll(() => started).toBe(true);
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await login(page, 'b@example.test');
  const rejected = page.waitForResponse('**/api/late-auth-fixture');
  release(); await rejected;
  await expect(page.locator('.account-email')).toContainText('b@example.test');
});

const navReport = {
  ...report,
  sha256: createHash('sha256').update(pdfBytes(6)).digest('hex'),
  evidence: {
    ...report.evidence, evidence_schema_version: 'idf-evidence-v1',
    reporting_period_description: 'Year ended 31 March 2022', detected_document_title: 'Annual Report and Accounts 2022',
    official_provenance: { kind: 'official_page_link' }, private_trace: 'NEVER_RENDER_PRIVATE_TRACE',
    navigation: {
      balance_sheet: { physical_page: 3, physical_pages: [3], physical_range: [3, 3], printed_labels: { '3': '1–2' }, spread_side: 'left', basis: 'consolidated', title: 'Consolidated statement of financial position', range_complete: false },
      income_statement: { physical_page: 4, physical_pages: [4], physical_range: [4, 4], printed_labels: { '4': '3–4' }, spread_side: 'left', basis: 'consolidated', title: 'Consolidated income statement', range_complete: false },
      cash_flows: { physical_page: 4, physical_pages: [4], physical_range: [4, 4], printed_labels: { '4': '3–4' }, spread_side: 'right', basis: 'consolidated', title: 'Consolidated cash flow statement', range_complete: false },
      notes: { physical_page: 5, physical_pages: [5, 6], physical_range: [5, 6], printed_labels: { '5': '5', '6': '6' }, basis: 'consolidated', title: 'Notes to the consolidated financial statements', range_complete: false },
      audit_opinion: { physical_page: 2, physical_pages: [2], physical_range: [2, 2], printed_labels: { '2': 'ii' }, basis: 'consolidated', title: 'Independent auditor report', range_complete: false },
    },
  },
};
function readyTask(selectedReport = navReport) {
  return { id: ids.report, query: 'Acme 2022 annual report', status: 'completed', progress: [], report: selectedReport, clarification: null, message: 'Verified fixture.', cache_hit: true };
}

test('verified navigation keeps physical pages distinct from printed labels and exposes keyboard fallback', async ({ page }, testInfo) => {
  await fixture(page);
  await page.route('**/api/search', route => route.fulfill({ json: readyTask() }));
  await page.route('**/api/reports/*/pdf?*', route => route.fulfill({ contentType: 'application/pdf', body: pdfBytes(6) }));
  await page.goto('/'); await login(page); await search(page);
  const navigation = page.getByRole('navigation', { name: 'Financial statement pages' });
  const balance = navigation.getByRole('button', { name: /Balance Sheet/ });
  await balance.focus(); await page.keyboard.press('Enter');
  const preview = page.getByTitle('Acme Corporation annual report PDF preview');
  await expect(preview).toHaveAttribute('src', /blob:.*#page=3$/);
  await expect(page.locator('.navigation-status')).toBeFocused();
  await expect(page.locator('.navigation-status')).toContainText('printed 1–2 · left half');
  await expect(page.locator('.navigation-status')).toContainText('enter 3 in your PDF reader');
  await page.getByText('Why this report is verified', { exact: true }).click();
  const evidence = page.locator('.evidence');
  await expect(evidence).toContainText('Officially linked external host');
  await expect(evidence).toContainText('Year ended 31 March 2022');
  await expect(evidence).toContainText('Annual Report and Accounts 2022');
  await expect(evidence).not.toContainText('NEVER_RENDER_PRIVATE_TRACE');
  await evidence.getByRole('button', { name: 'PDF page 6 · printed 6', exact: true }).click();
  await expect(preview).toHaveAttribute('src', /#page=6$/);
  const popupPromise = page.waitForEvent('popup');
  await page.getByRole('button', { name: 'Open at PDF page 6', exact: true }).click();
  const popup = await popupPromise;
  await expect.poll(() => popup.url()).toMatch(/blob:.*#page=6$/); await popup.close();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBeTruthy();
  await page.screenshot({ path: testInfo.outputPath('financial-navigation.png'), fullPage: true });
});

test('legacy evidence and mismatched-basis destinations remain unavailable', async ({ page }) => {
  await fixture(page);
  const malformed = structuredClone(navReport);
  malformed.evidence.navigation.balance_sheet.basis = 'standalone';
  malformed.evidence.navigation.cash_flows.physical_page = 0;
  await page.route('**/api/search', route => route.fulfill({ json: readyTask(malformed) }));
  await page.goto('/'); await login(page); await search(page);
  const navigation = page.getByRole('navigation', { name: 'Financial statement pages' });
  await expect(navigation.getByText('Balance Sheet / Financial Position: page destination unavailable')).toBeVisible();
  await expect(navigation.getByText('Cash Flow Statement: page destination unavailable')).toBeVisible();
  await page.route('**/api/search', route => route.fulfill({ json: { ...readyTask(), report } }));
  await search(page);
  await expect(navigation.getByRole('button')).toHaveCount(0);
  await expect(navigation.getByText(/page destination unavailable/)).toHaveCount(5);
});

test('filters survive conflicting clarification and send corrected structured constraints', async ({ page }) => {
  await fixture(page);
  let initial: Record<string, unknown> = {};
  let continuation: Record<string, unknown> = {};
  await page.route('**/api/search', async route => {
    initial = route.request().postDataJSON();
    await route.fulfill({ json: { ...readyTask(), report: null, status: 'clarification', cache_hit: false, filters: initial.filters, applied_constraints: { country: 'IN', language: 'en', period_end_year: 2022, financial_scope: 'standalone' }, constraint_conflicts: ['The request says 2022, but the filter says 2023–2024.'], clarification: { question: 'Which reporting period should be used?', choices: [] } } });
  });
  await page.route('**/api/tasks/*/clarify', async route => {
    continuation = route.request().postDataJSON();
    await route.fulfill({ json: { ...readyTask(), applied_constraints: continuation.filters } });
  });
  await page.goto('/'); await login(page);
  const summary = page.getByText('Optional filters', { exact: true });
  await summary.focus(); await page.keyboard.press('Enter');
  await page.getByLabel('Company country / jurisdiction').fill('IN');
  await page.getByLabel('Report language', { exact: true }).fill('en');
  await page.getByLabel('Financial year / reporting period').fill('2023–2024');
  await page.getByRole('combobox', { name: 'Financial statements', exact: true }).selectOption('standalone');
  await search(page);
  expect(initial.filters).toEqual({ country: 'IN', language: 'en', period_start_year: 2023, period_end_year: 2024, financial_scope: 'standalone' });
  await expect(page.getByRole('alert')).toContainText('The request says 2022');
  await expect(page.getByLabel('Company country / jurisdiction')).toHaveValue('IN');
  await page.getByLabel('Financial year / reporting period').fill('2022');
  await page.getByLabel('Your answer').fill('Acme 2022 annual report');
  await page.getByRole('button', { name: 'Continue search' }).click();
  expect(continuation.filters).toEqual({ country: 'IN', language: 'en', period_end_year: 2022, financial_scope: 'standalone' });
  const applied = page.getByLabel('Applied search constraints');
  await expect(applied).toContainText('India');
  await expect(applied).toContainText('2022');
  await expect(applied).toContainText('standalone only');
});

test('invalid period blocks submission and clearing filters sends an empty constraint object', async ({ page }) => {
  await fixture(page);
  let searches = 0; let constraints: unknown;
  await page.route('**/api/search', route => { searches += 1; constraints = route.request().postDataJSON().filters; return route.fulfill({ json: readyTask() }); });
  await page.goto('/'); await login(page);
  await page.getByText('Optional filters', { exact: true }).click();
  await page.getByLabel('Financial year / reporting period').fill('2021–2024');
  await search(page);
  await expect(page.getByRole('alert')).toContainText('two consecutive years');
  expect(searches).toBe(0);
  await page.getByRole('button', { name: 'Clear filters', exact: true }).click();
  await search(page);
  expect(searches).toBe(1); expect(constraints).toEqual({});
  await expect(page.getByRole('heading', { name: 'Your report is ready' })).toBeVisible();
  await page.getByLabel('Financial year / reporting period').fill('2022–2025');
  await search(page, 'Different issuer');
  await expect(page.getByRole('alert')).toContainText('two consecutive years');
  await expect(page.getByRole('button', { name: 'Preview PDF' })).toHaveCount(0);
  expect(searches).toBe(1);
});

test('report issue acknowledgement, deduplication and private status render untrusted comments as text', async ({ page }) => {
  await fixture(page);
  await page.route('**/api/search', route => route.fulfill({ json: readyTask() }));
  const rows: Record<string, Record<string, unknown>[]> = { [ids.a]: [], [ids.b]: [] };
  await page.route('**/api/reports/*/issues', async route => {
    const request = route.request();
    const owner = JSON.parse(Buffer.from(request.headers().authorization.slice(7).split('.')[1], 'base64url').toString()).sub as string;
    if (request.method() === 'GET') { await route.fulfill({ json: rows[owner] }); return; }
    const payload = request.postDataJSON(); const duplicate = rows[owner].length > 0;
    const row = { id: 'issue-fixture', report_id: ids.report, category: payload.category, comment: payload.comment, created_at: '2026-10-20T10:00:00Z', review_status: 'queued', duplicate };
    rows[owner] = [row]; await route.fulfill({ json: row });
  });
  await page.goto('/'); await login(page); await search(page);
  await page.getByText('Report an issue', { exact: true }).click();
  await page.getByLabel('Issue reason').selectOption('incomplete_financials');
  const unsafe = '<img src=x onerror="window.feedbackExecuted=true">Needs financial notes';
  await page.getByLabel('Optional comment').fill(unsafe);
  await page.getByRole('button', { name: 'Submit issue', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('Issue received');
  await expect(page.locator('.issue-submissions')).toContainText(unsafe);
  await expect(page.locator('.issue-submissions img')).toHaveCount(0);
  await expect(page.locator('.issue-submissions')).toContainText('Queued for review');
  await page.getByLabel('Optional comment').fill(unsafe);
  await page.getByRole('button', { name: 'Submit issue', exact: true }).click();
  await expect(page.getByRole('status')).toContainText('already submitted');
  await expect(page.locator('.issue-submissions li')).toHaveCount(1);
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await login(page, 'b@example.test'); await search(page);
  await page.getByText('Report an issue', { exact: true }).click();
  await expect(page.locator('.issue-submissions')).toHaveCount(0);
  await expect(page.getByLabel('Optional comment')).toHaveAttribute('maxlength', '2000');
});

for (const masked of [true, false]) {
  test(`existing signup gives private guidance and rejects invalid email (masked=${masked})`, async ({ page }) => {
    await fixture(page);
    let calls = 0;
    await page.route('**/auth/v1/signup**', async route => {
      calls++;
      expect(new URL(route.request().url()).searchParams.get('redirect_to')).toBe(new URL(page.url()).origin);
      await route.fulfill(masked ? { json: { id: ids.a, identities: [] } } : {
        status: 422, headers: { 'x-supabase-api-version': '2024-01-01', 'access-control-expose-headers': 'x-supabase-api-version' },
        json: { code: 'user_already_exists', message: 'User already registered' },
      });
    });
    await page.goto('/');
    await page.getByRole('banner').getByText('Sign in').click();
    const dialog = page.getByRole('dialog');
    await dialog.getByText('Create an account').click();
    const email = dialog.getByLabel('Email address');
    await email.fill('invalid');
    await dialog.getByLabel('Password', { exact: true }).fill('fixture-password');
    await dialog.getByText('Create account', { exact: true }).click();
    expect(await email.evaluate(el => el.matches(':invalid'))).toBe(true);
    expect(calls).toBe(0);
    await email.fill('a@example.test');
    await dialog.getByText('Create account', { exact: true }).click();
    await expect(dialog.getByRole('status')).toContainText('Signing up again does not change your password');
    expect(calls).toBe(1);
    await expect(page.locator('.account-email')).toHaveCount(0);
  });
}

test('confirmation restores the account across reload and logout protects saved reports', async ({ page }) => {
  await fixture(page);
  await page.goto(`/#access_token=${jwt(ids.a)}&refresh_token=fixture&expires_in=3600&token_type=bearer&type=signup`);
  await expect(page.locator('.account-email')).toContainText('a@example.test');
  await expect(page).not.toHaveURL(/access_token/);
  await page.reload();
  await expect(page.locator('.account-email')).toContainText('a@example.test');
  await page.getByRole('button', { name: 'Saved reports' }).first().click();
  await expect(page.getByText('Keep the important ones.')).toBeVisible();
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await page.reload();
  await page.getByRole('button', { name: 'Saved reports' }).first().click();
  await expect(page.getByText('A home for your reports')).toBeVisible();
  expect(await page.evaluate(() => Object.keys(localStorage).some(k => k.endsWith('-auth-token')))).toBe(false);
});

test('confirmation required, Auth outage and recovery throttling stay distinct', async ({ page }) => {
  await fixture(page);
  let calls = 0;
  const headers = { 'x-supabase-api-version': '2024-01-01', 'access-control-expose-headers': 'x-supabase-api-version' };
  await page.route('**/auth/v1/token**', route => route.fulfill({ status: 400, headers, json: { code: 'email_not_confirmed', message: 'fixture' } }));
  await page.route('**/auth/v1/recover**', route => {
    calls++;
    return route.fulfill({ status: 429, headers, json: { code: 'over_email_send_rate_limit', message: 'fixture' } });
  });
  await page.goto('/');
  await page.getByRole('banner').getByText('Sign in').click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Email address').fill('a@example.test');
  await dialog.getByLabel('Password', { exact: true }).fill('fixture-password');
  const submit = dialog.getByText('Sign in', { exact: true });
  await submit.click();
  await expect(dialog.getByRole('alert')).toContainText('Confirm your email');
  await page.route('**/auth/v1/token**', route => route.fulfill({ status: 503, json: { message: 'fixture' } }));
  await submit.click();
  await expect(dialog.getByRole('alert')).toContainText('Supabase Auth');
  await dialog.getByText('Forgot password?').click();
  await dialog.getByText('Send reset link').click();
  await expect(dialog.getByRole('alert')).toContainText('Too many recovery requests');
  await dialog.getByText('Send reset link').click();
  await expect(dialog.getByRole('status')).toHaveCount(0);
  expect(calls).toBe(1);
});

test('private workspace backend failure preserves the signed-in account', async ({ page }) => {
  await fixture(page);
  await page.route('**/api/saved', route => route.fulfill({ status: 502, body: 'gateway' }));
  await page.goto('/'); await login(page);
  await page.getByRole('button', { name: 'Saved reports' }).first().click();
  await expect(page.getByText(/Could not load your private workspace.*backend is temporarily unavailable/)).toBeVisible();
  await expect(page.locator('.account-email')).toContainText('a@example.test');
});

test('signup returning a session unlocks a previously signed-out workspace', async ({ page }) => {
  await fixture(page);
  await page.goto('/');
  await login(page);
  await page.getByRole('button', { name: 'Sign out', exact: true }).click();
  await expect.poll(() => page.evaluate(() => Object.keys(localStorage).some(k => k.endsWith('-auth-token')))).toBe(false);
  await page.route('**/auth/v1/signup**', route => route.fulfill({ json: {
    access_token: jwt(ids.b), refresh_token: 'signup-fixture', expires_in: 3600, token_type: 'bearer',
    user: { id: ids.b, email: 'b@example.test', aud: 'authenticated' },
  } }));
  await page.getByRole('banner').getByText('Sign in').click();
  const dialog = page.getByRole('dialog');
  await dialog.getByText('Create an account').click();
  await dialog.getByLabel('Email address').fill('b@example.test');
  await dialog.getByLabel('Password', { exact: true }).fill('fixture-password');
  await dialog.getByText('Create account', { exact: true }).click();
  await expect(page.locator('.account-email')).toContainText('b@example.test');
  await page.reload();
  await expect(page.locator('.account-email')).toContainText('b@example.test');
});
