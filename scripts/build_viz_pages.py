"""Build the Visualiser pages from current analysis outputs (run from the kit root)."""
import pandas as pd, sys; sys.path.insert(0, 'scripts'); from viz import build
O = 'outputs/viz'
cp = pd.read_csv('outputs/country_features/country_profile.csv'); sg = pd.read_csv('outputs/nlp_study/subgroup_by_country.csv'); sg.columns = ['country'] + ['n_' + c for c in sg.columns[1:]]
sg['n_sub_total'] = sg.iloc[:, 1:].sum(1)
for c in list(sg.columns[1:-1]): sg['pct_' + c[2:]] = (sg[c] / sg.n_sub_total).round(4)
ind = pd.read_csv('outputs/indic_study/indic_likeness_by_country.csv').rename(columns={'n': 'n_indic_scored'})
ph = pd.read_csv('outputs/nlp_study/phon_profile_by_country.csv')[['country', 'n_syll', 'end_vowel', 'phonotactic', 'n_morphs', 'morph_known']].add_prefix('ph_').rename(columns={'ph_country': 'country'})
co = cp.merge(sg[['country'] + [c for c in sg.columns if c.startswith('pct_')]], on='country', how='left').merge(ind, on='country', how='left').merge(ph, on='country', how='left')
SA = {'IN', 'PK', 'BD', 'LK', 'NP', 'BT', 'MV', 'AF'}; co['region'] = co.country.map(lambda c: 'South Asia' if c in SA else ('Anglosphere core' if c in {'US', 'GB', 'CA', 'AU', 'NZ', 'IE'} else 'Other'))
build(co, f'{O}/country_overview_viz.html')
pm = pd.read_parquet('outputs/nlp_study/brand_phon_morph.parquet'); pm['country'] = pm.country.str.split(';').str[0]
pm = pm.sample(min(30000, len(pm)), random_state=1)[['name_key', 'tier', 'brand_subgroup', 'cluster', 'country', 'key_len', 'n_syll', 'n_phones', 'phonotactic', 'end_vowel', 'n_morphs', 'morph_known', 'sh_plos', 'sh_fric', 'sh_nas', 'sh_liq', 'is_dict', 'zipf']]
build(pm, f'{O}/brand_phon_morph_viz.html'); build(pd.read_csv('outputs/nlp_study/cluster_profiles.csv'), f'{O}/brand_clusters_viz.html')
si = pd.read_parquet('outputs/indic_study/brand_indic_scores.parquet'); si = si[si.country.str.contains(r'(?:^|;)(?:IN|PK|BD|LK|NP)(?:;|$)') & si.tier.isin(['A', 'B'])].copy(); si['p_indic'] = si.p_indic.round(3); si['p_dravidian'] = si.p_dravidian.round(3)
si = si.sort_values(['tier', 'p_indic'], ascending=[True, False]).head(20000)[['name_key', 'tier', 'brand_subgroup', 'country', 'p_indic', 'top_lang', 'family', 'p_dravidian', 'indic_exact_langs', 'indic_exact_not_english', 'key_len']]
build(si, f'{O}/south_asia_indic_names_viz.html')
build(pd.concat([pd.read_csv('outputs/nlp_study/model_phon_morph.csv'), pd.read_csv('outputs/nlp_study/model_dictionary_brandability.csv').assign(task='dictionary words (first model, no phone/morph)')]), f'{O}/model_results_viz.html')
print('built')
