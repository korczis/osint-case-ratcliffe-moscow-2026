#!/usr/bin/env python3
"""Publish the briefs (report/brief/brief-{en,cs}.html) as pages of the site.

The repository's briefs stay standalone shareable files (inline CSS). On the site, the markup
they carry after their <style> is placed unchanged in the page shell (scripts/site_layout.py)
and laid out by the `.brief` rules of site/src/site.css on Flowbite's tokens; only their own
stylesheet, the web-font link and the outer tag of their closing line (<footer>, which would
stand for the page's footer) are left behind, and a scrolling table becomes keyboard-reachable.
Every word, link and figure stays as written."""
import json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from site_layout import document, write  # noqa: E402

out = pathlib.Path(sys.argv[1])
d = json.loads(pathlib.Path('data.json').read_text(encoding='utf-8'))
UPDATED = d["last_updated"][:16].replace("T", " ")


def content(source):
    """The brief's markup without its stylesheet and font link; its footer as a block."""
    title = re.search(r'<title>(.*?)</title>', source, re.S).group(1).strip()
    body = source.split('</style>', 1)[1]
    body = re.sub(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com/[^"]*">\s*', '', body)
    body = body.replace('<footer>', '<div class="brief-foot">').replace('</footer>', '</div>')
    # a table that scrolls inside itself on a phone can be reached and scrolled by keyboard
    body = re.sub(r'<h2>([^<]*)</h2>((?:(?!<h2>).)*?)<div class="table-wrap">',
                  lambda m: f'<h2>{m.group(1)}</h2>{m.group(2)}<div class="table-wrap" tabindex="0" '
                            f'role="region" aria-label="{m.group(1)}">', body, flags=re.S)
    return title, body.strip()


for lang, label in (('en', 'Brief · EN'), ('cs', 'Brief · CS')):
    path = f'brief/brief-{lang}.html'
    title, body = content(pathlib.Path('report', path).read_text(encoding='utf-8'))
    main = f'<div class="mx-auto max-w-screen-xl px-4 pt-4 pb-16 lg:px-6"><article class="brief max-w-4xl">\n{body}\n</article></div>'
    locale = '\n<meta property="og:locale" content="cs_CZ">' if lang == 'cs' else ''
    write(out, path, document(path, title, main, updated=UPDATED, crumbs=[], current=label,
                              lang=lang, extra_head=locale))
    print(f'{path}: {title}')
