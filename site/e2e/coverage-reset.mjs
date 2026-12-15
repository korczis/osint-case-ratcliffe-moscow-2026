// Before the run: no coverage from an earlier run may count for this one.
import fs from 'node:fs';
import { COVERAGE } from './fixtures.mjs';

export default function reset() {
  fs.rmSync(COVERAGE, { recursive: true, force: true });
}
