"""Dictionary-vs-brand analysis on the merged corpus (read-only inputs). Args: G OUT.
Evidence tiers (separate, never merged into one 'brand' claim):
  A_brand_list  : in a curated brand list (Wikipedia/kit/Wikidata/index) 
  B_trademark   : live trademark register only (US/CA), 
  C_domain_only : Tranco domain label only; D_legal_only : Companies House only."""
import duckdb, sys, os, pandas as pd, numpy as np
G, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
c = duckdb.connect()
c.execute("SET memory_limit='5GB'")
K = f"{G}/corpus/brand_corpus_clean.parquet"
lex = pd.read_csv(f"{G}/processed/lexicon.csv", keep_default_na=False, usecols=['word','zipf','pos'])
lex['word'] = lex.word.str.lower(); lex = lex[lex.word.str.fullmatch('[a-z]{3,20}')]
et = pd.read_csv(f"{G}/processed/etymology.csv", keep_default_na=False, usecols=['word','deep_family','is_proper'])
et['word'] = et.word.str.lower(); et = et.drop_duplicates('word')
c.register('lex', lex); c.register('et', et)
c.execute(f"""CREATE TABLE k AS SELECT name_key, key_len, n_sources, countries, in_brand_list, in_trademark_register, in_product_brand, in_stock_index,
  in_legal_entity, in_domain_list, best_tranco_rank, has_digit FROM '{K}' WHERE name_key ~ '^[a-z]{{3,20}}$'""")
c.execute("""CREATE TABLE t AS SELECT k.*, l.zipf, l.pos, e.deep_family, (l.word IS NOT NULL) is_dict,
  CASE WHEN in_brand_list OR in_stock_index THEN 'A_brand_list' WHEN in_trademark_register OR in_product_brand THEN 'B_trademark_or_product'
       WHEN in_domain_list THEN 'C_domain_only' ELSE 'D_legal_only' END tier
  FROM k LEFT JOIN lex l ON l.word=k.name_key LEFT JOIN et e ON e.word=k.name_key""")
q = lambda s: c.execute(s).df()
res = {}
res['tier_dict_share'] = q("SELECT tier, count(*) n, round(100*avg(is_dict::int),1) pct_dictionary, round(avg(key_len),2) mean_len, round(avg(n_sources),2) mean_sources FROM t GROUP BY 1 ORDER BY 1")
res['tier_origin'] = q("SELECT tier, coalesce(nullif(deep_family,''),'(none)') family, count(*) n FROM t WHERE is_dict GROUP BY 1,2 QUALIFY row_number() OVER (PARTITION BY tier ORDER BY count(*) DESC)<=12 ORDER BY 1,3 DESC")
res['tier_pos'] = q("SELECT tier, pos, count(*) n FROM t WHERE is_dict GROUP BY 1,2 ORDER BY 1,3 DESC")
res['tier_zipf'] = q("SELECT tier, least(greatest(floor(try_cast(zipf AS DOUBLE)),1),7)::INT zipf_band, count(*) n FROM t WHERE is_dict GROUP BY 1,2 ORDER BY 1,2")
# multi-source dictionary words: brand-like dictionary words by family
res['dict_brand_rate_by_family'] = q("""SELECT coalesce(nullif(deep_family,''),'(none)') family, count(*) dict_words_in_corpus,
  sum((tier IN ('A_brand_list','B_trademark_or_product'))::int) as brand_or_tm, round(100.0*avg((tier IN ('A_brand_list','B_trademark_or_product'))::int),2) pct FROM t WHERE is_dict GROUP BY 1 HAVING count(*)>=200 ORDER BY pct DESC""")
# per country (explode countries), dictionary share among tier A + B
res['country_dict_share'] = q("""SELECT ctry, count(*) n, round(100*avg(is_dict::int),1) pct_dictionary, round(avg(key_len),2) mean_len FROM
  (SELECT unnest(string_split(countries,';')) ctry, is_dict, key_len FROM t WHERE tier IN ('A_brand_list','B_trademark_or_product')) GROUP BY 1 HAVING count(*)>=300 ORDER BY n DESC""")
sa = ['IN','PK','BD','LK','NP','BT','MV','AF']
res['south_asia'] = res['country_dict_share'][res['country_dict_share'].ctry.isin(sa)]
for k, v in res.items(): v.to_csv(f"{OUT}/{k}.csv", index=False)
c.execute(f"COPY (SELECT name_key,tier,is_dict,zipf,pos,deep_family,n_sources,countries FROM t WHERE n_sources>=2 OR tier='A_brand_list') TO '{OUT}/corpus_single_word_tiered.parquet'")
for k, v in res.items(): print('\n##', k); print(v.head(15).to_string(index=False))
