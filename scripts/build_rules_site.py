"""Build the static pages in site/rules/ from outputs/rules_v3.json and the study tables.
Run from the repository root, after scripts/rules_v3.py:  python scripts/build_rules_site.py
No network and no external files are used by the pages.
"""
import json
import re
from html import escape as E
from pathlib import Path

import pandas as pd

OUT = Path('site/rules')
OUT.mkdir(parents=True, exist_ok=True)
D = json.load(open('outputs/rules_v3.json', encoding='utf-8'))
S = lambda f: pd.read_csv(f'outputs/study/{f}.csv')

CSS = """
:root{--bg:#f7f7f5;--card:#fff;--text:#191919;--muted:#5f5f5f;--line:#e2e2de;--s1:#257de0;--s2:#f47230}
@media (prefers-color-scheme:dark){:root{--bg:#111;--card:#191919;--text:#efefef;--muted:#a5a5a5;--line:#2e2e2e;--s1:#338ced;--s2:#e76624}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.55 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
main,header .in{max-width:920px;margin:0 auto;padding:0 20px}header{border-bottom:1px solid var(--line);background:var(--card)}
header .in{display:flex;gap:20px;flex-wrap:wrap;align-items:baseline;padding-top:14px;padding-bottom:14px}header b{margin-right:auto}
a{color:var(--s1)}nav a{text-decoration:none;margin-right:16px;color:var(--muted)}nav a[aria-current]{color:var(--text);font-weight:600}
h1{font-size:30px;line-height:1.2;margin:32px 0 8px}h2{font-size:21px;margin:36px 0 10px}h3{font-size:17px;margin:0 0 6px}
.muted{color:var(--muted)}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:16px 18px;margin:12px 0}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px}.tiles .card{margin:0}.num{font-size:30px;font-weight:650}
.scroll{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14.5px}th,td{text-align:left;vertical-align:top;padding:7px 10px;border-bottom:1px solid var(--line)}
.bar{display:grid;grid-template-columns:minmax(120px,240px) 1fr;gap:12px;align-items:center;margin:6px 0;font-size:14px}
.track{position:relative;display:flex;flex-direction:column;gap:2px}.fill{height:14px;border-radius:0 4px 4px 0;background:var(--s1);min-width:2px}
.fill.b{background:var(--s2)}.row{display:flex;align-items:center;gap:8px}.row .fill{flex:none}
.key{display:inline-block;width:12px;height:12px;border-radius:3px;background:var(--s1);margin:0 6px 0 14px}.key.b{background:var(--s2)}
.badge{display:inline-block;font-size:12px;border:1px solid var(--line);border-radius:999px;padding:1px 9px;color:var(--muted);margin-right:6px}
.chip{display:inline-block;background:var(--bg);border:1px solid var(--line);border-radius:6px;padding:0 8px;margin:2px 4px 2px 0;font-size:14px}
.filters{position:sticky;top:0;background:var(--bg);padding:12px 0;display:flex;gap:8px;flex-wrap:wrap;border-bottom:1px solid var(--line);z-index:1}
input,select{font:inherit;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--text)}input{flex:1;min-width:200px}
.src{font-size:13px}@media (max-width:640px){.filters{position:static}.bar{grid-template-columns:1fr;gap:3px}}
tr:target{outline:2px solid var(--s1)}footer{max-width:920px;margin:48px auto;padding:0 20px;color:var(--muted);font-size:13.5px}
"""

JS = """
const q=document.querySelector('#q'),sels=[...document.querySelectorAll('select[data-f]')],items=[...document.querySelectorAll('[data-item]')];
function run(){const t=(q.value||'').toLowerCase();let n=0;
 items.forEach(e=>{const ok=(!t||e.textContent.toLowerCase().includes(t))&&sels.every(s=>!s.value||e.dataset[s.dataset.f]===s.value);e.hidden=!ok;if(ok)n++});
 document.querySelectorAll('[data-group]').forEach(g=>g.hidden=!g.querySelector('[data-item]:not([hidden])'));
 document.querySelector('#count').textContent=n+' shown';}
[q,...sels].forEach(e=>e.addEventListener('input',run));run();
"""

PAGES = [('index.html', 'What we found'), ('rules.html', 'Rules and examples'), ('sources.html', 'Sources')]

def page(name, title, body, script=False):
    nav = ''.join(f'<a href="{f}"{" aria-current=page" if f == name else ""}>{t}</a>' for f, t in PAGES)
    html = (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{title} · BrandLex</title><style>{CSS}</style></head><body><header><div class="in"><b>BrandLex</b><nav>{nav}</nav></div></header>'
            f'<main>{body}</main><footer>A small computational study, frozen at v1.0 (25 December 2026). Not trademark clearance, a domain check, a valuation or a sales prediction.</footer>'
            f'{f"<script>{JS}</script>" if script else ""}</body></html>')
    (OUT / name).write_text(html, encoding='utf-8', newline='\n')

def inline(s):
    s = E(s, quote=False)
    s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
    return re.sub(r'`(.+?)`', r'<code>\1</code>', s)

def table(head, rows):
    return ('<div class="scroll"><table><tr>' + ''.join(f'<th>{h}</th>' for h in head) + '</tr>' +
            ''.join('<tr>' + ''.join(f'<td>{c}</td>' for c in r) + '</tr>' for r in rows) + '</table></div>')

def bars(rows, top, fmt):
    """rows: (label, [value, optional second value])."""
    out = ''
    for label, values in rows:
        inner = ''.join(f'<div class="row" title="{E(label)}: {fmt.format(v)}"><div class="fill{" b" if i else ""}" style="width:{v / top * 82:.1f}%"></div><span>{fmt.format(v)}</span></div>'
                        for i, v in enumerate(values))
        out += f'<div class="bar"><div>{E(label)}</div><div class="track">{inner}</div></div>'
    return out

# ---------- findings ----------
m = S('s10_names_models').set_index('model').auc
models = [('Length only', 'baseline: length only'), ('One measure: how ordinary the letters are', 'one measure: typicality'),
          ('Nine measures together', 'logistic regression (9 measures)'), ('Best of the nine-measure models', 'gradient boosting (9 measures)'),
          ('Letter sequences', 'letter sequences 2-4'), ('Check: labels shuffled', 'control: labels shuffled')]
g = S('s9_ngram_top').set_index('gram')
endings = [(f'ends in {x[0]}', [g.loc[x, 'brand_pct'], g.loc[x, 'word_pct']]) for x in ['a$', 'o$', 'i$', 'x$', 'k$']]
renew = S('s7_by_kind')

tile = lambda n, t: f'<div class="card"><div class="num">{n}</div><div class="muted">{t}</div></div>'
body = ('<h1>What we found, with limited research</h1>'
        '<p>We compared listed brand names with ordinary words, then screened and ranked candidate names. '
        'We can <b>describe and screen</b> names. We <b>cannot say which name people prefer</b>: nobody has rated them yet.</p>'
        '<div class="tiles">' + tile('0.78', 'How well letter sequences tell held-out brand names from words (AUC; 0.50 is guessing)') +
        tile('25,228', 'One-word brand names studied, against a matched set of words') +
        tile('19,857', 'Candidate names scored') + tile('0', 'Human ratings collected') + '</div>'
        '<h2>Brand names look different, mostly in their letter sequences</h2><div class="card">' +
        bars([(a, [m[k]]) for a, k in models], 1.0, '{:.2f}') +
        '<p class="muted">Held-out score (AUC). Higher is better; 0.50 is chance.</p></div>'
        '<h2>Endings that brands use more than words do</h2><div class="card"><p><span class="key"></span>Brand names<span class="key b"></span>Ordinary words</p>' +
        bars(endings, max(v for _, vs in endings for v in vs), '{:.1f}%') + '</div>'
        '<h2>US trademark renewal by type of name</h2><div class="card">' +
        bars([(r.kind.capitalize(), [r.renewed_share * 100]) for r in renew.itertuples()], 50, '{:.0f}%') +
        '<p class="muted">Share of marks renewed, before adjustment. After adjustment the gaps are small.</p></div>'
        '<h2>Other results</h2>' + table(['Question', 'Answer', 'Confidence'], [
            ['Which words become names?', 'Thing words more often (1.42x), adjectives less (0.65x)', 'Tested'],
            ['Do pleasant words get chosen more?', 'Yes, +53% per standard deviation. Association only', 'Tested'],
            ['Do name features predict popularity or renewal?', 'Only weakly: 1 to 2% of popularity; renewal score gain under 0.03', 'Tested'],
            ['Do places differ?', 'Languages yes. US, Australian, Canadian and Dutch lists are hard to tell apart', 'Medium to high'],
            ['Has US naming changed?', 'Slowly for US filers. The 2020 jump to invented words is from foreign filers', 'High'],
            ['Are there natural families of names?', 'None found in spelling', 'Tested'],
            ['Indian regions, religion, accent', 'Not established', 'Inconclusive'],
            ['Which name do people prefer, remember or trust?', 'Unknown', 'Not measured'],
            ['Legal availability, domains, commercial success', 'Not answerable with this data', 'None']]) +
        '<h2>The candidate list</h2><p>Candidates are scored on brand-likeness and crowding (from the study) and on ease and travel (untested rules of thumb), '
        'with weights 30/30/25/15 that are our choice. Only 24 names stay in the top 100 under most of 2,000 other weightings, so <b>rank depends heavily on what you value</b>. '
        '7,278 candidates had no identical US or Canadian filing and no listed name. That is not clearance, and no domain was checked.</p>'
        '<h2>What would settle the open question</h2><p>A rating study is built and unused: 15 or more people, three per block. It could detect a preference for higher-scored names.</p>')
page('index.html', 'What we found', body)

# ---------- rules ----------
def level(r):
    e = r['evidence']
    if e.startswith('Tested'):
        return 'Tested in this study'
    if e.startswith('Law') or e.startswith('Strong (law'):
        return 'Law'
    if e.startswith('Strong') or e.startswith('Moderate'):
        return 'Published: moderate or better'
    return 'Weak, practice or opinion'

def names(value):
    if value.startswith('none'):
        return f'<span class="muted">{E(value)}</span>'
    return ''.join(f'<span class="chip">{E(x.strip())}</span>' for x in re.split(r',\s*(?![^()]*\))', value))

refs = lambda r: ' '.join(f'<a href="sources.html#src{n}">{n}</a>' for n in r['sources'])
body = ('<h1>Rules and examples</h1><p><b>An example shows that a name has the feature, not that the feature made it succeed.</b> '
        'A source supports the rule, not the examples chosen for it.</p>'
        '<h2>Testing one name</h2>' + table(['Step', 'Question', 'Rules', 'Type'], [
            [1, 'Do competitors need this word to say what the product is?', 'L1', 'Stop'],
            [2, 'Does it describe quality, purpose, ingredient or place?', 'L2, L8, L10', 'Stop or weak'],
            [3, 'Can it come to mean "which company", not "what thing"?', 'L1, L7', 'Stop'],
            [4, 'How far is the dictionary meaning from the category?', 'L3, M1', 'Strategy'],
            [5, 'Is there room to build your own associations?', 'M2, M3, L4, M6', 'Strategy'],
            [6, 'Can people hear, say, spell and recall it?', 'F1 to F12, S1 to S13', 'Advantage'],
            [7, 'Will it still fit new products and places?', 'M2, M5', 'Strategy'],
            [8, 'Is it free and safe to use where you sell?', 'L4 to L6, L9, D1, D2', 'Stop']]) +
        '<h2>Where the evidence disagrees</h2>' + table(['Question', 'One side', 'Other side', 'Rules'], [[E(x) for x in row] for row in D['disagree']]) +
        '<h2>All rules</h2><div class="filters"><input id="q" type="search" placeholder="Search a rule or a name, e.g. nike" aria-label="Search">'
        '<select data-f="section" aria-label="Section"><option value="">All sections</option>' +
        ''.join(f'<option>{s}</option>' for s in dict.fromkeys(r['section'] for r in D['rules'])) +
        '</select><select data-f="level" aria-label="Evidence"><option value="">All evidence</option>' +
        ''.join(f'<option>{s}</option>' for s in dict.fromkeys(level(r) for r in D['rules'])) +
        '</select><span id="count" class="muted" aria-live="polite"></span></div>')
for section in dict.fromkeys(r['section'] for r in D['rules']):
    body += f'<section data-group><h2>{section}</h2>'
    for r in (x for x in D['rules'] if x['section'] == section):
        body += (f'<article class="card" id="{r["id"]}" data-item data-section="{section}" data-level="{level(r)}">'
                 f'<h3>{r["id"]}. {inline(r["title"])}</h3><p><span class="badge">{level(r)}</span><span class="muted">{inline(r["evidence"])}</span></p>' +
                 ''.join(f'<p><span class="muted">{inline(x["label"])}</span><br>{names(x["names"])}</p>' for x in r['groups']) +
                 ''.join(f'<p>{inline(n)}</p>' for n in r['notes']) + f'<p class="src muted">Sources: {refs(r)}</p></article>')
    body += '</section>'
body += ('<h2>Keller\'s six criteria</h2>' + table(['Criterion', 'Meaning', 'Rules'], D['keller']) +
         '<h2>Not established</h2><p>Indian regional patterns, religion, accent, and which names people prefer or remember.</p>')
page('rules.html', 'Rules and examples', body, script=True)

# ---------- sources ----------
href = lambda u: u if u.startswith('http') else '../../' + u
opts = lambda key: ''.join(f'<option>{E(v)}</option>' for v in sorted({s[key] for s in D['sources']}))
rows = ''.join(f'<tr id="src{s["n"]}" data-item data-origin="{E(s["origin"])}" data-kind="{E(s["kind"])}"><td>{s["n"]}</td>'
               f'<td><a href="{E(href(s["url"]))}" rel="noopener noreferrer">{E(s["title"])}</a></td><td>{E(s["kind"])}</td><td>{E(s["origin"])}</td><td>{E(s["rules"])}</td></tr>'
               for s in D['sources'])
body = ('<h1>Sources</h1><p>Papers found by this project were mostly read as abstracts or summaries. Sources that came with the two supplied reports '
        '<b>were not opened or re-read</b>. The type is judged from the web address only. The two reports cite some of the same studies.</p>'
        '<div class="filters"><input id="q" type="search" placeholder="Search sources" aria-label="Search">'
        f'<select data-f="kind" aria-label="Type"><option value="">All types</option>{opts("kind")}</select>'
        f'<select data-f="origin" aria-label="Origin"><option value="">All origins</option>{opts("origin")}</select>'
        '<span id="count" class="muted" aria-live="polite"></span></div>'
        f'<div class="scroll"><table><tr><th>#</th><th>Source</th><th>Type</th><th>Came from</th><th>Rules</th></tr>{rows}</table></div>')
page('sources.html', 'Sources', body, script=True)
print('built', [(f, (OUT / f).stat().st_size) for f, _ in PAGES])
