"""S1. What makes brand names distinct from the everyday words of their own language-country (and India region) pair?
Brand = single-token curated-list names attributed to exactly one country. Words = top 20k of the wordfreq list (everyday usage) for the
pair's language; where the language is written in another script, romanised Wiktionary headwords (not a frequency list; flagged)."""
import numpy as np, pandas as pd
from scipy.stats import mannwhitneyu
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from common import *

PAIRS = [(c, 'en') for c in 'US GB CA AU NZ IE IN PK ZA PH MY SG HK'.split()] + [
    ('FR', 'fr'), ('DE', 'de'), ('AT', 'de'), ('CH', 'de'), ('IT', 'it'), ('ES', 'es'), ('MX', 'es'), ('AR', 'es'), ('BR', 'pt'), ('PT', 'pt'),
    ('NL', 'nl'), ('BE', 'nl'), ('SE', 'sv'), ('DK', 'da'), ('NO', 'nb'), ('FI', 'fi'), ('PL', 'pl'), ('CZ', 'cs'), ('RO', 'ro'), ('HU', 'hu'),
    ('TR', 'tr'), ('ID', 'id'), ('VN', 'vi'), ('MY', 'ms'), ('PH', 'fil'), ('IN', 'hi'), ('PK', 'ur'), ('BD', 'bn'), ('LK', 'si'), ('NP', 'ne'),
    ('JP', 'ja'), ('KR', 'ko'), ('IL', 'he'), ('SA', 'ar'), ('AE', 'ar'), ('EG', 'ar')]
ROMANISED = {'hi', 'ur', 'bn', 'si', 'ne', 'ja', 'ko', 'he', 'ar', 'ta', 'te', 'kn', 'ml', 'mr', 'gu', 'pa'}
MIN_N = 80


def vocab(lang):
    if lang in ROMANISED:
        w = world()
        return w[w.lang == lang].key.drop_duplicates().tolist(), 'romanised headwords'
    w = wordfreq()
    return w[w.lang == lang].sort_values('zipf', ascending=False).key.drop_duplicates().head(20000).tolist(), 'everyday frequency list'


def auc(X, y, groups, model):
    p = cross_val_predict(model, X, y, cv=GroupKFold(5), groups=groups, method='predict_proba')[:, 1]
    return roc_auc_score(y, p)


def compare(brands, words, rng):
    """Return feature rows and summary for one pair."""
    bset = set(brands)
    share_word = float(np.mean([b in set(words) for b in brands]))
    words = rng.permutation(np.array(words, dtype=object))
    cut = int(len(words) * 0.6)
    lm = Trigram(words[:cut])                                    # language model on 60% of words
    held = [w for w in words[cut:] if w not in bset]             # compared and scored on the unseen 40%
    fb, fw = form_features(brands), form_features(held)
    fb['typicality'] = [lm.score(x) for x in brands]
    fw['typicality'] = [lm.score(x) for x in held]
    rows = []
    for c in FEATURES + ['typicality']:
        d, lo, hi = d_ci(fb[c], fw[c])
        rows.append(dict(feature=c, brand_mean=fb[c].mean(), word_mean=fw[c].mean(), d=d, lo=lo, hi=hi, p=mannwhitneyu(fb[c], fw[c]).pvalue))
    # classifier: brand names absent from the word list vs words of the same length
    only = [b for b in brands if b not in set(words)]
    pool = pd.DataFrame({'w': held, 'l': [min(len(x), 12) for x in held]})
    want = pd.Series([min(len(x), 12) for x in only]).value_counts()
    neg = []
    for l, k in want.items():
        g = pool[pool.l == l].w
        neg += g.sample(min(k, len(g)), random_state=1).tolist()
    X = only + neg
    y = np.r_[np.ones(len(only)), np.zeros(len(neg))]
    grp = [x[:3] for x in X]
    chars = make_pipeline(TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=2), LogisticRegression(C=2, max_iter=2000))
    rule = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
    R = form_features(X).drop(columns='length')
    R['typicality'] = [lm.score(x) for x in X]
    return rows, dict(n_brands=len(brands), n_brand_not_word=len(only), n_words=len(held), pct_brand_is_word=100 * share_word,
                      auc_char=auc(np.array(X, object), y, grp, chars), auc_rule=auc(R, y, grp, rule))


def run():
    rng = np.random.default_rng(3)
    n = names()
    single = n[n.country.fillna('').str.fullmatch('[A-Z]{2}')]
    items = [(f'{c}-{l}', c, l, single[single.country == c].name_key.tolist()) for c, l in PAIRS]
    # India regions: owners located by address/headquarters, compared with the regional language
    reg = pd.read_parquet('outputs/regions/located_names.parquet')
    reg = reg[reg.main.str.fullmatch('[a-z]{3,20}')]
    for cg, l in [('Hindi heartland', 'hi'), ('Marathi-Konkani', 'mr'), ('Kannada', 'kn'), ('Tamil', 'ta'), ('Telugu', 'te'), ('Gujarati', 'gu'),
                  ('Punjabi', 'pa'), ('Bengali', 'bn'), ('Malayali', 'ml')]:
        items.append((f'IN region {cg}-{l}', 'IN', l, reg[(reg.culture_group == cg) & (reg.country == 'IN')].main.drop_duplicates().tolist()))
    F, S, skipped = [], [], []
    en = Trigram(vocab('en')[0][:12000])
    cache = {}
    for label, c, l, brands in items:
        words, kind = cache.setdefault(l, vocab(l))
        if len(brands) < MIN_N or len(words) < 800:
            skipped.append(dict(pair=label, n_brands=len(brands), n_words=len(words)))
            continue
        rows, s = compare(brands, words, rng)
        if l != 'en' and l not in ROMANISED:
            loc = Trigram(words[:12000])
            s['pct_brands_more_english_than_local'] = 100 * np.mean([en.score(x) > loc.score(x) for x in brands])
            s['pct_words_more_english_than_local'] = 100 * np.mean([en.score(x) > loc.score(x) for x in words[12000:]])
        for r in rows:
            F.append(dict(pair=label, lang=l, **r))
        S.append(dict(pair=label, lang=l, word_source=kind, unit='brand name (first token)' if 'region' in label else 'brand name', **s))
        print(label, s['n_brands'], round(s['auc_char'], 3), flush=True)
    F = pd.DataFrame(F)
    F['q'] = bh(F.p)
    F.to_csv(f'{OUT}/s1_features.csv', index=False)
    pd.DataFrame(S).to_csv(f'{OUT}/s1_pairs.csv', index=False)
    pd.DataFrame(skipped).to_csv(f'{OUT}/s1_skipped.csv', index=False)
    g = F.groupby('feature').agg(pairs=('d', 'size'), median_d=('d', 'median'), higher_in_brands=('d', lambda x: int((x > 0).sum())),
                                 significant=('q', lambda x: int((x < 0.05).sum())), big=('d', lambda x: int((x.abs() >= 0.2).sum())))
    g.to_csv(f'{OUT}/s1_consistency.csv')
    print(g)


if __name__ == '__main__':
    run()
