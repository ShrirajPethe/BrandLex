"""Build RULES_AND_EXAMPLES_V2.md: the V1 rules, each with sources, plus rules added from Source 1.
Run from the repository root, after scripts/rule_examples.py:  python scripts/rules_v2.py
"""
import csv
import re
import pandas as pd

C = 'https://consensus.app/papers/details/w:{}/?utm_source=claude_code'
S1CSV = {int(r['n']): r for r in csv.DictReader(open('research/originals/Source1_citations.csv', encoding='utf-8'))}

# ---------- sources: key -> (label, url or file) ----------
SRC = {}
def add(key, label, url):
    SRC[key] = (label, url)

def s1(key, n, label):
    add(key, label, S1CSV[n]['url'])

# found by the research pass in this project (read as abstracts or summaries unless noted in research/BRANDABILITY_RULES.md)
add('lowrey07', 'Lowrey & Shrum 2007, phonetic symbolism and brand preference', 'https://uploads.strikinglycdn.com/files/55a920cc-934e-4933-b75f-2fa2386a1fb6/Lowrey%20Shrum%202007%20JCR%20Phonetic.pdf?id=101104')
add('shrum12', 'Shrum et al. 2012, replication with bilinguals', C.format('5df68826-9763-4cfd-9353-99ec8517da7e'))
add('doyle11', 'Doyle et al. 2011, letter shape as a rival explanation', C.format('ba1427e6-b89c-4faf-9d6f-482891c371b8'))
add('pathak20', 'Pathak et al. 2020, voiced and voiceless consonants', C.format('8537f123-dd9d-4ef9-9ef2-039aaeef1f05'))
add('oxford', 'Oxford review summarising Klink 2000', 'https://ora.ox.ac.uk/objects/uuid:39ccf1b1-1b79-497f-944c-a7e3f815ecbc/files/rpn89d721s')
add('cwiek21', 'Cwiek et al. 2021, round and spiky across 25 languages', C.format('16b79b5c-349d-41d9-8f79-905551b2a929'))
add('curve', 'Letter curvature as the dominant cue for literate readers', C.format('6af7e1cc-e88a-4b49-a92f-1d0d975c1ed9'))
add('argo10', 'Argo et al. 2010, repeated sounds spoken aloud', C.format('2d572807-7769-46c1-aaf8-691eebe9d9a7'))
add('redup', 'Reduplication and expectations', C.format('db9861d4-61b9-499b-bcfb-01cf5dc36867'))
add('pogacar21', 'Pogacar et al. 2021, feminine-form names', C.format('81343b86-553e-4555-89c3-6c2e4a71bfca'))
add('masch24', 'Maschmann et al. 2024, consonant onsets', C.format('fddddcd5-c021-4b1d-af00-6d085802ab91'))
add('nasal', 'Nasal codas and brand warmth, J. Product & Brand Management', 'https://www.emerald.com/jpbm/article-abstract/doi/10.1108/JPBM-12-2024-5637/1361512/Nasal-codas-reduce-brand-warmth-and-preference-a?redirectedFrom=fulltext')
add('lowrey03', 'Lowrey, Shrum & Dubitsky 2003, 480 brands (copy of the paper)', 'https://uploads.strikinglycdn.com/files/55a920cc-934e-4933-b75f-2fa2386a1fb6/Lowrey%20et%20al%202003%20JA%20Phonetic.pdf?id=101109')
add('kletter', 'Re-analysis of the initial-K claim', C.format('89e1f330-914e-4bde-9d76-277c9f0dedc9'))
add('loffler24', 'Loeffler et al. 2024, pronounceability, 1,183 people', C.format('2f4ceac5-f80e-46d1-bc8a-ef0b9b90529b'))
add('ebay', 'Silva et al. 2017, eBay usernames and trust', C.format('5b9d5107-658c-4bd9-9e1f-9585ed9ba27c'))
add('bahnik17', 'Bahnik & Vranka 2017, failed generalisation of fluency and risk', 'https://www.psychologicalscience.org/journals/psychological-science/0956797616685770/')
add('mahmood26', 'Mahmood et al. 2026, name length, 7,775 brands', C.format('fced7bfb-2f0a-4904-83ee-31490e270c74'))
add('zee26', 'Zee et al. 2026, policy brief on name length', 'https://smit.research.vub.be/en/policy-brief-94-rightsizing-brand-names-the-effects-of-brand-name-length-on-brand-name-attitude-and')
add('freq', 'Word frequency helps or harms memory by task', C.format('011d58ef-8fe2-40f0-969e-8098ba570597'))
add('freqnull', 'No frequency effect with tightly controlled words', C.format('9ed4a6b5-75dc-46b1-a73f-efcd75cb1a0f'))
add('smith25', 'Smith et al. 2025, minor misspellings', C.format('186513ec-88e9-46ea-be86-b043c199df27'))
add('malm02', 'Malmberg et al. 2002, rare letters and recognition', C.format('1fedcb3b-2ff4-432e-b600-9a83d90fb192'))
add('justi17', 'Justi et al. 2017, fewer word neighbours', C.format('74320c3e-a423-41ca-9194-8a3ada2d5cf7'))
add('coane15', 'Coane et al. 2015, non-word and word brands in recall', C.format('f4827c69-39c8-48fe-8ea4-ef1665f2abe4'))
add('robert87', 'Robertson 1987, imagery and brand memory', 'https://zendy.io/title/10.1002/mar.4220040103')
add('kohli00', 'Kohli et al. 2000, meaningful names', C.format('723f2c82-9739-4467-a64f-4a7f00c98e7b'))
add('guzman', 'Guzman & Stern, NBER w20954, eponymous startups', 'https://www.nber.org/papers/w20954')
add('eponymy', 'Belenzon et al. summary, eponymous small firms', 'https://www.fuqua.duke.edu/duke-fuqua-insights/chatterji-eponymy')
add('beebe', 'Beebe & Fromer, running out of trademarks', 'https://law.nyu.edu/news/ideas/Barton-Beebe-Jeanne-Fromer-running-out-of-trademarks')
add('manual', 'IP India draft Manual of Trade Marks, 2015 copy', 'https://www.jetro.go.jp/ext_images/world/asia/in/ip/pdf/manual_of_trade_marks_201503_en.pdf')
add('cadila', 'Commentary on phonetic similarity in Indian courts (Cadila)', 'https://www.mondaq.com/india/trademark/1113710/how-much-do-phonetic-similarities-matter-in-trademark-disputes')
add('tmep_tr', 'TMEP 1207.01(b)(vi), foreign equivalents', 'https://www.bitlaw.com/source/tmep/1207-01-b-vi-B.html')

# from Source 1 (its citation list; not opened or re-read for this project)
s1('uspto', 1, 'USPTO, strong trademarks')
s1('tmep', 2, 'USPTO TMEP 1200, distinctiveness')
s1('tmact', 3, 'India, Trade Marks Act 1999')
s1('keller93', 7, 'Keller 1993, customer-based brand equity')
s1('assoc', 8, 'Characteristics of memory associations and brand equity (1996)')
s1('wipo', 9, 'WIPO, Making a Mark (India guide)')
s1('booking', 10, 'USPTO v. Booking.com, US Supreme Court 2020')
s1('google', 11, 'Elliott v. Google, 9th Cir. 2017')
s1('byu', 12, 'Going Generic, BYU Law Review 50(1)')
s1('multi', 13, 'Brand names as multimodal constructions')
s1('memory03', 14, 'Relation between brand-name linguistics and memory (journal page of the 2003 study)')
s1('fluency', 15, 'Meaning or sound? Fluency, recall and willingness to buy')
s1('keller98', 16, 'Keller et al. 1998, suggestive names and recall')
s1('yorkston', 17, 'Yorkston & Menon 2004, A Sound Idea')
s1('snyre', 18, 'Phonesthemes give non-words meaning, J. Consumer Psychology')
s1('slogans', 19, 'Intel Inside: linguistic properties of slogans (slogans, not names)')
s1('costello', 20, 'Costello et al., "Choozing" the best spelling')
s1('exposure', 21, 'Creating brand identity: meaningful names over repeated exposure')
s1('moke', 22, 'Moke America v. Moke International, 4th Cir. 2025')
s1('bombay', 23, 'IP India examination record (Source 1: Bombay Food Company refusal)')
s1('basic', 25, 'USPTO, Basic Facts About Trademarks')
add('source1', 'Source 1: "Rules of Brand" (research report supplied by the project owner)', 'research/originals/Source1_Rules_of_Brand.md')

# this project's own data
for key, label, path in [('o_auc', 'Study S10, held-out model comparison', 'outputs/study/s10_names_models.csv'),
                         ('o_feat', 'Study S1, brand and word features by language', 'outputs/study/s1_features.csv'),
                         ('o_gram', 'Study S9, letter sequences', 'outputs/study/s9_ngram_top.csv'),
                         ('o_cat', 'Study S9, word categories', 'outputs/study/s9_word_categories.csv'),
                         ('o_pleas', 'Study S8, preference proxies', 'outputs/study/s8_effects.csv'),
                         ('o_renew', 'Study S7, US renewal', 'outputs/study/s7_by_kind.csv'),
                         ('o_crowd', 'Study S6, crowding', 'outputs/study/s6_crowding.csv'),
                         ('o_yc', 'Earlier kit, Y Combinator outcomes', 'legacy/brandkit/results/yc_outcomes.csv'),
                         ('o_dict', 'Earlier kit, which dictionary words became names', 'legacy/brandkit/results/dictword_logit.csv'),
                         ('o_screen', 'Study S12, scoring and meaning screen', 'scripts/study/s12_candidates.py')]:
    add(key, label, path)

RULES = {
    'B1': 'o_auc', 'B2': 'o_feat', 'B3': 'o_gram', 'B4': 'o_cat', 'B5': 'o_pleas', 'B6': 'o_renew', 'B7': 'o_crowd o_renew beebe',
    'S1': 'lowrey07 shrum12 yorkston doyle11 source1', 'S2': 'pathak20', 'S3': 'oxford', 'S4': 'cwiek21 curve', 'S5': 'argo10 redup',
    'S6': 'pogacar21', 'S7': 'masch24', 'S8': 'nasal', 'S9': 'lowrey03 memory03 kletter', 'S10': 'snyre source1',
    'F1': 'loffler24 ebay fluency bahnik17', 'F2': 'mahmood26 zee26 ebay', 'F3': 'slogans freq freqnull', 'F4': 'costello smith25',
    'F5': 'lowrey03 memory03 smith25', 'F6': 'lowrey03 memory03', 'F7': 'malm02 justi17 coane15', 'F8': 'robert87 slogans', 'F9': 'lowrey03 memory03 source1',
    'M1': 'keller98 kohli00 exposure wipo', 'M2': 'keller98 keller93 source1', 'M3': 'o_dict assoc', 'M4': 'o_yc guzman eponymy', 'M5': 'uspto tmep_tr o_screen',
    'L1': 'uspto tmep tmact booking source1', 'L2': 'tmact manual uspto bombay', 'L3': 'uspto tmep wipo basic', 'L4': 'beebe manual',
    'L5': 'cadila tmact basic', 'L6': 'manual tmact', 'L7': 'google byu moke source1',
}

# ---------- added rules ----------
n = pd.read_parquet('outputs/nlp_study/names_with_subgroups.parquet')
B = n[(n.tier == 'A') & (n.n_tokens == 1) & n.name_key.str.fullmatch('[a-z]{3,15}')].drop_duplicates('name_key')
B = list(B.sort_values(['n_sources', 'name_key'], ascending=[False, True]).name_key)
A = list(pd.read_csv('outputs/apply/ranked_pool.csv').sort_values('new_rank')['name'])
have = set(B)
start = lambda names, p: [x for x in names if x.startswith(p) and len(x) >= 4][:4]
hand = lambda d: [f'{k} ({v})' for k, v in d.items() if k in have]

NEW = {}
NEW['S10'] = ('A sound cluster that already carries a meaning can lend it to an invented name, if it suits the product', 'Moderate (experiments on invented names)',
              [(f'{p}- ({m}): {kind}', start(pool, p)) for p, m in [('gl', 'light'), ('fl', 'movement'), ('sn', 'nose and mouth'), ('sw', 'sweeping movement')]
               for kind, pool in [('listed brands', B), ('candidates', A)]],
              'The meanings given for each cluster are the usual linguistics description. Matching is by spelling only.')
NEW['F9'] = ('Wordplay or a pun helps memory of less familiar brands', 'Weak (one study)',
             [('Puns among listed brands (tagged by hand)', hand({'sunkist': 'sun-kissed', 'kleenex': 'clean + -ex'}))],
             'Hand-tagged from general knowledge; the stored data has no wordplay tag.')
gone = ['aspirin', 'escalator', 'cellophane', 'thermos', 'trampoline']
NEW['L7'] = ('Keep the name from becoming the word for the product itself (genericide)', 'Strong (law)',
             [('Former marks the sources describe as becoming generic', [f'{x} (also in stored names)' if x in have else x for x in gone]),
              ('Brand names now used as verbs, still brands: a warning sign, not a loss (examples from the project owner)',
               ['google ("let\'s google this")', 'whatsapp ("WhatsApp that")'])],
             'A launch check cannot predict this. It is about use after launch: write the brand as a name beside a product noun. People using a name as a verb does not by itself make it generic.')

EXTRA = {
    'M1': 'Two limits added in V2: the advantage over meaningless names shrinks with repeated exposure, and WIPO\'s India guide warns that a suggestive mark may be treated as descriptive there.',
    'L1': 'Added in V2: a generic word plus ".com" is not automatically generic in the US; the test is what consumers understand (Booking.com).',
    'L3': 'Added in V2: a real word unrelated to the goods (apple for computers) is legally strong; a coined word is strong too but may cost more to explain.',
    'M2': 'Added in V2: a benefit-suggesting name helped recall of matching claims and hurt recall of later, unrelated ones.',
}

# ---------- write ----------
v1 = open('RULES_AND_EXAMPLES.md', encoding='utf-8').read()
blocks = {m[1]: m[0].rstrip() for m in re.finditer(r'^### (\w+)\..*?(?=^###? |^## |\Z)', v1, re.M | re.S)}
for rid, (title, strength, groups, note) in NEW.items():
    body = [f'### {rid}. {title}', f'*Evidence: {strength}*', '']
    body += [f'- **{g}:** {", ".join(x) if x else "none: no stored name has this"}' for g, x in groups]
    blocks[rid] = '\n'.join(body + ['', note])

order = []
def num(key):
    if key not in order:
        order.append(key)
    return order.index(key) + 1

def with_sources(rid):
    keys = RULES[rid].split()
    cite = ' '.join(f'[[{num(k)}]](#src{num(k)})' for k in keys)
    text = re.sub(r'^(\*Evidence:.*\*)$', lambda m: f'{m[1]}  \n**Sources:** {cite}', blocks[rid], count=1, flags=re.M)
    return text + (f'\n\n{EXTRA[rid]}' if rid in EXTRA else '')

assert set(blocks) == set(RULES), sorted(set(blocks) ^ set(RULES))
md = ['# Rules and examples, version 2', '',
      f'{len(RULES)} rules, each with its sources and names from the stored data. [Version 1](RULES_AND_EXAMPLES.md) is unchanged.', '',
      '**An example shows that a name has the feature, not that the feature made it succeed.** A source supports the rule, not the examples chosen for it.', '',
      '**How far the sources were checked:** papers found by this project were mostly read as abstracts or summaries. Sources that came with Source 1 were not opened or re-read. '
      'Source 1\'s in-text markers could not be tied to its numbered list, so its sources are attached to rules by topic.', '',
      '## A test order for one name', '',
      'Taken from Source 1\'s pre-brand test and mapped to the rules here.', '',
      '| Step | Question | Rules | Type |', '|---|---|---|---|',
      '| 1 | Do competitors need this word to say what the product is? | L1 | Stop |',
      '| 2 | Does it describe quality, purpose, ingredient or place? | L2 | Stop or weak |',
      '| 3 | Can it come to mean "which company", not "what thing"? | L1, L7 | Stop |',
      '| 4 | How far is the dictionary meaning from the category? | L3, M1 | Strategy |',
      '| 5 | Is there room to build your own associations? | M2, M3, L4 | Strategy |',
      '| 6 | Can people hear, say, spell and recall it? | F1 to F9, S1 to S10 | Advantage |',
      '| 7 | Will it still fit new products and places? | M2, M5 | Strategy |',
      '| 8 | Is it free to use in your class and country? | L4, L5, L6 | Stop |', '']
for section, ids in [('Found in this study', [f'B{i}' for i in range(1, 8)]), ('Sound', [f'S{i}' for i in range(1, 11)]),
                     ('Spelling and fluency', [f'F{i}' for i in range(1, 10)]), ('Meaning', [f'M{i}' for i in range(1, 6)]),
                     ('Legal screens', [f'L{i}' for i in range(1, 8)])]:
    md += [f'## {section}', '']
    for rid in ids:
        md += [with_sources(rid), '']

pr = lambda keys: ' '.join(f'[[{num(k)}]](#src{num(k)})' for k in keys.split())
md += ['## Principles that cannot be checked from a name alone', '',
       f'- **A brand word tells people "whose", not only "what".** The same word can be generic for one product and strong for another. {pr("tmep uspto source1")}',
       f'- **Brandability is potential; brand equity is what the market has learned.** A weak name can earn strong equity, and the reverse. {pr("keller93 assoc source1")}',
       f'- **People must treat it as the same name each time.** Consistent form and design help. {pr("multi source1")}',
       f'- **What people like and what they remember can differ.** Shown for slogans. {pr("slogans")}', '',
       '## Not established', '',
       'This study did not establish Indian regional patterns, religion, accent, or which names people prefer or remember.', '',
       '## Sources', '']
kind = lambda k: 'own data' if k.startswith('o_') else 'Source 1' if k == 'source1' or SRC[k][1] in {r['url'] for r in S1CSV.values()} else 'research pass'
md += [f'<a id="src{i}"></a>{i}. [{SRC[k][0]}]({SRC[k][1]}) ({kind(k)})' + '\n' for i, k in enumerate(order, 1)]
open('RULES_AND_EXAMPLES_V2.md', 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
pd.DataFrame([dict(n=i, origin=kind(k), title=SRC[k][0], url=SRC[k][1], rules=' '.join(r for r in RULES if k in RULES[r].split()))
              for i, k in enumerate(order, 1)]).to_csv('research/SOURCES.csv', index=False)
old = pd.read_csv('outputs/rule_examples.csv')
new = pd.DataFrame([dict(rule=r, title=t, evidence=s, group=g, example=x) for r, (t, s, gs, _) in NEW.items() for g, xs in gs for x in xs])
pd.concat([old, new]).assign(sources=lambda d: d.rule.map(lambda r: ' '.join(SRC[k][1] for k in RULES[r].split()))).to_csv('outputs/rule_examples_v2.csv', index=False)
print(len(RULES), 'rules,', len(order), 'sources,', len(new), 'new examples')
print('unused sources:', sorted(set(SRC) - set(order)))
for r, (_, _, gs, _) in NEW.items():
    print(r, gs)
