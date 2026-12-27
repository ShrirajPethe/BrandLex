"""Exploratory NLP study + baseline models. Inputs read-only. Args: G OUT.
1) rule-based subgroups for brands (dictionary/compound/person_name/affix_coinage/other_coined) and for dictionary words (pos x origin x frequency band)
2) char n-gram TF-IDF -> SVD -> KMeans clusters of brand names, profiled by n-grams, tier mix and country over-representation
3) 'dictionary brandability' model: dictionary words that ARE curated brands (tier A) vs matched dictionary words that are not in any brand tier.
   Compares hand features / char n-grams / both, with GroupKFold on 3-letter prefix groups (near-variant leakage control). Metrics measured here."""
import sys, os, re, numpy as np, pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.cluster import MiniBatchKMeans
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.preprocessing import StandardScaler
from scipy.sparse import hstack, csr_matrix
G, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); rng = np.random.RandomState(42)
f = pd.read_parquet(f"{G}/../outputs_country_features/name_country_features.parquet") if os.path.exists(f"{G}/../outputs_country_features/name_country_features.parquet") else pd.read_parquet("outputs/country_features/name_country_features.parquet")
# one row per name, keep all countries
agg = f.groupby('name_key').agg(country=('country', lambda s: ';'.join(sorted(set(s)))), tier=('tier', 'min'), key_len=('key_len', 'first'), n_tokens=('n_tokens', 'first'),
      is_dict=('is_dict', 'first'), is_compound=('is_compound', 'first'), zipf=('zipf', 'first'), pos=('pos', 'first'), concreteness=('concreteness', 'first'),
      deep_family=('deep_family', 'first'), vowel_ratio=('vowel_ratio', 'first'), ends_vowel=('ends_vowel', 'first'), double_letter=('double_letter', 'first'),
      max_cons_run=('max_cons_run', 'first'), n_sources=('n_sources', 'first')).reset_index()
b = agg[(agg.n_tokens == 1) & agg.name_key.str.fullmatch('[a-z]{3,20}')].copy()
sur = set(pd.read_csv(f"{G}/raw/surnames_census2000.csv", keep_default_na=False, usecols=['name']).name.str.lower())
bn = pd.read_csv(f"{G}/raw/ssa_babynames.csv", keep_default_na=False); first = set(bn.name.str.lower())
AFX = re.compile(r'(ify|ly|io|ex|ix|ora|ia|ium|on|us|ova|eo|ao|oo|ify|ster|zy|ee|ino|ara|ana)$')
def sub(r):
    if r.is_dict: return 'dictionary'
    if r.is_compound: return 'compound'
    if r.name_key in sur or r.name_key in first: return 'person_name'
    if AFX.search(r.name_key): return 'affix_coinage'
    return 'other_coined'
b['brand_subgroup'] = [sub(r) for r in b.itertuples()]
b['zipf_band'] = pd.cut(b.zipf, [0, 2.5, 3.5, 4.5, 9], labels=['rare', 'uncommon', 'common', 'very_common'])
b['dict_subgroup'] = np.where(b.is_dict, b.pos.fillna('?') + '|' + b.deep_family.fillna('no_etym') + '|' + b.zipf_band.astype(str), None)
b.to_parquet(f"{OUT}/names_with_subgroups.parquet", index=False)
cnt = b.groupby(['tier', 'brand_subgroup']).size().unstack(fill_value=0); cnt.to_csv(f"{OUT}/brand_subgroup_counts_by_tier.csv")
ex = b.explode('country') if False else b.assign(country=b.country.str.split(';')).explode('country')
sc = ex[ex.tier.isin(['A', 'B'])].groupby(['country', 'brand_subgroup']).size().unstack(fill_value=0); sc = sc[sc.sum(1) >= 100]; sc.to_csv(f"{OUT}/subgroup_by_country.csv")
# 2) clusters on a stratified sample of brand names (tier A all, tier B sampled)
A = b[b.tier == 'A']; B = b[b.tier == 'B'].sample(min(120000, (b.tier == 'B').sum()), random_state=42); S = pd.concat([A, B]).reset_index(drop=True)
tv = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=20, sublinear_tf=True); X = tv.fit_transform(' ' + S.name_key + ' ')
Z = TruncatedSVD(64, random_state=42).fit_transform(X); km = MiniBatchKMeans(14, random_state=42, n_init=5, batch_size=4096).fit(Z); S['cluster'] = km.labels_
terms = np.array(tv.get_feature_names_out()); rows = []
world = ex[ex.tier.isin(['A', 'B'])].country.value_counts(normalize=True)
for k in range(14):
    m = S[S.cluster == k]; Xk = X[(S.cluster == k).values]; top = terms[np.asarray(Xk.mean(0)).ravel().argsort()[::-1][:8]]
    cc = m.assign(c=m.country.str.split(';')).explode('c').c.value_counts(); lift = (cc / cc.sum() / world.reindex(cc.index)).dropna(); lift = lift[cc.reindex(lift.index) >= 30].sort_values(ascending=False)
    rows.append(dict(cluster=k, n=len(m), pct_tierA=round((m.tier == 'A').mean(), 3), pct_dict=round(m.is_dict.mean(), 3), mean_len=round(m.key_len.mean(), 2),
        top_ngrams=' '.join(top), top_country_lift=';'.join(f"{c}:{v:.1f}" for c, v in lift.head(4).items()), examples=' '.join(m.sample(min(8, len(m)), random_state=1).name_key)))
cl = pd.DataFrame(rows); cl.to_csv(f"{OUT}/cluster_profiles.csv", index=False); S[['name_key', 'tier', 'brand_subgroup', 'cluster', 'country']].to_parquet(f"{OUT}/brand_clusters.parquet", index=False)
# 3) dictionary-brandability model
d = b[b.is_dict & b.zipf.notna()].copy(); d['y'] = (d.tier == 'A').astype(int)
# negatives: dictionary words in no brand tier come from the lexicon
lex = pd.read_csv(f"{G}/processed/lexicon.csv", keep_default_na=False, usecols=['word', 'zipf', 'pos', 'concreteness']); lex['word'] = lex.word.str.lower(); lex = lex[lex.word.str.fullmatch('[a-z]{3,20}')].drop_duplicates('word')
et = pd.read_csv(f"{G}/processed/etymology.csv", keep_default_na=False, usecols=['word', 'deep_family']); et['word'] = et.word.str.lower(); et = et.drop_duplicates('word').set_index('word').deep_family.replace('', np.nan)
anyb = set(agg.name_key)  # any brand-tier name (A or B)
neg = lex[~lex.word.isin(anyb)].copy(); neg['name_key'] = neg.word; neg['zipf'] = pd.to_numeric(neg.zipf); neg['concreteness'] = pd.to_numeric(neg.concreteness, errors='coerce'); neg['deep_family'] = neg.word.map(et)
neg['key_len'] = neg.word.str.len(); neg['y'] = 0
pos = d[d.y == 1][['name_key', 'zipf', 'pos', 'concreteness', 'deep_family', 'key_len', 'y']]
neg['zb'] = neg.zipf.round(0); neg['lb'] = neg.key_len.clip(3, 10); pos = pos.assign(zb=pos.zipf.round(0), lb=pos.key_len.clip(3, 10))
negm = pd.concat([neg[(neg.zb == z) & (neg.lb == l)].sample(min(len(g) * 3, ((neg.zb == z) & (neg.lb == l)).sum()), random_state=42) for (z, l), g in pos.groupby(['zb', 'lb'])])
M = pd.concat([pos, negm[pos.columns]]).reset_index(drop=True); grp = M.name_key.str[:3]
def hand(M): 
    X = pd.DataFrame({'zipf': M.zipf, 'len': M.key_len, 'conc': M.concreteness.fillna(M.concreteness.mean())})
    X = X.join(pd.get_dummies(M.pos.fillna('?'), prefix='pos')).join(pd.get_dummies(M.deep_family.fillna('none'), prefix='fam')); return X.astype(float)
H = hand(M); Hs = StandardScaler().fit_transform(H.values)
cv = TfidfVectorizer(analyzer='char_wb', ngram_range=(1, 3), min_df=5, sublinear_tf=True); C = cv.fit_transform(' ' + M.name_key + ' ')
res = []
for name, Xm in [('hand_features', csr_matrix(Hs)), ('char_ngrams', C), ('hand+char', hstack([csr_matrix(Hs), C]).tocsr())]:
    oof = np.zeros(len(M))
    for tr, te in GroupKFold(5).split(Xm, M.y, grp):
        oof[te] = LogisticRegression(max_iter=2000, C=0.5).fit(Xm[tr], M.y.iloc[tr]).predict_proba(Xm[te])[:, 1]
    res.append(dict(model=name, roc_auc=round(roc_auc_score(M.y, oof), 3), pr_auc=round(average_precision_score(M.y, oof), 3), base_rate=round(M.y.mean(), 3), n=len(M), n_pos=int(M.y.sum()), cv='GroupKFold5 by first-3-letter group'))
pd.DataFrame(res).to_csv(f"{OUT}/model_dictionary_brandability.csv", index=False); print(pd.DataFrame(res).to_string(index=False))
lr = LogisticRegression(max_iter=2000, C=0.5).fit(csr_matrix(Hs), M.y); co = pd.Series(lr.coef_[0], index=H.columns).sort_values(); pd.concat([co.head(10), co.tail(10)]).rename('std_coef').to_csv(f"{OUT}/model_hand_feature_coefs.csv")
print(cnt.to_string()); print(cl[['cluster', 'n', 'pct_tierA', 'pct_dict', 'mean_len', 'top_ngrams', 'top_country_lift', 'examples']].to_string(index=False)); print(pd.concat([co.head(6), co.tail(6)]))
