import { readFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
process.loadEnvFile('.env');
const [account] = JSON.parse(await readFile('.local/live-accounts.json', 'utf8'));
const task = JSON.parse(await readFile('.local/live-discovery.json', 'utf8'));
const auth = await fetch(`${process.env.SUPABASE_URL}/auth/v1/token?grant_type=password`, { method: 'POST', headers: { apikey: process.env.SUPABASE_PUBLISHABLE_KEY, 'Content-Type': 'application/json' }, body: JSON.stringify({ email: account.email, password: account.password }) });
if (!auth.ok) throw new Error('Test account login failed; response hidden.');
const session = await auth.json();
for (const port of [8000, 5173]) {
  const response = await fetch(`http://127.0.0.1:${port}/api/reports/${task.report.id}/pdf?download=false`, { headers: { Authorization: `Bearer ${session.access_token}` } });
  const bytes = Buffer.from(await response.arrayBuffer());
  const sha256 = createHash('sha256').update(bytes).digest('hex');
  console.log(JSON.stringify({ port, status: response.status, content_type: response.headers.get('content-type'), bytes: bytes.length, signature: bytes.subarray(0,5).toString(), sha256, matches_verified: sha256 === task.report.sha256 }));
}
await fetch(`${process.env.SUPABASE_URL}/auth/v1/logout?scope=local`, { method: 'POST', headers: { apikey: process.env.SUPABASE_PUBLISHABLE_KEY, Authorization: `Bearer ${session.access_token}` } });
