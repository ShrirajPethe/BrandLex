"""BrandLex Explorer: one offline, explanatory, subject-aware HTML covering everything done and learnt. Run from kit root."""
import json, os, re, datetime, pandas as pd
R = lambda p, **k: pd.read_csv(p, keep_default_na=False, **k); G = "G:/My Drive/BrandLex_persist"
D = {'built': datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}
D['corpus'] = json.load(open(f'{G}/corpus/corpus_report.json'))
D['tier'] = R('outputs/corpus_analysis/tier_dict_share.csv').to_dict('records')
D['subgroups'] = R('outputs/nlp_study/brand_subgroup_counts_by_tier.csv').to_dict('records')
D['models'] = [dict(task=r.task, model=r.model, roc=float(r.roc_auc), pr=float(r.pr_auc), base=float(r.base_rate), n=int(r.n)) for r in R('outputs/nlp_study/model_phon_morph.csv').itertuples()]
D['clusters'] = R('outputs/nlp_study/cluster_profiles.csv').to_dict('records')
D['sub_phon'] = R('outputs/nlp_study/phon_profile_by_subgroup.csv').to_dict('records')
D['countries'] = R('outputs/country_features/country_profile.csv').head(70).to_dict('records')
D['sa'] = R('outputs/country_features/south_asia_vs_world.csv').to_dict('records'); D['sa_phon'] = R('outputs/nlp_study/south_asia_phon_vs_world_d.csv').to_dict('records')
D['english'] = R('outputs/country_features/english_world_profile.csv').to_dict('records')
D['indic_stats'] = R('outputs/indic_study/lexicon_char_stats.csv').to_dict('records'); D['nb'] = R('outputs/indic_study/nb_sanity.csv').to_dict('records')
D['spot'] = R('outputs/indic_study/spot_check_known_names.csv').to_dict('records'); D['indic_country'] = R('outputs/indic_study/indic_likeness_by_country.csv').head(25).to_dict('records')
D['exact'] = R('outputs/indic_study/south_asia_exact_indic_word_brands_sample.csv').head(40).to_dict('records')
D['fam'] = R('outputs/corpus_analysis/family_brand_rate_lexicon_denominator.csv').to_dict('records')
wl = pd.read_parquet(f'{G}/lexicons/world_lexicon.parquet', columns=['lang']).lang.value_counts(); D['lexicon'] = [dict(lang=k, n=int(v)) for k, v in wl.items()]
import glob
lt = pd.concat([pd.read_parquet(f, columns=['lang']) for f in glob.glob(f'{G}/lexicons/shards_latin/*.parquet')]).lang.value_counts(); D['lexicon_latin'] = [dict(lang=k, n=int(v)) for k, v in lt.items()]
D['lexicon'] = D['lexicon'] + D['lexicon_latin']
D['latin_tier'] = R('outputs/latin_study/match_by_tier.csv').to_dict('records'); D['latin_sub'] = R('outputs/latin_study/match_by_subgroup_tierA.csv').to_dict('records')
D['latin_lang'] = R('outputs/latin_study/language_match_tierA_vs_B.csv').to_dict('records'); D['latin_perm'] = R('outputs/latin_study/own_language_permutation.csv').to_dict('records'); D['latin_cty'] = R('outputs/latin_study/own_language_by_country.csv').to_dict('records')
ac = pd.read_parquet(f'{G}/lexicons_accent/accent_pronunciations.parquet').accent_tag.value_counts().head(12); D['accents'] = [dict(tag=k, n=int(v)) for k, v in ac.items()]
for k, f in [('reg_tax', 'subcontinent_regions'), ('reg_cov', 'location_coverage'), ('reg_cg', 'culture_group_summary'), ('reg_sum', 'region_summary'), ('reg_mat', 'language_by_culture_group_pct'), ('reg_lift', 'own_language_lift_by_culture_group'), ('reg_stats', 'association_stats')]: D[k] = R(f'outputs/regions/{f}.csv').to_dict('records')
pm = pd.read_parquet('outputs/nlp_study/brand_phon_morph.parquet'); ind = pd.read_parquet('outputs/indic_study/brand_indic_scores.parquet')[['name_key', 'p_indic', 'indic_exact_langs']].drop_duplicates('name_key')
nm = pd.concat([pm[pm.tier == 'A'], pm[pm.tier == 'B'].head(6000)]).drop_duplicates('name_key').merge(ind, on='name_key', how='left')
nm['c'] = nm.country.str.split(';').map(lambda L: ','.join(L[:4]) if isinstance(L, list) else '')
D['names'] = [[r.name_key, r.tier, r.brand_subgroup, r.c, int(r.n_syll), int(r.key_len), round(float(r.p_indic), 2) if pd.notna(r.p_indic) else None, r.indic_exact_langs if isinstance(r.indic_exact_langs, str) else '', int(bool(r.is_dict))] for r in nm.itertuples()]
D['n_names_total'] = len(D['names'])
chart = open('C:/Users/USERNAME/AppData/Local/Temp/claude/s/861485213511/scratchpad/raw_src/chart.js', encoding='utf-8').read().replace('</script', '<\\/script')
html = open('tools/explorer_template.html', encoding='utf-8').read().replace('/*__CHARTJS__*/', chart).replace('/*__DATA__*/null', json.dumps(D, ensure_ascii=False).replace('</', '<\\/'))
os.makedirs('outputs/viz', exist_ok=True); open('outputs/viz/BrandLex_Explorer.html', 'w', encoding='utf-8').write(html); print('explorer', round(len(html) / 1e6, 2), 'MB', 'names', len(D['names']))
