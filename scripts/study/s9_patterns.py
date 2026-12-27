"""S9. Letter sequences (2-6 characters), how groups' sequence profiles correlate, and which meanings, word classes and origins
go with brand names. Native-script brand names (food labels and map entries) are compared with everyday words in the same script.
Needs the S7 cache and S8 lexicon loader; downloads nothing."""
import collections, re, unicodedata, numpy as np, pandas as pd, duckdb
import statsmodels.formula.api as smf
from scipy import sparse
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from wordfreq import top_n_list, zipf_frequency
from common import *
from s8_preference_proxies import lexicon

RNG = np.random.default_rng(0)


def grams(w, n, edges=True):
    s = f'^{w}$' if edges else w
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def enrich(a, b, n, edges=True, min_n=20):
    """Share of names containing each sequence: brands (a) against words (b)."""
    ca, cb = collections.Counter(), collections.Counter()
    for w in a:
        ca.update(grams(w, n, edges))
    for w in b:
        cb.update(grams(w, n, edges))
    d = pd.DataFrame({'gram': list(set(ca) | set(cb))})
    d['brands'], d['words'] = d.gram.map(ca).fillna(0), d.gram.map(cb).fillna(0)
    d = d[d.brands + d.words >= min_n].copy()
    x, y = d.brands + .5, d.words + .5
    d['log_odds'] = np.log(x / (len(a) - d.brands + .5)) - np.log(y / (len(b) - d.words + .5))
    d['z'] = d.log_odds / np.sqrt(1 / x + 1 / y + 1 / (len(a) - d.brands + .5) + 1 / (len(b) - d.words + .5))
    from scipy.stats import norm
    d['q'] = bh(2 * norm.sf(d.z.abs())) if len(d) else []
    d['brand_pct'], d['word_pct'] = 100 * d.brands / len(a), 100 * d.words / len(b)
    return d


def length_matched(pool, like):
    by = collections.defaultdict(list)
    for w in pool:
        by[len(w)].append(w)
    out = []
    for L, k in collections.Counter(map(len, like)).items():
        if by[L]:
            out += list(RNG.choice(by[L], min(k, len(by[L])), replace=False))
    return out


def auc(a, b, n):
    vocab, rows, cols = {}, [], []
    for i, w in enumerate(a + b):
        for g in grams(w, n):
            rows.append(i)
            cols.append(vocab.setdefault(g, len(vocab)))
    X = sparse.csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(a) + len(b), len(vocab)))
    y = np.r_[np.ones(len(a)), np.zeros(len(b))]
    return cross_val_score(LogisticRegression(C=0.3, max_iter=2000), X, y, cv=StratifiedKFold(5, shuffle=True, random_state=0), scoring='roc_auc').mean()


def sequences():
    N = names()
    coined = sorted(N[~N.is_dict].name_key)
    english = [w for w in top_n_list('en', 60000) if w.isascii() and w.isalpha() and 3 <= len(w) <= 20]
    words = length_matched(english, coined)
    a, b = list(RNG.permutation(coined)), list(RNG.permutation(words))
    tops, rows = [], []
    for n in [2, 3, 4, 5, 6]:
        d = enrich(a, b, n)
        first, second = enrich(a[::2], b[::2], n, min_n=10), enrich(a[1::2], b[1::2], n, min_n=1)
        lead = first.nlargest(50, 'z').merge(second[['gram', 'log_odds']], on='gram', how='left', suffixes=('', '_2'))
        rows.append(dict(letters=n, sequences_tested=len(d), over_in_brands=int(((d.q < .05) & (d.z > 0)).sum()), under_in_brands=int(((d.q < .05) & (d.z < 0)).sum()),
                         top50_hold_in_other_half=(lead.log_odds_2 > 0).mean(), auc=auc(a, b, n)))
        for sign, t in [('more in brands', d[d.q < .05].nlargest(15, 'z')), ('more in words', d[d.q < .05].nsmallest(15, 'z'))]:
            tops.append(t.assign(letters=n, direction=sign))
        print('letters', n, rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(f'{OUT}/s9_ngram_summary.csv', index=False)
    pd.concat(tops)[['letters', 'direction', 'gram', 'brand_pct', 'word_pct', 'log_odds', 'q']].to_csv(f'{OUT}/s9_ngram_top.csv', index=False)
    return english


def groups(english):
    N = names()
    one = N[~N.country.str.contains(';')]
    sets = {c: list(g.name_key) for c, g in one[~one.is_dict].groupby('country') if len(g) >= 300 and c not in ('UNK', 'FX')}
    c = duckdb.connect()
    for label, path in [('US trademarks', 'us_word_marks'), ('Canada trademarks', 'ca_word_marks')]:
        m = c.execute(f"SELECT DISTINCT lower(trim(mark)) w FROM read_parquet('{OUT}/cache/{path}.parquet') WHERE regexp_full_match(lower(trim(mark)), '[a-z]{{3,20}}') ORDER BY 1").df().w
        m = m[~m.isin(set(english))]
        sets[label] = list(m.sample(min(100000, len(m)), random_state=0))
    base = collections.Counter(g for w in english for n in (2, 3) for g in grams(w, n))
    keep = [g for g, k in base.items() if k >= 50]
    base = np.array([(base[g] + .5) / (len(english) + 1) for g in keep])
    prof = {}
    for label, ws in sets.items():
        cnt = collections.Counter(g for w in ws for n in (2, 3) for g in grams(w, n))
        prof[label] = np.log([(cnt[g] + .5) / (len(ws) + 1) for g in keep] / base)
    M = pd.DataFrame(prof).corr()
    M.to_csv(f'{OUT}/s9_group_correlation.csv')
    pd.DataFrame({'group': list(sets), 'names': [len(v) for v in sets.values()]}).to_csv(f'{OUT}/s9_group_sizes.csv', index=False)
    print(M.round(2).to_string())


SCRIPTS = {'ru': ('Cyrillic', r'\p{Cyrillic}'), 'zh': ('Chinese', r'\p{Han}'), 'ja': ('Japanese', r'[\p{Han}\p{Hiragana}\p{Katakana}ー]'),
           'ko': ('Korean', r'\p{Hangul}'), 'ar': ('Arabic', r'\p{Arabic}'), 'he': ('Hebrew', r'\p{Hebrew}'), 'el': ('Greek', r'\p{Greek}')}


# legal-form words say nothing about the name itself
LEGAL = '股份有限公司|有限责任公司|有限公司|株式会社|有限会社|合同会社|公司|会社|주식회사|\\(주\\)|㈜'


def scripts():
    c = duckdb.connect()
    U = f'{G}/corpus/brand_corpus_union.parquet'
    tops, rows = [], []
    for lang, (label, cls) in SCRIPTS.items():
        rx = f'({cls}| )+'
        raw = c.execute(f"SELECT DISTINCT lower(trim(raw_name)) w FROM read_parquet('{U}') WHERE regexp_full_match(trim(raw_name), ?) ORDER BY 1", [rx]).df().w
        brands = sorted({unicodedata.normalize('NFC', t) for w in raw for t in re.sub(LEGAL, ' ', str(w)).split()})
        import regex
        words = [w for w in top_n_list(lang, 40000) if regex.fullmatch(f'({cls})+', w)]
        brands = [w for w in brands if len(w) >= 2]
        words = [w for w in words if len(w) >= 2]
        if len(brands) < 300:
            continue
        matched = length_matched(words, brands)
        d = enrich(brands, matched, 2, edges=False, min_n=15)
        rows.append(dict(script=label, brand_words=len(brands), everyday_words=len(matched), share_also_everyday_word=np.mean([w in set(words) for w in brands]),
                         pairs_over=int(((d.q < .05) & (d.z > 0)).sum()), auc_pairs=auc(brands[:len(matched)], matched, 2)))
        tops.append(d[d.q < .05].nlargest(10, 'z').assign(script=label))
        print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(f'{OUT}/s9_scripts.csv', index=False)
    pd.concat(tops)[['script', 'gram', 'brand_pct', 'word_pct', 'log_odds', 'q']].to_csv(f'{OUT}/s9_script_pairs.csv', index=False)


POS = {'n': 'noun', 'v': 'verb', 'a': 'adjective', 's': 'adjective', 'r': 'adverb'}


def meaning_grammar_origin():
    lex = lexicon()
    ety = pd.read_csv(f'{G}/processed/etymology.csv', usecols=['word', 'deep_family', 'etym_kinds'], low_memory=False).drop_duplicates('word')
    full = pd.read_csv(f'{G}/processed/lexicon.csv', usecols=['word', 'lexname'], keep_default_na=False).drop_duplicates('word')
    d = lex.merge(full, on='word', how='left').merge(ety, on='word', how='left')
    d['on_list'] = d.word.isin(set(names().name_key)).astype(int)
    c = duckdb.connect()
    c.register('w', d[['word']])
    o = c.execute(f"""SELECT w.word, count(DISTINCT upper(trim(m.owner))) owners FROM read_parquet('{OUT}/cache/us_word_marks.parquet') m
        JOIN w ON lower(trim(m.mark)) = w.word GROUP BY 1""").df()
    d = d.merge(o, on='word', how='left').fillna({'owners': 0})
    d['log_owners'] = np.log1p(d.owners)
    d['word_class'] = d.pos.map(POS)
    d['meaning'] = d.lexname
    d['origin'] = d.deep_family
    d['formation'] = d.etym_kinds.str.split('|').str[0]
    rows = []
    for dim in ['meaning', 'word_class', 'origin', 'formation']:
        s = d.dropna(subset=[dim])
        for value, n in s[dim].value_counts().items():
            if n < 150 or value == '':
                continue
            s2 = s.assign(x=(s[dim] == value).astype(int))
            r = smf.logit('on_list ~ x + bs(zipf, df=5) + length', s2).fit(disp=0)
            r2 = smf.ols('log_owners ~ x + bs(zipf, df=5) + length', s2).fit(cov_type='HC1')
            for outcome, res in [('brand list (odds)', r), ('owners choosing (US)', r2)]:
                lo, hi = res.conf_int().loc['x']
                rows.append(dict(dimension=dim, value=value, n=n, outcome=outcome, times=np.exp(res.params['x']), lo=np.exp(lo), hi=np.exp(hi), p=res.pvalues['x']))
    R = pd.DataFrame(rows)
    R['q'] = bh(R.p)
    R.drop(columns='p').to_csv(f'{OUT}/s9_word_categories.csv', index=False)
    print(R[R.q < .05].sort_values(['dimension', 'outcome', 'times']).drop(columns='p').round(3).to_string(index=False))

    # word-class pairs in two-word US marks registered 1990-2003
    cls = d.dropna(subset=['word_class'])[['word', 'word_class']]
    c.register('p', cls)
    pairs = c.execute(f"""WITH m AS (SELECT str_split(lower(trim(mark)), ' ') t, renewal_dt IS NOT NULL AS renewed
            FROM read_parquet('{OUT}/cache/us_word_marks.parquet') WHERE year(TRY_CAST(registration_dt AS DATE)) BETWEEN 1990 AND 2003)
        SELECT a.word_class || ' + ' || b.word_class AS pattern, count(*) marks, avg(renewed::INT) renewed_share
        FROM m JOIN p a ON a.word = m.t[1] JOIN p b ON b.word = m.t[2] WHERE len(m.t) = 2 GROUP BY 1 ORDER BY 2 DESC""").df()
    pairs['share_of_pairs'] = pairs.marks / pairs.marks.sum()
    pairs[pairs.marks >= 500].to_csv(f'{OUT}/s9_grammar_pairs.csv', index=False)
    print(pairs.head(12).to_string(index=False))


if __name__ == '__main__':
    english = sequences()
    groups(english)
    scripts()
    meaning_grammar_origin()
