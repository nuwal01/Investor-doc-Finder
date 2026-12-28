// Real hosted recovery token + real local UI; no email transport claim.
import { chromium, expect } from '../web/node_modules/@playwright/test/index.mjs';
import { randomBytes } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';
if (process.env.IDF_RUN_LIVE_AUTH !== '1') throw new Error('Set IDF_RUN_LIVE_AUTH=1 for isolated-account recovery verification.');
process.loadEnvFile('.env');
const accounts = JSON.parse(await readFile('.local/live-accounts.json', 'utf8'));
const account = accounts[0];
const origin = 'http://127.0.0.1:5173';
const headers = { apikey: process.env.SUPABASE_SECRET_KEY, 'Content-Type': 'application/json' };
if (!headers.apikey.startsWith('sb_secret_')) headers.Authorization = `Bearer ${headers.apikey}`;
const response = await fetch(`${process.env.SUPABASE_URL}/auth/v1/admin/generate_link`, { method: 'POST', headers, body: JSON.stringify({ type: 'recovery', email: account.email, redirect_to: `${origin}/?auth=recovery` }) });
if (!response.ok) throw new Error(`Recovery link generation failed: HTTP ${response.status}; response hidden.`);
const generated = await response.json();
const link = new URL(generated.action_link);
const redirect = new URL(link.searchParams.get('redirect_to'));
const evidence = { checked_at: new Date().toISOString(), mocked: false, token_source: 'hosted admin-generated recovery link', email_delivery_verified: false, configured_redirect_origin: redirect.origin, local_redirect_allowed: redirect.origin === origin, recovery_update_passed: false };
if (redirect.origin === origin) {
  const browser = await chromium.launch({ channel: 'chromium', headless: true });
  try {
    const page = await browser.newPage();
    // Never print URLs or browser diagnostics here: the link includes a live token.
    await page.goto(link.toString());
    const dialog = page.getByRole('dialog');
    await expect(dialog.getByRole('heading', { name: 'Choose a new password.' })).toBeVisible({ timeout: 30000 });
    const nextPassword = `${randomBytes(24).toString('base64url')}aA1!`;
    await dialog.getByLabel('New password').fill(nextPassword);
    const updated = page.waitForResponse(r => r.url().includes('/auth/v1/user') && r.request().method() === 'PUT');
    await dialog.getByRole('button', { name: 'Update password', exact: true }).click();
    if ((await updated).status() !== 200) throw new Error('Recovery password update was rejected.');
    account.password = nextPassword;
    await writeFile('.local/live-accounts.json', JSON.stringify(accounts, null, 2));
    await expect(dialog.getByText('Your password has been updated.', { exact: false })).toBeVisible();
    const login = await fetch(`${process.env.SUPABASE_URL}/auth/v1/token?grant_type=password`, { method: 'POST', headers: { apikey: process.env.SUPABASE_PUBLISHABLE_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify({ email: account.email, password: account.password }) });
    evidence.recovery_update_passed = login.status === 200;
    const session = await login.json();
    if (session.access_token) await fetch(`${process.env.SUPABASE_URL}/auth/v1/logout?scope=global`, { method: 'POST', headers: { apikey: process.env.SUPABASE_PUBLISHABLE_KEY, Authorization: `Bearer ${session.access_token}` } });
  } catch { evidence.failure = 'Recovery callback or password update failed; credentials and token details withheld.'; }
  finally { await browser.close(); }
} else {
  evidence.blocker = 'Hosted Auth redirect allowlist does not include the local IDF origin. Configure the dedicated project URL settings.';
}
await writeFile('.local/live-recovery-evidence.json', JSON.stringify(evidence, null, 2));
console.log(JSON.stringify(evidence));
