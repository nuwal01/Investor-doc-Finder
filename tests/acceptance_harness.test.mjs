// Local fixture-server lifecycle regressions; no hosted requests or real accounts.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:net';
import { spawn } from 'node:child_process';
import { resolve } from 'node:path';

async function listener(port) {
  const server = createServer();
  await new Promise((ok, fail) => { server.once('error', fail); server.listen(port, '127.0.0.1', ok); });
  return server;
}
async function close(server) { await new Promise(ok => server.close(ok)); }
async function available(port) { await close(await listener(port)); }

async function failingHarness() {
  const child = spawn(process.execPath, ['scripts/check_batch4_frontend.mjs'], {
    cwd: resolve('.'), windowsHide: true,
    env: { ...process.env, PLAYWRIGHT_BROWSERS_PATH: resolve('.local/intentionally-missing-test-browser') },
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  let output = '';
  child.stdout.on('data', bytes => { output = (output + bytes).slice(-32000); });
  child.stderr.on('data', bytes => { output = (output + bytes).slice(-32000); });
  const code = await new Promise((ok, fail) => {
    const timer = setTimeout(() => { child.kill(); fail(new Error('Fixture harness did not exit within 30 seconds')); }, 30000);
    child.once('error', error => { clearTimeout(timer); fail(error); });
    child.once('exit', status => { clearTimeout(timer); ok(status); });
  });
  assert.notEqual(code, 0, 'The injected startup error must fail the harness');
  return output;
}

test('browser startup failure releases both owned fixture listeners', async () => {
  await available(4175); await available(8015);
  const output = await failingHarness();
  assert.match(output, /Executable doesn't exist/, 'Expected deliberately absent local browser');
  await available(4175); await available(8015);
});

test('occupied fixture API port is refused without contacting the existing listener', async () => {
  await available(4175);
  const server = await listener(8015);
  let connections = 0;
  server.on('connection', socket => { connections += 1; socket.destroy(); });
  try {
    const output = await failingHarness();
    assert.match(output, /EADDRINUSE/);
    assert.equal(connections, 0);
    assert.equal(server.listening, true);
    await available(4175);
  } finally { await close(server); }
});
