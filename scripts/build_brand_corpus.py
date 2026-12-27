"""Merge all brand/trademark name sources into one corpus. Inputs are READ-ONLY; originals are never modified.
Outputs (under $OUT): brand_corpus_union.parquet (every source row, raw name untouched + provenance),
brand_corpus_clean.parquet (one row per normalized name_key, flags, per-source aggregates), corpus_report.json."""
import duckdb, sys, json, os
G = sys.argv[1]; CA = sys.argv[2]; OUT = sys.argv[3]; os.makedirs(OUT, exist_ok=True)
import tempfile; WK = tempfile.mkdtemp(prefix='brandlex_work_'); c = duckdb.connect(os.path.join(WK, '_work.duckdb')); c.execute("SET memory_limit='5GB'; SET preserve_insertion_order=false; SET threads=4"); c.execute("SET temp_directory='" + os.path.join(os.environ.get('TEMP', '.'), 'duck_spill').replace('\\', '/') + "'")
c.execute("""CREATE TABLE u(source VARCHAR, source_kind VARCHAR, raw_name VARCHAR, country VARCHAR, rank INT, n_regs INT, n_classes INT, owner VARCHAR, category VARCHAR, licence VARCHAR, note VARCHAR)""")
ins = lambda q: c.execute("INSERT INTO u " + q)
ins(f"SELECT 'kit_brand_names:'||source,'brand_list',raw,NULL,NULL,NULL,NULL,NULL,name_type,'mixed (see sources_manifest)',NULL FROM read_csv('{G}/processed/brand_names.csv',header=true,all_varchar=true)")
ins(f"""SELECT 'wikipedia:'||w.list_kind,'brand_list',w.name,w.country,NULL,NULL,NULL,NULL,n.desc,'CC BY-SA 4.0',w.source_page||' | '||coalesce(n.n_wikipedias,'')||' wikis'
 FROM read_csv('{G}/countries/wikipedia_brand_lists.csv',header=true,all_varchar=true) w LEFT JOIN read_csv('{G}/countries/wiki_notability.csv',header=true,all_varchar=true) n USING(wiki_title)""")
ins(f"SELECT 'stock_index:'||\"index\",'stock_index_constituent',company,country,try_cast(position_on_page AS INT),NULL,NULL,NULL,NULL,'Wikipedia CC BY-SA 4.0','kept separate: indices may not be brandable' FROM read_csv('{G}/countries/index_constituents.csv',header=true,all_varchar=true)")
ins(f"SELECT 'uspto','trademark_live_word_mark',mark,country,NULL,1,n_classes,own_name,NULL,'public domain (USPTO via HF illeatmyhat)','reg '||registration_no FROM '{G}/countries/uspto_live_marks_by_country.parquet'")
M = f"read_csv('{CA}/CA_TM_main.csv',delim='\t',header=true,all_varchar=true,quote='',ignore_errors=true)"
P = f"read_csv('{CA}/CA_TM_parties.csv',delim='\t',header=true,all_varchar=true,quote='',ignore_errors=true)"
ins(f"""SELECT 'cipo_canada','trademark_live_word_mark',m.TMText,o.country,NULL,1,NULL,m.OwnerName,NULL,'CC BY 4.0 + CIPO attribution','reg '||m.RegNo
 FROM {M} m LEFT JOIN (SELECT AppNo,nullif(trim(Country),'') country FROM (SELECT *,row_number() OVER (PARTITION BY AppNo ORDER BY ProceedingSeq DESC) rn FROM {P} WHERE PartyType='Current Owner') WHERE rn=1) o USING(AppNo)
 WHERE m.CurrStatus='Registered' AND m.MarkType='Word' AND m.TMText IS NOT NULL""")
ins(f"SELECT 'usda_branded_foods','product_brand',brand,'US',NULL,try_cast(n_products AS INT),NULL,example_owner,top_category,'public domain','n_products' FROM read_csv('{G}/outputs_countries/next_sources/brand_summary_usda.csv',header=true,all_varchar=true)")
ins(f"SELECT 'open_food_facts','product_brand',brand,NULL,NULL,try_cast(n_products AS INT),NULL,NULL,NULL,'ODbL 1.0 (share-alike)','user-entered, noisy' FROM read_csv('{G}/outputs_countries/next_sources/brand_summary_off.csv',header=true,all_varchar=true,quote='',strict_mode=false,ignore_errors=true)")
ins(f"SELECT 'wikidata_brands','brand_list',name,country_of_origin,NULL,NULL,NULL,NULL,NULL,'CC0',qid FROM read_csv('{G}/outputs_countries/more_sources/wikidata_brands.csv',header=true,all_varchar=true)")
ins(f"SELECT 'wikidata_south_asia_orgs','organisation',name,country,NULL,NULL,NULL,NULL,instance_of,'CC0',qid||' | '||n_wikipedias||' wikis' FROM read_csv('{G}/outputs_countries/more_sources/wikidata_south_asia_orgs.csv',header=true,all_varchar=true)")
ins(f"""SELECT 'companies_house_uk','legal_entity',company_name,'GB',NULL,NULL,NULL,company_name,CompanyStatus,'OGL v3.0','legal entity name, not a brand; '||coalesce(sic1,'') FROM '{G}/outputs_countries/more_sources/companies_house_names.parquet' WHERE company_name IS NOT NULL""")
import zipfile, io
_z = zipfile.ZipFile(f'{G}/raw_more/tranco_top1m.zip'); _t = os.path.join(WK, '_tranco.csv'); open(_t, 'wb').write(_z.read(_z.namelist()[0]))
ins(f"""SELECT 'tranco_top1m','domain_label',lbl,NULL,try_cast(rk AS INT),NULL,NULL,NULL,NULL,'Tranco (research use, cite)','domain '||dom FROM (
 SELECT rk, dom, CASE WHEN len(parts)>=3 AND length(parts[len(parts)])=2 AND parts[len(parts)-1] IN ('co','com','org','net','ac','gov','edu','or','ne','go','ltd','biz','info','mil','nic','res','sch','id','web') THEN parts[len(parts)-2] ELSE parts[greatest(len(parts)-1,1)] END lbl
 FROM (SELECT rk, dom, string_split(lower(dom),'.') parts FROM read_csv('{_t}',header=false,names=['rk','dom'],all_varchar=true)) ) WHERE lbl IS NOT NULL""")
os.remove(_t)
# --- Anglo-world broadening: OSM name-suggestion-index brands (CC0, exploded by location scope) and the ASX listed-company list (kept as stock-index kind)
ins(f"""SELECT 'osm_nsi','brand_list',name,CASE WHEN regexp_matches(cc,'^[A-Z][A-Z]$') THEN cc END,NULL,NULL,NULL,nullif(operator,''),category_path,'CC0 (OSM name-suggestion-index)',nullif(brand_wikidata,'')
 FROM (SELECT name, unnest(string_split(countries,';')) cc, operator, category_path, brand_wikidata FROM read_csv('{G}/countries/nsi_brands.csv',header=true,all_varchar=true)) WHERE name IS NOT NULL""")
ins(f"SELECT 'stock_index:ASX_all','stock_index_constituent',company,'AU',NULL,NULL,NULL,NULL,gics_group,'ASX public listing (check terms before redistribution)','kept separate: listed companies, not brands' FROM read_csv('{G}/countries/asx_listed_companies.csv',header=true,all_varchar=true)")
# --- country normalisation: raw `country` is left untouched; country_iso holds ISO-2 (names like 'India' mapped; unresolved kept as is)
import pycountry, pandas as pd
_OV = {'South Korea':'KR','North Korea':'KP','Russia':'RU','Taiwan':'TW','Vietnam':'VN','Iran':'IR','Syria':'SY','Turkey':'TR','Czech Republic':'CZ','Czechia':'CZ','Ivory Coast':'CI','United States':'US','United Kingdom':'GB','UK':'GB','USA':'US','Laos':'LA','Bolivia':'BO','Venezuela':'VE','Tanzania':'TZ','Moldova':'MD','Brunei':'BN','Hong Kong':'HK','Macau':'MO','Palestine':'PS','Kosovo':'XK','Burma':'MM','Cape Verde':'CV','East Timor':'TL','Swaziland':'SZ','DR Congo':'CD','Republic of the Congo':'CG','The Bahamas':'BS','The Gambia':'GM','Macedonia':'MK','North Macedonia':'MK','Republic of Ireland':'IE'}
def _iso(x):
    if x is None: return None
    x = x.strip()
    if len(x) == 2: return x.upper()
    if x in _OV: return _OV[x]
    try: return pycountry.countries.lookup(x).alpha_2
    except LookupError:
        try: return pycountry.countries.search_fuzzy(x)[0].alpha_2
        except LookupError: return x
_dc = [r[0] for r in c.execute("select distinct country from u where country is not null").fetchall()]
cmap = pd.DataFrame({'country': _dc, 'country_iso': [_iso(x) for x in _dc]}); c.register('cmap', cmap)
c.execute("ALTER TABLE u ADD COLUMN country_iso VARCHAR"); c.execute("UPDATE u SET country_iso = cmap.country_iso FROM cmap WHERE u.country = cmap.country")
c.execute(f"COPY u TO '{OUT}/brand_corpus_union.parquet' (FORMAT parquet, COMPRESSION zstd)")
n_union = c.execute("select count(*) from u").fetchone()[0]
# clean: normalize key, drop junk, flag generic/person-ish/own-label; keep originals in union
c.execute(r"""CREATE TABLE n AS SELECT *,
  trim(regexp_replace(regexp_replace(lower(strip_accents(raw_name)),'\b(inc|incorporated|llc|ltd|limited|corp|corporation|co|company|plc|gmbh|ag|sa|nv|bv|pvt|private|holdings|group|the)\b\.?','','g'),'[^a-z0-9]+',' ','g')) AS name_key FROM u WHERE raw_name IS NOT NULL""")
c.execute("""CREATE TABLE clean AS SELECT name_key, replace(name_key,' ','') AS key_nospace, length(replace(name_key,' ','')) AS key_len,
  count(*) n_rows, count(DISTINCT source) n_sources, string_agg(DISTINCT split_part(source,':',1), ';' ORDER BY split_part(source,':',1)) sources,
  string_agg(DISTINCT country_iso, ';' ORDER BY country_iso) FILTER (WHERE country_iso IS NOT NULL) countries, count(DISTINCT country_iso) n_countries,
  sum(n_regs) FILTER (WHERE source_kind='trademark_live_word_mark') n_live_tm_regs,
  bool_or(source_kind IN ('brand_list')) in_brand_list, bool_or(source_kind='trademark_live_word_mark') in_trademark_register,
  bool_or(source_kind='product_brand') in_product_brand, bool_or(source_kind='stock_index_constituent') in_stock_index, bool_or(source_kind='legal_entity') in_legal_entity, bool_or(source_kind='domain_label') in_domain_list, min(rank) FILTER (WHERE source_kind='domain_label') best_tranco_rank,
  arg_min(raw_name, length(raw_name)) example_raw
  FROM n WHERE length(replace(name_key,' ',''))>=3 AND length(name_key)<=40 AND regexp_matches(name_key,'[a-z]') GROUP BY 1""")
c.execute("ALTER TABLE clean ADD COLUMN has_digit BOOLEAN; UPDATE clean SET has_digit=regexp_matches(name_key,'[0-9]')")
c.execute(f"COPY clean TO '{OUT}/brand_corpus_clean.parquet' (FORMAT parquet, COMPRESSION zstd)")
rep = dict(union_rows=n_union, clean_unique_keys=c.execute("select count(*) from clean").fetchone()[0],
  by_source=dict(c.execute("select split_part(source,':',1), count(*) from u group by 1 order by 2 desc").fetchall()),
  multi_source_keys=c.execute("select count(*) from clean where n_sources>=2").fetchone()[0],
  in_trademark_and_brand_list=c.execute("select count(*) from clean where in_trademark_register and in_brand_list").fetchone()[0],
  single_word_keys=c.execute("select count(*) from clean where key_nospace=name_key").fetchone()[0])
c.close()
import shutil; shutil.rmtree(WK, ignore_errors=True)
json.dump(rep, open(OUT + '/corpus_report.json', 'w'), indent=1); print(json.dumps(rep, indent=1))
