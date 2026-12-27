"""Results + progress dashboard (single offline HTML, Chart.js inlined). Run from the kit root after the analyses.
Reads: outputs/ analysis CSVs/JSON, Drive lexicons (counts only), outputs/rerun_all.log (status). Writes outputs/viz/BrandLex_Dashboard.html"""
import json, os, re, pandas as pd, datetime
R = lambda p, **k: pd.read_csv(p, keep_default_na=False, **k)
G = "G:/My Drive/BrandLex_persist"
D = {'built': datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}
rep = json.load(open(f'{G}/corpus/corpus_report.json')); D['corpus'] = rep
D['tier'] = R('outputs/corpus_analysis/tier_dict_share.csv').to_dict('records')
D['subgroups'] = R('outputs/nlp_study/brand_subgroup_counts_by_tier.csv').to_dict('records')
m1 = R('outputs/nlp_study/model_dictionary_brandability.csv'); m2 = R('outputs/nlp_study/model_phon_morph.csv')
D['models'] = [dict(task=r.task if 'task' in m2.columns else '', model=r.model, roc=float(r.roc_auc), pr=float(r.pr_auc), base=float(r.base_rate)) for r in m2.itertuples()] + [dict(task='dictionary words (first model)', model=r.model, roc=float(r.roc_auc), pr=float(r.pr_auc), base=float(r.base_rate)) for r in m1.itertuples()]
D['clusters'] = R('outputs/nlp_study/cluster_profiles.csv').to_dict('records')
cp = R('outputs/country_features/country_profile.csv'); D['countries'] = cp.head(60).to_dict('records')
D['sa'] = R('outputs/country_features/south_asia_vs_world.csv').to_dict('records')
D['english'] = R('outputs/country_features/english_world_profile.csv').to_dict('records')
D['indic_stats'] = R('outputs/indic_study/lexicon_char_stats.csv').to_dict('records'); D['nb'] = R('outputs/indic_study/nb_sanity.csv').to_dict('records')
D['indic_country'] = R('outputs/indic_study/indic_likeness_by_country.csv').head(40).to_dict('records')
D['indic_exact'] = R('outputs/indic_study/south_asia_exact_indic_word_brands_sample.csv').head(60).to_dict('records')
D['spot'] = R('outputs/indic_study/spot_check_known_names.csv').to_dict('records')
wl = pd.read_parquet(f'{G}/lexicons/world_lexicon.parquet', columns=['lang']).lang.value_counts(); D['lexicon'] = [dict(lang=k, n=int(v)) for k, v in wl.items()]
ac = pd.read_parquet(f'{G}/lexicons_accent/accent_pronunciations.parquet').accent_tag.value_counts().head(12); D['accents'] = [dict(tag=k, n=int(v)) for k, v in ac.items()]
log = open('outputs/rerun_all.log').read() if os.path.exists('outputs/rerun_all.log') else ''; D['rerun'] = dict(done=re.findall(r'^(\w+) ok$', log, re.M), finished='ALL_DONE' in log)
D['stages'] = [  # status: done / partial / todo / blocked
 ['Sources collected & registered', 'done', 'Wikipedia lists, Wikidata, USPTO, CIPO Canada, USDA, OFF, Companies House, Tranco, OSM NSI, ASX; registry in DATA_SOURCES.md'],
 ['Merge & clean corpus (raw preserved)', 'done', 'Union + clean parquet on Drive; ISO country column added; v4 includes Anglo sources'],
 ['Dictionary vs brand analysis', 'done', 'Tier split, origin families, frequency bands, matched-control model'],
 ['Country-keyed feature table', 'done', 'One row per name x country; country labels normalised to ISO-2'],
 ['NLP subgroups, clusters, baseline models', 'done', 'Rule-based subgroups, char n-gram clusters, GroupKFold models'],
 ['Phoneme + morpheme features', 'done', 'CMUdict/g2p phones (English reading), Morfessor morphs; small model gain'],
 ['Accent & dialect dictionary', 'done', 'Accent-tagged IPA, dialect words, spelling variants (Wiktionary)'],
 ['World/Indic lexicon (17 langs)', 'done', '292k entries; romanisation ~99% for Indic; Mandarin/ja/ko limited'],
 ['Indic phonology study', 'partial', 'Lexicon stats solid; spelling-shape classifier is a weak origin signal; exact matches reliable'],
 ['Visualiser pages + this dashboard', 'done', 'Offline pages in outputs/viz'],
 ['Rerun everything on corpus v4', 'running' if not D['rerun']['finished'] else 'done', 'Stages finished: ' + ', '.join(D['rerun']['done'])],
 ['Subcontinent cultural/state regions', 'todo', 'User asked: after English-speaking world; needs region definitions + each language dictionary'],
 ['More languages (Latin-script world, Arabic, Japanese, Korean)', 'todo', 'Large Wiktionary files skipped so far; wordfreq lists cover 39 langs'],
 ['Indian trademark register', 'blocked', 'No bulk download found for IP India'],
 ['Outcome labels (value, sales, ratings)', 'blocked', 'None in the data; no correlation with success possible yet'],
 ['SEC / IP Australia / GLEIF sources', 'todo', 'SEC needs a contact for the User-Agent (ask user); IP RAPID URL not found'],
 ['Domain (RDAP) & trademark screening of shortlist', 'todo', 'Not started; needs explicit go-ahead; statuses default to unchecked'],
]
D['limits'] = ['Country is a source-recorded owner/list country, not language of origin.', 'Trademark-register presence is weak brand evidence; curated lists (tier A) are the clean brand signal.', 'Phones are an English reading of spellings; Indic names are mispronounced by construction.', 'Indic-likeness score is noisy (Kodak/Toyota score Indic); trust exact lexical matches.', 'No significance tests, no outcome labels; results are descriptive or proxy-membership models.', 'Companies House names are legal entities, not brands.']
chart = open(os.path.join(os.environ.get('SCRATCH', 'C:/Users/USERNAME/AppData/Local/Temp/claude/s/861485213511/scratchpad/raw_src'), 'chart.js'), encoding='utf-8').read().replace('</script', '<\\/script')
tpl = open('tools/dashboard_template.html', encoding='utf-8').read()
html = tpl.replace('/*__CHARTJS__*/', chart).replace('/*__DATA__*/null', json.dumps(D, ensure_ascii=False).replace('</', '<\\/'))
os.makedirs('outputs/viz', exist_ok=True); open('outputs/viz/BrandLex_Dashboard.html', 'w', encoding='utf-8').write(html); print('dashboard', len(html))
