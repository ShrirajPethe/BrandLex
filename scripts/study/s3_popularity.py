"""S3. Do name features predict popularity? Two factual, worldwide measures already held: number of Wikipedia language editions for the
brand's page (public attention) and best Tranco web-traffic rank of the name's domain. Plus the subjective side available without a new
survey: published human ratings (pleasantness, concreteness, age of acquisition) for names that are dictionary words."""
import numpy as np, pandas as pd
import statsmodels.formula.api as smf
from common import *

COLS = ['length', 'syllable_groups', 'ends_vowel', 'rare_letters', 'double_letter', 'typicality', 'is_dictionary', 'is_compound', 'is_person']


def table():
    w = pd.read_csv(f'{G}/countries/wiki_notability.csv')
    title = w.wiki_title.fillna('').str.replace(r'\s*\(.*\)$', '', regex=True).str.replace(r',.*$', '', regex=True)
    w['name_key'] = title.map(lambda t: key(t) if len(t.split()) == 1 else '')
    w = w[w.name_key.str.len().between(3, 20)].groupby('name_key').n_wikipedias.max()
    k = pd.read_parquet(f'{G}/corpus/brand_corpus_clean.parquet', columns=['name_key', 'best_tranco_rank'])
    n = names().merge(k.drop_duplicates('name_key'), on='name_key', how='left').merge(w, left_on='name_key', right_index=True, how='left')
    words = wordfreq()
    lm = Trigram(words[words.lang == 'en'].sort_values('zipf', ascending=False).key.drop_duplicates().head(20000))
    f = form_features(n.name_key)
    f.index = n.index
    n = pd.concat([n.drop(columns=[c for c in f.columns if c in n.columns]), f], axis=1)
    n['typicality'] = n.name_key.map(lm.score)
    n['is_dictionary'] = (n.brand_subgroup == 'dictionary').astype(int)
    n['is_compound'] = (n.brand_subgroup == 'compound').astype(int)
    n['is_person'] = (n.brand_subgroup == 'person_name').astype(int)
    n['country1'] = n.country.fillna('').str.split(';').str[0]
    n['country_group'] = np.where(n.country1.map(n.country1.value_counts()) >= 150, n.country1, 'other')
    n['wiki_attention'] = np.log1p(n.n_wikipedias)
    n['web_attention'] = -np.log10(pd.to_numeric(n.best_tranco_rank, errors='coerce'))
    return n


def run():
    n = table()
    rows, fit = [], []
    for target in ['wiki_attention', 'web_attention']:
        d = n.dropna(subset=[target]).copy()
        for c in ['length', 'syllable_groups', 'typicality']:
            d[c] = (d[c] - d[c].mean()) / d[c].std()
        d[target] = (d[target] - d[target].mean()) / d[target].std()
        base = smf.ols(f'{target} ~ C(country_group)', d).fit()
        full = smf.ols(f'{target} ~ C(country_group) + ' + ' + '.join(COLS), d).fit(cov_type='HC3')
        r2 = smf.ols(f'{target} ~ C(country_group) + ' + ' + '.join(COLS), d).fit().rsquared
        ci = full.conf_int()
        for c in COLS:
            rows.append(dict(target=target, feature=c, coef=full.params[c], lo=ci.loc[c, 0], hi=ci.loc[c, 1], p=full.pvalues[c]))
        fit.append(dict(target=target, n=len(d), r2_country_only=base.rsquared, r2_with_name_features=r2, gain=r2 - base.rsquared))
    R = pd.DataFrame(rows)
    R['q'] = bh(R.p)
    R.to_csv(f'{OUT}/s3_coefficients.csv', index=False)
    pd.DataFrame(fit).to_csv(f'{OUT}/s3_fit.csv', index=False)
    both = n.dropna(subset=['wiki_attention', 'web_attention'])
    pd.DataFrame([dict(n=len(both), spearman_wiki_vs_web=both[['wiki_attention', 'web_attention']].corr('spearman').iloc[0, 1])]
                 ).to_csv(f'{OUT}/s3_measure_agreement.csv', index=False)
    n.groupby('brand_subgroup').agg(n_wiki=('n_wikipedias', 'count'), median_wikipedias=('n_wikipedias', 'median'),
                                     n_web=('web_attention', 'count'), median_tranco=('best_tranco_rank', 'median')).to_csv(f'{OUT}/s3_by_subgroup.csv')
    # subjective ratings of the word itself vs popularity of the brand that uses it
    lex = pd.read_csv(f'{G}/processed/lexicon.csv', keep_default_na=False, low_memory=False)
    lex['name_key'] = lex.word.str.lower()
    cols = ['zipf', 'valence', 'arousal', 'dominance', 'concreteness', 'aoa']
    for c in cols:
        lex[c] = pd.to_numeric(lex[c], errors='coerce')
    s = n[n.is_dictionary == 1].drop(columns=['zipf', 'concreteness'], errors='ignore').merge(lex.drop_duplicates('name_key')[['name_key'] + cols], on='name_key')
    out = []
    from scipy.stats import spearmanr
    for target in ['wiki_attention', 'web_attention']:
        for c in cols:
            x = s[[target, c]].dropna()
            if len(x) >= 50:
                r, p = spearmanr(x[c], x[target])
                out.append(dict(target=target, rating=c, n=len(x), rho=r, p=p))
    o = pd.DataFrame(out)
    o['q'] = bh(o.p)
    o.to_csv(f'{OUT}/s3_subjective.csv', index=False)
    print(pd.DataFrame(fit).round(4)); print(R.round(3).to_string(index=False)); print(o.round(3).to_string(index=False))
    print(pd.read_csv(f'{OUT}/s3_measure_agreement.csv')); print(pd.read_csv(f'{OUT}/s3_by_subgroup.csv'))


if __name__ == '__main__':
    run()
