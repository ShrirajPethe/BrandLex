"""Build site/v2/: one combined showcase (study findings, rules, examples, both reports,
candidates, sources) as two styles that share the same data.
Run from the repository root, after scripts/rules_v3.py:  python scripts/build_showcase.py
"""
import base64
import json
import re
import shutil
from html import escape as E
from pathlib import Path

import pandas as pd

from showcase_charts import series, specs

OUT = Path('site/v2')
(OUT / 'img').mkdir(parents=True, exist_ok=True)
read = lambda p: Path(p).read_text(encoding='utf-8')
rules = json.loads(read('outputs/rules_v3.json'))

# ---------- the study report, section by section ----------
rep = read('outputs/study/BrandLex_Study_Report.html')
rep = re.sub(r'<script[\s\S]*?</script>|<style[\s\S]*?</style>', '', rep)
figs = []

def clean(fragment):
    def save(m):
        figs.append(f'img/fig{len(figs) + 1}.png')
        (OUT / figs[-1]).write_bytes(base64.b64decode(m.group(1)))
        return (f'<div class="viz" data-viz="{len(figs) - 1}"></div><details class="orig"><summary>Original figure from the report</summary>'
                f'<img src="{figs[-1]}" loading="lazy" alt="Figure {len(figs)} from the study report"></details>')
    fragment = re.sub(r'<img src="data:image/png;base64,([^"]+)">', save, fragment)
    # the report's captions name its own colours; the interactive charts use the page's colours
    fragment = fragment.replace('blue means lower in brand names', 'the key shows which side means lower in brand names')
    fragment = fragment.replace('Blue: main model with 95% interval; grey dots:', 'Large dots: main model with 95% interval; small dots:')
    fragment = re.sub(r'<(input|select|label)\b[\s\S]*?(</select>|</label>|>)', '', fragment)
    return fragment.replace('<table', '<div class="scroll"><table').replace('</table>', '</table></div>')

sections = re.findall(r'<section[^>]*>([\s\S]*?)</section>', rep)
findings = []
for body in sections:
    m = re.match(r'\s*<h2>([\s\S]*?)</h2>', body)
    head = m.group(1)
    verdict = re.search(r'<span class="v[^"]*">(.*?)</span>', head)
    title = re.sub(r'<span[\s\S]*</span>', '', head).strip()
    code, _, title = title.partition('. ')
    findings.append({'id': code, 'title': title, 'verdict': verdict.group(1) if verdict else '',
                     'html': clean(body[m.end():])})
front = clean(rep[rep.find('<h2'):rep.find('<section')])
tail = clean(rep[rep.rfind('</section>') + 10:].split('</body>')[0])
assert [f['id'] for f in findings] == [f'S{i}' for i in range(1, 15)], [f['id'] for f in findings]

# ---------- the two supplied reports and this project's research notes ----------
def md(text, cite_links=False):
    text = re.sub('\ue200[\\s\\S]*?\ue201', '', text)
    text = re.sub(r'\\([\-\+=\.\*_$&()#\[\]])', r'\1', text)
    def inline(s):
        s = E(s, quote=False)
        if cite_links:
            s = re.sub(r'(?<=[a-z\)”"\*])(\d{1,3})(?=[\.,;:]?(?:\s|$))', r'<sup>\1</sup>', s)
        s = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', s)
        s = re.sub(r'(?<![\*\w])\*(?!\s)(.+?)(?<!\s)\*(?!\*)', r'<i>\1</i>', s)
        s = re.sub(r'`(.+?)`', r'<code>\1</code>', s)
        return re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)', r'<a href="\2" rel="noopener noreferrer">\1</a>', s)
    out, lines, i = [], text.split('\n'), 0
    while i < len(lines):
        s = lines[i].strip()
        if not s:
            i += 1
        elif s.startswith('#'):
            level = min(len(s) - len(s.lstrip('#')) + 2, 5)
            out.append(f'<h{level}>{inline(s.lstrip("#").strip().replace("**", ""))}</h{level}>')
            i += 1
        elif s.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].strip().startswith('|'):
                rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')])
                i += 1
            rows = [r for r in rows if not all(re.fullmatch(r':?-+:?', c) for c in r)]
            out.append('<div class="scroll"><table>' + ''.join(
                '<tr>' + ''.join(f'<{"th" if n == 0 else "td"}>{inline(c)}</{"th" if n == 0 else "td"}>' for c in r) + '</tr>'
                for n, r in enumerate(rows)) + '</table></div>')
        elif re.match(r'(>|[\*\-] |\d+\. )', s):
            quote = s.startswith('>')
            if quote:
                block = []
                while i < len(lines) and lines[i].strip().startswith('>'):
                    block.append(lines[i].strip()[1:].strip())
                    i += 1
                out.append('<blockquote>' + md('\n'.join(block), cite_links) + '</blockquote>')
                continue
            tag = 'ol' if s[0].isdigit() else 'ul'
            items = []
            while i < len(lines) and re.match(r'\s*([\*\-] |\d+\. )', lines[i]):
                items.append(re.sub(r'^\s*([\*\-]|\d+\.) +', '', lines[i]).strip())
                i += 1
            out.append(f'<{tag}>' + ''.join(f'<li>{inline(x)}</li>' for x in items) + f'</{tag}>')
        else:
            out.append(f'<p>{inline(s)}</p>')
            i += 1
    return ''.join(out)

reports = [
    {'id': 'r1', 'title': 'Source 1: Rules of Brand', 'note': 'Supplied AI-assisted report. Its sources were not re-read; its citation markers are removed here (the list is under Sources).',
     'html': md(read('research/originals/Source1_Rules_of_Brand.md'))},
    {'id': 'r2', 'title': 'Source 2: What Makes a Word Brandable', 'note': 'Supplied AI-assisted report, shown as received. Small raised numbers are its own citation numbers. Claims and prices were not verified; some sources are weak.',
     'html': md(read('research/originals/Source2_What_Makes_a_Word_Brandable.md'), cite_links=True)},
    {'id': 'r0', 'title': "This project's research notes", 'note': 'Published rules gathered during the project, mostly from abstracts and summaries.',
     'html': md(read('research/BRANDABILITY_RULES.md'))},
]

# ---------- examples given inside the two reports ----------
G = lambda topic, names, note, src: {'topic': topic, 'names': names.split(', '), 'note': note, 'src': src}
given = [
    G('Arbitrary dictionary words', 'Apple, Amazon, Shell, Ivory, Target, Subway', 'Ordinary word used away from its literal meaning', 'Source 1 and 2'),
    G('Coined words', 'Kodak, Exxon, Xerox, Keurig, Zappos, Nikon', 'Invented; strong protection, meaning must be built', 'Source 1 and 2'),
    G('Suggestive names', 'Netflix, Greyhound', 'Hint at a benefit', 'Source 2'),
    G('Descriptive names', 'Holiday Inn, Sharp, Organic Juice, Ford, DieHard', 'Name a trait or use a surname', 'Source 2'),
    G('Became generic', 'Aspirin, Escalator, Cellophane, Thermos, Zipper, Linoleum, Trampoline, Laundromat', 'Lost or weakened trademark, mostly in the US', 'Source 1 and 2'),
    G('Guarding against generic use', 'Google, Band-Aid, Velcro, Xerox, Dalda', 'Verb or noun use that owners work against', 'Source 2'),
    G('Generic.com and registry cases', 'Booking.com, PhonePe, The Bombay Food Company, OBST, Billy O Naire, Simla, LOSORB, MAGIC MASALA', 'Decisions on descriptive or generic wording', 'Source 1 and 2'),
    G('Sound-alike cases', 'ZEGNA, JENYA, IBUFEN, MEBUFEN, ELEMENTIN, ELEMENTAL, INDI', 'Courts compare marks by ear too', 'Source 2'),
    G('Tested in memory experiments', 'PicturePerfect, Emporium', 'Suggestive name helped one claim, hurt recall of another', 'Source 2'),
    G('Sound symbolism studies', 'Frosh, Frish, Bromley, Brimley, Prozac, Kraft, Kellogg, Intel, Starbucks, Budweiser', 'Vowels and consonants suggest size, speed, weight', 'Source 2'),
    G('Sound devices (Keller)', 'Coca-Cola, Kal Kan, Weight Watchers, Max Pax, American Airlines, Black & Decker, Wisk, Chevy, Aspergum, Duracell, Bic', 'Alliteration, rhyme, clipping, blending, plosives', 'Source 2'),
    G('Repetition and palindromes', 'Lululemon, Laffy Taffy, Sonos, Kayak', 'Repeated or mirrored sounds', 'Source 2'),
    G('Smooth invented strings', 'Zovia, Lumio, Kavor', 'Offered by domain writers as easy to say; tkxmn and brnzd as the opposite', 'Source 2'),
    G('Lexicon Branding names', 'Pentium, BlackBerry, Swiffer, Febreze, Sonos, PowerBook, Dasani, Impossible, Outback, Turo, Windsurf, Vercel', 'Agency examples', 'Source 2'),
    G('Watkins: spelling-challenged', 'Svbtle, Twyxt, Houzz, Xobni', 'Named as faults by one author', 'Source 2'),
    G('Watkins: copycat, restrictive, annoying, tame', 'Chatter, Yammer, 99c Only Stores, 24-Hour Fitness, Diapers.com, Vungle, DocuSign, Enfagrow', 'One author’s opinion; a review disputes parts of it', 'Source 2'),
    G('Watkins: obscure or hard to say', 'M202, Eukanuba, SPQR, THX, TCHO, Alter Eco, Aneres', 'Same list', 'Source 2'),
    G('Counter-examples to strict rules', 'Flickr, Google', 'Succeeded despite breaking them', 'Source 2'),
    G('Translation stories that are myths', 'Chevrolet Nova, Ford Pinto, Coca-Cola wax tadpole', 'Check lore before relying on it', 'Source 2'),
    G('Translation stories unproven', 'Pepsi ancestors slogan, KFC, Parker Pen', 'No solid primary evidence', 'Source 2'),
    G('Documented cultural problems', 'Honda Fitta, Mitsubishi Pajero, Hyundai Kona, Audi e-tron, Toyota MR2, Renault Arkana, Kiri, Schweppes, Ayds, Mayochup, Siri, IKEA Lufsig', 'Sound or script problems in some market', 'Source 2'),
    G('Dictionary .com sales reported', 'Shop.com, AI.com, Voice.com, Chat.com, Rocket.com, Icon.com, Crypto.com', 'Prices unverified; see the report table', 'Source 2'),
]

# ---------- candidates, sources, headline numbers ----------
c = pd.read_csv('outputs/apply/ranked_pool.csv')
cands = [[r.name_, r.family, round(r.brandlike), round(r.uncrowded), round(r.ease), round(r.travel), round(r.composite, 1),
          int(r.new_rank), '' if pd.isna(r.review_flags) else str(r.review_flags), int(bool(r.no_exact_use_found))]
         for r in c.rename(columns={'name': 'name_'}).sort_values('new_rank').itertuples()]
S = lambda f: pd.read_csv(f'outputs/study/{f}.csv')
m = S('s10_names_models').set_index('model').auc
g = S('s9_ngram_top').set_index('gram')
nums = {
    'auc': round(float(m['letter sequences 2-4']), 2),
    'models': [[a, round(float(m[k]), 2)] for a, k in [('Length only', 'baseline: length only'), ('Typicality', 'one measure: typicality'),
               ('Nine measures', 'logistic regression (9 measures)'), ('Best tree model', 'gradient boosting (9 measures)'),
               ('Letter sequences', 'letter sequences 2-4'), ('Shuffled check', 'control: labels shuffled')]],
    'endings': [[x[0], round(float(g.loc[x, 'brand_pct']), 1), round(float(g.loc[x, 'word_pct']), 1)] for x in ['a$', 'o$', 'i$', 'x$', 'k$']],
    'renewal': [[r.kind.capitalize(), round(r.renewed_share * 100, 1)] for r in S('s7_by_kind').itertuples()],
}
viz = specs()
assert len(viz) == len(figs), (len(viz), len(figs))
for key, rows, names, unit, title, top in [
        ('models', nums['models'], ['AUC'], '', 'Telling brand names from words (held-out AUC, 0.5 is chance)', 1),
        ('endings', [['ends in ' + e[0], e[1], e[2]] for e in nums['endings']], ['Brand names', 'Ordinary words'], '%', 'Endings: brand names against ordinary words', None),
        ('renewal', nums['renewal'], ['renewed'], '%', 'US trademarks renewed, by type of name (before adjustment)', None)]:
    viz.append(dict(type='bars', title=title, rows=[r[0] for r in rows], unit=unit, digits=2 if key == 'models' else 1,
                    series=[series(n, [r[i + 1] for r in rows]) for i, n in enumerate(names)], **({'domain': [0, top]} if top else {})))
sources = [dict(s, url=s['url'] if s['url'].startswith('http') else '../../' + s['url']) for s in rules['sources']]
data = dict(findings=findings, front=front, tail=tail, rules=rules['rules'], disagree=rules['disagree'], keller=rules['keller'],
            sources=sources, reports=reports, given=given, nums=nums, cands=cands, viz=viz)
(OUT / 'data.js').write_text('window.BL=' + json.dumps(data, ensure_ascii=False, separators=(',', ':')) + ';\n', encoding='utf-8', newline='\n')
for f in Path('scripts/showcase').iterdir():
    shutil.copy(f, OUT / f.name)
print(f'findings {len(findings)}, figures {len(figs)}, rules {len(data["rules"])}, sources {len(sources)}, '
      f'given examples {sum(len(x["names"]) for x in given)}, candidates {len(cands)}, data.js {(OUT / "data.js").stat().st_size // 1024} KB')
