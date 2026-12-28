import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { readFile, writeFile } from 'node:fs/promises';

const accounts = JSON.parse(await readFile('.local/live-accounts.json', 'utf8'));
const browser = await chromium.launch({ channel: 'chromium', headless: true });
try {
  const page = await browser.newPage();
  await page.goto('http://127.0.0.1:5173');
  await page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true }).click();
  const dialog = page.getByRole('dialog');
  await dialog.getByLabel('Email address').fill(accounts[0].email);
  await dialog.getByLabel('Password', { exact: true }).fill(accounts[0].password);
  await dialog.getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(dialog).not.toBeVisible();
  await page.getByLabel('What annual report are you looking for?').fill('2022 annual report');
  await page.getByRole('button', { name: 'Find report', exact: true }).click();
  const reply = page.getByLabel('Your answer');
  await expect(reply).toBeVisible({ timeout: 30000 });
  const choices = await page.locator('.clarification button').allTextContents();
  await reply.fill('Hikma');
  const completed = page.waitForResponse(async response => {
    if (!response.url().includes('/api/tasks/') || ![200, 202].includes(response.status())) return false;
    const task = await response.json().catch(() => null);
    return task?.status && !['running', 'pending'].includes(task.status);
  }, { timeout: 60000 });
  await page.getByRole('button', { name: 'Continue search', exact: true }).click();
  const task = await (await completed).json();
  if (task.status !== 'completed') throw new Error(JSON.stringify({ status: task.status, query: task.query, clarification: task.clarification }));
  if (task.report.period_end_year !== 2022 || !task.report.company_name.toLowerCase().includes('hikma')) throw new Error('Original year/company was lost');
  await writeFile('.local/accuracy-live-clarification.json', JSON.stringify({ mocked: false, original_query: '2022 annual report', answer: 'Hikma', visible_controls: choices, task }, null, 2));
  await page.screenshot({ path: '.local/accuracy-live-clarification.png', fullPage: true });
  console.log(JSON.stringify({ status: task.status, cache_hit: task.cache_hit, resumed_query: task.query }));
} finally { await browser.close(); }
