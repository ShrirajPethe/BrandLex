"""Build RULES_AND_EXAMPLES_V3.md (version 2 plus Source 2) and outputs/rules_v3.json for the web pages.
Run from the repository root:  python scripts/rules_v3.py   (this also rewrites version 2, unchanged)
"""
import csv
import json
import re
import runpy
from urllib.parse import urlparse

import cmudict
import pandas as pd

v2 = runpy.run_path('scripts/rules_v2.py')
SRC, RULES, blocks, B, A, have = (v2[k] for k in ['SRC', 'RULES', 'blocks', 'B', 'A', 'have'])
NEW2, EXTRA2 = v2['NEW'], v2['EXTRA']
P = cmudict.dict()

S2 = {int(r['n']): r for r in csv.DictReader(open('research/originals/Source2_citations.csv', encoding='utf-8'))}
url_key = {url: k for k, (_, url) in SRC.items()}

def s2(*ns):
    """Source keys for Source 2 citation numbers, reusing an existing entry with the same link."""
    out = []
    for i in ns:
        url = S2[i]['url']
        if url not in url_key:
            url_key[url] = f's2_{i}'
            SRC[f's2_{i}'] = (S2[i]['title'].strip(), url)
        out.append(url_key[url])
    return ' '.join(out)

SRC['source2'] = ('Source 2: "What Makes a Word Brandable" (research report supplied by the project owner)',
                  'research/originals/Source2_What_Makes_a_Word_Brandable.md')

# ---------- examples ----------
phones = lambda w: [re.sub(r'\d', '', p) for p in P.get(w, [[]])[0]]

def take(pool, test, k=5):
    return [w for w in pool if len(w) >= 4 and test(w)][:k]

def stored(words):
    return [f'{w} ({"in stored names" if w in have else "not in stored names"})' for w in words]

def hand(d):
    return [f'{w} ({note})' for w, note in d.items() if w in have]

NEW = {}
def rule(rid, title, strength, groups, note, sources):
    NEW[rid] = title
    body = [f'### {rid}. {title}', f'*Evidence: {strength}*', '']
    body += [f'- **{g}:** {", ".join(x) if x else "none: no stored name has this"}' for g, x in groups]
    blocks[rid] = '\n'.join(body + ['', note])
    RULES[rid] = sources

STOPS, FRIC = set('P T K B D G'.split()), set('F V S Z'.split())
rule('S11', 'Hissing sounds (f, v, s, z) suggest smaller, lighter and faster than stops (p, t, k, b, d, g)', 'Weak to moderate',
     [('Starts with f, v, s or z: listed brands', take(B, lambda w: phones(w)[:1] and phones(w)[0] in FRIC)),
      ('Starts with a stop: listed brands', take(B, lambda w: phones(w)[:1] and phones(w)[0] in STOPS)),
      ('Starts with f, v, s or z: candidates', take(A, lambda w: w[0] in 'fvsz')),
      ('Starts with a stop: candidates', take(A, lambda w: w[0] in 'ptkbdg'))],
     'Listed brands are matched by pronunciation, candidates by first letter. It suggests a feeling; it does not rank names.', s2(66, 76))
rule('S12', 'Later-learned sounds (sh, th, s, z) are rated better suited to luxury goods', 'Weak (few studies)',
     [('With sh or th: listed brands', take(B, lambda w: {'SH', 'TH'} & set(phones(w)))),
      ('With sh or th: candidates', take(A, lambda w: 'sh' in w or 'th' in w))],
     'The same source notes that "th" is the rarest hissing sound among top brands, so suiting luxury and being common are different things.', s2(73, 68))
TOP = {'S', 'M', 'L'}
rule('S13', 'Some sounds are more common in top brands than in brand names generally: s, m, l, the "o" of posh, "ee"', 'Correlation only (100 top brands)',
     [('Listed brands with two or more of s, m, l', take(B, lambda w: len(TOP & set(phones(w))) >= 2)),
      ('Listed brands with "ee"', take(B, lambda w: 'IY' in phones(w)))],
     'Under-represented in the same study: r, w, short "i" (Intel), "a" (Amazon). Adding non-English brands reversed the pattern for starting stops, and managers may pick fashionable sounds. See S9.',
     s2(46, 69, 68))
rule('F10', 'Sound devices make a name easier to hold: alliteration, rhyme, repetition, clipping, sound-imitating words', 'Textbook list; tested mainly for repetition (S5)',
     [('Repetition or rhyme (tagged by hand)', hand({'lululemon': 'repeated lu', 'tiktok': 'tick-tock', 'kitkat': 'kit-kat', 'bonbon': 'full repeat', 'coca': 'co-ca'})),
      ('Clipped forms (tagged by hand)', hand({'chevy': 'Chevrolet', 'fedex': 'Federal Express', 'intel': 'integrated electronics', 'cisco': 'San Francisco'})),
      ('Sound-imitating (tagged by hand)', hand({'twitter': 'bird chatter', 'swoosh': 'rush of air', 'wisk': 'whisk', 'zoom': 'fast movement'}))],
     'Hand-tagged from general knowledge; the stored data has no sound-device tag.', s2(11))
rule('F11', 'Alternating consonant and vowel is sayable in every language; long consonant clusters are not', 'Linguistic description; not tested on brand success',
     [('Alternating throughout: listed brands', take(B, lambda w: re.fullmatch(r'(?:[^aeiou][aeiou]){2,4}', w))),
      ('Alternating throughout: candidates', take(A, lambda w: re.fullmatch(r'(?:[^aeiouy][aeiou]){2,4}', w))),
      ('Four or more consonant letters together: listed brands', take(B, lambda w: re.search(r'[^aeiouy]{4}', w), 4))],
     'Well-known brands in the last group show that a cluster does not stop a name succeeding.', s2(59, 60, 8))
rule('F12', 'A name that reads the same backwards has a visual rhythm', 'Practitioner opinion only',
     [('Palindromes: listed brands', take(B, lambda w: w == w[::-1])), ('Palindromes: candidates', take(A, lambda w: w == w[::-1]))],
     'No study of brand outcomes was given.', s2(62))
MOD = ('hyper', 'extra', 'super', 'luxe', 'ultra')
rule('M6', 'Avoid trendy boosters (hyper, super, extra, ultra, luxe) and long strings of words', 'Practitioner and small-business studies',
     [('Uses a booster: listed brands', take(B, lambda w: w.startswith(MOD) and len(w) > 5)),
      ('Uses a booster: candidates', take(A, lambda w: w.startswith(MOD) and len(w) > 5))],
     'The concern is that boosters are shared by many names and add little difference.', s2(93))
rule('M7', 'Concrete nouns and action verbs read as more brandable than abstract words', 'Vendor claim (domain appraisal tool)',
     [('Words the source gives', stored(['clay', 'voice', 'grow', 'deploy'])), ('The abstract contrast it gives', stored(['durable']))],
     'This is a domain seller describing its own price model. It fits F8 and B4 but does not prove them.', s2(7))
rule('L8', 'Respelling a descriptive word does not make it yours (PhonePe: "Pe" sounds like "Pay")', 'Law (India, Delhi High Court 2021)',
     [('Case example', stored(['phonepe']))],
     'The court gave no monopoly over the descriptive part. Sales volume alone also does not prove a descriptive name has become distinctive.', s2(13, 65))
rule('L9', 'Apply only for the goods and services you really plan to sell', 'Law (UK Supreme Court 2024)',
     [('Case example (SkyKick v Sky)', stored(['sky']))],
     'Very broad wording such as "computer software" can be struck out as bad faith. This is about the filing, not the name.', s2(101, 102, 103))
rule('L10', 'In the EU, a word that describes the goods in any member language can be refused', 'Law',
     [('Case example (German for "fruit", refused for food)', stored(['obst']))],
     'Check the meaning in every language of the markets you file in, not only English.', s2(9, 100))
rule('D1', 'A name shared with a common word or a bigger namesake is easily confused by AI answer engines', 'Practitioner reports, not peer reviewed',
     [('Dictionary-word brands that need context', stored(['apple', 'amazon', 'shell', 'target', 'subway']))],
     'Suggested remedy: one exact spelling everywhere, a short category label beside it, and matching facts on independent sites. The same sources advise against renaming only for this.',
     s2(30, 19, 33))
rule('D2', 'For a web address: short enough to type (about 6 to 14 letters), no hyphens or ambiguous digits', 'Domain-trade practice',
     [('6 to 14 letters: candidates', take(A, lambda w: 6 <= len(w) <= 14)),
      ('Over 14 letters: listed brands', take(B, lambda w: len(w) > 14, 4))],
     'A keyword in the address gives no search advantage, according to the source\'s quotations from Google staff. Availability was not checked for any name here.', s2(3, 7, 115))

EXTRA = dict(EXTRA2)
def extra(rid, text, sources):
    EXTRA[rid] = (EXTRA.get(rid, '') + f'\n\n**Source 2 adds:** {text}').strip()
    RULES[rid] += ' ' + sources

extra('S1', 'The "ee" sound is common in top brands but the short "i" of Intel is not. The "oo" sound can evoke disgust.', s2(46, 69))
extra('S2', 'Mouth position also scales size: t, d, n smaller than p, b, m, smaller than k, g (a 1933 finding).', s2(72))
extra('S5', 'The liking came from emotion and disappeared when emotion was suppressed. Full repetition suited mass-market but not luxury goods. Repeating the brand name inside a slogan lowered liking of the slogan.', s2(48, 75, 49))
extra('F1', 'In two markets, stocks with pronounceable ticker codes did better on the first day (13.45% against 9.67%), and the difference faded after that. A separate thesis found no effect on trading volume.', s2(50, 52, 53))
extra('F4', 'A review names Flickr as a success despite a dropped vowel, so treat spelling lists as friction warnings, not bans.', s2(64))
extra('L1', 'US examiners still refuse most "generic.com" names at first; five years of use is usually not enough.', s2(20, 35))
extra('L5', 'Indian courts compare by ear: JENYA was held too close to ZEGNA, while IBUFEN and MEBUFEN were not.', s2(65))
extra('L7', 'Use the mark as an adjective before a plain noun. Loss is country by country: Aspirin and Thermos are still protected in some places.', s2(39, 18, 34))
extra('M2', 'This rests on the same 1998 experiment as Source 1, so it is not a second confirmation.', s2(12))
extra('M5', 'Several famous translation failures are myths (Chevy Nova sold well); others are documented (Honda renamed "Fitta" before launch). Screen by spoken sound and local script with native speakers.', s2(94, 95, 114))

# ---------- order, numbering, text ----------
SECTIONS = [('Found in this study', [f'B{i}' for i in range(1, 8)]), ('Sound', [f'S{i}' for i in range(1, 14)]),
            ('Spelling and fluency', [f'F{i}' for i in range(1, 13)]), ('Meaning', [f'M{i}' for i in range(1, 8)]),
            ('Legal screens', [f'L{i}' for i in range(1, 11)]), ('Online', ['D1', 'D2'])]
assert set(blocks) == {r for _, ids in SECTIONS for r in ids} == set(RULES)

order = []
def num(k):
    if k not in order:
        order.append(k)
    return order.index(k) + 1

cite = lambda keys: ' '.join(f'[[{n}]](#src{n})' for n in dict.fromkeys(num(k) for k in keys.split()))

S1_URLS = {r['url'] for r in v2['S1CSV'].values()}
S2_URLS = {r['url'] for r in S2.values()}

def origin(k):
    url = SRC[k][1]
    if k.startswith('o_'):
        return 'own data'
    if k in ('source1', 'source2'):
        return k.replace('source', 'Source ')
    got = [n for n, s in [('Source 1', S1_URLS), ('Source 2', S2_URLS)] if url in s]
    return ', '.join(got) or 'research pass'

def kind(k):
    url = SRC[k][1]
    if not url.startswith('http'):
        return 'this project' if k.startswith('o_') else 'supplied report'
    h = urlparse(url).netloc.lower()
    test = lambda *a: any(x in h for x in a)
    if test('your-website.com'):
        return 'unreliable (placeholder site)'
    if test('uspto', 'supremecourt', 'gov.uk', 'wipo', 'euipo', 'ipindia', 'indiacode.nic', 'law.cornell', 'justia', 'nber'):
        return 'official or court text'
    if test('scribd', 'studocu', 'homeworkforyou', 'skills.rest'):
        return 'unofficial copy or listing'
    if test('consensus.app', 'pnas', 'sagepub', 'sciencedirect', 'tandfonline', 'wiley', 'oup.com', 'degruyter', 'repec', 'emerald', 'aclanthology', 'smjournal', 'ceon.rs', 'pubmed', 'pmc.ncbi', 'psychologicalscience', 'researchgate', 'semanticscholar', 'doi.org', 'proquest'):
        return 'research paper or listing'
    if test('.edu', '.ac.', 'digitalcommons', 'research-collection', 'thesis', 'aaltodoc', 'esource', 'princeton'):
        return 'university page, thesis or repository'
    if test('wikipedia'):
        return 'encyclopedia'
    return 'firm, trade or blog page'

v2text = open('RULES_AND_EXAMPLES_V2.md', encoding='utf-8').read()
order_table = re.search(r'\| Step \| Question.*?(?=\n\n)', v2text, re.S)[0]
order_table = order_table.replace('F1 to F9, S1 to S10', 'F1 to F12, S1 to S13').replace('| L4, L5, L6 |', '| L4 to L6, L8 to L10, D1, D2 |')

md = ['# Rules and examples, version 3', '',
      f'{len(RULES)} rules, each with sources and names from the stored data. Versions [1](RULES_AND_EXAMPLES.md) and [2](RULES_AND_EXAMPLES_V2.md) are unchanged.', '',
      '**An example shows that a name has the feature, not that the feature made it succeed.** A source supports the rule, not the examples chosen for it.', '',
      '**How far the sources were checked:** papers found by this project were mostly read as abstracts or summaries. Sources that came with the two supplied reports were not opened or re-read; their links were only tested for a response. '
      'Source 1\'s sources are attached by topic; Source 2\'s follow its own numbering. The two reports cite some of the same studies, so agreement between them is not independent evidence.', '',
      '## A test order for one name', '', order_table, '']
for name, ids in SECTIONS:
    md += [f'## {name}', '']
    for rid in ids:
        text = re.sub(r'^(\*Evidence:.*\*)$', lambda m: f'{m[1]}  \n**Sources:** {cite(RULES[rid])}', blocks[rid], count=1, flags=re.M)
        md += [text + (f'\n\n{EXTRA[rid]}' if rid in EXTRA else ''), '']

DISAGREE = [
    ('Short or long names', 'Naming practice and Kodak\'s founder say keep it short', 'For invented names, recognition improved with length in one study', 'F2'),
    ('Dictionary or coined words', 'Domain buyers pay most for single dictionary words', 'Trademark law and AI search favour coined words', 'L3, D1'),
    ('Starting stop sounds', 'Older studies: better recall', 'The pattern reversed when non-English brands were added', 'S9, S13'),
    ('Unusual spelling', 'Helps less familiar names get noticed', 'Lowers willingness to support an unfamiliar brand', 'F4, F5'),
    ('Suggestive names', 'Better recall of the matching benefit', 'Worse recall of later, different benefits', 'M2'),
    ('Easy or unusual', 'Easy names are liked and trusted more', 'This study found brand names use less ordinary letter patterns than words', 'F1, B1'),
]
md += ['## Where the evidence disagrees', '', '| Question | One side | Other side | Rules |', '|---|---|---|---|']
md += [f'| {a} | {b} | {c} | {d} |' for a, b, c, d in DISAGREE] + ['']

KELLER = [('Memorable', 'easily recognised and recalled', 'F5 to F10'), ('Meaningful', 'says something about category or benefit', 'M1, M2'),
          ('Likable', 'pleasant, with imagery', 'B5, F8, S5'), ('Transferable', 'works for new products and places', 'M2, M5'),
          ('Adaptable', 'can be updated over time; a name is the hardest element to change', 'M2'), ('Protectable', 'can be registered and defended', 'L1 to L10')]
md += [f'## Keller\'s six criteria, mapped to the rules {cite("source2 " + s2(4))}', '', '| Criterion | Meaning | Rules |', '|---|---|---|']
md += [f'| {a} | {b} | {c} |' for a, b, c in KELLER] + ['']
md += ['## Principles that cannot be checked from a name alone', '',
       f'- **A brand word tells people "whose", not only "what".** {cite("tmep uspto source1 source2")}',
       f'- **Brandability is potential; brand equity is what the market has learned.** {cite("keller93 assoc source1")}',
       f'- **People must treat it as the same name each time.** {cite("multi source1")}',
       f'- **What people like and what they remember can differ.** Shown for slogans. {cite("slogans")}', '',
       '## Not established', '',
       'This study did not establish Indian regional patterns, religion, accent, or which names people prefer or remember. Domain prices in Source 2 are left out of the rules: they were not verified and one cites a placeholder website.', '',
       '## Sources', '']
md += [f'<a id="src{i}"></a>{i}. [{SRC[k][0]}]({SRC[k][1]}) ({origin(k)}; {kind(k)})\n' for i, k in enumerate(order, 1)]
open('RULES_AND_EXAMPLES_V3.md', 'w', encoding='utf-8', newline='\n').write('\n'.join(md))

sources = [dict(n=i, origin=origin(k), kind=kind(k), title=SRC[k][0], url=SRC[k][1], rules=' '.join(r for r in RULES if k in RULES[r].split()))
           for i, k in enumerate(order, 1)]
pd.DataFrame(sources).to_csv('research/SOURCES_V3.csv', index=False)

rules = []
for name, ids in SECTIONS:
    for rid in ids:
        text = blocks[rid]
        head, evidence = re.match(r'### \w+\. (.*)\n\*Evidence: (.*)\*', text).groups()
        rest = text.split('\n', 2)[2].strip()
        groups = [dict(label=a, names=b) for a, b in re.findall(r'^- \*\*(.+?):\*\* (.*)$', rest, re.M)]
        notes = [p for p in (re.sub(r'^- \*\*.*$', '', rest, flags=re.M) + '\n\n' + EXTRA.get(rid, '')).split('\n\n') if p.strip()]
        rules.append(dict(id=rid, section=name, title=head, evidence=evidence, groups=groups, notes=[p.strip() for p in notes],
                          sources=list(dict.fromkeys(order.index(k) + 1 for k in RULES[rid].split()))))
json.dump(dict(rules=rules, sources=sources, disagree=DISAGREE, keller=KELLER), open('outputs/rules_v3.json', 'w', encoding='utf-8'), indent=1)
print(len(rules), 'rules,', len(sources), 'sources')
print(pd.Series([s['kind'] for s in sources]).value_counts().to_string())
for rid in NEW:
    print(rid, [(g['label'][:28], g['names'][:90]) for r in rules if r['id'] == rid for g in r['groups']])
