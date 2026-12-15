#!/usr/bin/env python3
"""Generate _site/index.html and _site/report.html from data.json + report.md.
The page shell (navbar, breadcrumb, footer, scripts) is scripts/site_layout.py; this file fills
<main> with Flowbite 4 semantic tokens (text-heading, text-body, bg-neutral-*, border-default)."""
import html, json, pathlib, re, sys

import markdown  # CI installs it (pip install markdown); the report needs it

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from site_layout import BASE, CHIP, LINK, REPO, document, write  # noqa: E402

out = pathlib.Path(sys.argv[1])
d = json.loads(pathlib.Path('data.json').read_text(encoding='utf-8'))
md = pathlib.Path('report.md').read_text(encoding='utf-8')
e = html.escape
UPDATED = d["last_updated"][:16].replace("T", " ")

CARD = 'rounded-base border border-default bg-neutral-primary-soft p-5 shadow-xs'


def scroller(inner, label):
    """A table that scrolls sideways inside itself, never the page; keyboard-reachable."""
    return (f'<div class="overflow-x-auto rounded-base border border-default" tabindex="0" '
            f'role="region" aria-label="{e(label)}">{inner}</div>')


# ---------------- report.html (typography / prose on Flowbite tokens) ----------------
body = markdown.markdown(md, extensions=['tables', 'fenced_code', 'toc'])
def heading_before(html_text, pos):
    """The text of the last heading before `pos`: the name of what a table there holds."""
    found = re.findall(r'<h[1-6][^>]*>(.*?)</h[1-6]>', html_text[:pos], re.S)
    return re.sub(r'<[^>]+>', '', found[-1]).strip() if found else 'Table'


body = re.sub(r'<table>(.*?)</table>',
              lambda m: scroller(f'<table>{m.group(1)}</table>',
                                 f'Table: {html.unescape(heading_before(body, m.start()))}'),
              body, flags=re.S)
body = body.replace('<pre>', '<pre tabindex="0">')

write(out, 'report.html', document(
    'report.html', f'{d["title"]} — full report', f'''
<div class="mx-auto max-w-screen-xl px-4 pb-16 lg:px-6"><div class="max-w-4xl">
  <p class="mb-6"><a href="report.md" class="{CHIP} {LINK}">raw markdown</a></p>
  <article class="report prose max-w-none dark:prose-invert">
    {body}
  </article>
</div></div>''', updated=UPDATED, crumbs=[], current='Full report', nav='report.html'))

# ---------------- index.html components ----------------
def conf_badge(c):
    w = c.split(' ')[0].split('–')[0].split('-')[0].lower()
    color = {'high': 'bg-success-soft text-fg-success-strong',
             'low': 'bg-danger-soft text-fg-danger-strong'}.get(
        w, 'bg-warning-soft text-fg-warning')
    return (f'<span class="me-2 rounded-base px-2.5 py-0.5 text-sm font-medium {color}" title="{e(c)}">'
            f'{e(c.split("(")[0].strip())} confidence</span>')

kj = '\n'.join(f'''
<div class="{CARD}">
  <div class="mb-2 flex flex-wrap items-center gap-x-3">
    <a href="kj/{k["id"].lower()}.html" class="{CHIP} text-sm font-semibold {LINK}">{e(k["id"])} &rarr;</a>{conf_badge(k["confidence"])}
  </div>
  <p class="mb-2 text-lg font-semibold text-heading">{e(k["statement"])}</p>
  <p class="text-base text-body">{e(k["support"])}</p>
</div>''' for k in d['key_judgments'])

hyp = '\n'.join(f'''
<tr class="border-b border-default bg-neutral-primary-soft last:border-b-0">
  <th scope="row" class="whitespace-nowrap px-4 py-3 align-top font-medium"><a href="hy/{h["id"].lower()}.html" class="{CHIP} {LINK}">{e(h["id"])} &rarr;</a></th>
  <td class="px-4 py-3 align-top"><span class="font-medium text-heading">{e(h["label"])}</span>
    <p class="mt-1 text-body">{e(h["description"])}</p></td>
  <td class="px-4 py-3 align-top text-body">{e(h.get("likelihood",""))}</td>
</tr>''' for h in d['alternative_hypotheses'])

DOT = 'absolute -start-1.5 h-3 w-3 rounded-full border border-neutral-primary'

# Flowbite vertical timeline component
tl = '\n'.join(f'''
<li class="mb-6 ms-4">
  <div class="{DOT} mt-4 bg-neutral-quaternary"></div>
  <time class="text-sm text-body"><a href="tl/t{n+1}.html" class="{CHIP} {LINK}">{e(t["date"])} &rarr;</a></time>
  <p class="text-base text-heading">{e(t["event"])}</p>
  <span class="text-sm text-body">{e(t.get("source",""))}</span>
</li>''' for n, t in enumerate(d['timeline']))

def ent(x):
    name = x.get('name') or x.get('id', '')
    role = x.get('role') or x.get('notes') or ''
    return (f'<li class="py-2"><span class="font-medium text-heading">{e(name)}</span>'
            f'<span class="text-body"> — {e(role)}</span></li>')
persons = ''.join(ent(p) for p in d.get('entities', {}).get('persons', []))
orgs = ''.join(ent(o) for o in d.get('entities', {}).get('organizations', []))

def _itxt(x): return x if isinstance(x, str) else x.get('text', '')
ind = '\n'.join(f'''
<li class="flex items-start gap-2.5 py-2 text-base text-body">
  <a href="ind/i{n+1}.html" class="{CHIP} shrink-0 text-sm font-semibold {LINK}">I{n+1} &rarr;</a>
  <span class="pt-2.5">{e(_itxt(x))}</span></li>''' for n, x in enumerate(d['indicators_to_watch']))

srcs = '\n'.join(
    f'<li class="py-2"><a href="src/s{n+1}.html" class="{LINK}">{e(s["outlet"])}</a>'
    f'<span class="text-body"> — {e(s.get("title",""))}</span>'
    f' <a href="{e(s["url"])}" rel="noopener" class="text-sm {LINK}">[original]</a></li>'
    for n, s in enumerate(d.get('sources', [])))

chlog = '\n'.join(f'''
<li class="mb-5 ms-4">
  <div class="{DOT} mt-1.5 bg-brand-soft"></div>
  <time class="mb-1 text-sm leading-none text-body">{e(c["date"][:16].replace("T"," "))} UTC</time>
  <p class="text-base text-body">{e(c["change"])}</p>
</li>''' for c in reversed(d['changelog']))

n_sections = len(re.findall(r'^#{2,3} 8\.\d+', md, re.M))
docs = [('brief/brief-en.html', 'Brief · EN', 'one-page shareable HTML'),
        ('brief/brief-cs.html', 'Brief · CS', 'jednostránkový přehled'),
        ('pdf/report-en.pdf', 'PDF · EN', 'print layout'),
        ('pdf/report-cs.pdf', 'PDF · CS', 'tisková verze'),
        ('report.html', 'Full report', 'source of truth'),
        ('findings.html', 'All findings', 'every claim, historized'),
        ('data.json', 'data.json', 'structured mirror')]
doc_cards = '\n'.join(f'''
<a href="{u}" class="block rounded-base border border-default bg-neutral-primary-soft p-4 shadow-xs hover:bg-neutral-secondary-medium">
  <span class="mb-1 block text-base font-semibold text-heading">{t}</span>
  <span class="text-sm text-body"{' lang="cs"' if t.endswith('CS') else ''}>{s}</span>
</a>''' for u, t, s in docs)

def section(sid, title, inner, sub=''):
    subhtml = f'<p class="mb-6 max-w-3xl text-base text-body">{sub}</p>' if sub else ''
    return f'''<section id="{sid}" class="scroll-mt-20 border-t border-default py-10">
<h2 class="mb-2 text-2xl font-bold tracking-tight text-heading">{title}</h2>{subhtml}{inner}</section>'''

toolkit_rows = [
    ('/update-case', 'One call runs the whole cycle: status → sweep every open indicator (web, GDELT, Wayback) → trace claims to primary sources → adversarial red-team gate → write the evidence section → mirror into data.json and four HTML/PDF artifacts → render → check.'),
    ('/publish', 'Render PDFs, build this site, run the consistency gate, conventional commit, push, confirm the GitHub Pages deploy.'),
    ('/new-case', 'Scaffold a fresh case with the same layout, tooling and rules from a one-line subject.'),
    ('Subagents', 'indicator-sweeper, source-tracer and red-team run with strict JSON contracts; nothing changes a confidence level without passing the red-team gate.'),
    ('Guard hooks', 'Raw data pulls are append-only, PDFs are never hand-edited, no force-push or history rewrite, and reconnaissance tooling is blocked at the tool-call level.'),
    ('CI', 'GitHub Actions renders the PDFs with WeasyPrint, rebuilds this site from data.json and deploys Pages on every push.')]
toolkit = '\n'.join(f'''
<div class="{CARD}">
  <h3 class="mb-2 text-base font-semibold text-heading"><code class="text-fg-brand">{e(t)}</code></h3>
  <p class="text-base text-body">{e(x)}</p>
</div>''' for t, x in toolkit_rows)


# ---- stats (infographic row) ----
conf_counts = {'High': 0, 'Medium': 0, 'Low': 0}
for k in d['key_judgments']:
    w = k['confidence'].split(' ')[0].split('–')[0].split('-')[0].capitalize()
    conf_counts[w if w in conf_counts else 'Medium'] += 1
data_pulls = len(list(pathlib.Path('data').glob('*.json')))
stats = [
    (str(len(d['key_judgments'])), 'key judgments',
     f"{conf_counts['High']} high · {conf_counts['Medium']} medium · {conf_counts['Low']} low"),
    (str(len(d['alternative_hypotheses'])), 'hypotheses', 'scored by inconsistencies'),
    (str(len(d['indicators_to_watch'])), 'open indicators', 're-swept every cycle'),
    (str(n_sections), 'evidence sections', 'append-only, superseded never deleted'),
    (str(len(d.get('sources', []))), 'primary sources', 'graded A1–F6'),
    (str(data_pulls), 'raw data pulls', 'timestamped, immutable'),
]
stats_html = '\n'.join(f"""
<div class="rounded-base border border-default bg-neutral-primary-soft p-4 text-center shadow-xs">
  <p class="text-3xl font-extrabold text-fg-brand">{v}</p>
  <p class="mt-1 text-base font-semibold text-heading">{l}</p>
  <p class="mt-0.5 text-sm text-body">{sub}</p>
</div>""" for v, l, sub in stats)

# ---- pipeline stepper (Flowbite stepper pattern) ----
steps = [('Status', 'read judgments + open indicators'),
         ('Sweep', 'web · GDELT · Wayback, per indicator'),
         ('Trace', 'every claim back to a primary'),
         ('Red-team', '6 axioms + bias sweep gate'),
         ('Write', '§8.N + confidence moves'),
         ('Mirror', 'data.json + 4 artifacts'),
         ('Publish', 'render · check · CI · Pages')]
LINE = ("md:after:order-first md:after:h-0.5 md:after:w-full md:after:translate-y-4 "
        "md:after:bg-neutral-quaternary md:after:content-['']")
pipeline = '<ol class="flex w-full flex-col items-start gap-5 md:flex-row md:gap-0">' + '\n'.join(f"""
<li class="flex flex-1 items-start gap-3 md:flex-col md:items-center md:gap-0 {LINE if i else ''}">
  <span class="flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-bold md:mb-2 {'bg-brand-softer text-fg-brand-strong' if i == 0 else 'bg-neutral-tertiary text-heading'}">{i+1}</span>
  <span class="md:text-center"><span class="block text-base font-semibold text-heading">{t}</span>
  <span class="block text-sm text-body md:px-2">{x}</span></span>
</li>""" for i, (t, x) in enumerate(steps)) + '</ol>'

# ---- quickstart (run your own case) ----
def codeblock(code):
    return (f'<pre tabindex="0" class="overflow-x-auto rounded-base border border-default '
            f'bg-neutral-secondary-medium p-4 font-mono text-sm text-heading"><code>{e(code)}</code></pre>')
quickstart = f"""
<div class="grid gap-6 lg:grid-cols-3">
  <div class="min-w-0 space-y-4 lg:col-span-2">
    <h3 class="text-base font-semibold text-heading">1 · Clone and install the tooling</h3>
    {codeblock('git clone ' + REPO + chr(10) + 'cd osint-case-ratcliffe-moscow-2026' + chr(10) + 'brew install just jq yq weasyprint   # or apt/pip equivalents' + chr(10) + 'just                                  # list all tasks')}
    <h3 class="pt-2 text-base font-semibold text-heading">2 · Open it in Claude Code</h3>
    {codeblock('claude' + chr(10) + chr(10) + '> /update-case            # one call: sweep -> trace -> red-team -> write -> render -> check' + chr(10) + '> /publish                # commit, push, deploy GitHub Pages' + chr(10) + '> /new-case my-case "My subject"   # start your own case, same layout + rules')}
    <h3 class="pt-2 text-base font-semibold text-heading">3 · Inspect without Claude</h3>
    {codeblock('just status     # judgments + open indicators' + chr(10) + 'just gdelt      # GDELT DOC 2.0 pull into data/' + chr(10) + 'just watch      # Wayback CDX snapshots of watch URLs' + chr(10) + 'just pdf check  # render PDFs, run the consistency gate')}
  </div>
  <div class="space-y-3">
    <div class="rounded-base border border-brand-subtle bg-brand-softer p-4">
      <h3 class="mb-1 text-base font-semibold text-fg-brand-strong">What you get</h3>
      <ul class="list-inside list-disc space-y-1 text-base text-heading">
        <li>Tradecraft as version-controlled skill files</li>
        <li>Three subagents with strict JSON contracts</li>
        <li>Guard hooks: scope, append-only data, no force-push</li>
        <li>Consistency gate (<code>just check</code>) incl. forbidden-terms scan</li>
        <li>CI that renders PDFs and deploys this page</li>
      </ul>
    </div>
    <div class="{CARD}">
      <h3 class="mb-1 text-base font-semibold text-heading">Requirements</h3>
      <p class="text-base text-body"><code>curl</code>, <code>jq</code>, <code>yq</code>, <code>python3</code>, <code>weasyprint</code>, <code>just</code>; <code>gh</code> for publishing; <a href="https://claude.com/claude-code" class="{LINK}">Claude Code</a> for the one-call workflow. No API keys needed — GDELT and Wayback are public.</p>
    </div>
  </div>
</div>"""

BTN = ('inline-flex min-h-11 items-center justify-center rounded-base px-5 text-base font-medium '
       'focus:outline-none focus:ring-4')

main = f'''
<header class="border-b border-default bg-neutral-secondary-soft">
  <div class="mx-auto grid max-w-screen-xl gap-8 px-4 py-8 sm:py-14 lg:grid-cols-3 lg:items-center lg:gap-12 lg:px-6 lg:py-20">
    <div class="lg:col-span-2">
    <span class="mb-4 inline-block rounded-base bg-brand-softer px-2.5 py-0.5 text-sm font-medium text-fg-brand-strong">Open-source intelligence assessment</span>
    <h1 class="mb-4 max-w-3xl text-3xl font-extrabold leading-tight tracking-tight text-heading md:text-4xl">{e(d["title"])}</h1>
    <p class="mb-3 max-w-3xl text-lg text-body">A living intelligence report built from public sources only — graded sourcing, explicit confidence levels, competing hypotheses, and indicators that are re-swept on every update.</p>
    <p class="mb-6 max-w-3xl text-base text-body sm:mb-8">The whole case is maintained by a single <code class="text-sm">/update-case</code> call in <a href="https://claude.com/claude-code" class="{LINK}">Claude Code</a>: skills carry the tradecraft, subagents sweep and red-team the evidence, guard hooks enforce scope, and CI publishes this page. Clone the repo and run your own case the same way.</p>
    <div class="flex flex-wrap gap-3">
      <a href="report.html" class="{BTN} bg-brand text-white hover:bg-brand-strong focus:ring-brand-medium">Read the full report</a>
      <a href="{REPO}" class="{BTN} border border-default-medium bg-neutral-secondary-medium text-heading hover:bg-neutral-tertiary-medium focus:ring-neutral-tertiary">Use it for your own case</a>
    </div>
    </div>
    <dl class="grid grid-cols-2 gap-6 rounded-base border border-default bg-neutral-primary-soft p-5 shadow-xs sm:grid-cols-4 lg:grid-cols-2">
      <div><dt class="text-sm uppercase text-body">Status</dt><dd class="text-base font-semibold text-heading">{e(d["status"])}</dd></div>
      <div><dt class="text-sm uppercase text-body">Created</dt><dd class="text-base font-semibold text-heading">{e(d["created"])}</dd></div>
      <div><dt class="text-sm uppercase text-body">Last updated</dt><dd class="text-base font-semibold text-heading">{e(UPDATED)} UTC</dd></div>
      <div><dt class="text-sm uppercase text-body">Evidence sections</dt><dd class="text-base font-semibold text-heading">{n_sections}</dd></div>
    </dl>
  </div>
</header>

<div class="mx-auto max-w-screen-xl px-4 lg:px-6">

<section class="py-10" aria-labelledby="documents">
  <h2 id="documents" class="mb-6 text-2xl font-bold tracking-tight text-heading">Documents</h2>
  <div class="grid grid-cols-1 gap-3 min-[400px]:grid-cols-2 sm:grid-cols-3 lg:grid-cols-7">{doc_cards}</div>
</section>

<section class="pb-2" aria-label="Case in numbers"><div class="grid grid-cols-1 gap-3 min-[400px]:grid-cols-2 sm:grid-cols-3 lg:grid-cols-6">{stats_html}</div></section>

{section('judgments', 'Key judgments', f'<div class="grid gap-4 md:grid-cols-2">{kj}</div>')}

{section('pipeline', 'How each update is produced', pipeline, 'Every cycle is one <code>/update-case</code> call; no step can be skipped and no confidence level moves without the red-team gate.')}

{section('hypotheses', 'Competing hypotheses (ACH)', scroller(f"""
<table class="w-full text-left text-base text-body">
<thead class="bg-neutral-secondary-medium text-sm uppercase text-heading">
<tr><th scope="col" class="px-4 py-3">ID</th><th scope="col" class="px-4 py-3">Hypothesis</th><th scope="col" class="px-4 py-3">Assessment</th></tr></thead>
<tbody>{hyp}</tbody></table>""", 'Competing hypotheses'),
'Ranked by fewest inconsistencies with graded evidence (Heuer), not by count of consistent items.')}

{section('timeline', 'Timeline', f'<ol class="relative border-s border-default">{tl}</ol>')}

{section('entities', 'Entities', f"""
<div class="grid gap-8 md:grid-cols-2">
<div><h3 class="mb-2 text-lg font-semibold text-heading">Persons</h3><ul class="divide-y divide-default text-base">{persons}</ul></div>
<div><h3 class="mb-2 text-lg font-semibold text-heading">Organizations</h3><ul class="divide-y divide-default text-base">{orgs}</ul></div>
</div>""")}

{section('indicators', 'Indicators to watch', f'<ul class="max-w-3xl divide-y divide-default">{ind}</ul>',
'What would confirm or refute each hypothesis. Re-swept on every update; "still open" is a recorded finding.')}

{section('sources', 'Primary sourcing', f'<ul class="max-w-3xl divide-y divide-default text-base">{srcs}</ul>',
'Full graded sourcing, attribution chains and negative results are in the report, §7–§8.')}

{section('method', 'Method & scope', f"""
<div class="prose max-w-3xl dark:prose-invert">
<p><strong>What this project is.</strong> A worked, public example of running a rigorous intelligence assessment with an AI coding agent:
the analytic tradecraft lives in version-controlled skill files, the evidence work is done by subagents, and every artifact
(report, structured data, bilingual briefs, PDFs, this page) is kept in sync and published automatically.</p>
<p><strong>Tradecraft.</strong> Key judgments carry High / Medium / Low confidence with a one-line reason and move only on traced
primary sources. Every source is graded on the Admiralty scale (A1–F6); two outlets repeating one wire count as one source.
Commentary is logged but never counts as evidence. Each proposed change passes an adversarial review — six evidence axioms
plus a cognitive-bias sweep — before it lands. Negative results are findings.</p>
<p><strong>Scope.</strong> Public web, GDELT, Wayback CDX and published sanctions lists — strictly open sources.
No reconnaissance against anyone's infrastructure and no bypass of any access control, regardless of instruction.</p>
</div>
<div class="mt-8 grid gap-4 md:grid-cols-2 lg:grid-cols-3">{toolkit}</div>""")}

{section('quickstart', 'Run your own case', quickstart, 'This repository doubles as a reusable mini case app: fork it, keep the toolkit, replace the content.')}

{section('changelog', 'Changelog', f'<ol class="relative max-w-3xl border-s border-default">{chlog}</ol>',
f'{len(d["changelog"])} entries, newest first. Earlier findings are never deleted — they are superseded.')}

</div>'''

# ---------------- 404.html: the same shell, absolute links (any depth); seo.mjs marks it noindex ----
write(out, '404.html', document('404.html', 'Page not found', f'''
<section class="mx-auto flex min-h-[60vh] max-w-screen-xl flex-col items-center justify-center px-4 py-16 text-center lg:px-6">
  <p class="mb-4 text-7xl font-extrabold tracking-tight text-fg-brand lg:text-9xl">404</p>
  <h1 class="mb-4 text-3xl font-bold tracking-tight text-heading md:text-4xl">This page does not exist</h1>
  <p class="mb-8 max-w-xl text-lg text-body">The address may be old or mistyped. Every page of the case is listed in its sitemap.</p>
  <div class="flex flex-col gap-3 sm:flex-row">
    <a href="{BASE}" class="{BTN} bg-brand text-white hover:bg-brand-strong focus:ring-brand-medium">Back to the case</a>
    <a href="{BASE}sitemap.xml" class="{BTN} border border-default-medium bg-neutral-secondary-medium text-heading hover:bg-neutral-tertiary-medium focus:ring-neutral-tertiary">The sitemap</a>
  </div>
</section>''', updated=UPDATED, root=BASE))

page = document('index.html', d["title"], main, updated=UPDATED,
                description='Living open-source intelligence assessment maintained end-to-end with a reusable Claude Code toolkit — key judgments, competing hypotheses, indicators, full sourcing.')
write(out, 'index.html', page)
print(f'index.html ({len(page)} bytes), report.html written (Flowbite)')
