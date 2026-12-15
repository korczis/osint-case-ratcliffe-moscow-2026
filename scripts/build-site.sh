#!/usr/bin/env bash
# Build _site/ for GitHub Pages: the landing, the full report, the briefs, one page per judgment,
# hypothesis, indicator, timeline event, source and finding plus a catalogue per kind (Python
# generators on the shell scripts/site_layout.py), the PDFs and the raw data; then the
# stylesheet (Tailwind v4 + Flowbite 4), self-hosted Flowbite JS and Alpine (site/yarn.lock),
# the SEO step (canonical, OpenGraph cards, JSON-LD, sitemap.xml, robots.txt, llms.txt, 404.html)
# and the link gate, which fails the build on a broken link, a missing tag or an orphan page.
# PYTHON overrides the interpreter (CI runs the generators under coverage this way).
set -euo pipefail
cd "$(dirname "$0")/.."
OUT=_site; rm -rf "$OUT"; mkdir -p "$OUT/pdf" "$OUT/assets"
PYTHON=${PYTHON:-python3}
REV=${GITHUB_SHA:-$(git rev-parse HEAD)}
cp report/pdf/report-en.pdf report/pdf/report-cs.pdf "$OUT/pdf/" 2>/dev/null || echo "warn: PDFs missing (run 'just pdf')"
cp report.md data.json case.yaml "$OUT/"
$PYTHON scripts/gen-index.py "$OUT"
$PYTHON scripts/gen-detail-pages.py "$OUT"
$PYTHON scripts/gen-briefs.py "$OUT"
[ -d site/node_modules ] || yarn --cwd site install --frozen-lockfile --non-interactive
cp site/node_modules/flowbite/dist/flowbite.min.js "$OUT/assets/flowbite.min.js"
cp site/node_modules/alpinejs/dist/module.esm.js "$OUT/assets/alpine.esm.js"
cp site/src/app.js "$OUT/assets/app.js"
yarn --cwd site --silent css
printf '%s\n' "$REV" > "$OUT/revision.txt"
node site/kit/seo.mjs "$OUT" --config site/site-kit.json --commit "$REV" | tail -1
node site/kit/links.mjs "$OUT" --config site/site-kit.json
touch "$OUT/.nojekyll"; echo "site built in $OUT/ ($REV)"
