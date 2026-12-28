import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests', fullyParallel: false, workers: 1, retries: 0,
  timeout: 30_000, use: { baseURL: 'http://127.0.0.1:4173', trace: 'retain-on-failure', channel: 'chromium' },
  projects: [{ name: 'desktop', use: { ...devices['Desktop Chrome'] } },
    { name: 'mobile', use: { ...devices['Pixel 7'] } }],
  globalSetup: './tests/start-fixture.ts',
});
