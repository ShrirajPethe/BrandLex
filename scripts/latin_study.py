"""Latin-script lexicons vs brand names. Single-token names (n_tokens==1, not an English dictionary word, key_len>=4) of evidence tiers A and B are matched
exactly (ascii-folded key) to headwords of 22 Latin-script Wiktionary lexicons. Outputs outputs/latin_study/*.csv"""
import pandas as pd, numpy as np, glob, collections
G = 'G:/My Drive/BrandLex_persist/lexicons/shards_latin'; O = 'outputs/latin_study/'
lex = pd.concat([pd.read_parquet(f, columns=['lang', 'key', 'pos']) for f in glob.glob(G + '/*.parquet')], ignore_index=True)
_w = pd.read_parquet('G:/My Drive/BrandLex_persist/lexicons/world_lexicon.parquet', columns=['lang', 'key', 'pos']); lex = pd.concat([lex, _w[_w.lang.isin(['ar', 'ja', 'ko'])]], ignore_index=True)  # romanised Arabic, Japanese, Korean
lex = lex[(lex.key.str.len() >= 4) & (lex.pos != 'name')]  # common words only: proper-noun entries (surnames, places) excluded
size = lex.groupby('lang').key.nunique().rename('headwords_len4plus').reset_index(); size.to_csv(O + 'lexicon_sizes.csv', index=False)
k2l = lex.groupby('key').lang.agg(lambda s: ';'.join(sorted(set(s))))
n = pd.read_parquet('outputs/nlp_study/names_with_subgroups.parquet')
n = n[(n.n_tokens == 1) & (~n.is_dict.astype(bool)) & (n.key_len >= 4) & n.tier.isin(['A', 'B'])].copy()
n['langs'] = n.name_key.map(k2l)
n['match'] = n.langs.notna()
# 1 match rate by tier and subgroup
t = n.groupby('tier').agg(n=('match', 'size'), pct_match=('match', 'mean')); t['pct_match'] *= 100; t.round(2).to_csv(O + 'match_by_tier.csv')
s = n[n.tier == 'A'].groupby('brand_subgroup').agg(n=('match', 'size'), pct_match=('match', 'mean')); s['pct_match'] *= 100; s.round(2).to_csv(O + 'match_by_subgroup_tierA.csv')
# 2 language share among matches, tier A vs B (share of each tier's names)
rows = []
for tier in 'AB':
    m = n[(n.tier == tier) & n.match]; tot = (n.tier == tier).sum(); c = collections.Counter(l for x in m.langs for l in x.split(';'))
    for l, v in c.items(): rows.append((tier, l, v, round(100 * v / tot, 3)))
lang = pd.DataFrame(rows, columns=['tier', 'lang', 'n_names', 'pct_of_tier']).pivot(index='lang', columns='tier', values=['n_names', 'pct_of_tier']); lang.columns = [a + '_' + b for a, b in lang.columns]
lang = lang.fillna(0).reset_index().merge(size, left_on='lang', right_on='lang', how='left'); lang['lift_A_over_B'] = (lang.pct_of_tier_A / lang.pct_of_tier_B.replace(0, np.nan)).round(2)
lang.sort_values('n_names_A', ascending=False).to_csv(O + 'language_match_tierA_vs_B.csv', index=False)
# 3 own-language by country (tier A, country-level), with permutation baseline
OWN = {'FR': 'fr', 'DE': 'de', 'ES': 'es', 'IT': 'it', 'PT': 'pt', 'NL': 'nl', 'SE': 'sv', 'DK': 'da', 'CZ': 'cs', 'RO': 'ro', 'TR': 'tr', 'HU': 'hu', 'PL': 'pl', 'ID': 'id', 'VN': 'vi', 'PH': 'tl', 'MY': 'ms', 'ZA': 'af', 'IE': 'ga', 'GB': 'cy', 'JP': 'ja', 'KR': 'ko', 'AE': 'ar', 'SA': 'ar', 'EG': 'ar', 'MA': 'ar', 'QA': 'ar', 'KW': 'ar'}
a = n[(n.tier == 'A') & n.match & n.country.notna()].copy(); a = a[a.country.str.split(';').str.len() == 1]; a = a[a.country.isin(OWN)]
a['own'] = [OWN[c] in l.split(';') for c, l in zip(a.country, a.langs)]
rng = np.random.default_rng(7); cs = a.country.values.copy(); ls = [set(x.split(';')) for x in a.langs]; sim = []
for _ in range(1000):
    p = rng.permutation(cs); sim.append(np.mean([OWN[c] in l for c, l in zip(p, ls)]))
st = pd.DataFrame([('observed share matching own-country language', a.own.mean(), len(a)), ('shuffled-country mean (1000)', np.mean(sim), len(a)), ('permutation p', float((np.array(sim) >= a.own.mean()).mean()), len(a))], columns=['stat', 'value', 'n'])
st.round(4).to_csv(O + 'own_language_permutation.csv', index=False)
g = a.groupby('country').agg(n_matched=('own', 'size'), own_share=('own', 'mean')).round(3).reset_index()
exp = []
for c, grp in a.groupby('country'): exp.append(np.mean([np.mean([OWN[c] in l for l in ls_]) for ls_ in [[set(x.split(';')) for x in a.langs.sample(len(grp), random_state=i)] for i in range(50)]]))
g['expected_random_country'] = np.round(exp, 3); g['lift'] = (g.own_share / g.expected_random_country.replace(0, np.nan)).round(2); g.sort_values('n_matched', ascending=False).to_csv(O + 'own_language_by_country.csv', index=False)
# 4 South Asia / India vs rest: which Latin languages do their coined-looking names match
sa = n[(n.tier == 'A') & n.match & n.country.fillna('').str.contains(r'\bIN\b|\bPK\b|\bBD\b|\bLK\b|\bNP\b')]
c = collections.Counter(l for x in sa.langs for l in x.split(';')); pd.DataFrame(c.most_common(), columns=['lang', 'n_names']).to_csv(O + 'south_asia_tierA_matches.csv', index=False)
n[(n.tier == 'A') & n.match & n.country.fillna('').str.contains(r'\bIN\b')][['name_key', 'country', 'brand_subgroup', 'langs']].to_csv(O + 'india_tierA_latin_matches.csv', index=False)
print(t.round(2)); print(s.round(2)); print(lang.sort_values('n_names_A', ascending=False).head(12).to_string()); print(st.round(4)); print(g.sort_values('n_matched', ascending=False).head(12).to_string()); print(len(sa), len(n[(n.tier == 'A') & n.match & n.country.fillna('').str.contains(r'\bIN\b')]))
