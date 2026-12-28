// Exercise the built application through Vite preview and the real local API.
// No auth credentials, search providers, route mocks, or external mutations.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { mkdir, writeFile } from 'node:fs/promises';

await mkdir('.local', { recursive: true });
const baseUrl = 'http://127.0.0.1:4173';
const browser = await chromium.launch({ channel: 'chromium', headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
const errors = [];
const assets = [];
page.on('pageerror', error => errors.push(error.message));
page.on('response', response => {
  const url = new URL(response.url());
  if (url.origin === baseUrl && url.pathname.startsWith('/assets/')) {
    assets.push({ path: url.pathname, status: response.status() });
  }
});

try {
  const healthResponse = page.waitForResponse(response =>
    response.url().endsWith('/api/health') && response.status() === 200
  );
  const response = await page.goto(baseUrl);
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Your next report');
  const health = await (await healthResponse).json();
  const protectedStatus = await page.evaluate(async () => (await fetch('/api/history')).status);
  const evidence = {
    checked_at: new Date().toISOString(),
    production_dist: true,
    mocked: false,
    url: baseUrl,
    page_status: response.status(),
    react_heading_visible: true,
    bundled_assets: assets,
    api_health_via_browser: health,
    unauthenticated_history_status: protectedStatus,
    browser_page_errors: errors,
    provider_searches: 0,
  };
  await page.screenshot({ path: '.local/final-acceptance-production.png', fullPage: true });
  await writeFile('.local/final-acceptance-production.json', JSON.stringify(evidence, null, 2));
  console.log(JSON.stringify(evidence, null, 2));
  if (
    response.status() !== 200 || protectedStatus !== 401 || errors.length ||
    !assets.some(asset => asset.path.endsWith('.js') && asset.status === 200) ||
    !assets.some(asset => asset.path.endsWith('.css') && asset.status === 200)
  ) process.exitCode = 1;
} finally {
  await browser.close();
}
