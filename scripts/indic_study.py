"""Indic phonology/lexicon study. Args: G OUT.  Inputs read-only.
1) romanised Indic lexicon (Wiktionary via kaikki) char statistics per language (aspirates, long vowels, retroflex marks from the raw romanisation)
2) Multinomial naive Bayes on char 1-4grams of romanised keys: English + 13 Indic languages (balanced classes) -> sanity accuracy, then applied to all single-token brand names
3) exact matches of brand names with romanised Indic words (and not English dictionary words), per language
Caveat: Wiktionary headwords are not brand-oriented; romanisation schemes vary; Indic-likeness is a spelling-shape score, not proof of Indian origin."""
import sys, os, re, unicodedata, numpy as np, pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, roc_auc_score
G, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True); rng = np.random.RandomState(42)
IA = ['hi', 'ur', 'bn', 'mr', 'gu', 'pa', 'ne', 'si', 'sa']; DR = ['ta', 'te', 'kn', 'ml']; FAM = {**{l: 'Indo-Aryan' for l in IA}, **{l: 'Dravidian' for l in DR}}
w = pd.read_parquet(f"{G}/lexicons/world_lexicon.parquet"); w = w[w.lang.isin(FAM)].copy(); w['romanization'] = w.romanization.fillna('')
w = w[w.key.str.fullmatch('[a-z]{3,20}')].drop_duplicates(['lang', 'key'])
# 1) char stats from raw romanisation (diacritics kept)
def st(r):
    r = r.lower(); return dict(asp=len(re.findall(r'(kh|gh|ch|jh|th|dh|ph|bh)', r)), retro=len(re.findall(r'[ṭḍṇṣḷṛ]', r)), long_v=len(re.findall(r'[āīūēō]', r)), L=len(r) or 1)
sub = w[w.romanization != ''].groupby('lang').head(5000); S = pd.DataFrame([st(r) for r in sub.romanization]); S['lang'] = sub.lang.values
cs = S.groupby('lang').agg(n=('L', 'size'), asp_per_char=('asp', lambda s: s.sum() / S.loc[s.index, 'L'].sum()), retro_per_char=('retro', lambda s: s.sum() / S.loc[s.index, 'L'].sum()), long_v_per_char=('long_v', lambda s: s.sum() / S.loc[s.index, 'L'].sum())).round(4)
cs.insert(0, 'family', [FAM[l] for l in cs.index]); cs.to_csv(f"{OUT}/lexicon_char_stats.csv"); print(cs.to_string())
# 2) naive Bayes
lex = pd.read_csv(f"{G}/processed/lexicon.csv", keep_default_na=False, usecols=['word', 'zipf']); lex['word'] = lex.word.str.lower(); lex['zipf'] = pd.to_numeric(lex.zipf)
en = lex[lex.word.str.fullmatch('[a-z]{3,20}') & (lex.zipf >= 2)].drop_duplicates('word'); EN = set(lex.word)
wf = pd.read_parquet(f"{G}/lexicons/wordfreq_lexicon.parquet"); wf = wf[(wf.lang != 'en') & ~wf.lang.isin(list(FAM)) & wf.key.str.fullmatch('[a-z]{3,20}') & (wf.zipf >= 2)].drop_duplicates(['lang', 'key'])
fo = wf.groupby('lang', group_keys=False).apply(lambda g: g.sample(min(len(g), 700), random_state=1))[['key']].rename(columns={'key': 'x'}).assign(y='foreign')
_k = lambda t: re.sub(r'[^a-z]', '', ''.join(c for c in unicodedata.normalize('NFKD', t.lower()) if not unicodedata.combining(c)))
zh = pd.read_parquet(f"{G}/lexicons/world_lexicon.parquet"); zh = zh[zh.lang == 'zh']   # Wiktionary Mandarin headwords here are tone-marked pinyin
zh = pd.DataFrame({'x': [_k(t) for t in zh.word]}).drop_duplicates(); zh = zh[zh.x.str.fullmatch('[a-z]{3,20}')]; zh = zh.sample(min(8000, len(zh)), random_state=1).assign(y='zh_pinyin')
tr = pd.concat([w.groupby('lang').head(8000)[['key', 'lang']].rename(columns={'key': 'x', 'lang': 'y'}), en.sample(min(16000, len(en)), random_state=1).rename(columns={'word': 'x'}).assign(y='en')[['x', 'y']], fo, zh]).reset_index(drop=True)
print(tr.y.value_counts().to_dict())
# English prior mass = 3x one language to balance 'english vs all Indic' (13 langs ~ 3 'english' units); weights set via uniform class prior below
cv = CountVectorizer(analyzer='char_wb', ngram_range=(1, 4), min_df=3); Xa = cv.fit_transform(' ' + tr.x + ' ')
Xtr, Xte, ytr, yte = train_test_split(Xa, tr.y, test_size=0.2, random_state=0, stratify=tr.y)
_cls = sorted(set(ytr)); _pri = {'en': .25, 'foreign': .25, 'zh_pinyin': .15, **{l: .35 / 13 for l in FAM}}
nb = MultinomialNB(alpha=0.3, class_prior=[_pri[c] for c in _cls]).fit(Xtr, ytr); p = nb.predict_proba(Xte); cl = list(nb.classes_); ie = cl.index('en')
acc = accuracy_score(yte, nb.predict(Xte)); isI = [i for i, c in enumerate(cl) if c in FAM]; auc = roc_auc_score(yte.isin(list(FAM)).astype(int), p[:, isI].sum(1))
m_ = yte.isin(list(FAM)).values; fam_acc = accuracy_score(yte[m_].map(FAM).values, pd.Series(nb.predict(Xte[m_])).map(FAM).fillna('other').values)
pd.DataFrame([dict(metric='15-way accuracy (en + 13 langs... on random 80/20 split)', value=round(acc, 3)), dict(metric='Indic-vs-(English+foreign+pinyin) ROC AUC', value=round(auc, 3)), dict(metric='Indo-Aryan vs Dravidian accuracy (Indic words only)', value=round(fam_acc, 3))]).to_csv(f"{OUT}/nb_sanity.csv", index=False)
print(f"acc {acc:.3f} auc {auc:.3f} fam {fam_acc:.3f}")
# apply to brand names
B = pd.read_parquet(f"{OUT}/../nlp_study/names_with_subgroups.parquet")[['name_key', 'tier', 'brand_subgroup', 'is_dict', 'country', 'key_len']]
P = np.vstack([nb.predict_proba(cv.transform(' ' + B.name_key.iloc[i:i + 200000] + ' ')) for i in range(0, len(B), 200000)])
ind = [i for i, c in enumerate(cl) if c in FAM]; B['p_indic'] = P[:, ind].sum(1); B['top_lang'] = np.array(cl)[ind][P[:, ind].argmax(1)]; B['family'] = B.top_lang.map(FAM)
B['p_dravidian'] = P[:, [i for i, c in enumerate(cl) if c in DR]].sum(1) / np.maximum(P[:, ind].sum(1), 1e-12)
key2lang = w.groupby('key').lang.apply(lambda s: ';'.join(sorted(s))); B['indic_exact_langs'] = B.name_key.map(key2lang); B['indic_exact_not_english'] = B.indic_exact_langs.notna() & ~B.name_key.isin(EN)
B.to_parquet(f"{OUT}/brand_indic_scores.parquet", index=False)
ex = B.assign(country=B.country.str.split(';')).explode('country'); ex = ex[ex.tier.isin(['A', 'B'])]
bc = ex.groupby('country').agg(n=('p_indic', 'size'), mean_p_indic=('p_indic', 'mean'), share_p_gt_50=('p_indic', lambda s: (s > .5).mean()), share_dravidian_like=('p_dravidian', lambda s: ((s > .5)).mean()), share_exact_indic_word=('indic_exact_not_english', 'mean')).round(4)
bc = bc[bc.n >= 200].sort_values('mean_p_indic', ascending=False); bc.to_csv(f"{OUT}/indic_likeness_by_country.csv"); print(bc.head(12).to_string()); print(bc.loc[[c for c in ['IN', 'PK', 'BD', 'LK', 'NP', 'US', 'GB', 'CN', 'JP', 'DE'] if c in bc.index]].to_string())
chk = ['haldiram', 'amul', 'dabur', 'tata', 'infosys', 'flipkart', 'zomato', 'swiggy', 'parle', 'ganga', 'surya', 'bharat', 'kodak', 'google', 'nike', 'samsung', 'sony', 'toyota', 'nestle', 'zepto']
v = B[B.name_key.isin(chk)].drop_duplicates('name_key').set_index('name_key').loc[:, ['p_indic', 'top_lang', 'p_dravidian']].round(2); v.to_csv(f"{OUT}/spot_check_known_names.csv"); print(v.to_string())
ind_t = ex[(ex.country == 'IN') & (ex.tier == 'A')].sort_values('p_indic', ascending=False)[['name_key', 'p_indic', 'top_lang', 'indic_exact_langs']].head(60); ind_t.to_csv(f"{OUT}/india_tierA_most_indic_like.csv", index=False)
exm = B[B.indic_exact_not_english & B.country.str.contains(r'(^|;)(IN|PK|BD|LK|NP)(;|$)')].drop_duplicates('name_key'); exm['n_langs'] = exm.indic_exact_langs.str.count(';') + 1
exm.sort_values(['tier', 'key_len'], ascending=[True, False])[['name_key', 'tier', 'country', 'indic_exact_langs']].head(500).to_csv(f"{OUT}/south_asia_exact_indic_word_brands_sample.csv", index=False)
print('South Asia names that exactly match an Indic romanised word (not English):', len(exm), 'tierA:', (exm.tier == 'A').sum())
print(exm.indic_exact_langs.str.split(';').explode().value_counts().head(10).to_dict())
