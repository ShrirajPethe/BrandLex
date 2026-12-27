"""S2. Closeness of brand names to each other, within and across categories (Nice classes from the Canadian trademark register),
and whether dictionary-word names are reused across more categories than invented ones."""
import os, zipfile, numpy as np, pandas as pd, duckdb
from rapidfuzz import process
from rapidfuzz.distance import DamerauLevenshtein
from common import *

CACHE = f'{OUT}/cache/ca_mark_classes.parquet'
ZIP = f'{G}/raw_next/canada_trademarks_csv.zip'


def build_cache():
    """Extract mark text, owner, status and Nice classes from the local Canada dump (once)."""
    tmp = os.path.join(os.environ.get('TEMP', '/tmp'), 'brandlex_ca')
    os.makedirs(tmp, exist_ok=True)
    with zipfile.ZipFile(ZIP) as z:
        for f in ['CA_TM_main.csv', 'CA_TM_classes.csv']:
            with z.open('csv/' + f) as src, open(os.path.join(tmp, f), 'wb') as dst:
                while chunk := src.read(1 << 22):
                    dst.write(chunk)
    t = tmp.replace('\\', '/')
    opt = "delim='\t',header=true,all_varchar=true,quote='',ignore_errors=true"
    cls = ', '.join(f"CASE WHEN c.IC{i}='1' THEN {i} END" for i in range(1, 46))
    duckdb.sql(f"""COPY (SELECT m.TMText mark, m.OwnerName owner, m.CurrStatus status,
        list_filter([{cls}], lambda x: x IS NOT NULL) classes
      FROM read_csv('{t}/CA_TM_main.csv',{opt}) m JOIN read_csv('{t}/CA_TM_classes.csv',{opt}) c USING (AppNo, ExtNo)
      WHERE m.TMText IS NOT NULL) TO '{CACHE}' (FORMAT parquet)""")
    for f in os.listdir(tmp):
        os.remove(os.path.join(tmp, f))


def run():
    if not os.path.exists(CACHE):
        build_cache()
    ca = pd.read_parquet(CACHE)
    ca['key'] = ca.mark.map(key)
    ca = ca[(ca['classes'].map(len) > 0)]
    n = names()
    ca = ca[ca.key.isin(set(n.name_key))]
    ex = ca[['key', 'owner', 'classes']].explode('classes')
    cat = ex.groupby('key').agg(classes=('classes', lambda s: frozenset(int(x) for x in s)), owners=('owner', 'nunique'))
    m = n.merge(cat, left_on='name_key', right_index=True, how='left')
    m['n_classes'] = m.classes.map(lambda s: len(s) if isinstance(s, frozenset) else np.nan)

    # closeness: nearest other curated name by normalised Damerau-Levenshtein similarity (all names, then same vs other category)
    keys = m.name_key.tolist()
    mask = np.zeros((len(keys), 46), bool)
    for i, s in enumerate(m.classes):
        if isinstance(s, frozenset):
            mask[i, list(s)] = True
    has = mask.any(1)
    best = np.zeros(len(keys)); who = np.zeros(len(keys), int)
    same = np.full(len(keys), np.nan); other = np.full(len(keys), np.nan)
    for a in range(0, len(keys), 1000):
        S = process.cdist(keys[a:a + 1000], keys, scorer=DamerauLevenshtein.normalized_similarity, workers=-1)
        rows = np.arange(len(S))
        S[rows, a + rows] = -1
        who[a:a + 1000] = S.argmax(1)
        best[a:a + 1000] = S.max(1)
        share = (mask[a:a + 1000].astype(np.int16) @ mask.T.astype(np.int16)) > 0
        for r in rows:
            i = a + r
            if not has[i]:
                continue
            x = S[r][has & share[r]]; y = S[r][has & ~share[r]]
            x = x[x >= 0]; y = y[y >= 0]
            if len(x) and len(y):
                # compare equal-sized neighbour pools so that pool size does not drive the maximum
                k = min(len(x), len(y))
                rng = np.random.default_rng(i)
                same[i] = rng.choice(x, k, replace=False).max()
                other[i] = rng.choice(y, k, replace=False).max()
    m['nearest'] = [keys[j] for j in who]
    m['nearest_similarity'] = best.round(3)
    m['uniqueness'] = (1 - best).round(3)
    m['nearest_same_category'] = same
    m['nearest_other_category'] = other
    out = m[['name_key', 'brand_subgroup', 'is_dict', 'country', 'uniqueness', 'nearest', 'nearest_similarity', 'n_classes', 'owners']]
    out = out.assign(uniqueness_percentile_same_length=out.groupby(out.name_key.str.len().clip(3, 14)).uniqueness.rank(pct=True).round(3))
    out.sort_values(['uniqueness_percentile_same_length', 'uniqueness', 'name_key'], ascending=[False, False, True]).to_csv(f'{OUT}/s2_name_closeness.csv', index=False)

    m['kind'] = m.brand_subgroup
    g = m.groupby('kind').agg(n=('name_key', 'size'), mean_uniqueness=('uniqueness', 'mean'), median_nearest=('nearest_similarity', 'median'),
                              n_in_ca_register=('n_classes', 'count'), mean_classes=('n_classes', 'mean'),
                              pct_3plus_classes=('n_classes', lambda s: 100 * (s.dropna() >= 3).mean()), mean_owners=('owners', 'mean'))
    g.to_csv(f'{OUT}/s2_by_subgroup.csv')
    # dictionary vs invented, holding name length fixed
    c = m.dropna(subset=['n_classes']).copy()
    c['lb'] = c.name_key.str.len().clip(3, 10)
    rows = []
    for l, x in c.groupby('lb'):
        a, b = x[x.brand_subgroup == 'dictionary'], x[x.brand_subgroup == 'other_coined']
        if len(a) >= 20 and len(b) >= 20:
            rows.append(dict(length=int(l), n_dict=len(a), n_coined=len(b), dict_classes=a.n_classes.mean(), coined_classes=b.n_classes.mean(),
                             dict_owners=a.owners.mean(), coined_owners=b.owners.mean()))
    pd.DataFrame(rows).to_csv(f'{OUT}/s2_classes_by_length.csv', index=False)
    both = m.dropna(subset=['nearest_same_category', 'nearest_other_category'])
    diff = both.nearest_same_category - both.nearest_other_category
    pd.DataFrame([dict(n=len(both), same_category=both.nearest_same_category.mean(), other_category=both.nearest_other_category.mean(),
                       difference=diff.mean(), ci=1.96 * diff.std() / np.sqrt(len(diff)))]).to_csv(f'{OUT}/s2_same_vs_other.csv', index=False)
    ex2 = m.dropna(subset=['classes'])[['name_key', 'classes', 'uniqueness']].explode('classes')
    ex2.groupby('classes').agg(n=('name_key', 'size'), mean_uniqueness=('uniqueness', 'mean'),
                               median_length=('name_key', lambda s: s.str.len().median())).to_csv(f'{OUT}/s2_by_class.csv')
    print(g.round(3)); print(pd.DataFrame(rows).round(2)); print(pd.read_csv(f'{OUT}/s2_same_vs_other.csv'))


if __name__ == '__main__':
    run()
