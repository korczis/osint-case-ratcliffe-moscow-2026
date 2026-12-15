// The site in a real browser (Chromium): at 390 px (a phone, touch) and 1280 px, each in the
// light and the dark colour scheme. Run from site/: `yarn test:e2e` after scripts/build-site.sh.
import { defineConfig } from '@playwright/test';
import { BASE } from './fixtures.mjs';

const PORT = Number(process.env.SITE_PORT ?? 4173);
const phone = { viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true };
const desktop = { viewport: { width: 1280, height: 900 } };

export default defineConfig({
  testDir: '.',
  testMatch: '*.spec.mjs',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  workers: process.env.CI ? 2 : 4,
  reporter: [['list']],
  outputDir: '../test-results',
  globalSetup: './coverage-reset.mjs',
  globalTeardown: './coverage.mjs',
  webServer: {
    command: 'node serve.mjs',
    url: `http://127.0.0.1:${PORT}${BASE}`,
    reuseExistingServer: false,
  },
  use: { baseURL: `http://127.0.0.1:${PORT}${BASE}` },
  projects: [
    { name: 'phone-light', use: { ...phone, colorScheme: 'light' } },
    { name: 'phone-dark', use: { ...phone, colorScheme: 'dark' } },
    { name: 'desktop-light', use: { ...desktop, colorScheme: 'light' } },
    { name: 'desktop-dark', use: { ...desktop, colorScheme: 'dark' } },
  ],
});
