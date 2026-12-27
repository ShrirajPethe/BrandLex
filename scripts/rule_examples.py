"""Attach stored-name examples to every rule. Run from the repository root:
    pip install pandas pyarrow cmudict wordfreq
    python scripts/rule_examples.py
Writes RULES_AND_EXAMPLES.md and outputs/rule_examples.csv. An example shows that a name HAS a
feature. It does not show that the feature made the name succeed.
"""
import re
from collections import Counter
import cmudict
import pandas as pd
from wordfreq import zipf_frequency

CMU = cmudict.dict()
FRONT, BACK = {'IY', 'IH', 'EY', 'EH', 'AE'}, {'UW', 'UH', 'OW', 'AO', 'AA'}
STOPS, FRIC = set('P T K B D G'.split()), set('F V TH DH S Z SH ZH HH'.split())
VOICED, VOICELESS = set('B D G V DH Z ZH JH'.split()), set('P T K F TH S SH CH'.split())

# ---------- stored names ----------
n = pd.read_parquet('outputs/nlp_study/names_with_subgroups.parquet')
B = n[(n.tier == 'A') & (n.n_tokens == 1) & n.name_key.str.fullmatch('[a-z]{3,15}')].drop_duplicates('name_key')
B = B.sort_values(['n_sources', 'name_key'], ascending=[False, True]).rename(columns={'name_key': 'name'}).reset_index(drop=True)
B['phones'] = [CMU[x][0] if x in CMU else None for x in B['name']]
P = pd.read_csv('outputs/ranked_pool.csv')                      # candidates; coined pronunciations are machine guesses
P['phones'] = P.phones.fillna('').str.split()
A = pd.read_csv('outputs/apply/ranked_pool.csv').sort_values('new_rank')
C = A[['name', 'new_rank']].merge(P.drop(columns=['pool_rank']), on='name')
W = pd.read_csv('legacy/brandkit/out/brandable_words.csv')      # dictionary words, with word ratings

used, rows = Counter(), []


def pick(frame, mask, k=5, india=1, col='name'):
    """First k matches (brands: most widely listed first), at least `india` Indian ones, no name used more than twice."""
    m = frame[mask.reindex(frame.index)]
    lead = list(m[m.country == 'IN'][col])[:40] if 'country' in m else []
    out = []
    for pool, want in ((lead, india), (list(m[col]), k)):
        for x in pool:
            if len(out) >= want:
                break
            if x not in out and used[x] < 2:
                out.append(x)
    used.update(out)
    return out


def rule(rid, title, strength, groups, note=''):
    rows.append((rid, title, strength, groups, note))


def brands(test, k=5, india=1, need=4):
    ok = B.phones.notna() & (B['name'].str.len() >= need)
    ok &= pd.Series([p is not None and bool(test([x.rstrip('012') for x in p], p)) for p in B.phones], index=B.index)
    return pick(B, ok, k, india)


def cands(test, k=4):
    ok = pd.Series([bool(p) and bool(test([x.rstrip('012') for x in p], p)) for p in C.phones], index=C.index)
    return pick(C, ok & (C.n_chars >= 4), k, 0)


def sound(rid, title, strength, tests, note=''):
    groups = []
    for label, t in tests:
        groups.append((f'{label}: listed brands', brands(t)))
        groups.append((f'{label}: candidates', cands(t)))
    rule(rid, title, strength, groups, note)


def vowels(s):
    return sum(x in FRONT for x in s), sum(x in BACK for x in s)


def share(s, a, b):
    return sum(p in a for p in s), sum(p in b for p in s)


# ---------- sound rules ----------
sound('S1', 'Front vowels suggest small, light, fast; back vowels big, heavy, strong', 'Moderate',
      [('Front', lambda s, p: vowels(s)[0] >= 2 and not vowels(s)[1]), ('Back', lambda s, p: vowels(s)[1] >= 2 and not vowels(s)[0])])
sound('S2', 'Voiced consonants sound strong or harsh; voiceless sound mild', 'Moderate',
      [('Voiced', lambda s, p: share(s, VOICED, VOICELESS)[0] >= 2 and not share(s, VOICED, VOICELESS)[1]),
       ('Voiceless', lambda s, p: share(s, VOICED, VOICELESS)[1] >= 2 and not share(s, VOICED, VOICELESS)[0])])
sound('S3', 'Fricatives sound smaller, faster and softer than stops', 'Weak',
      [('Fricative', lambda s, p: share(s, FRIC, STOPS)[0] >= 2 and not share(s, FRIC, STOPS)[1]),
       ('Stop', lambda s, p: share(s, FRIC, STOPS)[1] >= 3 and not share(s, FRIC, STOPS)[0])])
ROUND, SPIKY = set('UW UH OW AO B D G M N L'.split()), set('P T K IY IH'.split())
sound('S4', 'Round or spiky sound should match the product shape', 'Moderate as perception, weak for brands',
      [('Round', lambda s, p: share(s, ROUND, SPIKY)[0] >= 3 and not share(s, ROUND, SPIKY)[1]),
       ('Spiky', lambda s, p: share(s, ROUND, SPIKY)[1] >= 3 and not share(s, ROUND, SPIKY)[0])])


def repeats(s, p):
    cons = [x for i, x in enumerate(s) if not p[i][-1].isdigit() and i + 1 < len(p) and p[i + 1][-1].isdigit()]
    return len(cons) != len(set(cons))


sound('S5', 'A consonant or rhyme repeated aloud raises liking', 'Moderate', [('Repeated onset', repeats)],
      'Only repeated syllable onsets are checked here, not rhyme.')


def feminine(s, p):
    st = [x[-1] for x in p if x[-1].isdigit()]
    return len(st) >= 2 and st[0] != '1' and p[-1][-1].isdigit()


sound('S6', 'Feminine form (2+ syllables, later stress, vowel ending) raises warmth', 'Moderate', [('Matches all three', feminine)],
      'Weaker for practical or male-targeted products. Conflicts with F2 (short).')
sound('S7', 'Consonant onset and vowel ending raise liking', 'Weak (pseudowords)',
      [('Both', lambda s, p: not p[0][-1].isdigit() and p[-1][-1].isdigit())])
sound('S8', 'A nasal ending sounds masculine and less warm', 'Weak', [('Ends in M, N or NG', lambda s, p: s[-1] in {'M', 'N', 'NG'})])
sound('S9', 'An initial plosive helps memory of unfamiliar brands', 'Weak, small', [('Starts with a stop', lambda s, p: s[0] in STOPS)],
      'A study of 480 brands found no overall effect.')

# ---------- fluency and spelling ----------
onsets = {tuple(x.rstrip('012') for x in v[0][:next((i for i, q in enumerate(v[0]) if q[-1].isdigit()), 0)]) for v in CMU.values()}
codas = set()
for v in CMU.values():
    last = max((i for i, q in enumerate(v[0]) if q[-1].isdigit()), default=-1)
    codas.add(tuple(v[0][last + 1:]))


def clusters_ok(s, p):
    idx = [i for i, q in enumerate(p) if q[-1].isdigit()]
    return bool(idx) and tuple(s[:idx[0]]) in onsets and tuple(s[idx[-1] + 1:]) in codas


hard = pick(C, pd.Series([bool(p) and not clusters_ok([x.rstrip('012') for x in p], p) for p in C.phones], index=C.index), 5, 0)
rule('F1', 'Easy to pronounce: more liking and trust', 'Strong in lab',
     [('Familiar sound pattern, rated easy: candidates', pick(C, (C.pronounce >= .99) & (C.n_syll <= 2), 5, 0)),
      ('Unusual start or end cluster (check aloud): candidates', hard)], 'A proxy. Confirm with three or more readers.')
rule('F2', 'Short (at most 7 letters and 3 syllables): more warmth and trust, not memory', 'Moderate',
     [('Short: listed brands', brands(lambda s, p: sum(q[-1].isdigit() for q in p) <= 3 and len(p) <= 6, need=3)),
      ('Long: listed brands', pick(B, B['name'].str.len() >= 11, 5))])
B['z'] = [zipf_frequency(x, 'en') for x in B['name']]
rule('F3', 'Familiar words are liked more; the memory effect depends on the task', 'Weak',
     [('Common word (Zipf above 4.5): listed brands', pick(B, B.z > 4.5)), ('Invented or unseen (Zipf 0): listed brands', pick(B, B.z == 0))])


def respelled(x):
    """A rare spelling one common change away from a common word."""
    if zipf_frequency(x, 'en') >= 3:
        return ''
    tries = []
    for a, b in [('y', 'i'), ('k', 'c'), ('k', 'ck'), ('f', 'ph'), ('z', 's'), ('x', 'cks'), ('oo', 'u'), ('u', 'oo')]:
        tries += [x[:m.start()] + b + x[m.end():] for m in re.finditer(a, x)]
    if len(x) > 4 and x[-1] == 'r' and x[-2] not in 'aeiou':
        tries.append(x[:-1] + 'er')
    return next((t for t in tries if len(t) >= 4 and zipf_frequency(t, 'en') >= 4), '')


B['resp'] = [respelled(x) if len(x) >= 4 else '' for x in B['name']]
show = lambda names: [f'{x} ({B.loc[B["name"] == x, "resp"].iloc[0]})' for x in names]
r1 = pick(B, B.resp != '', 6)
rule('F4', 'Respelled words reduce support for unfamiliar brands', 'Moderate', [('Respelled: listed brands (nearest word)', show(r1))],
     'Found by one spelling change, so some are coincidences or other languages.')
r2 = pick(B, (B.resp != '') & ~B['name'].isin(r1), 5, 0)
rule('F5', 'Unusual spelling helps memory', 'Weak', [('Respelled: listed brands (nearest word)', show(r2))],
     'Trade-off with F4: the same feature can cost liking and add memory.')
have = set(B['name'])
blends = {'groupon': 'group + coupon', 'pinterest': 'pin + interest', 'microsoft': 'microcomputer + software',
          'intel': 'integrated + electronics', 'netflix': 'internet + flicks', 'fedex': 'federal + express'}
rule('F6', 'Blended names are remembered less well', 'Weak',
     [('Blends among listed brands (tagged by hand)', [f'{k} ({v})' for k, v in blends.items() if k in have])],
     'The stored data has no blend tag, so these origins are hand-written from general knowledge. Famous blends show the effect is small or can be overcome.')
rule('F7', 'Distinctive form (few look-alikes, rare letters) helps recognition', 'Weak',
     [('Rare letters j q x z k v: listed brands', pick(B, B['name'].str.count('[jqxzkv]') >= 2)),
      ('Few look-alike words: candidates', pick(C, C.old20 >= C.old20.quantile(.75), 5, 0))])
rule('F8', 'Concrete, imageable words aid memory', 'Weak to moderate',
     [('Concreteness 4.5 or more: listed brands', pick(B, B.concreteness >= 4.5)), ('Abstract (2 or less): listed brands', pick(B, B.concreteness <= 2))],
     'Invented names have no rating.')

# ---------- meaning (M1, M2 are human judgements) ----------
hand = lambda d: [f'{k} ({v})' for k, v in d.items() if k in have]
rule('M1', 'A name that suggests a benefit is recalled and liked early on', 'Moderate',
     [('Suggestive, my judgement: listed brands', hand({'paytm': 'pay', 'spicejet': 'flying', 'easemytrip': 'easy travel', 'lenskart': 'lens shopping',
                                                      'razorpay': 'payments', 'netflix': 'films online', 'facebook': 'faces, directory'}))])
rule('M2', 'Do not tie the name to one narrow benefit', 'Weak',
     [('Open meaning, my judgement', hand({'apple': 'not about computers', 'amazon': 'not about books', 'titan': 'not about watches', 'orion': 'open'})),
      ('Narrow, my judgement', hand({'lenskart': 'lenses', 'spicejet': 'flights', 'toolsvilla': 'tools', 'autozone': 'car parts'}))])
real = W[W.used_by_real_company.fillna(0).astype(int) == 1].sort_values(['zipf', 'name'], ascending=[False, True])
rule('M3', 'Neutral-to-positive words', 'Weak (imitation data)',
     [('Rated 7 or more of 9: dictionary words used by companies', pick(real, real.valence >= 7, 6, 0)),
      ('Rated 4 or less: dictionary words used by companies', pick(real, real.valence <= 4, 4, 0))])
rule('M4', 'Name type does not predict survival', 'Moderate null',
     [(f'{t}: listed brands', pick(B, (B.brand_subgroup == k) & (B['name'].str.len() >= 4), 4))
      for t, k in [('Invented', 'other_coined'), ('Dictionary', 'dictionary'), ('Compound', 'compound'), ('Person name', 'person_name')]])
flag = A[A.review_flags.notna()].head(5)
rule('M5', 'Check the meaning in every target language', 'Weak (advice)',
     [('Flagged by the stored screen: candidates', [f'{x} ({y})' for x, y in zip(flag['name'], flag.review_flags)])],
     'A flag means look it up. It is not a verdict.')

# ---------- legal screens (never clearance) ----------
hit = lambda words: [w for w in words if w in have]
rule('L1', 'A generic word for the goods cannot be registered', 'Strong',
     [('Would fail IF sold as that thing', hit(['coffee', 'bank', 'auto', 'foods', 'software', 'hotel']))], 'Depends on the product.')
rule('L2', 'Descriptive, place and praising words are weak', 'Strong',
     [('Praise or description: listed brands', hit(['best', 'ultra', 'perfect', 'quality', 'super', 'smart', 'premier', 'royal'])),
      ('Place names: listed brands', hit(['india', 'bombay', 'delhi', 'canada', 'pacific', 'everest']))])
rule('L3', 'Invented or unrelated words are strongest', 'Strong',
     [('Invented: listed brands', hit(['kodak', 'xerox', 'wipro', 'sony', 'exxon', 'accenture'])),
      ('Real word unrelated to the goods: listed brands', hit(['apple', 'puma', 'orion', 'indigo', 'lotus']))])
rule('L4', 'Avoid crowded words and surnames', 'Strong',
     [('Very common words: listed brands', pick(B, B.z >= 5)), ('Surnames or person names: listed brands', pick(B, B.brand_subgroup == 'person_name'))])
near = A[(A.nearest_listed_sim >= 80) & A.nearest_listed.notna() & (A.nearest_listed_sim < 100)].head(8)
rule('L5', 'No confusing look-alike or sound-alike', 'Strong',
     [('Too close: candidate (nearest listed name)', [f'{a} ({b})' for a, b in zip(near['name'], near.nearest_listed)])], 'Also search the official registers.')
rule('L6', 'No deity, religious, emblem or official names (India)', 'Strong',
     [('Would need review: listed brands', hit(['shiva', 'ganesh', 'lakshmi', 'krishna', 'durga', 'buddha', 'jesus', 'ashoka']))],
     'A short hand-made list; a real check needs the official one.')

# ---------- the study's own findings ----------
auc = pd.read_csv('outputs/study/s10_names_models.csv').set_index('model').auc
rule('B1', f'Brand names use less ordinary letter sequences than English words (AUC {auc["letter sequences 2-4"]:.2f}; 0.50 is guessing)', 'Tested in this study',
     [('Candidates scoring most brand-like', pick(A, A.brandlike >= 98, 6, 0)), ('Candidates scoring most word-like', pick(A, A.brandlike <= 3, 6, 0))])
f = pd.read_csv('outputs/study/s1_features.csv')
d = f[f.pair == 'US-en'].set_index('feature').d
rule('B2', f'US brand names end in a, o or i (d={d["ends_a_o_i"]:.2f}) and use rare letters (d={d["rare_letters"]:.2f}) more than English words', 'Tested; differs by language',
     [('Ends a, o, i: listed US brands', pick(B, (B.country == 'US') & B['name'].str.match('.*[aoi]$') & (B.brand_subgroup == 'other_coined'), 6, 0)),
      ('Rare letters: listed US brands', pick(B, (B.country == 'US') & B['name'].str.contains('[xzqkv]') & (B.brand_subgroup == 'other_coined'), 6, 0))])
g = pd.read_csv('outputs/study/s9_ngram_top.csv')
grams = g[(g.direction == 'more in brands') & (g.letters == 2)].head(6)
rule('B3', 'Some letter pairs are much more common in brand names', 'Tested in this study (^ is the start, $ the end)',
     [(f'{x.gram}: {x.brand_pct:.1f}% of brands, {x.word_pct:.1f}% of words', pick(B, B['name'].str.contains(x.gram, regex=True) & (B['name'].str.len() >= 4), 5))
      for x in grams.itertuples()])
w = pd.read_csv('outputs/study/s9_word_categories.csv')
o = w[(w.dimension == 'meaning') & (w.outcome == 'brand list (odds)')].set_index('value').times
rule('B4', f'Thing words become brands more often ({o["noun.artifact"]:.2f}x); adjectives less ({o["adj.all"]:.2f}x)', 'Tested in this study',
     [('Object words used by companies', pick(real, real.lexname == 'noun.artifact', 6, 0)), ('Adjectives used by companies', pick(real, real.lexname == 'adj.all', 4, 0))])
e = pd.read_csv('outputs/study/s8_effects.csv')
pl = e[(e.outcome == 'owners choosing the word (US)') & (e.rating == 'pleasant')]['pct_change'].iloc[0]
top = pd.read_csv('outputs/study/s8_most_chosen_us.csv')
rule('B5', f'Pleasant words are chosen by more trademark owners (+{pl:.0f}% per step of one standard deviation)', 'Tested in this study; association only',
     [('Most chosen words (US)', [str(x) for x in top.iloc[:8, 0]])])
k = pd.read_csv('outputs/study/s7_by_kind.csv').set_index('kind').renewed_share
rule('B6', f'US renewal differs a little by name type: one dictionary word {k["one dictionary word"]:.0%}, one invented word {k["one invented word"]:.0%}, phrases {k["phrase of dictionary words"]:.0%}',
     'Tested; after adjustment the gaps are small', [('One dictionary word: listed brands', pick(B, B.brand_subgroup == 'dictionary', 4)), ('One invented word: listed brands', pick(B, B.brand_subgroup == 'other_coined', 4))],
     'These are examples of each type, not marks known to have been renewed. After adjustment, one invented word renews slightly more often than one dictionary word.')
rule('B7', 'Text that is filed or listed less often is less crowded', 'Tested (renewal effect small)',
     [('No identical US or Canada filing: candidates', pick(A, (A.us_filings == 0) & (A.ca_filings == 0), 6, 0)),
      ('Filed many times: candidates', pick(A.sort_values('us_filings', ascending=False), A.us_filings > 50, 6, 0))])

# ---------- write ----------
NOT_FOUND = ('Looked for and not established by this study: Indian regional patterns, religion, accent, and which names people prefer or remember. '
             'No examples are given for those, because there is no finding to illustrate.')
md = ['# Rules, with examples from the stored names', '',
      'Each rule shows names from the stored data that have the feature. **An example does not show that the feature made a name succeed.**', '',
      'Listed brands come from the curated name lists, most widely listed first, with an Indian one where found. Their sounds come from the CMU dictionary (American English). '
      'Candidates are the study\'s new names; pronunciations of invented ones are machine guesses.', '',
      'B rules are findings of this study. S, F, M and L rules are from published work, described in [research/BRANDABILITY_RULES.md](research/BRANDABILITY_RULES.md). '
      'The cut-offs used to match names are this project\'s choices, not published values.', '']
csv = []
for section, letter in [('Found in this study', 'B'), ('Sound', 'S'), ('Spelling and fluency', 'F'), ('Meaning', 'M'), ('Legal screens', 'L')]:
    md += [f'## {section}', '']
    for rid, title, strength, groups, note in rows:
        if rid[0] != letter:
            continue
        md += [f'### {rid}. {title}', f'*Evidence: {strength}*', '']
        for label, names in groups:
            md.append(f'- **{label}:** {", ".join(names) if names else "none: no stored name has this"}')
            csv += [dict(rule=rid, title=title, evidence=strength, group=label, example=x) for x in names]
        md += ([f'', note] if note else []) + ['']
md += ['## Not established', '', NOT_FOUND, '']
open('RULES_AND_EXAMPLES.md', 'w', encoding='utf-8', newline='\n').write('\n'.join(md))
pd.DataFrame(csv).to_csv('outputs/rule_examples.csv', index=False)
empty = [(r[0], l) for r in rows for l, x in r[3] if not x]
print(len(rows), 'rules,', len(csv), 'examples; empty groups:', empty)
