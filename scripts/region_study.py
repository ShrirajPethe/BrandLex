"""Region study for the Indian subcontinent. Run from kit root: python scripts/region_study.py G
Locates owners by address/HQ text -> region (scripts/subcontinent_regions.py), then compares names across regions and
tests how often a name equals a romanised word of the region's own language(s) vs other languages."""
import sys, re, unicodedata, numpy as np, pandas as pd, pycountry
from scipy.stats import chi2_contingency
sys.path.insert(0, 'scripts'); import subcontinent_regions as SR
G = sys.argv[1]; OUT = 'outputs/regions'; O = 'outputs/countries/more_sources/'
pd.DataFrame(SR.TAX).to_csv(f'{OUT}/subcontinent_regions.csv', index=False)
def iso(x):
    try: return pycountry.countries.lookup(x).alpha_2
    except LookupError: return None
rows = []
ca = pd.read_parquet('outputs/countries/ca_south_asia_owner_addresses.parquet')
for r in ca.itertuples(): rows.append((r.name, 'cipo_canada_owner_address', r.ctry, SR.assign(f'{r.addr} {r.prov or ""}', r.ctry)))
us = pd.read_parquet('outputs/countries/uspto_south_asia_owners.parquet'); us = us[us.mark_draw_cd == '4']
for r in us.itertuples(): rows.append((r.mark, 'uspto_owner_address', r.country, SR.assign(' '.join(str(x) for x in (r.own_addr_1, r.own_addr_2, r.own_addr_city, r.own_addr_state_cd) if x), r.country)))
l2 = pd.read_csv(O + 'wikidata_loc2.csv', keep_default_na=False, dtype=str)
hq = pd.read_csv(O + 'wikidata_hq_locations.csv', keep_default_na=False, dtype=str)
a = pd.read_csv(O + 'wikidata_south_asia_orgs.csv', keep_default_na=False, dtype=str)[['qid', 'country']]; b = pd.read_csv(O + 'wikidata_brands.csv', keep_default_na=False, dtype=str)[['qid', 'country_of_origin']].rename(columns={'country_of_origin': 'country'})
cmap = pd.concat([a, b]).drop_duplicates('qid').set_index('qid').country
for r in hq.itertuples():
    c = iso(cmap.get(r.qid, '') or '') or ''
    rows.append((r.name, 'wikidata_hq', c, SR.assign(f'{r.hq} {r.admin1} {r.admin2}', c)))
for r in l2.itertuples():
    c = iso(cmap.get(r.qid, '') or '') or ''; rows.append((r.name, 'wikidata_P740_P131', c, SR.assign(f'{r.place} {r.admin1}', c)))
L = pd.DataFrame(rows, columns=['name', 'source', 'country', 'region_id']); L['n_total_input'] = 1
cov = L.groupby('source').agg(rows=('name', 'size'), located=('region_id', lambda s: s.notna().sum())); cov['pct_located'] = (100 * cov.located / cov.rows).round(1); cov.to_csv(f'{OUT}/location_coverage.csv'); print(cov)
L = L[L.region_id.notna()].copy()
CORP = r'\b(limited|ltd|pvt|private|inc|llc|co|company|corp|corporation|industries|enterprises|group|holdings|the|of|and)\b'
def key(s):
    s = ''.join(c for c in unicodedata.normalize('NFKD', str(s).lower()) if not unicodedata.combining(c)); s = re.sub(CORP, ' ', re.sub(r'[^a-z ]+', ' ', s)); return ' '.join(s.split())
L['name_key'] = L.name.map(key); L['main'] = L.name_key.str.split().str[0].fillna(''); L = L[L.main.str.fullmatch('[a-z]{3,20}')].drop_duplicates(['name_key', 'region_id']).copy()
tax = pd.DataFrame(SR.TAX); L = L.merge(tax[['region_id', 'region', 'culture_group', 'dict_langs']], on='region_id')
lex = pd.read_csv(f"{G}/processed/lexicon.csv", keep_default_na=False, usecols=['word']); EN = set(lex.word.str.lower())
w = pd.read_parquet(f'{G}/lexicons/world_lexicon.parquet', columns=['lang', 'key']); IND = ['hi', 'ur', 'bn', 'mr', 'gu', 'pa', 'ne', 'si', 'sa', 'ta', 'te', 'kn', 'ml', 'or', 'as', 'sd', 'ps', 'ks', 'kok', 'dv', 'sat', 'mni', 'mag', 'fa']
w = w[w.lang.isin(IND) & w.key.str.fullmatch('[a-z]{3,20}')].drop_duplicates(['lang', 'key']); size = w.lang.value_counts(); k2l = w.groupby('key').lang.apply(set)
L['is_dict'] = L.main.isin(EN); L['langs'] = L.main.map(k2l); L['indic_match'] = L.langs.notna() & ~L.is_dict
L['n_tokens'] = L.name_key.str.split().str.len(); L['key_len'] = L.main.str.len(); L['syll'] = L.main.map(lambda s: len(re.findall(r'[aeiouy]+', s)))
L['own'] = [bool(m and isinstance(l, set) and l & set(str(d).split(';'))) for m, l, d in zip(L.indic_match, L.langs, L.dict_langs)]
L.drop(columns=['langs']).to_parquet(f'{OUT}/located_names.parquet', index=False)
def summ(g):
    n = len(g); m = g.indic_match.sum(); return pd.Series(dict(n=n, pct_english_dict=round(100 * g.is_dict.mean(), 1), mean_len=round(g.key_len.mean(), 2), mean_syll=round(g.syll.mean(), 2), n_indic_match=int(m), pct_indic_match=round(100 * m / n, 1), pct_match_in_own_language=round(100 * g.own.sum() / max(m, 1), 1)))
rs = L.groupby(['culture_group', 'region_id', 'region']).apply(summ, include_groups=False).reset_index().sort_values('n', ascending=False); rs.to_csv(f'{OUT}/region_summary.csv', index=False)
cg = L.groupby('culture_group').apply(summ, include_groups=False).reset_index().sort_values('n', ascending=False); cg.to_csv(f'{OUT}/culture_group_summary.csv', index=False); print(cg.to_string(index=False))
# language x culture-group matrix: share of names (within group) that exactly match each language (not English)
mat = pd.DataFrame({lg: L.groupby('culture_group').apply(lambda g: round(100 * np.mean([bool(isinstance(s, set) and lg in s) and not d for s, d in zip(g.main.map(k2l), g.is_dict)]), 2), include_groups=False) for lg in IND}); mat.insert(0, 'n_names', L.groupby('culture_group').size()); mat.to_csv(f'{OUT}/language_by_culture_group_pct.csv')
# association: among matched names, culture group vs the first matching language (names with 1+ match; each name counted under each matched language)
ex = L[L.indic_match].assign(lg=lambda d: d.main.map(k2l).map(sorted)).explode('lg'); ct = pd.crosstab(ex.culture_group, ex.lg); ct = ct.loc[ct.sum(1) >= 5, ct.sum() >= 5]
chi2, p, dof, _ = chi2_contingency(ct); V = np.sqrt(chi2 / (ct.values.sum() * (min(ct.shape) - 1)))
# own-language enrichment against a permutation baseline: shuffle region assignments among matched names (their language sets stay fixed)
rng = np.random.default_rng(42); M_ = L[L.indic_match].reset_index(drop=True); langsets = M_.main.map(k2l).tolist(); dl = [set(str(d).split(';')) - {''} for d in M_.dict_langs]
own_obs = np.array([bool(l & d) for l, d in zip(langsets, dl)]); perm = np.zeros((1000, len(M_)), bool)
for i in range(1000):
    sh = rng.permutation(len(M_)); perm[i] = [bool(l & dl[j]) for l, j in zip(langsets, sh)]
obs = own_obs.mean(); pm = perm.mean(1); expected = pm.mean(); pperm = float((pm >= obs).mean())
M_['own_obs'] = own_obs; M_['own_exp'] = perm.mean(0)
cgo = M_.groupby('culture_group').agg(n_matched=('own_obs', 'size'), own_observed=('own_obs', 'mean'), own_expected_by_shuffle=('own_exp', 'mean')).round(3); cgo['lift'] = (cgo.own_observed / cgo.own_expected_by_shuffle).round(2); cgo.sort_values('n_matched', ascending=False).to_csv(f'{OUT}/own_language_lift_by_culture_group.csv'); print(cgo.sort_values('n_matched', ascending=False).to_string())
st = pd.DataFrame([dict(stat='chi-square culture_group x matched language', value=round(chi2, 1), dof=dof, p=float(f'{p:.3g}'), n_cells=int(ct.values.sum()), cramers_v=round(V, 3)), dict(stat='share of matched names whose matched language(s) include a language of their own region (observed)', value=round(float(obs), 3)), dict(stat='same share when region labels are shuffled among matched names (mean of 1000)', value=round(float(expected), 3)), dict(stat='permutation p (share >= observed)', value=pperm)])
st.to_csv(f'{OUT}/association_stats.csv', index=False); print(st.to_string(index=False)); print(rs.head(15).to_string(index=False)); print(mat.round(1).to_string())
