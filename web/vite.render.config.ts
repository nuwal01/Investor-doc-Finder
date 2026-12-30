import { defineConfig } from 'vite';
import config from './vite.config.ts';
import { renderDefinitions } from './vite.public.ts';

// Do not read local env files or Vite's automatic VITE_* process environment.
export default defineConfig({
  ...config,
  envDir: false,
  envPrefix: [],
  define: renderDefinitions(process.env),
  plugins: [
    ...(config.plugins ?? []),
    {
      name: 'idf-production-auth-origin',
      enforce: 'pre',
      transform(code, id) {
        // The SDK also ships a standalone Auth client with a local development default.
        if (id.replaceAll('\\', '/').includes('/@supabase/auth-js/') && code.includes('http://localhost:9999')) {
          return code.replaceAll('http://localhost:9999', process.env.VITE_SUPABASE_URL + '/auth/v1');
        }
      },
    },
  ],
});
