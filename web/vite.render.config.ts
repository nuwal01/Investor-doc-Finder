import { defineConfig } from 'vite';
import config from './vite.config.ts';
import { renderDefinitions } from './vite.public.ts';

// Do not read local env files or Vite's automatic VITE_* process environment.
export default defineConfig({
  ...config,
  envDir: false,
  envPrefix: [],
  define: renderDefinitions(process.env),
});
