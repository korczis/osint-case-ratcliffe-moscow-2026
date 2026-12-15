// The case site in a real browser, in each project of playwright.config.mjs (390 px and 1280 px,
// light and dark). The pages come from the built sitemap.xml, never from a typed list.
import fs from 'node:fs';
import path from 'node:path';
import AxeBuilder from '@axe-core/playwright';
import { BASE, SITE, expect, test } from './fixtures.mjs';

const BUILT = path.resolve(import.meta.dirname, '../../_site');
const sitemap = fs.readFileSync(path.join(BUILT, 'sitemap.xml'), 'utf8');
const routes = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((m) => m[1].slice(SITE.length));

/** The shape of a route: `kj/kj1.html` is `kj/*`, `kj/` and `report.html` are themselves. */
const shape = (route) => (/\/[^/]+$/.test(route) ? route.replace(/[^/]+$/, '*') : route);
const sample = [...new Map(routes.map((r) => [shape(r), r])).values()];

const phone = (info) => info.project.name.startsWith('phone');
const dark = (info) => info.project.name.endsWith('dark');

test('the sitemap lists the landing, a catalogue per kind and an entity page of each kind', () => {
  expect(routes[0]).toBe('');
  for (const kind of ['kj', 'hy', 'ind', 'tl', 'src']) {
    expect(routes).toContain(`${kind}/`);
    expect(routes.some((r) => r.startsWith(`${kind}/`) && r.endsWith('.html'))).toBe(true);
  }
  expect(routes).toEqual(expect.arrayContaining(['report.html', 'findings.html',
    'brief/brief-en.html', 'brief/brief-cs.html']));
});

for (const route of routes) {
  test(`/${route} loads with its shell, SEO tags and no sideways scroll`, async ({ page }, info) => {
    const res = await page.goto(route);
    expect(res.status()).toBe(200);
    await page.waitForFunction(() => window.Alpine && typeof window.initFlowbite === 'function');
    await expect(page.locator('h1')).toHaveCount(1);
    await expect(page.locator('link[rel=canonical]')).toHaveAttribute('href', SITE + route);
    await expect(page.locator('meta[property="og:image"]')).toHaveCount(1);
    await expect(page.locator('html')).toHaveClass(dark(info) ? /\bdark\b/ : /^(?!.*\bdark\b)/);
    const types = await page.$$eval('script[type="application/ld+json"]',
      (els) => els.flatMap((el) => [JSON.parse(el.textContent)].flat())
        .flatMap((n) => n['@graph'] ?? [n]).map((n) => n['@type']));
    if (route) expect(types).toContain('BreadcrumbList');
    else expect(types).toContain('WebSite');
    await expect(page.locator('footer ul')).toHaveCount(3);
    const { scroll, client } = await page.evaluate(() => ({
      scroll: document.documentElement.scrollWidth, client: document.documentElement.clientWidth,
    }));
    expect(scroll).toBeLessThanOrEqual(client);
  });
}

for (const route of sample) {
  test(`/${route}: WCAG 2.2 AA, 44 px targets and a 16 px base on a phone`, async ({ page }, info) => {
    await page.goto(route);
    await page.waitForFunction(() => window.Alpine);
    const axe = await new AxeBuilder({ page })
      .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']).analyze();
    expect(axe.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target).join(' | ')}`)).toEqual([]);
    if (!phone(info)) return; // tap targets and the base size are judged on a phone
    const small = await page.evaluate(() => {
      const shown = (el) => {
        const r = el.getBoundingClientRect();
        const s = getComputedStyle(el);
        return r.width > 1 && r.height > 1 && s.visibility !== 'hidden' && !el.closest('.sr-only');
      };
      const block = (el) => {
        let p = el.parentElement;
        while (p && getComputedStyle(p).display.startsWith('inline')) p = p.parentElement;
        return p;
      };
      return [...document.querySelectorAll('a[href], button, input')].filter(shown).filter((el) => {
        const r = el.getBoundingClientRect();
        if (r.width >= 43.5 && r.height >= 43.5) return false;
        // a link inside a sentence is exempt (WCAG 2.5.5 inline exception)
        const inline = el.tagName === 'A' && getComputedStyle(el).display === 'inline';
        const text = (n) => n.textContent.replace(/\s+/g, ' ').trim().length;
        return !(inline && text(block(el)) > text(el) + 3);
      }).map((el) => `${el.tagName} "${el.textContent.trim().slice(0, 30)}"`);
    });
    expect(small).toEqual([]);
    expect(await page.evaluate(() => parseFloat(getComputedStyle(document.body).fontSize))).toBe(16);
  });
}

test('the navbar collapses behind its button on a phone and shows every link on a desktop', async ({ page }, info) => {
  await page.goto('kj/');
  await page.waitForFunction(() => typeof window.initFlowbite === 'function');
  const button = page.locator('[data-collapse-toggle="site-menu"]');
  const menu = page.locator('#site-menu');
  await expect(menu.locator('a[aria-current=page]')).toHaveText('Judgments');
  if (!phone(info)) {
    await expect(button).toBeHidden();
    await expect(menu.getByRole('link')).toHaveCount(7);
    for (const link of await menu.getByRole('link').all()) await expect(link).toBeVisible();
    return;
  }
  await expect(button).toBeVisible();
  await expect(menu).toBeHidden();
  await button.click();
  await expect(menu).toBeVisible();
  await expect(button).toHaveAttribute('aria-expanded', 'true');
  await menu.getByRole('link', { name: 'Hypotheses' }).click();
  await expect(page).toHaveURL(/\/hy\/$/);
  await expect(page.locator('h1')).toHaveText('Competing hypotheses');
  await page.locator('[data-collapse-toggle="site-menu"]').click();
  await expect(menu).toBeVisible();
  await page.locator('[data-collapse-toggle="site-menu"]').click();
  await expect(menu).toBeHidden();
});

test('the theme toggle flips dark mode, remembers it and keeps it after a reload', async ({ page }, info) => {
  await page.goto('');
  await page.waitForFunction(() => window.Alpine);
  const html = page.locator('html');
  const toggle = page.locator('#theme-toggle');
  const start = dark(info);
  await expect(toggle).toHaveAttribute('aria-pressed', String(start));
  for (const want of [!start, start]) {
    await toggle.click();
    await expect(html).toHaveClass(want ? /\bdark\b/ : /^(?!.*\bdark\b)/);
    await expect(toggle).toHaveAttribute('aria-pressed', String(want));
    expect(await page.evaluate(() => localStorage.getItem('color-theme'))).toBe(want ? 'dark' : 'light');
    await page.reload();
    await page.waitForFunction(() => window.Alpine);
    await expect(html).toHaveClass(want ? /\bdark\b/ : /^(?!.*\bdark\b)/);
  }
  // after a reload the store starts from the remembered choice and still flips it
  await expect(toggle).toHaveAttribute('aria-pressed', String(start));
  await toggle.click();
  await expect(html).toHaveClass(!start ? /\bdark\b/ : /^(?!.*\bdark\b)/);
});

test('the findings filter narrows the list, lives in the address and survives a reload', async ({ page }) => {
  await page.goto('findings.html');
  await page.waitForFunction(() => window.Alpine);
  const rows = page.locator('[data-filter-item]');
  const total = await rows.count();
  const count = page.locator('[aria-live=polite] [x-text=shown]');
  await expect(count).toHaveText(String(total));
  await page.getByLabel('Filter the findings').fill('gdelt');
  await expect(page).toHaveURL(/[?&]q=gdelt/);
  const shown = rows.filter({ visible: true });
  const n = await shown.count();
  expect(n).toBeGreaterThan(0);
  expect(n).toBeLessThan(total);
  await expect(count).toHaveText(String(n));
  for (const text of await shown.allTextContents()) expect(text.toLowerCase()).toContain('gdelt');
  await page.reload();
  await page.waitForFunction(() => window.Alpine);
  await expect(page.getByLabel('Filter the findings')).toHaveValue('gdelt');
  await expect(count).toHaveText(String(n));
  await page.getByLabel('Filter the findings').fill('');
  await expect(count).toHaveText(String(total));
  await expect(page).not.toHaveURL(/[?&]q=/);
});

test('a catalogue filters its rows by ID', async ({ page }) => {
  await page.goto('kj/?q=KJ2');
  await page.waitForFunction(() => window.Alpine);
  await expect(page.getByLabel('Filter the key judgments')).toHaveValue('KJ2');
  await expect(page.locator('[data-filter-item]').filter({ visible: true })).toHaveCount(1);
  await page.locator('[data-filter-item]').filter({ visible: true }).getByRole('link').click();
  await expect(page.locator('h1')).toHaveText('KJ2 — key judgment');
  await expect(page.getByRole('navigation', { name: 'Breadcrumb' }).getByRole('link', { name: 'Key judgments' })).toHaveAttribute('href', '../kj/');
});

test.describe('a missing page', () => {
  test.use({ expectedErrors: [/status of 404/] });
  test('answers 404 with the site\'s own page, which links home', async ({ page }) => {
    const res = await page.goto('kj/no-such-judgment.html');
    expect(res.status()).toBe(404);
    await expect(page.locator('h1')).toHaveText('This page does not exist');
    await expect(page.getByRole('link', { name: 'Back to the case' })).toHaveAttribute('href', BASE);
    await expect(page.locator('meta[name=robots]')).toHaveAttribute('content', /noindex/);
    await page.waitForFunction(() => window.Alpine && typeof window.initFlowbite === 'function');
  });
});

test('robots.txt, llms.txt and revision.txt describe the build', async ({ request }, info) => {
  test.skip(info.project.name !== 'desktop-light', 'site files are checked once');
  const text = async (p) => (await request.get(p)).text();
  expect(await text('robots.txt')).toContain(`Sitemap: ${SITE}sitemap.xml`);
  const llms = await text('llms.txt');
  for (const route of ['report.html', 'findings.html', 'kj/']) expect(llms).toContain(SITE + route);
  expect((await text('revision.txt')).trim()).toMatch(/^[0-9a-f]{40}$/);
});
