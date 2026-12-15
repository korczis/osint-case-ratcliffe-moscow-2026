// The coverage gate of the browser code: after the run, the V8 block coverage of assets/app.js
// from every test is merged, and every line of site/src/app.js that holds code must have run.
// Exempt, listed on every run: site/kit/*.mjs (vendored unchanged from the site-kit skill, whose
// own suite covers 100 % of its lines; here every build runs them on the real site).
import fs from 'node:fs';
import path from 'node:path';
import { COVERAGE } from './fixtures.mjs';

const SOURCE = path.resolve(import.meta.dirname, '../src/app.js');
export const EXEMPT = [
  ['site/kit/*.mjs', 'vendored unchanged from the site-kit skill (100 % line coverage in its own suite); run by every build'],
];

/** Per character of `source`: did it run in any entry? The innermost range decides. */
export function covered(source, entries) {
  const ran = new Uint8Array(source.length);
  for (const entry of entries) {
    const count = new Int32Array(source.length).fill(-1);
    const ranges = entry.functions.flatMap((f) => f.ranges)
      .sort((a, b) => (b.endOffset - b.startOffset) - (a.endOffset - a.startOffset));
    for (const r of ranges) count.fill(r.count, r.startOffset, Math.min(r.endOffset, source.length));
    for (let i = 0; i < source.length; i++) if (count[i] > 0) ran[i] = 1;
  }
  return ran;
}

/** The 1-based numbers of the lines with code of which some character never ran. */
export function uncovered(source, ran) {
  const out = [];
  let offset = 0;
  source.split('\n').forEach((line, i) => {
    const code = line.replace(/\/\/.*$/, '');
    const missed = [...code].some((c, j) => c.trim() && !ran[offset + j]);
    if (code.trim() && !/^\s*(\/\*|\*)/.test(line) && missed) out.push(i + 1);
    offset += line.length + 1;
  });
  return out;
}

export default function gate() {
  const files = fs.existsSync(COVERAGE) ? fs.readdirSync(COVERAGE) : [];
  const entries = files.flatMap((f) => JSON.parse(fs.readFileSync(path.join(COVERAGE, f), 'utf8')));
  const source = fs.readFileSync(SOURCE, 'utf8');
  for (const e of entries) {
    if (e.source !== source) throw new Error('coverage: the served assets/app.js is not site/src/app.js; rebuild the site');
  }
  const missed = uncovered(source, covered(source, entries));
  const lines = source.split('\n').filter((l) => l.trim()).length;
  for (const [what, why] of EXEMPT) console.log(`coverage: exempt ${what}: ${why}`);
  if (!entries.length) throw new Error('coverage: no test loaded assets/app.js');
  if (missed.length) throw new Error(`coverage: site/src/app.js lines never run: ${missed.join(', ')}`);
  console.log(`coverage: site/src/app.js, every line with code ran (${lines} lines, ${files.length} test(s))`);
}
