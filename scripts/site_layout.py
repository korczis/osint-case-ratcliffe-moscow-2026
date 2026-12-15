"""The page shell of every generated page of the site (Flowbite 4 semantic tokens).

One place owns the head, the Pro marketing navbar (collapses under lg, 44 px targets), the
dark-mode toggle (Alpine store, localStorage 'color-theme'), the breadcrumb with its JSON-LD
BreadcrumbList, the Pro sitemap footer and the self-hosted scripts. The generators
(gen-index.py, gen-detail-pages.py, gen-briefs.py) only fill <main>. Canonical, OpenGraph,
Twitter, the page type's JSON-LD, sitemap.xml, robots.txt, llms.txt and 404.html are added after
the build by site/kit/seo.mjs from site/site-kit.json, the same config this module reads.
"""
import html
import json
import pathlib

e = html.escape
ROOT = pathlib.Path(__file__).resolve().parent.parent
KIT = json.loads((ROOT / 'site' / 'site-kit.json').read_text(encoding='utf-8'))
SITE = KIT['site']
BASE = '/' + SITE.split('/', 3)[3]  # the site's path on its host
NAME = KIT['name']
SHORT = NAME.split(' · ')[0]  # the navbar's name on a phone
# https://<owner>.github.io/<repo>/ is published from https://github.com/<owner>/<repo>
REPO = 'https://github.com/{}/{}'.format(SITE.split('//')[1].split('.')[0], BASE.strip('/'))

# The navbar: one entry per catalogue, in reading order.
NAV = [('report.html', 'Report'), ('kj/', 'Judgments'), ('hy/', 'Hypotheses'),
       ('tl/', 'Timeline'), ('ind/', 'Indicators'), ('src/', 'Sources'),
       ('findings.html', 'Findings')]

FOOTER = [
    ('The case', [('report.html', 'Full report'), ('findings.html', 'All findings'),
                  ('brief/brief-en.html', 'Brief · EN'), ('brief/brief-cs.html', 'Brief · CS'),
                  ('pdf/report-en.pdf', 'PDF · EN'), ('pdf/report-cs.pdf', 'PDF · CS')]),
    ('Analysis', [('kj/', 'Key judgments'), ('hy/', 'Hypotheses'), ('tl/', 'Timeline'),
                  ('ind/', 'Indicators'), ('src/', 'Sources')]),
    ('Data', [('data.json', 'data.json'), ('report.md', 'report.md'), ('case.yaml', 'case.yaml'),
              ('llms.txt', 'llms.txt'), ('sitemap.xml', 'Sitemap'),
              (REPO, 'Source on GitHub')]),
]

FOCUS = 'rounded-base focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand'
LINK = 'font-medium text-fg-brand underline-offset-2 hover:underline'
CHIP = 'inline-flex min-h-11 min-w-11 items-center ' + FOCUS

DARK_FIRST = '''<script>
  // Flowbite's dark-mode rule, before the first paint: the remembered choice, else the system's.
  if (localStorage.getItem('color-theme') === 'dark' || (!('color-theme' in localStorage) &&
    window.matchMedia('(prefers-color-scheme: dark)').matches)) {
    document.documentElement.classList.add('dark');
  } else {
    document.documentElement.classList.remove('dark');
  }
</script>'''

GITHUB_ICON = ('<svg class="h-5 w-5" fill="currentColor" viewBox="0 0 24 24" aria-hidden="true">'
               '<path fill-rule="evenodd" clip-rule="evenodd" d="M12 2C6.477 2 2 6.484 2 12.017c0 '
               '4.425 2.865 8.18 6.839 9.504.5.092.682-.217.682-.483 0-.237-.008-.868-.013-1.703-'
               '2.782.605-3.369-1.343-3.369-1.343-.454-1.158-1.11-1.466-1.11-1.466-.908-.62.069-'
               '.608.069-.608 1.003.07 1.531 1.032 1.531 1.032.892 1.53 2.341 1.088 2.91.832.092-'
               '.647.35-1.088.636-1.338-2.22-.253-4.555-1.113-4.555-4.951 0-1.093.39-1.988 1.029-'
               '2.688-.103-.253-.446-1.272.098-2.65 0 0 .84-.27 2.75 1.026A9.564 9.564 0 0112 '
               '6.844c.85.004 1.705.115 2.504.337 1.909-1.296 2.747-1.027 2.747-1.027.546 1.379.202 '
               '2.398.1 2.651.64.7 1.028 1.595 1.028 2.688 0 3.848-2.339 4.695-4.566 4.943.359.309'
               '.678.92.678 1.855 0 1.338-.012 2.419-.012 2.747 0 .268.18.58.688.482A10.019 10.019 '
               '0 0022 12.017C22 6.484 17.522 2 12 2z"/></svg>')

CHEVRON = ('<svg class="h-4 w-4 shrink-0 text-body-subtle rtl:rotate-180" aria-hidden="true" '
           'fill="none" viewBox="0 0 24 24"><path stroke="currentColor" stroke-linecap="round" '
           'stroke-linejoin="round" stroke-width="2" d="m9 5 7 7-7 7"/></svg>')


def url_of(path):
    """The production URL of a page given by its path under the site root."""
    return SITE + (path[:-len('index.html')] if path.endswith('index.html') else path)


def href(up, target):
    """A link from a page `up` levels deep to a site path, or an absolute URL as it is."""
    return target if target.startswith('https://') else up + target


def navbar(up, current):
    items = '\n'.join(
        f'<li><a href="{href(up, t)}"{" aria-current=\"page\"" if t == current else ""} '
        f'class="{FOCUS} flex min-h-11 items-center px-3 py-2 text-base font-medium '
        'text-heading hover:bg-neutral-tertiary aria-[current=page]:text-fg-brand lg:px-0 '
        f'lg:hover:bg-transparent lg:hover:text-fg-brand">{e(label)}</a></li>'
        for t, label in NAV)
    return f'''<header>
<nav class="fixed start-0 top-0 z-40 w-full border-b border-default bg-neutral-primary/95 backdrop-blur-md" aria-label="Main">
  <div class="mx-auto flex max-w-screen-xl flex-wrap items-center justify-between gap-x-3 px-4 py-2 lg:gap-x-6 lg:px-6">
    <a href="{up or './'}" class="flex min-h-11 min-w-0 flex-1 basis-0 items-center gap-2.5 rounded-base focus:outline-none focus-visible:ring-4 focus-visible:ring-brand-medium lg:flex-none lg:basis-auto">
      <span class="flex h-9 w-9 shrink-0 items-center justify-center rounded-base bg-brand text-base font-extrabold text-white shadow-xs" aria-hidden="true">RM</span>
      <span class="truncate text-base font-bold tracking-tight text-heading sm:text-lg">{e(SHORT)}<span class="hidden sm:inline">{e(NAME[len(SHORT):])}</span></span>
    </a>
    <div class="flex shrink-0 items-center gap-1 lg:order-2">
      <button id="theme-toggle" type="button" x-data aria-pressed="false" :aria-pressed="String($store.theme.dark)" @click="$store.theme.toggle()" class="inline-flex h-11 w-11 items-center justify-center rounded-base text-body hover:bg-neutral-tertiary hover:text-heading focus:outline-none focus:ring-4 focus:ring-neutral-tertiary">
        <span class="sr-only">Dark mode</span>
        <svg class="h-5 w-5 dark:hidden" fill="currentColor" viewBox="0 0 20 20" aria-hidden="true"><path d="M17.293 13.293A8 8 0 016.707 2.707a8.001 8.001 0 1010.586 10.586z"/></svg>
        <svg class="hidden h-5 w-5 dark:block" fill="none" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="4" stroke="currentColor" stroke-width="2"/><path stroke="currentColor" stroke-linecap="round" stroke-width="2" d="M12 2v2m0 16v2M4.93 4.93l1.41 1.41m11.32 11.32 1.41 1.41M2 12h2m16 0h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>
      </button>
      <a href="{REPO}" class="hidden min-h-11 items-center gap-2 rounded-base bg-brand px-4 text-base font-medium text-white shadow-xs hover:bg-brand-strong focus:outline-none focus:ring-4 focus:ring-brand-medium sm:inline-flex">{GITHUB_ICON}GitHub</a>
      <button data-collapse-toggle="site-menu" type="button" class="inline-flex h-11 w-11 items-center justify-center rounded-base text-body hover:bg-neutral-tertiary hover:text-heading focus:outline-none focus:ring-4 focus:ring-neutral-tertiary lg:hidden" aria-controls="site-menu" aria-expanded="false">
        <span class="sr-only">Main menu</span>
        <svg class="h-6 w-6" aria-hidden="true" fill="none" viewBox="0 0 24 24"><path stroke="currentColor" stroke-linecap="round" stroke-width="2" d="M5 7h14M5 12h14M5 17h14"/></svg>
      </button>
    </div>
    <div id="site-menu" class="hidden max-h-[calc(100dvh-4rem)] w-full overflow-y-auto lg:order-1 lg:flex lg:max-h-none lg:w-auto lg:flex-1 lg:items-center lg:justify-end lg:overflow-visible">
      <ul class="flex flex-col gap-1 border-t border-default py-3 lg:flex-row lg:items-center lg:gap-5 lg:border-0 lg:py-0">
        {items}
      </ul>
    </div>
  </div>
</nav>
</header>'''


def breadcrumb(up, path, crumbs, current):
    """The visible trail and its JSON-LD twin: the landing, `crumbs` [(label, path)], this page."""
    items = ''.join(
        f'<li class="inline-flex items-center gap-1.5">{CHEVRON}<a href="{href(up, p)}" '
        f'class="{CHIP} text-sm font-medium text-body hover:text-fg-brand">{e(label)}</a></li>'
        for label, p in crumbs)
    trail = [(NAME, SITE)] + [(label, url_of(p)) for label, p in crumbs] + [(current, url_of(path))]
    ld = json.dumps({'@context': 'https://schema.org', '@type': 'BreadcrumbList',
                     'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': n,
                                          'item': u} for i, (n, u) in enumerate(trail)]},
                    ensure_ascii=False).replace('<', '\\u003c')
    return f'''<nav class="mb-2 flex" aria-label="Breadcrumb">
  <ol class="inline-flex min-w-0 flex-wrap items-center gap-x-1.5">
    <li class="inline-flex items-center gap-1.5"><a href="{up or './'}" class="{CHIP} gap-1.5 text-sm font-medium text-body hover:text-fg-brand"><svg class="h-4 w-4" aria-hidden="true" fill="none" viewBox="0 0 24 24"><path stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="m4 12 8-8 8 8M6 10v10h4v-6h4v6h4V10"/></svg>Case</a></li>
    {items}
    <li class="inline-flex min-w-0 items-center gap-1.5" aria-current="page">{CHEVRON}<span class="truncate text-sm font-medium text-body-subtle">{e(current)}</span></li>
  </ol>
</nav>
<script type="application/ld+json">{ld}</script>'''


def footer(up, updated):
    cols = '\n'.join(
        f'<div><h2 class="mb-3 text-sm font-semibold uppercase tracking-wide text-heading">{e(title)}</h2>'
        '<ul class="text-body">' + ''.join(
            f'<li><a href="{href(up, t)}" class="{CHIP} hover:text-fg-brand hover:underline">{e(label)}</a></li>'
            for t, label in links) + '</ul></div>'
        for title, links in FOOTER)
    return f'''<footer class="border-t border-default bg-neutral-secondary-soft">
  <div class="mx-auto max-w-screen-xl px-4 py-12 lg:px-6">
    <div class="grid grid-cols-1 gap-10 lg:grid-cols-3">
      <div class="max-w-sm">
        <a href="{up or './'}" class="inline-flex min-h-11 items-center gap-2.5">
          <span class="flex h-9 w-9 items-center justify-center rounded-base bg-brand text-base font-extrabold text-white" aria-hidden="true">RM</span>
          <span class="text-lg font-bold tracking-tight text-heading">{e(NAME)}</span>
        </a>
        <p class="mt-4 text-base leading-7 text-body">Open sources only · every claim carries its source · unsourced assertions are logged as such</p>
      </div>
      <div class="grid grid-cols-2 gap-8 sm:grid-cols-3 lg:col-span-2">
        {cols}
      </div>
    </div>
    <hr class="my-8 border-default">
    <div class="flex flex-col gap-2 text-base text-body sm:flex-row sm:items-center sm:justify-between">
      <p>Generated from <a href="{up}data.json" class="{LINK}">data.json</a> and its git history · last updated {e(updated)} UTC</p>
      <p><a href="{REPO}/blob/main/LICENSE" class="{CHIP} hover:text-fg-brand hover:underline">MIT + CC BY 4.0</a></p>
    </div>
  </div>
</footer>'''


def document(path, title, main, *, updated, crumbs=None, current=None, lang='en',
             description=None, nav=None, extra_head='', root=None):
    """One complete page at `path` (relative to the site root). `crumbs` is None on the
    landing, else the ancestors [(label, path)] between the landing and `current`. `root`
    makes every link absolute (the 404 page answers at any depth)."""
    up = root or '../' * path.count('/')
    chrome = '' if lang == 'en' else ' lang="en"'  # the navbar and footer are in English
    desc = f'\n<meta name="description" content="{e(description)}">' if description else ''
    trail = '' if crumbs is None else breadcrumb(up, path, crumbs, current)
    return f'''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#1d4ed8">
<title>{e(title)}</title>{desc}{extra_head}
{DARK_FIRST}
<link rel="stylesheet" href="{up}assets/site.css">
<link rel="alternate" type="text/plain" href="{up}llms.txt" title="llms.txt">
</head>
<body class="bg-neutral-primary font-sans text-base text-body antialiased">
<a href="#main" class="sr-only z-50 rounded-base bg-brand font-medium text-white focus:not-sr-only focus:fixed focus:start-4 focus:top-4 focus:px-4 focus:py-3">Skip to the content</a>
{navbar(up, nav).replace('<header>', f'<header{chrome}>', 1)}
<main id="main" class="pt-16">
{f'<div class="mx-auto max-w-screen-xl px-4 pt-4 lg:px-6">{trail}</div>' if trail else ''}
{main}
</main>
{footer(up, updated).replace('<footer ', f'<footer{chrome} ', 1)}
<script defer src="{up}assets/flowbite.min.js"></script>
<script type="module" src="{up}assets/app.js"></script>
</body>
</html>
'''


def write(out, path, text):
    target = pathlib.Path(out) / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf-8')
