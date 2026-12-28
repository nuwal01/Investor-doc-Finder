// A second temporary Vite process with empty public configuration; no mocked HTTP.
import { spawn } from 'node:child_process';
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { writeFile } from 'node:fs/promises';
const child = spawn(process.execPath, ['node_modules/vite/bin/vite.js', '--host', '127.0.0.1', '--port', '5175', '--strictPort'], {
  cwd: 'web', windowsHide: true, stdio: 'ignore', env: { ...process.env, VITE_SUPABASE_URL: '', VITE_SUPABASE_PUBLISHABLE_KEY: '', VITE_API_URL: '' },
});
const browser = await chromium.launch({ channel: 'chromium', headless: true });
try {
  for (let attempt = 0; attempt < 30; attempt++) {
    if (child.exitCode !== null) throw new Error('Temporary missing-config server did not start.');
    try { if ((await fetch('http://127.0.0.1:5175/')).ok) break; } catch { /* Wait for actual server. */ }
    await new Promise(resolve => setTimeout(resolve, 250));
  }
  const page = await browser.newPage();
  let errors = 0;
  page.on('pageerror', () => errors++);
  await page.goto('http://127.0.0.1:5175/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Your next report');
  await expect(page.getByText('Your workspace is ready to connect', { exact: true })).toBeVisible();
  await page.getByRole('banner').getByRole('button', { name: 'Sign in', exact: true }).click();
  await expect(page.getByRole('dialog').getByText('Accounts are not connected yet.', { exact: false })).toBeVisible();
  const evidence = { mocked: false, checked_at: new Date().toISOString(), blank_public_credentials_page_loaded: true, connection_notice_visible: true, account_notice_visible: true, browser_errors: errors };
  await writeFile('.local/unconfigured-browser-evidence.json', JSON.stringify(evidence, null, 2));
  console.log(JSON.stringify(evidence));
  if (errors) process.exitCode = 1;
} finally { await browser.close(); child.kill(); }
