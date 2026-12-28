import { fileURLToPath } from 'node:url';
import { createServer } from 'vite';

// The runner owns the listener directly, including when setup fails to bind.
export default async function startFixture() {
  const root = fileURLToPath(new URL('../', import.meta.url));
  const server = await createServer({
    root,
    configFile: fileURLToPath(new URL('../vite.acceptance.config.ts', import.meta.url)),
    define: {
      'import.meta.env.VITE_SUPABASE_URL': JSON.stringify('https://idf-fixture.supabase.co'),
      'import.meta.env.VITE_SUPABASE_PUBLISHABLE_KEY': JSON.stringify('sb_publishable_browser_fixture'),
      'import.meta.env.VITE_API_URL': JSON.stringify(''),
    },
    server: { host: '127.0.0.1', port: 4173, strictPort: true },
  });
  try {
    await server.listen();
  } catch (error) {
    await server.close();
    throw error;
  }
  return () => server.close();
}
