# Case tooling — run `just` for the list.
default:
    @just --list

status:        # one-screen case status from data.json
    scripts/status.sh

gdelt *ARGS:   # GDELT DOC 2.0 sweep (query/window from case.yaml)
    scripts/gdelt-sweep.sh {{ARGS}}

wayback URL *ARGS:   # snapshots of one URL
    scripts/wayback-cdx.sh {{URL}} {{ARGS}}

watch *ARGS:   # snapshots of all case.yaml watch_urls
    scripts/wayback-watch.sh {{ARGS}}

section:       # scaffold next §8.N + changelog line in report.md
    scripts/new-section.sh

pdf:           # render report/pdf/*.html -> PDF
    scripts/render-pdf.sh

check:         # gate: json valid, EN/CS parity, forbidden terms, changelog/section parity
    scripts/check.sh

site:          # build _site/ (pages, stylesheet, SEO files) and run its link gate
    scripts/build-site.sh

test:          # the site's tests: lockfile registry check, then Playwright (390/1280 px, light/dark, axe AA)
    yarn --cwd site --silent test:unit
    yarn --cwd site --silent test:e2e

serve:         # preview _site/ as GitHub Pages serves it, under the production path
    @echo "http://127.0.0.1:4173$(jq -r '.site | sub("^https://[^/]+"; "")' site/site-kit.json)"
    node site/e2e/serve.mjs

open:          # open case folder in Finder
    open .
