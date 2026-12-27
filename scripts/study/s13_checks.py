"""S13. Targeted validity checks and two gaps that need no new data:
(a) missing values per source; (b) whether S10's name-vs-word score survives stricter separation of training and test;
(c) whether brand names of one English-speaking or other country can be told from another's (region separated correctly);
(d) how US word marks changed by filing year. Reads existing files only."""
import numpy as np, pandas as pd, duckdb
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.metrics import roc_auc_score
from wordfreq import top_n_list
from common import *
from s9_patterns import length_matched
from s12_candidates import ngrams


def missing():
    rows = []
    def add(source, d, cols):
        for c in cols:
            x = d[c]
            rows.append(dict(source=source, column=c, rows=len(d), pct_missing=100 * float((x.isna() | (x.astype(str).isin(['', 'UNK', 'None']))).mean())))
    n = names()
    add('curated names (tier A)', n, ['country', 'pos', 'zipf', 'concreteness', 'deep_family'])
    add('US word marks', pd.read_parquet(f'{OUT}/cache/us_word_marks.parquet', columns=['filing_dt', 'registration_dt', 'owner', 'owner_country']), ['filing_dt', 'registration_dt', 'owner', 'owner_country'])
    add('Canada word marks', pd.read_parquet(f'{OUT}/cache/ca_word_marks.parquet'), ['app_date', 'reg_date', 'owner', 'owner_country'])
    add('word ratings', pd.read_csv(f'{G}/processed/lexicon.csv', low_memory=False, keep_default_na=False, na_values=['']), ['valence', 'concreteness', 'aoa', 'iconicity', 'pos'])
    add('candidate pool', pd.read_csv('outputs/ranked_pool.csv'), ['valence', 'concreteness', 'zipf', 'phones'])
    pd.DataFrame(rows).to_csv(f'{OUT}/s13_missing.csv', index=False)
    print(pd.DataFrame(rows).round(1).to_string(index=False), flush=True)


def score(keys, y, groups):
    X = CountVectorizer(analyzer=ngrams, min_df=3).fit_transform(keys)     # vocabulary only; no labels used
    a = []
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=0).split(X, y, groups):
        a.append(roc_auc_score(y[te], LogisticRegression(C=.3, max_iter=3000).fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]))
    return float(np.mean(a)), float(np.std(a))


def leakage():
    rng = np.random.default_rng(0)
    brands = sorted(set(names().name_key))
    vocab = list(rng.permutation([w for w in top_n_list('en', 80000) if w.isascii() and w.isalpha() and 3 <= len(w) <= 20]))
    listed = set(pd.read_parquet('outputs/nlp_study/names_with_subgroups.parquet', columns=['name_key']).name_key)
    rows = []
    for label, pool, grouping in [('as in S10 (first 4 letters kept together)', [w for w in vocab if w not in set(brands)], 'prefix4'),
                                  ('first 3 letters kept together', [w for w in vocab if w not in set(brands)], 'prefix3'),
                                  ('words that appear in any name list removed', [w for w in vocab if w not in listed], 'prefix4'),
                                  ('control: labels shuffled', [w for w in vocab if w not in set(brands)], 'shuffle')]:
        words = length_matched(pool, brands)
        keys = np.array(brands + words)
        y = np.r_[np.ones(len(brands)), np.zeros(len(words))].astype(int)
        groups = pd.factorize(pd.Series(keys).str[:3 if grouping == 'prefix3' else 4])[0]
        if grouping == 'shuffle':
            y = rng.permutation(y)
        auc, sd = score(keys, y, groups)
        rows.append(dict(check=label, brands=len(brands), words=len(words), auc=auc, sd=sd))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(f'{OUT}/s13_leakage.csv', index=False)


def countries():
    rng = np.random.default_rng(0)
    n = names()
    one = n[n.country.fillna('').str.fullmatch('[A-Z]{2}') & (n.country != 'FX')]
    big = one.country.value_counts()
    big = [c for c in big[big >= 150].index]
    rows = []
    for i, a in enumerate(big):
        for b in big[i + 1:]:
            x, z = one[one.country == a].name_key.to_numpy(), one[one.country == b].name_key.to_numpy()
            k = min(len(x), len(z), 1200)
            keys = np.r_[rng.choice(x, k, replace=False), rng.choice(z, k, replace=False)]
            y = np.r_[np.ones(k), np.zeros(k)].astype(int)
            auc, sd = score(keys, y, pd.factorize(pd.Series(keys).str[:4])[0])
            rows.append(dict(country_a=a, country_b=b, per_side=k, auc=auc, sd=sd))
        print('country', a, flush=True)
    pd.DataFrame(rows).to_csv(f'{OUT}/s13_countries.csv', index=False)


def trends():
    """US word marks by filing year, US and foreign owners apart: up to 8,000 marks each a year, one per owner and first word."""
    c = duckdb.connect()
    d = c.execute(f"""WITH m AS (SELECT try_cast(substr(CAST(filing_dt AS VARCHAR),1,4) AS INT) AS year, lower(mark) AS mark, upper(owner) AS owner, serial_no, coalesce(owner_country,'US') IN ('US','') AS us
            FROM read_parquet('{OUT}/cache/us_word_marks.parquet')),
        u AS (SELECT year, owner, split_part(mark,' ',1) AS f, min(mark) AS mark, min(serial_no) AS s, bool_and(us) AS us FROM m WHERE year BETWEEN 1980 AND 2025 GROUP BY 1,2,3)
        SELECT year, us, mark FROM (SELECT year, us, mark, row_number() OVER (PARTITION BY year, us ORDER BY hash(s)) r FROM u) WHERE r <= 8000""").df()
    words = set(w for w in top_n_list('en', 80000) if w.isalpha())
    typical = Trigram(sorted(words))
    d['toks'] = d.mark.str.findall('[a-z]+')
    d = d[d.toks.str.len() > 0].copy()
    d['single'] = d.toks.str.len() == 1
    w = d.toks.str[0]
    d['digit'] = d.mark.str.contains('[0-9]')
    d['dictionary_word'] = d.single & w.isin(words)
    d['invented'] = d.single & ~w.isin(words)
    s = d.single & w.str.len().between(3, 20)
    d.loc[s, 'length'] = w[s].str.len()
    d.loc[s, 'ends_vowel'] = w[s].str[-1].isin(list('aeiouy')).astype(float)
    d.loc[s, 'ends_a_o_i'] = w[s].str[-1].isin(list('aoi')).astype(float)
    d.loc[s, 'rare_letters'] = w[s].str.contains('[xzqjkv]').astype(float)
    d.loc[s, 'typicality'] = [typical.score(x) for x in w[s]]
    d['owners'] = np.where(d.us, 'US', 'outside US')
    t = d.groupby(['owners', 'year']).agg(marks=('mark', 'size'), words_per_mark=('toks', lambda x: x.str.len().mean()), single_word=('single', 'mean'),
                              invented=('invented', 'mean'), dictionary_word=('dictionary_word', 'mean'), has_digit=('digit', 'mean'), length=('length', 'mean'),
                              ends_vowel=('ends_vowel', 'mean'), ends_a_o_i=('ends_a_o_i', 'mean'), rare_letters=('rare_letters', 'mean'), typicality=('typicality', 'mean'))
    t.to_csv(f'{OUT}/s13_trends.csv')
    print(t[t.index.get_level_values('year') % 5 == 0].round(3).to_string(), flush=True)


if __name__ == '__main__':
    missing(); leakage(); countries(); trends()
