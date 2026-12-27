"""Phoneme + morpheme features and studies. Args: G OUT_DIR (reads outputs/nlp_study from OUT_DIR).
Phones: CMUdict where the word is in it, else g2p_en neural prediction (English-model reading of the SPELLING; not the real pronunciation of Hindi/Urdu etc. names).
Morphemes: Morfessor Baseline trained on lexicon words (unsupervised).
Studies: (a) dictionary-brandability model with added phone/morph features, (b) real coined brands vs random pseudo-words, (c) profiles by subgroup and country."""
import sys, os, re, math, collections, numpy as np, pandas as pd, morfessor
from g2p_en import G2p
import nltk; from nltk.corpus import cmudict
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.preprocessing import StandardScaler
from scipy.sparse import hstack, csr_matrix
G, OUT = sys.argv[1], sys.argv[2]; rng = np.random.RandomState(42)
cmu = cmudict.dict(); g2p = G2p(); cache = {}
def phones(w):
    if w in cache: return cache[w]
    p = cmu[w][0] if w in cmu else g2p.predict(w); cache[w] = p; return p
lex = pd.read_csv(f"{G}/processed/lexicon.csv", keep_default_na=False, usecols=['word', 'zipf', 'pos', 'concreteness']); lex['word'] = lex.word.str.lower()
lex = lex[lex.word.str.fullmatch('[a-z]{3,20}')].drop_duplicates('word'); lex['zipf'] = pd.to_numeric(lex.zipf)
# --- morphemes
mm = morfessor.BaselineModel(); mm.load_data([(max(1, int(10 ** (z - 2))), w) for w, z in zip(lex.word, lex.zipf) if z >= 2.0 and w.isalpha()], count_modifier=lambda x: 1 + int(math.log(x + 1)))
mm.train_batch(finish_threshold=0.005, max_epochs=8)
def morphs(w): return mm.viterbi_segment(w)[0]
LEXSET = set(lex.word)
# --- phone features
V = {'AA', 'AE', 'AH', 'AO', 'AW', 'AY', 'EH', 'ER', 'EY', 'IH', 'IY', 'OW', 'OY', 'UH', 'UW'}
MAN = {'P': 'plos', 'B': 'plos', 'T': 'plos', 'D': 'plos', 'K': 'plos', 'G': 'plos', 'F': 'fric', 'V': 'fric', 'TH': 'fric', 'DH': 'fric', 'S': 'fric', 'Z': 'fric', 'SH': 'fric', 'ZH': 'fric', 'HH': 'fric',
       'CH': 'affr', 'JH': 'affr', 'M': 'nas', 'N': 'nas', 'NG': 'nas', 'L': 'liq', 'R': 'liq', 'W': 'gl', 'Y': 'gl'}
strip = lambda p: re.sub(r'\d', '', p)
# phone bigram model from dictionary words (phonotactic typicality)
big = collections.Counter(); uni = collections.Counter()
for w in lex.word.sample(min(40000, len(lex)), random_state=1):
    ph = ['^'] + [strip(x) for x in phones(w)] + ['$']
    for a, b in zip(ph, ph[1:]): big[(a, b)] += 1; uni[a] += 1
NV = len(set(k[1] for k in big)) + 1
def phonotactic(ph):
    s = ['^'] + ph + ['$']; return float(np.mean([math.log((big[(a, b)] + 1) / (uni[a] + NV)) for a, b in zip(s, s[1:])]))
def feats(w):
    raw = phones(w); ph = [strip(x) for x in raw]; n = len(ph); nv = sum(p in V for p in ph) or 1
    stress = ''.join(re.findall(r'\d', ' '.join(raw))); cm = [MAN.get(p, 'v') for p in ph]; m = morphs(w)
    d = dict(n_phones=n, n_syll=nv, init_stress=int(stress[:1] == '1'), end_vowel=int(ph[-1] in V), start_vowel=int(ph[0] in V), phonotactic=phonotactic(ph),
             onset_cluster=int(len(ph) > 1 and ph[0] not in V and ph[1] not in V), max_cluster=max([len(x) for x in re.findall(r'[^v]+', ''.join('v' if p in V else 'c' for p in ph))] or [0]) if False else 0,
             n_morphs=len(m), last_morph_len=len(m[-1]), first_morph_len=len(m[0]), morph_known=float(np.mean([x in LEXSET and len(x) >= 3 for x in m])),
             ends_known_suffix=int(len(m) > 1 and m[-1] in SUF))
    for k in ('plos', 'fric', 'nas', 'liq', 'gl', 'affr'): d['sh_' + k] = cm.count(k) / n
    d['ph_str'] = ' '.join(ph); d['morph_str'] = ' '.join(m); d['cv'] = ''.join('V' if p in V else 'C' for p in ph); return d
# frequent final morphs in the lexicon = suffix-like units
fin = collections.Counter(morphs(w)[-1] for w in lex.word.sample(20000, random_state=2) if len(morphs(w)) > 1); SUF = {m for m, c in fin.most_common(150) if len(m) <= 4}
pd.Series(sorted(SUF)).to_csv(f"{OUT}/nlp_study/learned_suffix_morphs.csv", index=False, header=['suffix_morph'])
S = pd.read_parquet(f"{OUT}/nlp_study/brand_clusters.parquet"); names = pd.read_parquet(f"{OUT}/nlp_study/names_with_subgroups.parquet")
S = S.merge(names[['name_key', 'is_dict', 'key_len', 'zipf', 'pos', 'concreteness', 'deep_family', 'is_compound']], on='name_key', how='left')
F = pd.DataFrame([feats(w) for w in S.name_key]); S = pd.concat([S.reset_index(drop=True), F], axis=1)
S.to_parquet(f"{OUT}/nlp_study/brand_phon_morph.parquet", index=False)
num = [c for c in F.columns if c not in ('ph_str', 'morph_str', 'cv')]
# (c) profiles
prof = S.groupby('brand_subgroup')[num].mean().round(3); prof.insert(0, 'n', S.groupby('brand_subgroup').size()); prof.to_csv(f"{OUT}/nlp_study/phon_profile_by_subgroup.csv")
ex = S.assign(country=S.country.str.split(';')).explode('country'); ex = ex[ex.tier.isin(['A', 'B'])]
cp = ex.groupby('country')[num].mean().round(3); cp.insert(0, 'n', ex.groupby('country').size()); cp = cp[cp.n >= 80]; cp.to_csv(f"{OUT}/nlp_study/phon_profile_by_country.csv")
SA = ['IN', 'PK', 'BD', 'LK', 'NP']; rows = []
for c in SA:
    a = ex[ex.country == c]; w = ex[ex.country != c]
    if len(a) < 30: continue
    r = {'country': c, 'n': len(a)}
    for k in ['n_syll', 'end_vowel', 'phonotactic', 'sh_plos', 'sh_nas', 'n_morphs', 'morph_known', 'ends_known_suffix']:
        sd = np.sqrt((a[k].var() + w[k].var()) / 2); r[k + '_d'] = round((a[k].mean() - w[k].mean()) / sd, 3)
    rows.append(r)
pd.DataFrame(rows).to_csv(f"{OUT}/nlp_study/south_asia_phon_vs_world_d.csv", index=False); print(pd.DataFrame(rows).to_string(index=False))
# (a) dictionary-brandability with phone/morph features
d = pd.read_parquet(f"{OUT}/nlp_study/names_with_subgroups.parquet"); d = d[d.is_dict & d.zipf.notna()]
pos = d[d.tier == 'A'][['name_key', 'zipf', 'pos', 'concreteness', 'deep_family', 'key_len']].assign(y=1)
anyb = set(names.name_key); et = pd.read_csv(f"{G}/processed/etymology.csv", keep_default_na=False, usecols=['word', 'deep_family']); et['word'] = et.word.str.lower(); et = et.drop_duplicates('word').set_index('word').deep_family.replace('', np.nan)
neg = lex[~lex.word.isin(anyb)].rename(columns={'word': 'name_key'}); neg['concreteness'] = pd.to_numeric(neg.concreteness, errors='coerce'); neg['deep_family'] = neg.name_key.map(et); neg['key_len'] = neg.name_key.str.len(); neg['y'] = 0
neg['zb'] = neg.zipf.round(0); neg['lb'] = neg.key_len.clip(3, 10); pos = pos.assign(zb=pos.zipf.round(0), lb=pos.key_len.clip(3, 10))
negm = pd.concat([neg[(neg.zb == z) & (neg.lb == l)].sample(min(len(g) * 3, ((neg.zb == z) & (neg.lb == l)).sum()), random_state=42) for (z, l), g in pos.groupby(['zb', 'lb'])])
M = pd.concat([pos, negm[pos.columns]]).reset_index(drop=True); grp = M.name_key.str[:3]
FM = pd.DataFrame([feats(w) for w in M.name_key]); 
hand = pd.DataFrame({'zipf': M.zipf, 'len': M.key_len, 'conc': M.concreteness.fillna(M.concreteness.mean())}).join(pd.get_dummies(M.pos.fillna('?'), prefix='pos')).join(pd.get_dummies(M.deep_family.fillna('none'), prefix='fam')).astype(float)
def run(name, parts, y, grp):
    X = hstack([p for p in parts]).tocsr(); oof = np.zeros(len(y))
    for tr, te in GroupKFold(5).split(X, y, grp): oof[te] = LogisticRegression(max_iter=3000, C=0.5).fit(X[tr], y.iloc[tr]).predict_proba(X[te])[:, 1]
    return dict(model=name, roc_auc=round(roc_auc_score(y, oof), 3), pr_auc=round(average_precision_score(y, oof), 3), base_rate=round(y.mean(), 3), n=len(y))
sc = lambda df: csr_matrix(StandardScaler().fit_transform(df.values.astype(float)))
Hs = sc(hand); Ps = sc(FM[num]); Cc = TfidfVectorizer(analyzer='char_wb', ngram_range=(1, 3), min_df=5, sublinear_tf=True).fit_transform(' ' + M.name_key + ' ')
Pp = TfidfVectorizer(analyzer=lambda s: [' '.join(t) for t in zip(s.split(), s.split()[1:])] + s.split(), min_df=5).fit_transform(FM.ph_str)
Mm = TfidfVectorizer(analyzer=lambda s: s.split(), min_df=5).fit_transform(FM.morph_str)
resA = [run('hand', [Hs], M.y, grp), run('hand+char', [Hs, Cc], M.y, grp), run('phon_morph_numeric_only', [Ps], M.y, grp), run('hand+phon_morph_numeric', [Hs, Ps], M.y, grp),
        run('hand+char+phon_ngrams+morphs+numeric', [Hs, Cc, Pp, Mm, Ps], M.y, grp)]
for r in resA: r['task'] = 'dictionary words: curated brand vs matched non-brand'
# (b) real coined brands vs pseudo-words from a char-trigram model on dictionary words
real = S[(S.brand_subgroup == 'other_coined') & (S.tier == 'A')].name_key.drop_duplicates().tolist()
tri = collections.defaultdict(collections.Counter)
for w in lex.word:
    s = '^^' + w + '$'
    for i in range(2, len(s)): tri[s[i - 2:i]][s[i]] += 1
def gen(L):
    s = '^^'
    while True:
        c = tri[s[-2:]]; 
        if not c: return None
        ch = rng.choice(list(c), p=np.array(list(c.values())) / sum(c.values())); 
        if ch == '$': break
        s += ch
        if len(s) > 22: return None
    w = s[2:]; return w if 3 <= len(w) <= 20 else None
lens = pd.Series([len(w) for w in real]); fake = set()
while len(fake) < len(real):
    w = gen(0)
    if w and w not in LEXSET and w not in anyb: fake.add(w)
fake = list(fake)
B = pd.DataFrame({'name_key': real + fake, 'y': [1] * len(real) + [0] * len(fake)}); B = B.sample(min(len(B), 16000), random_state=1).reset_index(drop=True); gb = B.name_key.str[:3]
FB = pd.DataFrame([feats(w) for w in B.name_key]); Cb = TfidfVectorizer(analyzer='char_wb', ngram_range=(1, 3), min_df=5, sublinear_tf=True).fit_transform(' ' + B.name_key + ' ')
Pb = TfidfVectorizer(analyzer=lambda s: [' '.join(t) for t in zip(s.split(), s.split()[1:])] + s.split(), min_df=5).fit_transform(FB.ph_str); Mb = TfidfVectorizer(analyzer=lambda s: s.split(), min_df=5).fit_transform(FB.morph_str)
Lb = sc(pd.DataFrame({'len': B.name_key.str.len()}))
resB = [run('length_only', [Lb], B.y, gb), run('char_ngrams', [Cb], B.y, gb), run('phon_morph_numeric', [sc(FB[num])], B.y, gb), run('phone_ngrams', [Pb], B.y, gb), run('morph_tokens', [Mb], B.y, gb), run('all', [Cb, Pb, Mb, sc(FB[num])], B.y, gb)]
for r in resB: r['task'] = 'coined curated brands vs char-trigram pseudo-words (50:50)'
R = pd.DataFrame(resA + resB); R.to_csv(f"{OUT}/nlp_study/model_phon_morph.csv", index=False); print(R.to_string(index=False))
print(prof.T.to_string())
