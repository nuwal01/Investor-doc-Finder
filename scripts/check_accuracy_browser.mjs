// Live browser acceptance; uses existing isolated account and never mocks requests.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const mode = process.argv[2] ?? 'cold';
const suite = process.argv[3] ?? 'accuracy';
const evaluation = process.env.IDF_EVALUATION_FILE
  ? JSON.parse((await readFile(process.env.IDF_EVALUATION_FILE, 'utf8')).replace(/^\uFEFF/, '')) : null;
const queries = process.env.IDF_EVALUATION_FILE
  ? evaluation.cases.map(item => item.query)
  : suite === 'unseen'
  ? ['Shell plc 2023 annual report', 'Tesco plc 2024 annual report', 'NEXT plc 2024 annual report']
  : suite === 'additional'
  ? ['Diageo plc 2024 annual report', 'The Sage Group plc 2023 annual report', 'Siemens AG 2023 annual report']
  : suite === 'holdout'
  ? ['Unilever plc 2023 annual report', 'Infosys Ltd FY 2023-2024 annual report', 'Microsoft Corporation 2023 annual report']
  : suite === 'spellings'
    ? ['Hermes International 2022 annual report', 'Krishna Phoschem Limited 2024 annual report']
    : ['Tullow Oil 2024 annual report', 'Hermès International 2022 annual report', 'Hikma 2022 annual report', 'Krishana Phoschem Limited 2024 annual report'];
const accounts = JSON.parse(await readFile('.local/live-accounts.json', 'utf8'));
const browser = await chromium.launch({ channel: 'chromium', headless: true });
const context = await browser.newContext({ viewport: { width: 1440, height: 1000 }, acceptDownloads: true });
const page = await context.newPage();
page.setDefaultTimeout(45000);
const errors = [];
const responses = [];
page.on('pageerror', error => errors.push(error.message));
page.on('requestfailed', request => { if (request.url().includes('/api/')) errors.push(request.url() + ': ' + request.failure()?.errorText); });
page.on('response', response => { if (response.url().includes('/api/')) responses.push({ url: response.url(), status: response.status() }); });
const outcomes = [];
try {
  await page.goto('http://127.0.0.1:5173');
  await page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Email address').fill(accounts[0].email);
  await dialog.getByLabel('Password', { exact: true }).fill(accounts[0].password);
  await dialog.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(dialog).not.toBeVisible();
  if (mode !== 'baseline') await page.getByLabel('Search live sources again').setChecked(mode === 'cold');
  for (const [index, query] of queries.entries()) {
    if (process.env.IDF_QUERY_INDEX && Number(process.env.IDF_QUERY_INDEX) !== index) continue;
    if (process.env.IDF_QUERY_INDICES && !process.env.IDF_QUERY_INDICES.split(',').map(Number).includes(index)) continue;
    const filters = evaluation?.cases[index]?.filters ?? {};
    if (evaluation) {
      await page.locator('.search-filters').evaluate(element => { element.open = true; });
      await page.getByLabel('Company country / jurisdiction').fill(filters.country ?? '');
      await page.getByLabel('Report language', { exact: true }).fill(filters.language ?? '');
      await page.locator('.search-filters select').selectOption(filters.financial_scope ?? '');
    }
    await page.getByLabel('What annual report are you looking for?').fill(query);
    const started = performance.now();
    const finished = new Promise((resolve, reject) => {
      const timer = setTimeout(() => { page.off('response', listener); reject(new Error('Search timed out')); }, 160000);
      const listener = async response => {
        if ((!response.url().includes('/api/tasks/') && !response.url().endsWith('/api/search')) || ![200, 202].includes(response.status())) return;
        const task = await response.json().catch(() => null);
        if (task && !['pending', 'running'].includes(task.status)) {
          clearTimeout(timer); page.off('response', listener); resolve(task);
        }
      };
      page.on('response', listener);
    });
    await page.getByRole('button', { name: 'Find report', exact: true }).click();
    const task = await finished;
    const search_elapsed_ms = Math.round(performance.now() - started);
    await writeFile(`.local/${suite}-${mode}-${index}.json`, JSON.stringify(task, null, 2));
    await page.screenshot({ path: `.local/${suite}-${mode}-${index}.png`, fullPage: true });
    const outcome = { query, filters, search_elapsed_ms, status: task.status, cache_hit: task.cache_hit, recent_outcome_hit: task.recent_outcome_hit,
      retry_after_seconds: task.retry_after_seconds, provider_usage: task.provider_usage, url: task.report?.pdf_url, period: task.report?.period, evidence: task.report?.evidence, errors: [] };
    outcomes.push(outcome);
    console.log(JSON.stringify({ query, search_elapsed_ms, status: task.status, cache_hit: task.cache_hit, provider_usage: task.provider_usage, reasons: task.verification_outcomes }));
    if (task.status === 'clarification') outcome.visible_choices = await page.locator('.clarification button').allTextContents();
    if (!task.report && task.official_report_pages?.length) {
      outcome.official_page_links = await page.getByRole('link', { name: /^Open official report page:/ }).evaluateAll(
        links => links.map(link => ({ text: link.textContent, url: link.href })));
      await expect(page.getByText('A downloadable annual-report PDF has not been verified.')).toBeVisible();
      if (!outcome.official_page_links.length) outcome.errors.push('Official report-page fallback is missing');
      for (const name of ['Preview PDF', 'Open', 'Download']) {
        await expect(page.getByRole('button', { name, exact: true })).toHaveCount(0);
      }
    }
    if (task.status === 'completed' && mode !== 'baseline') {
      const delivery_started = performance.now();
      try {
        if (mode === 'cold' && (!task.bypass_report_cache || task.cache_hit || task.provider_usage.exa < 1)) throw new Error('Cold run did not perform live discovery');
        if (mode === 'warm' && (!task.cache_hit || task.provider_usage.exa !== 0)) throw new Error('Warm run did not reuse verified cache');
        const blobHash = async url => page.evaluate(async address => {
          const buffer = await (await fetch(address)).arrayBuffer();
          return { bytes: buffer.byteLength, sha256: Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', buffer)), n => n.toString(16).padStart(2, '0')).join('') };
        }, url);
        await page.getByRole('button', { name: 'Preview PDF', exact: true }).click();
        const preview = page.getByTitle(/annual report PDF preview/);
        await expect(preview).toBeVisible({ timeout: 45000 });
        outcome.preview = await blobHash(await preview.getAttribute('src'));
        const popupPromise = page.waitForEvent('popup');
        await page.getByRole('button', { name: 'Open', exact: true }).click();
        const popup = await popupPromise;
        await popup.waitForURL('blob:**', { timeout: 45000 });
        outcome.open = await blobHash(popup.url());
        await popup.close();
        const downloadPromise = page.waitForEvent('download');
        await page.getByRole('button', { name: 'Download', exact: true }).click();
        const download = await downloadPromise;
        const bytes = await readFile(await download.path());
        await writeFile(`.local/${suite}-${mode}-${index}.pdf`, bytes);
        outcome.download = { bytes: bytes.length, sha256: createHash('sha256').update(bytes).digest('hex') };
        outcome.transport_matches = [outcome.preview, outcome.open, outcome.download].every(item => item.sha256 === task.report.sha256);
        if (!outcome.transport_matches) throw new Error('PDF controls returned different bytes');
        if (process.env.IDF_CHECK_FEATURES === '1') {
          await page.getByText('Why this report is verified', { exact: true }).click();
          await expect(page.locator('.evidence')).toContainText(task.report.company_name);
          const navigation = page.getByRole('navigation', { name: 'Financial statement pages' });
          outcome.navigation = [];
          for (const [position, key] of ['balance_sheet', 'income_statement', 'cash_flows', 'notes', 'audit_opinion'].entries()) {
            const destination = task.report.evidence.navigation[key];
            await navigation.getByRole('button').nth(position).click();
            await expect(page.locator('.pdf-preview iframe')).toHaveAttribute('src', new RegExp('#page=' + destination.physical_page + '$'));
            outcome.navigation.push({ key, physical_page: destination.physical_page, basis: destination.basis });
          }
          await page.getByText('Report an issue', { exact: true }).click();
          await expect(page.getByLabel('Issue reason')).toBeVisible();
          outcome.evidence_and_private_issue_controls = true;
        }
      } catch (error) { outcome.errors.push(error.message); }
      outcome.delivery_elapsed_ms = Math.round(performance.now() - delivery_started);
    }
    await writeFile(`.local/${suite}-browser-${mode}.json`, JSON.stringify({ mocked: false, outcomes, browser_errors: errors }, null, 2));
  }
} catch (error) {
  await page.screenshot({ path: `.local/${suite}-${mode}-failure.png`, fullPage: true }).catch(() => {});
  await writeFile(`.local/${suite}-${mode}-failure.json`, JSON.stringify({ error: error.message, browser_errors: errors,
    responses: responses.slice(-30), visible_text: await page.locator('body').innerText().catch(() => '') }, null, 2));
  throw error;
} finally { await browser.close(); }
