// Every browser HTTP request is fulfilled by Python's DNS-pinned SafeFetcher.
import { createInterface } from 'node:readline';
import { channel } from 'node:diagnostics_channel';
const bootstrapMs = process.uptime() * 1000;
let diagnosticEnabled = false;
function event(stage, status, elapsedMs = 0, processInfo) {
  if (diagnosticEnabled) process.stdout.write(JSON.stringify({ kind: 'diagnostic',
    stage, status, elapsed_ms: elapsedMs, pid: process.pid, ...processInfo }) + '\n');
}
async function measured(stage, action) {
  const start = performance.now();
  event(stage, 'started');
  try {
    const result = await action();
    event(stage, 'ok', performance.now() - start);
    return result;
  } catch (error) {
    event(stage, error?.name === 'TimeoutError' ? 'timeout' : 'failed', performance.now() - start);
    throw error;
  }
}
const input = createInterface({ input: process.stdin });
const pending = new Map();
let resolveConfig;
let browser;
let context;
let closing;
let closeRequested = false;
function closeBrowser() {
  closeRequested = true;
  for (const resolve of pending.values()) resolve({ error: true });
  pending.clear();
  // A close received during launch is honored immediately after launch resolves.
  if (!browser) return Promise.resolve();
  closing ??= (async () => {
    try { await measured('context_close', () => context?.close()); }
    finally { await measured('browser_close', () => browser.close()); }
  })();
  return closing;
}
const configPromise = new Promise(resolve => { resolveConfig = resolve; });
input.on('line', line => {
  const message = JSON.parse(line);
  if (message.kind === 'config') resolveConfig(message);
  else if (message.kind === 'close') void closeBrowser().catch(() => {});
  else { pending.get(message.id)?.(message); pending.delete(message.id); }
});
const config = await configPromise;
diagnosticEnabled = config.diagnostics === true;
event('node_bootstrap', 'ok', bootstrapMs);
let html;
try {
  const { chromium } = await measured('playwright_import', () => import('../web/node_modules/@playwright/test/index.mjs'));
  const executable = await measured('executable_discovery', () => chromium.executablePath());
  if (diagnosticEnabled) {
    // One browser per Node worker. Observe its OS spawn separately from the
    // Playwright handshake. Never serialize spawn options, arguments or stderr.
    const spawned = channel('tracing:child_process.spawn:start');
    const observe = ({ process: child }) => {
      if (child.spawnfile !== executable) return;
      spawned.unsubscribe(observe);
      event('chromium_spawn_attempt', 'started');
      child.once('error', () => event('chromium_child_error', 'failed'));
      child.once('spawn', () => {
        const info = { browser_pid: child.pid };
        event('chromium_spawn', 'ok', 0, info);
        const started = performance.now();
        child.once('exit', code => event('chromium_exit', code === 0 ? 'ok' : 'failed',
          performance.now() - started, { ...info, exit_code: code }));
      });
    };
    spawned.subscribe(observe);
  }
  browser = await measured('chromium_launch', () => chromium.launch({ channel: 'chromium', headless: true,
  chromiumSandbox: process.platform === 'linux',
  args: ['--disable-background-networking', '--disable-quic', '--renderer-process-limit=2', '--js-flags=--max-old-space-size=128'] }));
  if (closeRequested) throw new Error('Browser request cancelled during startup');
  context = await measured('context_create', () => browser.newContext({ serviceWorkers: 'block', acceptDownloads: false }));
  if (closeRequested) throw new Error('Browser request cancelled during context creation');
  const brokerStart = performance.now();
  event('broker_initialize', 'started');
  await context.routeWebSocket('**/*', route => route.close());
  let sequence = 0;
  await context.route('**/*', async route => {
    const request = route.request();
    if (request.method() !== 'GET' || !['document', 'script', 'fetch', 'xhr'].includes(request.resourceType()) ||
        request.frame().parentFrame()) return route.abort();
    const id = ++sequence;
    if (id > 40) return route.abort();
    const answer = new Promise(resolve => pending.set(id, resolve));
    process.stdout.write(JSON.stringify({ kind: 'fetch', id, url: request.url() }) + '\n');
    const response = await answer;
    if (response.error) return route.abort();
    await route.fulfill({ status: 200, contentType: response.mime, body: Buffer.from(response.body, 'base64') });
  });
  event('broker_initialize', 'ok', performance.now() - brokerStart);
  const page = await measured('page_create', () => context.newPage());
  await measured('first_operation', () => page.goto(config.url, { waitUntil: 'domcontentloaded', timeout: 18000 }));
  await page.waitForLoadState('networkidle', { timeout: 6000 }).catch(() => {});
  await page.waitForFunction(() => [...document.querySelectorAll('a[href], [onclick]')].some(element =>
    /annual|report|registration/i.test(element.textContent ?? '') &&
    (element.hasAttribute('onclick') || /\.pdf|download/i.test(element.getAttribute('href') ?? ''))),
    null, { timeout: 10000 }).catch(() => {});
  // Expose document destinations hidden behind read-only download buttons as ordinary links.
  // Intercept popups instead of navigating to them; Python verifies every eventual destination.
  await page.evaluate(() => {
    let active;
    window.open = address => {
      if (active && typeof address === 'string') {
        const target = new URL(address, location.href);
        const file = target.searchParams.get('file') ?? target.searchParams.get('url');
        const anchor = active.tagName === 'A' ? active : document.createElement('a');
        anchor.setAttribute('href', file && /^https?:/.test(file) ? file : target.href);
        anchor.setAttribute('type', 'application/pdf');
        if (anchor !== active) { anchor.textContent = active.textContent; active.replaceWith(anchor); }
      }
      return null;
    };
    const anchors = [...document.querySelectorAll('[onclick]')]
      .filter(anchor => /annual|report|registration/i.test(anchor.textContent ?? '')).slice(0, 20);
    for (const anchor of anchors) { active = anchor; anchor.click(); }
    active = null;
  });
  html = await page.content();
  if (Buffer.byteLength(html) > config.maxBytes) throw new Error('Rendered page size limit');
} finally {
  try { await closeBrowser(); }
  finally { input.close(); process.stdin.destroy(); }
}
// The parent may release capacity/delete the owned directory after this message.
// Never advertise success while Playwright is still closing the profile.
process.stdout.write(JSON.stringify({ kind: 'result', html }) + '\n');
