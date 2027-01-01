import assert from 'node:assert/strict';
import { mkdtemp, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { build } from 'vite';
import { renderDefinitions, validateBrowserSettings } from './vite.public.ts';

const settings = {
  VITE_CLERK_PUBLISHABLE_KEY: 'pk_test_browser_fixture',
  VITE_API_URL: 'https://api.example.com',
  VITE_SUPABASE_URL: 'https://auth.example.com',
  VITE_SUPABASE_PUBLISHABLE_KEY: 'sb_publishable_browser_fixture',
};
const legacy = role => ['eyJhbGciOiJIUzI1NiJ9', Buffer.from(JSON.stringify({ role })).toString('base64url'), 'fixture'].join('.');

test('normal and fixture settings allow missing configuration and both public key formats', () => {
  validateBrowserSettings({});
  validateBrowserSettings({ VITE_SUPABASE_PUBLISHABLE_KEY: '' });
  for (const key of [settings.VITE_SUPABASE_PUBLISHABLE_KEY, legacy('anon')]) {
    const env = { ...settings, VITE_SUPABASE_PUBLISHABLE_KEY: key };
    validateBrowserSettings(env);
    assert.equal(Object.keys(renderDefinitions(env)).length, 4);
  }
});

test('private, malformed and unexpected credentials are rejected without reproducing values', () => {
  for (const key of ['sb_secret_private_canary', legacy('service_role'), legacy('authenticated'), 'eyJbad.invalid.fixture', 'other-private-canary']) {
    const env = { ...settings, VITE_SUPABASE_PUBLISHABLE_KEY: key };
    for (const check of [validateBrowserSettings, renderDefinitions]) {
      assert.throws(() => check(env), error => !error.message.includes(key));
    }
  }
  assert.throws(() => renderDefinitions({ ...settings, VITE_CLERK_PUBLISHABLE_KEY: 'sk_test_canary' }), /Unsafe browser/);
  assert.throws(() => validateBrowserSettings({ VITE_GROQ_API_KEY: 'private-canary' }), /Unsafe browser/);
});

test('Render refuses missing values and noncanonical or insecure origins', () => {
  for (const name of Object.keys(settings)) assert.throws(() => renderDefinitions({ ...settings, [name]: '' }));
  for (const value of ['http://api.example.com', 'https://127.0.0.1', 'https://[::1]', 'https://localhost',
    'https://local.internal', 'https://bad-.example.com', 'https://api.example.com/api', 'https://api.example.com/',
    'https://user:pw@api.example.com', 'https://api.example.com?q=1', 'https://api.example.com#abc', 'https://api.example.com:0']) {
    for (const name of ['VITE_API_URL', 'VITE_SUPABASE_URL']) {
      assert.throws(() => renderDefinitions({ ...settings, [name]: value }), /Render requires/);
    }
  }
});

test('the actual Vite build rejects an unsafe local key and isolates Render from files and extra env', async t => {
  const root = await mkdtemp(join(tmpdir(), 'idf-vite-config-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  await writeFile(join(root, '.env'), 'VITE_SUPABASE_PUBLISHABLE_KEY=sb_secret_file_canary\nVITE_FILE_CANARY=unexpected_file_value\n');
  await writeFile(join(root, 'index.html'), '<script type="module" src="/entry.js"></script>');
  await writeFile(join(root, 'entry.js'), 'console.log(import.meta.env.VITE_CLERK_PUBLISHABLE_KEY, import.meta.env, import.meta.env.VITE_API_URL, import.meta.env.VITE_SUPABASE_URL, import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY)');
  const env = { ...settings, VITE_EXTRA_CANARY: 'unexpected_process_value' };
  const previous = Object.fromEntries(Object.keys(env).map(key => [key, process.env[key]]));
  t.after(() => {
    for (const [key, value] of Object.entries(previous)) {
      if (value === undefined) delete process.env[key];
      else process.env[key] = value;
    }
  });
  const compile = config => build({
    root, configFile: join(import.meta.dirname, config), logLevel: 'silent',
    build: { write: false, minify: false },
  });
  delete process.env.VITE_SUPABASE_PUBLISHABLE_KEY;
  await assert.rejects(compile('vite.config.ts'), /Unsafe browser/);
  await assert.rejects(compile('vite.render.config.ts'), /Render requires/);
  Object.assign(process.env, env);
  const result = await compile('vite.render.config.ts');
  const code = [result].flat().flatMap(bundle => bundle.output.map(asset => asset.code ?? '')).join('');
  for (const value of Object.values(settings)) assert.ok(code.includes(value));
  assert.doesNotMatch(code, /unexpected_process_value|unexpected_file_value|sb_secret_file_canary|VITE_EXTRA_CANARY|VITE_FILE_CANARY/);
});

test('personal owner gate accepts a UUID without organization context and fails closed on missing RPC', async () => {
  const { verifiedOwner, ownerAccessError } = await import('./src/ownerAccess.ts');
  assert.equal(verifiedOwner('35ae6356-3278-48cc-b11a-a39b45891db5'), true);
  for (const invalid of [null, '', 'user_personal', 'org_demo']) assert.equal(verifiedOwner(invalid), false);
  assert.match(ownerAccessError('PGRST202'), /ownership function is missing/);
  assert.match(ownerAccessError('PGRST301'), /rejected this session/);
});
