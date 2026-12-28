// Actual running services, without route interception or fixture responses.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { mkdir, writeFile } from 'node:fs/promises';

await mkdir('.local', { recursive: true });
const browser = await chromium.launch({ channel: 'chromium', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
let pageErrors = 0;
page.on('pageerror', () => pageErrors++);
try {
  const healthResponse = page.waitForResponse(response => response.url().endsWith('/api/health') && response.status() === 200);
  const response = await page.goto('http://127.0.0.1:5173/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Your next report');
  const health = await (await healthResponse).json();
  const protectedStatus = await page.evaluate(async () => (await fetch('/api/history')).status);
  await page.screenshot({ path: '.local/startup-browser.png', fullPage: true });
  const evidence = { checked_at: new Date().toISOString(), mocked: false, page_status: response.status(), react_heading_visible: true, api_health_via_browser: health, unauthenticated_history_status: protectedStatus, browser_page_errors: pageErrors };
  await writeFile('.local/startup-evidence.json', JSON.stringify(evidence, null, 2));
  console.log(JSON.stringify(evidence));
  if (pageErrors || protectedStatus !== 401) process.exitCode = 1;
} finally { await browser.close(); }
