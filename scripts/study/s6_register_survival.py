"""S6. Factual outcome: of Canadian word marks registered 1990-2003 (15-year term, so the renewal decision has happened), which were renewed
(still 'Registered') and which lapsed or were struck off ('Expunged')? Do properties of the name predict it, beyond registration year and
owner? Source: local Canada trademark dump (parsed once, cached). Renewal is evidence the owner still wanted the mark, not of brand value."""
import os, zipfile, numpy as np, pandas as pd, duckdb
import statsmodels.formula.api as smf
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler
from scipy import sparse
from common import *

CACHE = f'{OUT}/cache/ca_word_marks.parquet'
CLASSES = f'{OUT}/cache/ca_mark_classes_by_app.parquet'
COHORT, OLDER = (1990, 2003), (1975, 1987)
NAME = ['kind', 'n_words', 'length', 'typicality', 'has_digit', 'is_surname', 'rare_letters', 'ends_vowel',
        'same_text_own_before', 'same_text_others_before', 'first_word_own_before', 'first_word_others_before']


def build_cache():
    tmp = os.path.join(os.environ.get('TEMP', '/tmp'), 'brandlex_ca')
    os.makedirs(tmp, exist_ok=True)
    files = ['CA_TM_main.csv', 'CA_TM_parties.csv', 'CA_TM_classes.csv']
    with zipfile.ZipFile(f'{G}/raw_next/canada_trademarks_csv.zip') as z:
        for f in files:
            with z.open('csv/' + f) as src, open(os.path.join(tmp, f), 'wb') as dst:
                while chunk := src.read(1 << 22):
                    dst.write(chunk)
    t = tmp.replace('\\', '/')
    opt = "delim='\t',header=true,all_varchar=true,quote='',ignore_errors=true"
    duckdb.sql(f"""COPY (WITH o AS (SELECT AppNo, ExtNo, any_value(Country) owner_country FROM read_csv('{t}/CA_TM_parties.csv',{opt})
          WHERE PartyType='Current Owner' GROUP BY 1,2)
        SELECT m.AppNo, m.ExtNo, m.TMText mark, m.CurrStatus status, m.RegDate reg_date, m.AppDate app_date, m.OwnerName owner, o.owner_country
        FROM read_csv('{t}/CA_TM_main.csv',{opt}) m LEFT JOIN o USING (AppNo, ExtNo)
        WHERE m.MarkType='Word' AND m.TMText IS NOT NULL) TO '{CACHE}' (FORMAT parquet)""")
    cls = ' + '.join(f"(IC{i}='1')::int" for i in range(1, 46))
    duckdb.sql(f"COPY (SELECT AppNo, ExtNo, {cls} n_classes FROM read_csv('{t}/CA_TM_classes.csv',{opt})) TO '{CLASSES}' (FORMAT parquet)")
    for f in files:
        os.remove(os.path.join(tmp, f))


def data():
    if not os.path.exists(CACHE):
        build_cache()
    m = pd.read_parquet(CACHE)
    m['text'] = m.mark.str.lower().str.normalize('NFKD').str.encode('ascii', 'ignore').str.decode('ascii')
    m['tokens'] = m.text.str.findall(r'[a-z0-9]+')
    m = m[m.tokens.map(len) > 0].copy()
    m['k'] = m.tokens.map(' '.join)
    m['first'] = m.tokens.map(lambda t: t[0])
    # crowding at filing time: how many earlier-filed word marks already used the same text / the same first word
    m['when'] = m.app_date.fillna(m.reg_date)
    m = m.sort_values(['when', 'AppNo'], kind='stable')
    dated = m.when.notna()
    d = m[dated].assign(who=m.owner.fillna('?').str.upper().str.strip())
    for col, field in [('same_text', 'k'), ('first_word', 'first')]:
        own = d.groupby([field, 'who']).cumcount()
        m.loc[dated, col + '_own_before'] = np.log1p(own)
        m.loc[dated, col + '_others_before'] = np.log1p(d.groupby(field).cumcount() - own)
    m['year'] = pd.to_numeric(m.reg_date.str[:4], errors='coerce')
    return m


def features(m):
    w = wordfreq()
    en = w[w.lang == 'en'].sort_values('zipf', ascending=False).key.drop_duplicates()
    lex = pd.read_csv(f'{G}/processed/lexicon.csv', keep_default_na=False, usecols=['word'], low_memory=False)
    known = set(lex.word.str.lower()) | set(w[w.lang.isin(['fr'])].key) | set(en.head(30000)) | {'a', 'of', 'the', 'de', 'la', 'le', 'and', 'et', 'i', 'my'}
    surn = pd.read_csv(f'{G}/raw/surnames_census2000.csv', usecols=['name'])
    surn = set(surn.name.astype(str).str.lower().head(50000)) - set(en.head(10000))
    lm = Trigram(en.head(20000))
    cache = {}

    def typ(x):
        if x not in cache:
            cache[x] = lm.score(x)
        return cache[x]
    letters = m.tokens.map(lambda t: [x for x in t if x.isalpha()])
    n_words = m.tokens.map(len)
    all_known = letters.map(lambda t: bool(t) and all(x in known for x in t))
    m['kind'] = np.select([(n_words == 1) & all_known, (n_words == 1), all_known], ['one dictionary word', 'one invented word', 'phrase of dictionary words'],
                          'phrase with an invented word')
    m['n_words'] = n_words.clip(upper=6)
    m['length'] = m.k.str.replace(' ', '').str.len().clip(upper=30)
    m['typicality'] = letters.map(lambda t: np.mean([typ(x) for x in t]) if t else np.nan)
    m['typicality'] = m.typicality.fillna(m.typicality.mean())
    m['has_digit'] = m.k.str.contains(r'\d').astype(int)
    m['is_surname'] = m.tokens.map(lambda t: int(any(x in surn for x in t)))
    m['rare_letters'] = m.k.str.contains('[xzqjkv]').astype(int)
    m['ends_vowel'] = m.k.str[-1].isin(list('aeiouy')).astype(int)
    return m


def cohort(m, years):
    c = m[m.year.between(*years) & m.status.isin(['Registered', 'Expunged'])].dropna(subset=['same_text_own_before']).copy()
    c['renewed'] = (c.status == 'Registered').astype(int)
    c['owner'] = c.owner.fillna('?').str.upper().str.strip()
    c['portfolio'] = np.log(c.owner.map(c.owner.value_counts()))
    top = c.owner_country.fillna('?')
    c['ocountry'] = np.where(top.isin(['CA', 'US', 'GB', 'FR', 'DE', 'JP', 'CH', 'IT']), top, 'other')
    return c.reset_index(drop=True)


def odds(c, controls, label):
    d = c.copy()
    for col in ['length', 'typicality', 'n_words'] + NAME[-4:]:
        d[col] = (d[col] - d[col].mean()) / d[col].std()
    f = ("renewed ~ C(kind, Treatment('one invented word')) + n_words + length + typicality + has_digit + is_surname + rare_letters + ends_vowel"
         " + " + " + ".join(NAME[-4:]) + " + " + controls)
    fit = smf.logit(f, d).fit(disp=0, cov_type='cluster', cov_kwds={'groups': pd.factorize(d.owner)[0]})
    ci = fit.conf_int()
    rows = []
    for name in fit.params.index:
        if name == 'Intercept' or name.startswith(('C(year)', 'C(ocountry)', 'portfolio', 'n_classes')):
            continue
        nice = name.split('[T.')[1].rstrip(']') + ' (vs one invented word)' if 'kind' in name else name
        rows.append(dict(model=label, feature=nice, odds_ratio=np.exp(fit.params[name]), lo=np.exp(ci.loc[name, 0]), hi=np.exp(ci.loc[name, 1]),
                         p=fit.pvalues[name]))
    return rows


def aucs(c):
    """Out-of-fold AUC with owners never split between training and test."""
    s = c.sample(min(len(c), 80000), random_state=1).reset_index(drop=True)
    y, grp = s.renewed.values, pd.factorize(s.owner)[0]
    ctl = pd.get_dummies(s[['year', 'ocountry']].astype(str)).astype(float)
    name = pd.concat([pd.get_dummies(s.kind).astype(float), s[NAME[1:]].astype(float)], axis=1)
    chars = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 4), min_df=20).fit_transform(s.k)

    def run(X, label):
        m = LogisticRegression(C=0.5, max_iter=3000)
        p = cross_val_predict(m, X, y, cv=GroupKFold(5), groups=grp, method='predict_proba')[:, 1]
        return dict(features=label, auc=roc_auc_score(y, p), n=len(s))
    Z = lambda d: StandardScaler().fit_transform(d)
    return [run(Z(ctl), 'year + owner country'), run(Z(name), 'name features only'),
            run(Z(pd.concat([ctl, name], axis=1)), 'year + owner country + name features'),
            run(sparse.hstack([sparse.csr_matrix(Z(ctl)), chars]).tocsr(), 'year + owner country + all letter patterns'),
            run(Z(pd.concat([ctl, s[['portfolio']]], axis=1)), 'year + owner country + owner portfolio size')]


def run():
    m = features(data())
    main = cohort(m, COHORT)
    old = cohort(m, OLDER)
    base = 'C(year) + C(ocountry)'
    rows = odds(main, base, 'main: 1990-2003')
    rows += odds(main, base + ' + portfolio', 'plus owner portfolio size')
    rows += odds(main.drop_duplicates(['owner', 'first']), base, 'one mark per owner and first word')
    rows += odds(main[main.ocountry == 'CA'], 'C(year)', 'Canadian owners only')
    rows += odds(old, base, 'older cohort: 1975-1987')
    cl = pd.read_parquet(CLASSES)
    j = main.merge(cl, on=['AppNo', 'ExtNo'], how='left')
    rows += odds(j.fillna({'n_classes': 0}), base + ' + n_classes', 'plus number of classes')
    rows += odds(main[main.year <= 1996], base, 'registered 1990-1996')
    rows += odds(main[main.year >= 1997], base, 'registered 1997-2003')
    R = pd.DataFrame(rows)
    R['q'] = bh(R.p)
    R.to_csv(f'{OUT}/s6_odds.csv', index=False)
    by = main.groupby('kind').renewed.agg(['size', 'mean']).reset_index()
    by.columns = ['kind', 'n', 'renewed_share']
    by.to_csv(f'{OUT}/s6_by_kind.csv', index=False)
    A = pd.DataFrame(aucs(main))
    A.to_csv(f'{OUT}/s6_auc.csv', index=False)
    bins = []
    for col, label in [('same_text_own_before', 'same text, same owner'), ('same_text_others_before', 'same text, other owners'),
                       ('first_word_own_before', 'first word, same owner'), ('first_word_others_before', 'first word, other owners')]:
        cnt = np.expm1(main[col]).round()
        g = main.groupby(pd.cut(cnt, [-1, 0, 2, 10, 100, 1e9], labels=['0', '1-2', '3-10', '11-100', '100+']), observed=False).renewed.agg(['size', 'mean'])
        bins += [dict(measure=label, earlier_marks=i, n=r['size'], renewed_share=r['mean']) for i, r in g.iterrows()]
    pd.DataFrame(bins).to_csv(f'{OUT}/s6_crowding.csv', index=False)
    clean = main[(main.same_text_own_before == 0) & (main.same_text_others_before == 0)]
    clean.groupby('kind').renewed.agg(['size', 'mean']).to_csv(f'{OUT}/s6_by_kind_never_filed_before.csv')
    print(pd.read_csv(f'{OUT}/s6_by_kind_never_filed_before.csv'))
    cl = pd.read_parquet(CLASSES)
    j = main.merge(cl, on=['AppNo', 'ExtNo'], how='left')
    j.assign(has=j.n_classes.fillna(0) > 0).groupby('renewed').has.mean().to_csv(f'{OUT}/s6_class_coverage_by_outcome.csv')
    pd.DataFrame([dict(n_main=len(main), renewed_share=main.renewed.mean(), owners=main.owner.nunique(), n_older=len(old),
                       older_alive_share=old.renewed.mean())]).to_csv(f'{OUT}/s6_cohort.csv', index=False)
    for f in ['s6_cohort', 's6_by_kind', 's6_auc', 's6_crowding', 's6_class_coverage_by_outcome']:
        print(pd.read_csv(f'{OUT}/{f}.csv').round(3).to_string(index=False))
    print(R.drop(columns='p').round(3).to_string(index=False))


if __name__ == '__main__':
    run()
