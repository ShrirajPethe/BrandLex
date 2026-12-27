"""Universal per-name feature table with a country column (one row per name x country), for later correlation work.
Read-only inputs. Args: G OUT. Evidence tier kept as a column (A brand list/index, B trademark/product, C domain only, D legal only).
Outputs: name_country_features.parquet, country_profile.csv, country_feature_corr_spearman.csv, south_asia_vs_world.csv"""
import duckdb, sys, os, re, pandas as pd, numpy as np

import pycountry
_OV = {'South Korea':'KR','North Korea':'KP','Russia':'RU','Taiwan':'TW','Vietnam':'VN','Iran':'IR','Syria':'SY','Turkey':'TR','Czech Republic':'CZ','Czechia':'CZ','Ivory Coast':'CI',"Côte d'Ivoire":'CI','United States':'US','United Kingdom':'GB','UK':'GB','USA':'US','Laos':'LA','Bolivia':'BO','Venezuela':'VE','Tanzania':'TZ','Moldova':'MD','Brunei':'BN','Hong Kong':'HK','Macau':'MO','Palestine':'PS','Kosovo':'XK','Burma':'MM','Cape Verde':'CV','East Timor':'TL','Swaziland':'SZ','DR Congo':'CD','Democratic Republic of the Congo':'CD','Republic of the Congo':'CG','The Bahamas':'BS','The Gambia':'GM','Macedonia':'MK','North Macedonia':'MK'}
def to_iso2(x):
    if x == '': return 'UNK'
    if len(x) == 2 or x in ('UNK', 'geo') or x.isdigit(): return x.upper() if len(x) == 2 else x
    if x in _OV: return _OV[x]
    try: return pycountry.countries.lookup(x).alpha_2
    except LookupError:
        try: return pycountry.countries.search_fuzzy(x)[0].alpha_2
        except LookupError: return x
G, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
c = duckdb.connect(); c.execute("SET memory_limit='5GB'")
d = c.execute(f"""SELECT name_key, key_len, n_sources, countries, in_brand_list, in_trademark_register, in_product_brand, in_stock_index,
  in_legal_entity, in_domain_list, has_digit FROM '{G}/corpus/brand_corpus_clean.parquet' WHERE key_len BETWEEN 3 AND 30""").df()
d['tier'] = np.select([d.in_brand_list | d.in_stock_index, d.in_trademark_register | d.in_product_brand, d.in_domain_list], ['A', 'B', 'C'], 'D')
d = d[d.tier.isin(['A', 'B'])].copy()   # brand-evidence tiers only; C/D are not brand claims
lex = pd.read_csv(f"{G}/processed/lexicon.csv", keep_default_na=False, usecols=['word','zipf','pos','concreteness'])
lex['word'] = lex.word.str.lower(); lex = lex[lex.word.str.fullmatch('[a-z]{2,25}')].drop_duplicates('word').set_index('word')
et = pd.read_csv(f"{G}/processed/etymology.csv", keep_default_na=False, usecols=['word','deep_family']); et['word'] = et.word.str.lower()
fam = et.drop_duplicates('word').set_index('word').deep_family.replace('', np.nan)
words = set(lex.index); V = set('aeiouy')
k = d.name_key.str.replace(' ', '', regex=False)
d['n_tokens'] = d.name_key.str.count(' ') + 1
d['is_dict'] = k.isin(words)
d['zipf'] = pd.to_numeric(k.map(lex.zipf), errors='coerce'); d['pos'] = k.map(lex.pos)
d['concreteness'] = pd.to_numeric(k.map(lex.concreteness), errors='coerce')
d['deep_family'] = k.map(fam)
def compound(s):
    if len(s) < 6 or not s.isalpha(): return False
    return any(s[:i] in words and s[i:] in words and i >= 3 and len(s) - i >= 3 for i in range(3, len(s) - 2))
d['is_compound'] = [(not a) and compound(s) for a, s in zip(d.is_dict, k)]
d['vowel_ratio'] = [sum(ch in V for ch in s) / max(len(s), 1) for s in k]
d['ends_vowel'] = k.str[-1].isin(list(V)); d['starts_vowel'] = k.str[0].isin(list(V))
d['double_letter'] = k.str.contains(r'(.)\1'); d['max_cons_run'] = [max([len(m) for m in re.findall(r'[^aeiouy]+', s)] or [0]) for s in k]
d['digraph_indic'] = k.str.contains(r'kh|gh|bh|dh|th|ph|chh|jh'); d['has_hyphen_like'] = d.name_key.str.contains(r'[^a-z ]')
d['coined'] = (~d.is_dict) & (~d.is_compound) & (d.n_tokens == 1)
d['country'] = d.countries.str.split(';').map(lambda L: sorted({to_iso2(x) for x in (L if isinstance(L, list) else [''])})); d = d.explode('country'); d['country'] = d.country.replace('', 'UNK').fillna('UNK')
d = d.drop(columns=['countries'])
d.to_parquet(f"{OUT}/name_country_features.parquet", index=False)
feats = ['key_len','n_tokens','is_dict','is_compound','coined','vowel_ratio','ends_vowel','starts_vowel','double_letter','max_cons_run','digraph_indic','has_digit','n_sources']
g = d.groupby('country'); prof = g[feats].mean().round(4); prof.insert(0, 'n_names', g.size()); prof['pct_tier_A'] = (g.tier.apply(lambda s: (s == 'A').mean())).round(4)
prof['mean_zipf_dict'] = d[d.is_dict].groupby('country').zipf.mean().round(3)
prof = prof[prof.n_names >= 100].sort_values('n_names', ascending=False); prof.to_csv(f"{OUT}/country_profile.csv")
prof.drop(columns=['n_names']).corr(method='spearman').round(3).to_csv(f"{OUT}/country_feature_corr_spearman.csv")
SA = ['IN','PK','BD','LK','NP','BT','MV','AF']
rows = []
for ctry in SA:
    s = d[d.country == ctry]; w = d[~d.country.isin([ctry])]
    if len(s) == 0: continue
    r = {'country': ctry, 'n': len(s), 'n_tier_A': int((s.tier == 'A').sum())}
    for f in feats:
        a, b = s[f].astype(float), w[f].astype(float); sd = np.sqrt((a.var() + b.var()) / 2)
        r[f + '_mean'] = round(a.mean(), 4); r[f + '_vs_world_d'] = round((a.mean() - b.mean()) / sd, 3) if sd > 0 else np.nan
    rows.append(r)
pd.DataFrame(rows).to_csv(f"{OUT}/south_asia_vs_world.csv", index=False)
print(len(d), 'rows;', d.country.nunique(), 'countries;', len(prof), 'profiled')
print(prof.loc[[x for x in SA if x in prof.index], ['n_names','key_len','is_dict','is_compound','coined','vowel_ratio','ends_vowel','digraph_indic','pct_tier_A']].to_string())
print(prof.loc[['US','GB','CN','DE','JP'], ['n_names','key_len','is_dict','is_compound','coined','vowel_ratio','ends_vowel','digraph_indic','pct_tier_A']].to_string())
