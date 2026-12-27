"""S8. Data proxies for what people prefer, on dictionary words, and whether they agree.
Ratings (human norms in lexicon.csv: valence etc.) against behaviour: how many different owners file a word as a mark (US, Canada),
whether such marks are renewed (US), presence on curated brand lists, and Wikipedia attention. Everyday frequency and length are held
fixed. Needs the S6 and S7 caches; downloads nothing."""
import numpy as np, pandas as pd, duckdb
import statsmodels.formula.api as smf
from common import *

RATINGS = {'valence': 'pleasant', 'arousal': 'exciting', 'dominance': 'in control', 'concreteness': 'concrete', 'aoa': 'learned later',
           'iconicity': 'sounds like meaning', 'humor': 'funny'}


def lexicon():
    d = pd.read_csv(f'{G}/processed/lexicon.csv', low_memory=False, usecols=['word', 'zipf', 'pos'] + list(RATINGS), keep_default_na=False, na_values=[''])
    d = d[d.word.astype(str).str.fullmatch('[a-z]{3,20}')].drop_duplicates('word')
    d = d[d.valence.notna() & (d.zipf > 0)].copy()
    d['length'] = d.word.str.len()
    d['surname'] = d.word.isin(set(pd.read_csv(f'{G}/raw/surnames_census2000.csv', nrows=50000).iloc[:, 0].astype(str).str.lower())).astype(int)
    return d


def z(d):
    for f in RATINGS:
        d[f + '_z'] = (d[f] - d[f].mean()) / d[f].std()
    return d


def fit(d, outcome, label, logit=False, controls='bs(zipf, df=5) + length + surname + C(pos)', groups=None):
    """One rating at a time (they are correlated and cover different words)."""
    rows = []
    for f, plain in RATINGS.items():
        s = d.dropna(subset=[f + '_z', outcome, 'pos'])
        if len(s) < 200 or (logit and s[outcome].sum() < 50):
            continue
        model = (smf.logit if logit else smf.ols)(f'{outcome} ~ {f}_z + {controls}', s)
        kw = dict(cov_type='cluster', cov_kwds={'groups': pd.factorize(s[groups])[0]}) if groups else dict(cov_type='HC1')
        r = model.fit(disp=0, **kw) if logit else model.fit(**kw)
        b, (lo, hi) = r.params[f + '_z'], r.conf_int().loc[f + '_z']
        rows.append(dict(outcome=label, rating=plain, n=len(s), pct_change=100 * (np.exp(b) - 1), lo=100 * (np.exp(lo) - 1), hi=100 * (np.exp(hi) - 1), p=r.pvalues[f + '_z']))
    return rows


def run():
    lex = lexicon()
    rows, tops = [], {}
    c = duckdb.connect()
    c.register('w', lex[['word']])
    for country, path, col in [('US', f'{OUT}/cache/us_word_marks.parquet', 'mark'), ('Canada', f'{OUT}/cache/ca_word_marks.parquet', 'mark')]:
        o = c.execute(f"""SELECT w.word, count(DISTINCT upper(trim(m.owner))) owners FROM read_parquet('{path}') m
            JOIN w ON lower(trim(m.{col})) = w.word GROUP BY 1""").df()
        d = z(lex.merge(o, on='word', how='left').fillna({'owners': 0}))
        d['log_owners'] = np.log1p(d.owners)
        rows += fit(d, 'log_owners', f'owners choosing the word ({country})')
        d['excess'] = smf.ols('log_owners ~ bs(zipf, df=8) + length', d).fit().resid
        d.sort_values('excess', ascending=False).head(40)[['word', 'owners', 'zipf', 'valence']].to_csv(f'{OUT}/s8_most_chosen_{country.lower()}.csv', index=False)
        tops[country] = d[['word', 'excess']]
        print(country, 'words', len(d), 'used as a mark', int((d.owners > 0).sum()), flush=True)
    agree = tops['US'].merge(tops['Canada'], on='word', suffixes=('_us', '_ca'))

    # renewal of single-dictionary-word US marks
    m = c.execute(f"""SELECT w.word, year(TRY_CAST(m.registration_dt AS DATE)) AS year, (m.renewal_dt IS NOT NULL)::INT renewed
        FROM read_parquet('{OUT}/cache/us_word_marks.parquet') m JOIN w ON lower(trim(m.mark)) = w.word
        WHERE year(TRY_CAST(m.registration_dt AS DATE)) BETWEEN 1990 AND 2003""").df()
    m = m.merge(z(lex.copy()), on='word')
    rows += fit(m, 'renewed', 'odds a mark is renewed (US)', logit=True, controls='bs(zipf, df=5) + length + surname + C(pos) + C(year)', groups='word')

    listed = z(lex.copy())
    listed['on_list'] = listed.word.isin(set(names().name_key)).astype(int)
    rows += fit(listed, 'on_list', 'odds of being on a brand list', logit=True)

    wiki = pd.read_csv(f'{G}/countries/wiki_notability.csv')
    wiki['word'] = wiki.wiki_title.map(key)
    fame = listed[listed.on_list == 1].merge(wiki.groupby('word', as_index=False).n_wikipedias.max(), on='word')
    fame['log_fame'] = np.log1p(fame.n_wikipedias)
    rows += fit(fame, 'log_fame', 'Wikipedia attention of word brands')

    R = pd.DataFrame(rows)
    R['q'] = bh(R.p)
    R.to_csv(f'{OUT}/s8_effects.csv', index=False)
    pd.DataFrame([dict(words=len(lex), us_marks_tested=len(m), us_ca_agreement=agree.excess_us.corr(agree.excess_ca, method='spearman'),
                       brand_list_words=int(listed.on_list.sum()), fame_words=len(fame))]).to_csv(f'{OUT}/s8_summary.csv', index=False)
    print(pd.read_csv(f'{OUT}/s8_summary.csv').to_string(index=False))
    print(R.drop(columns='p').round(3).to_string(index=False))
    for k in ['us', 'canada']:
        print(k, ', '.join(pd.read_csv(f'{OUT}/s8_most_chosen_{k}.csv').word))


if __name__ == '__main__':
    run()
