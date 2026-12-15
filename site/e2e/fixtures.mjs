// The page every test gets: console errors and uncaught page errors fail the test (unless the
// test declares the one it expects), and the browser's V8 coverage of assets/app.js is written
// to test-results/coverage/ for the coverage gate (coverage.mjs) to merge after the run.
import fs from 'node:fs';
import path from 'node:path';
import { test as base, expect } from '@playwright/test';

export const COVERAGE = path.resolve(import.meta.dirname, '../test-results/coverage');
// The production URL and its path, from the config the build's SEO step reads.
export const SITE = JSON.parse(fs.readFileSync(path.resolve(import.meta.dirname, '../site-kit.json'), 'utf8')).site;
export const BASE = new URL(SITE).pathname;
export { expect };

export const test = base.extend({
  expectedErrors: [[], { option: true }],
  page: async ({ page, expectedErrors }, use, info) => {
    const errors = [];
    page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()); });
    page.on('pageerror', (e) => errors.push(String(e)));
    await page.coverage.startJSCoverage({ resetOnNavigation: false });
    await use(page);
    const app = (await page.coverage.stopJSCoverage()).filter((e) => e.url.endsWith('/assets/app.js'));
    if (app.length) {
      fs.mkdirSync(COVERAGE, { recursive: true });
      fs.writeFileSync(path.join(COVERAGE, `${info.testId}-${info.retry}.json`), JSON.stringify(app));
    }
    expect(errors.filter((t) => !expectedErrors.some((re) => re.test(t))), 'console errors').toEqual([]);
  },
});
