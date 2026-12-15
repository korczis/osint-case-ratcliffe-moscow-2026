#!/usr/bin/env python3
"""Generate per-entity detail pages (_site/kj/, hy/, ind/, tl/, src/, cl/) and one catalogue
page per kind (kj/index.html, ...) from data.json, with per-entity history reconstructed from
the git history of data.json. The page shell is scripts/site_layout.py (Flowbite 4 tokens).
Data-driven: no hand-written pages."""
import html, json, pathlib, re, subprocess, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from site_layout import CHIP, LINK, REPO, document, write  # noqa: E402

out = pathlib.Path(sys.argv[1])
d = json.loads(pathlib.Path('data.json').read_text(encoding='utf-8'))
e = html.escape
UPDATED = d["last_updated"][:16].replace("T", " ")
A = f'class="{LINK}"'

# ---------- history: every committed state of data.json ----------
def git(*a):
    return subprocess.run(['git'] + list(a), capture_output=True, text=True).stdout

revs = []  # oldest -> newest committed snapshots + working copy
for line in reversed(git('log', '--format=%H %cI', '--', 'data.json').strip().splitlines()):
    sha, date = line.split(' ', 1)
    try:
        revs.append((sha[:10], date[:16].replace('T', ' '), json.loads(git('show', f'{sha}:data.json'))))
    except Exception:  # pragma: no cover - a commit whose data.json does not parse is skipped
        pass
revs.append(('working', d.get('last_updated', '')[:16].replace('T', ' '), d))

def ind_text(x): return x if isinstance(x, str) else x.get('text', '')
def ind_id(x, i): return f'I{i+1}' if isinstance(x, str) else x.get('id', f'I{i+1}')
def ind_status(x): return 'open' if isinstance(x, str) else x.get('status', 'open')

def history_for(extract, key):
    """Yield (sha, date, value) whenever extract(snapshot) changes."""
    seen, hist = None, []
    for sha, date, snap in revs:
        try: v = extract(snap)
        except Exception: v = None  # pragma: no cover - an older snapshot without the field
        if v is not None and v != seen:
            hist.append((sha, date, v)); seen = v
    return hist

def timeline_html(items):
    rows = []
    for i, (sha, date, txt) in enumerate(items):
        last = ' font-medium text-fg-brand' if i == len(items) - 1 else ''
        rows.append(f'''<li class="mb-5 ms-4">
<div class="absolute -start-1.5 mt-1.5 h-3 w-3 rounded-full border border-neutral-primary {'bg-brand' if i == len(items)-1 else 'bg-neutral-quaternary'}"></div>
<time class="mb-1 text-sm leading-none text-body">{e(date)} · <a {A} href="{REPO}/commits/main/data.json">{e(sha)}</a></time>
<p class="text-base text-body{last}">{txt}</p></li>''')
    return '<ol class="relative border-s border-default">' + '\n'.join(rows) + '</ol>'

# ---------- cross-linking ----------
def slug(x): return re.sub(r'[^a-z0-9]+', '-', x.lower()).strip('-')
kj_ids = [k['id'] for k in d['key_judgments']]
hy_ids = [h['id'] for h in d['alternative_hypotheses']]
inds = d['indicators_to_watch']
srcs = d.get('sources', [])
src_ids = {s['url']: f'S{i+1}' for i, s in enumerate(srcs)}

def autolink(text, depth=1):
    """Turn KJx / Hx / outlet names into links; escape everything else."""
    t = e(text); up = '../' * depth
    for k in kj_ids:
        t = re.sub(rf'\b{k}\b', f'<a {A} href="{up}kj/{k.lower()}.html">{k}</a>', t)
    for h in hy_ids:
        t = re.sub(rf'\b{h}\b(?![\w-])', f'<a {A} href="{up}hy/{h.lower()}.html">{h}</a>', t)
    for i, s in enumerate(srcs):
        o = s['outlet']
        t = re.sub(rf'\b{re.escape(o)}\b', f'<a {A} href="{up}src/s{i+1}.html">{e(o)}</a>', t, count=1)
    return t

# The catalogue of each kind: its path, its name in the breadcrumb and the navbar entry.
KINDS = {'kj': ('kj/', 'Key judgments'), 'hy': ('hy/', 'Hypotheses'),
         'ind': ('ind/', 'Indicators'), 'tl': ('tl/', 'Timeline'), 'src': ('src/', 'Sources'),
         'cl': ('findings.html', 'All findings')}

def page(path, title, kicker, body, kind=None, current=None):
    """Write one detail or catalogue page; `kind` puts it under that catalogue."""
    nav = KINDS[kind][0] if kind else path.replace('index.html', '')
    crumbs = [(KINDS[kind][1], KINDS[kind][0])] if kind else []
    main = f'''<div class="mx-auto max-w-screen-xl px-4 pb-16 lg:px-6"><div class="max-w-4xl">
<p class="mb-2 text-sm font-semibold uppercase tracking-widest text-fg-brand">{e(kicker)}</p>
<h1 class="mb-6 break-words text-3xl font-extrabold tracking-tight text-heading">{e(title)}</h1>
{body}</div></div>'''
    write(out, path, document(path, f'{title} — {d["report_id"]}', main, updated=UPDATED,
                              crumbs=crumbs, current=current or title, nav=nav))

def card(title_html, body_html):
    return (f'<div class="mb-6 rounded-base border border-default bg-neutral-primary-soft p-5 shadow-xs">'
            f'<h2 class="mb-3 text-sm font-semibold uppercase tracking-widest text-body">{title_html}</h2>{body_html}</div>')

def conf_badge(c):
    w = c.split(' ')[0].split('–')[0].split('-')[0].lower()
    color = {'high': 'bg-success-soft text-fg-success-strong',
             'low': 'bg-danger-soft text-fg-danger-strong'}.get(w, 'bg-warning-soft text-fg-warning')
    return f'<span class="rounded-base px-2.5 py-0.5 text-sm font-medium {color}">{e(c.split("(")[0].strip())}</span>'

def related(entity_id, texts_pages, depth=1):
    """List of (label, url, text) whose text mentions entity_id."""
    hits = [(lbl, url, txt) for lbl, url, txt in texts_pages if re.search(rf'\b{re.escape(entity_id)}\b', txt)]
    if not hits: return ''
    lis = ''.join(f'<li class="py-1.5"><a {A} href="{"../"*depth}{u}">{e(l)}</a>'
                  f'<span class="text-base text-body"> — {e(t[:140])}{"…" if len(t)>140 else ""}</span></li>' for l, u, t in hits)
    return card('Cross-referenced by', f'<ul class="divide-y divide-default">{lis}</ul>')

# corpus for cross-references
corpus = ([(k['id'], f'kj/{k["id"].lower()}.html', k['statement'] + ' ' + k['support']) for k in d['key_judgments']] +
          [(h['id'], f'hy/{h["id"].lower()}.html', h['label'] + ' ' + h['description']) for h in d['alternative_hypotheses']] +
          [(ind_id(x, i), f'ind/{ind_id(x, i).lower()}.html', ind_text(x)) for i, x in enumerate(inds)] +
          [(f'CL{i}', '', c['change']) for i, c in enumerate(d['changelog'])])

# ---------- the catalogues: one page per kind, filterable (Alpine, ?q= in the address) ----------
def catalogue(path, title, sub, items, kind_label):
    """`items` are (href, id, badge_html, text_html); the filter matches their text."""
    rows = '\n'.join(
        f'<li data-filter-item class="flex flex-col gap-1 py-3 sm:flex-row sm:items-start sm:gap-4">'
        f'<a href="{h}" class="{CHIP} shrink-0 font-mono text-sm font-semibold {LINK}">{e(i)}</a>'
        f'<div class="min-w-0 sm:pt-2.5">{badge}<p class="mt-1 text-base text-body">{txt}</p></div></li>'
        for h, i, badge, txt in items)
    body = f'''<p class="mb-6 max-w-3xl text-base text-body">{sub}</p>
<div x-data="filter" class="rounded-base border border-default bg-neutral-primary-soft p-5 shadow-xs">
  <label for="filter" class="mb-2 block text-sm font-medium text-heading">Filter the {e(kind_label)}</label>
  <input id="filter" type="search" x-model.debounce.150ms="q" autocomplete="off" placeholder="Type a word, an ID or an outlet" class="block min-h-11 w-full rounded-base border border-default-medium bg-neutral-secondary-medium px-3 text-base text-heading placeholder:text-body focus:border-brand focus:ring-brand">
  <p class="mt-3 text-sm text-body" aria-live="polite"><span x-text="shown">{len(items)}</span> of {len(items)} shown</p>
  <ul class="mt-2 divide-y divide-default">{rows}</ul>
</div>'''
    page(path, title, f'{len(items)} {kind_label}', body)

catalogue('kj/index.html', 'Key judgments', 'Each judgment carries a confidence level with a one-line reason and moves only on traced primary sources.',
          [(f'{k["id"].lower()}.html', k['id'], conf_badge(k['confidence']), e(k['statement'])) for k in d['key_judgments']],
          'key judgments')
catalogue('hy/index.html', 'Competing hypotheses', 'Ranked by fewest inconsistencies with graded evidence (Heuer), not by count of consistent items.',
          [(f'{h["id"].lower()}.html', h['id'], f'<span class="font-medium text-heading">{e(h["label"])}</span>', e(h.get('likelihood', '')))
           for h in d['alternative_hypotheses']], 'hypotheses')
catalogue('ind/index.html', 'Indicators to watch', 'What would confirm or refute each hypothesis. Re-swept on every update; "still open" is a recorded finding.',
          [(f'{ind_id(x, i).lower()}.html', ind_id(x, i), f'<span class="text-sm font-medium text-heading">{e(ind_status(x))}</span>', e(ind_text(x)))
           for i, x in enumerate(inds)], 'indicators')
catalogue('tl/index.html', 'Timeline', 'Every dated event of the case, in the order the report records them.',
          [(f't{i+1}.html', f'T{i+1}', f'<span class="font-mono text-sm text-heading">{e(t["date"])}</span>', f'{e(t["event"])} <span class="text-sm">({e(t.get("source", ""))})</span>')
           for i, t in enumerate(d.get('timeline', []))], 'timeline events')
catalogue('src/index.html', 'Sources', 'Primary sourcing. Full graded sourcing, attribution chains and negative results are in the report, §7–§8.',
          [(f's{i+1}.html', f'S{i+1}', f'<span class="font-medium text-heading">{e(s["outlet"])}</span>', e(s.get('title', '')))
           for i, s in enumerate(srcs)], 'sources')

# ---------- key judgment pages ----------
for idx, k in enumerate(d['key_judgments']):
    kid = k['id']
    hist = history_for(lambda s, i=idx, kid=kid: next((f"[{x['confidence']}] {x['statement']} — {x['support']}"
        for x in s.get('key_judgments', []) if x.get('id') == kid), None), kid)
    body = (card('Statement', f'<div class="mb-2 flex items-center gap-3">{conf_badge(k["confidence"])}</div>'
                 f'<p class="text-lg text-heading">{autolink(k["statement"])}</p>')
            + card('Supporting evidence', f'<p class="text-base text-body">{autolink(k["support"])}</p>'
                   + f'<p class="mt-2 text-sm text-body">Full confidence rationale: <a {A} href="../report.html">report</a> §2, §8.</p>')
            + card('History (from git)', timeline_html([(s, dt, autolink(v)) for s, dt, v in hist]))
            + related(kid, corpus))
    page(f'kj/{kid.lower()}.html', f'{kid} — key judgment', 'Key judgment', body, 'kj', kid)

# ---------- hypothesis pages ----------
for idx, h in enumerate(d['alternative_hypotheses']):
    hid = h['id']
    hist = history_for(lambda s, hid=hid: next((f"{x['label']} — {x['description']} [{x.get('likelihood','')}]"
        for x in s.get('alternative_hypotheses', []) if x.get('id') == hid), None), hid)
    body = (card('Hypothesis', f'<p class="mb-2 text-lg font-medium text-heading">{e(h["label"])}</p>'
                 f'<p class="text-base text-body">{autolink(h["description"])}</p>')
            + card('Current assessment', f'<p class="text-base text-body">{e(h.get("likelihood",""))}</p>'
                   '<p class="mt-2 text-sm text-body">Scored by fewest inconsistencies with graded evidence (ACH, Heuer) — see report §3.</p>')
            + card('History (from git)', timeline_html([(s, dt, autolink(v)) for s, dt, v in hist]))
            + related(hid, corpus))
    page(f'hy/{hid.lower()}.html', f'{hid} — hypothesis', 'Competing hypothesis', body, 'hy', hid)

# ---------- indicator pages ----------
for idx, x in enumerate(inds):
    iid, txt, st = ind_id(x, idx), ind_text(x), ind_status(x)
    hist = history_for(lambda s, idx=idx: (lambda l: f"[{ind_status(l[idx])}] {ind_text(l[idx])}" if idx < len(l) else None)(s.get('indicators_to_watch', [])), iid)
    stc = {'open': 'bg-brand-softer text-fg-brand-strong',
           'observed': 'bg-success-soft text-fg-success-strong',
           'refuted': 'bg-danger-soft text-fg-danger-strong'}.get(st, 'bg-neutral-tertiary text-heading')
    body = (card('Indicator', f'<span class="rounded-base px-2.5 py-0.5 text-sm font-medium {stc}">{e(st)}</span>'
                 f'<p class="mt-3 text-base text-heading">{autolink(txt)}</p>')
            + card('History (from git)', timeline_html([(s, dt, autolink(v)) for s, dt, v in hist]))
            + related(iid, corpus))
    page(f'ind/{iid.lower()}.html', f'{iid} — indicator', 'Indicator to watch', body, 'ind', iid)

# ---------- timeline event pages ----------
for idx, t in enumerate(d.get('timeline', [])):
    tid = f'T{idx+1}'
    hist = history_for(lambda s, idx=idx: (lambda l: f"{l[idx]['date']}: {l[idx]['event']} ({l[idx].get('source','')})" if idx < len(l) else None)(s.get('timeline', [])), tid)
    body = (card('Event', f'<p class="mb-2 font-mono text-sm text-body">{e(t["date"])}</p>'
                 f'<p class="text-base text-heading">{autolink(t["event"])}</p>'
                 f'<p class="mt-2 text-sm text-body">source: {autolink(t.get("source",""))}</p>')
            + card('History (from git)', timeline_html([(sh, dt, autolink(v)) for sh, dt, v in hist]))
            + related(tid, corpus))
    page(f'tl/{tid.lower()}.html', f'{tid} — {t["date"]}', 'Timeline event', body, 'tl', tid)

# ---------- source pages ----------
for i, s in enumerate(srcs):
    sid = f'S{i+1}'
    mentions = [(l, u, t) for l, u, t in corpus if s['outlet'].lower() in t.lower() and u]
    lis = ''.join(f'<li class="py-1.5"><a {A} href="../{u}">{e(l)}</a>'
                  f'<span class="text-base text-body"> — {e(t[:140])}…</span></li>' for l, u, t in mentions)
    body = (card('Source', f'<p class="flex flex-wrap items-center gap-x-2 text-base"><a class="{CHIP} {LINK}" href="{e(s["url"])}" rel="noopener">{e(s["outlet"])}</a>'
                 + (f'<span class="rounded-base bg-neutral-tertiary px-2 py-0.5 font-mono text-sm text-heading">{e(s["grade"])}</span>' if s.get('grade') else '')
                 + f'</p><p class="mt-2 text-base text-body">{e(s.get("title",""))}</p>'
                 f'<p class="mt-2 break-all text-sm text-body">{e(s["url"])}</p>')
            + (card('Cited in', f'<ul class="divide-y divide-default">{lis}</ul>') if lis else '')
            + card('Grading', '<p class="text-base text-body">Admiralty system: reliability A–F × credibility 1–6. '
                   'Two outlets repeating one wire count as one source. Full per-claim grades live in the report evidence sections (§8.N).</p>'))
    page(f'src/s{i+1}.html', s['outlet'], 'Source', body, 'src', sid)

# ---------- claim/finding pages ----------
def findings_of(snap):
    out = []
    for key, v in snap.items():
        if isinstance(v, dict):
            fl = v.get('findings') or v.get('new_findings')
            if isinstance(fl, list):
                for j, f in enumerate(fl):
                    if isinstance(f, dict):
                        f = ' — '.join(str(v) for k2, v in f.items() if isinstance(v, str))
                    if isinstance(f, str) and f:
                        out.append((f'{key}-f{j+1}', key, f))
    return out

claims = findings_of(d)
cl_rows = []
for cid, sweep, txt in claims:
    hist = history_for(lambda s, cid=cid: next((t for c, _k, t in findings_of(s) if c == cid), None), cid)
    meth = d[sweep].get('method', '')
    body = (card('Claim / finding', f'<p class="mb-2 font-mono text-sm text-body">{e(cid)} · sweep <span class="text-heading">{e(sweep)}</span></p>'
                 f'<p class="text-base text-heading">{autolink(txt)}</p>')
            + card('Collection method', f'<p class="text-base text-body">{autolink(meth)}</p>')
            + card('History (from git)', timeline_html([(sh, dt, autolink(v)) for sh, dt, v in hist]))
            + related(cid, corpus))
    page(f'cl/{cid}.html', f'Finding {cid}', 'Claim / finding', body, 'cl', cid)
    cl_rows.append(f'<li data-filter-item class="py-2"><a class="{CHIP} break-all font-mono text-sm {LINK}" href="cl/{cid}.html">{e(cid)}</a>'
                   f'<span class="mt-0.5 block text-base text-body">{autolink(txt[:220], depth=0)}{"…" if len(txt) > 220 else ""}</span></li>')

groups = {}
for cid, sweep, txt in claims:
    groups.setdefault(sweep, 0); groups[sweep] += 1
summary = ' · '.join(f'{k} ({v})' for k, v in groups.items())
page('findings.html', 'All findings', f'{len(claims)} findings across {len(groups)} sweeps',
     card('Sweeps', f'<p class="break-words font-mono text-sm text-body">{e(summary)}</p>')
     + f'''<div x-data="filter" class="mb-6 rounded-base border border-default bg-neutral-primary-soft p-5 shadow-xs">
<h2 class="mb-3 text-sm font-semibold uppercase tracking-widest text-body">Findings (newest sweep last)</h2>
<label for="filter" class="mb-2 block text-sm font-medium text-heading">Filter the findings</label>
<input id="filter" type="search" x-model.debounce.150ms="q" autocomplete="off" placeholder="Type a word, a sweep or an outlet" class="block min-h-11 w-full rounded-base border border-default-medium bg-neutral-secondary-medium px-3 text-base text-heading placeholder:text-body focus:border-brand focus:ring-brand">
<p class="mt-3 text-sm text-body" aria-live="polite"><span x-text="shown">{len(claims)}</span> of {len(claims)} shown</p>
<ul class="divide-y divide-default">''' + '\n'.join(cl_rows) + '</ul></div>')

print(f'claim pages: {len(claims)}')
print(f'detail pages: {len(kj_ids)} kj, {len(hy_ids)} hy, {len(inds)} ind, {len(srcs)} src, {len(revs)} data.json revisions')
