import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { validateBrowserSettings } from './vite.public.ts';

export default defineConfig({
  plugins: [react(), {
    name: 'idf-public-settings',
    configResolved(config) { validateBrowserSettings(config.env); },
  }],
  server: {
    host: '127.0.0.1',
    port: 5173,
    strictPort: true,
    proxy: { '/api': 'http://127.0.0.1:8000' },
  },
});
