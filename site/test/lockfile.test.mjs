// Every package this public repository installs resolves from a public registry. A machine-local
// npm mirror would write its private host into site/yarn.lock; this test refuses any `resolved`
// URL outside the public registries, and never prints the URL itself (a CI log is public too).
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { test } from 'node:test';

const LOCK = path.resolve(import.meta.dirname, '../yarn.lock');
const PUBLIC = /^https:\/\/registry\.(yarnpkg\.com|npmjs\.org)\//;

export function foreignResolved(text) {
  return [...text.matchAll(/^\s*resolved "([^"]+)"/gm)].map((m) => m[1]).filter((u) => !PUBLIC.test(u));
}

test('a lockfile entry on a private host is refused', () => {
  const planted = 'alpinejs@3:\n  resolved "https://npm-mirror.example.invalid/alpinejs/-/a.tgz#00"\n';
  assert.equal(foreignResolved(planted).length, 1);
  assert.deepEqual(foreignResolved('  resolved "https://registry.yarnpkg.com/a/-/a.tgz#00"\n'), []);
});

test('site/yarn.lock resolves every package from a public registry', () => {
  const text = fs.readFileSync(LOCK, 'utf8');
  assert.ok(/^\s*resolved "/m.test(text), 'the lockfile has resolved entries');
  const foreign = foreignResolved(text);
  assert.equal(foreign.length, 0, `${foreign.length} entries resolve outside the public registries`);
});
