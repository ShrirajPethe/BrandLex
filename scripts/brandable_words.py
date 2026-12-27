"""Which dictionary words end up on curated brand lists? Brand words = lexicon words in a curated brand list / stock index;
control = other dictionary words matched on frequency band x length. Proper nouns and pure inflected forms excluded.
Outputs outputs/brandable_words/*.csv"""
import pandas as pd, numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
G = 'G:/My Drive/BrandLex_persist'; O = 'outputs/brandable_words/'
lex = pd.read_csv(f'{G}/processed/lexicon.csv', keep_default_na=False, low_memory=False); lex['word'] = lex.word.str.lower()
lex = lex[lex.word.str.fullmatch('[a-z]{3,20}')].drop_duplicates('word')
et = pd.read_csv(f'{G}/processed/etymology.csv', keep_default_na=False, usecols=['word', 'deep_family', 'first_hop_family', 'is_proper', 'is_form_of_only', 'capitalised_only'], low_memory=False)
et['word'] = et.word.str.lower(); w = lex.merge(et.drop_duplicates('word'), on='word', how='left')
for c in ['is_proper', 'is_form_of_only', 'capitalised_only']: w[c] = pd.to_numeric(w[c], errors='coerce').fillna(0)
w = w[(w.is_proper == 0) & (w.is_form_of_only == 0) & (w.capitalised_only == 0)].copy()
k = pd.read_parquet(f'{G}/corpus/brand_corpus_clean.parquet', columns=['name_key', 'in_brand_list', 'in_stock_index'])
brand = set(k[k.in_brand_list.astype(bool) | k.in_stock_index.astype(bool)].name_key)
w['y'] = w.word.isin(brand).astype(int)
for c in ['zipf', 'concreteness', 'valence', 'arousal', 'dominance', 'aoa', 'iconicity', 'n_senses']: w[c] = pd.to_numeric(w[c], errors='coerce')
w['deep_family'] = w.deep_family.fillna('').replace('', '(none recorded)')
s = w.word
w['length'] = s.str.len(); w['vowel_share'] = s.str.count('[aeiouy]') / w.length
w['ends_vowel'] = s.str[-1].isin(list('aeiouy')).astype(float); w['ends_o_a'] = s.str[-1].isin(['a', 'o']).astype(float)
w['double_letter'] = s.str.contains(r'(.)\1').astype(float); w['rare_letter_xzqjkv'] = s.str.contains('[xzqjkv]').astype(float)
ph = w.phones.astype(str).str.split(); has = ph.str.len().fillna(0) > 0
V = lambda p: p[-1].isdigit()
w['syllables'] = [sum(V(x) for x in p) if h else np.nan for p, h in zip(ph, has)]
w['starts_plosive'] = [float(p[0] in ('B', 'D', 'G', 'K', 'P', 'T')) if h else np.nan for p, h in zip(ph, has)]
def cluster(p):
    m = r = 0
    for x in p: r = 0 if V(x) else r + 1; m = max(m, r)
    return m
w['max_consonant_cluster'] = [cluster(p) if h else np.nan for p, h in zip(ph, has)]
w['stress_first'] = [float(next((x[-1] for x in p if V(x)), '0') == '1') if h else np.nan for p, h in zip(ph, has)]
for n in ['noun', 'verb', 'adj', 'adv']: w['is_' + n] = (w.pos.astype(str).str[0] == {'noun': 'n', 'verb': 'v', 'adj': 'a', 'adv': 'r'}[n]).astype(float)
w['zb'] = w.zipf.round(0); w['lb'] = w.length.clip(3, 11)
pos, neg = w[w.y == 1], w[w.y == 0]
ctl = pd.concat([neg[(neg.zb == z) & (neg.lb == l)].sample(min(3 * len(g), ((neg.zb == z) & (neg.lb == l)).sum()), random_state=42) for (z, l), g in pos.groupby(['zb', 'lb'])])
print('all words', len(w), 'brand words', len(pos), 'matched controls', len(ctl))
F = ['zipf', 'length', 'syllables', 'vowel_share', 'ends_vowel', 'ends_o_a', 'double_letter', 'rare_letter_xzqjkv', 'starts_plosive', 'stress_first', 'max_consonant_cluster',
     'n_senses', 'concreteness', 'valence', 'arousal', 'dominance', 'aoa', 'iconicity', 'is_noun', 'is_verb', 'is_adj', 'is_adv']
rows = []
for c in F:
    a, b, al = pos[c].dropna(), ctl[c].dropna(), w[c].dropna(); sd = np.sqrt((a.var() + b.var()) / 2)
    rows.append((c, round(a.mean(), 3), round(b.mean(), 3), round(al.mean(), 3), round((a.mean() - b.mean()) / sd, 3), len(a), round(len(a) / len(pos), 2)))
ft = pd.DataFrame(rows, columns=['feature', 'brand_words', 'matched_controls', 'all_dictionary', 'effect_d_vs_matched', 'n_brand', 'coverage']); ft.to_csv(O + 'features.csv', index=False)
M = pd.concat([pos, ctl]); base = M.y.mean()
def cat(col, minn):
    g = M.groupby(col).y.agg(['size', 'sum', 'mean']); g = g[g['size'] >= minn]
    r = w.groupby(col).y.mean()
    return pd.DataFrame({'brand_words': g['sum'], 'lift_matched': (g['mean'] / base).round(2), 'raw_pct_on_brand_lists': (100 * r.reindex(g.index)).round(2)}).sort_values('lift_matched', ascending=False)
for col, mn, fn in [('deep_family', 150, 'origin_deep'), ('first_hop_family', 150, 'origin_first_hop')]:
    cat(col, mn).to_csv(O + fn + '.csv')
# incremental model: each block alone and all together
blocks = {'frequency+length (matched, should be ~0.5)': ['zipf', 'length'], 'spelling': ['vowel_share', 'ends_vowel', 'ends_o_a', 'double_letter', 'rare_letter_xzqjkv'],
          'sound': ['syllables', 'starts_plosive', 'stress_first', 'max_consonant_cluster'], 'meaning': ['n_senses', 'concreteness', 'valence', 'arousal', 'dominance', 'aoa', 'iconicity'],
          'part of speech': ['is_noun', 'is_verb', 'is_adj', 'is_adv']}
dm = pd.get_dummies(M.deep_family.where(M.deep_family.map(M.deep_family.value_counts()) >= 100, 'other'), prefix='o', dtype=float)
grp = M.word.str[:3]; res = []
def auc(X):
    X = X.fillna(X.mean()); m = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000))
    return roc_auc_score(M.y, cross_val_predict(m, X, M.y, cv=GroupKFold(5), groups=grp, method='predict_proba')[:, 1])
for n, c in blocks.items(): res.append((n, round(auc(M[c]), 3)))
res.append(('word origin', round(auc(dm), 3)))
res.append(('everything', round(auc(pd.concat([M[sum(blocks.values(), [])], dm], axis=1)), 3)))
md = pd.DataFrame(res, columns=['feature_block', 'roc_auc']); md.to_csv(O + 'model_blocks.csv', index=False)
print(ft.to_string(index=False)); print(cat('deep_family', 150).to_string()); print(cat('first_hop_family', 150).to_string()); print(md.to_string(index=False))
