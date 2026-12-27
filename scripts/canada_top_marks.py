"""Canada register (CIPO via Sheff/Zenodo, CC BY 4.0): live word marks grouped by owner country. Ranking = heuristic (live regs of same text, then earliest reg), NOT brand value."""
import duckdb, sys, os
D = sys.argv[1]; OUT = sys.argv[2]
c = duckdb.connect()
M = f"read_csv('{D}/CA_TM_main.csv',delim='\t',header=true,all_varchar=true,quote='',ignore_errors=true)"
P = f"read_csv('{D}/CA_TM_parties.csv',delim='\t',header=true,all_varchar=true,quote='',ignore_errors=true)"
c.execute(f"""CREATE TABLE live AS SELECT AppNo, upper(trim(TMText)) mark, RegDate, OwnerName FROM {M}
 WHERE CurrStatus='Registered' AND MarkType='Word' AND TMText IS NOT NULL AND length(trim(TMText)) BETWEEN 3 AND 30 AND regexp_matches(upper(TMText),'[A-Z][A-Z][A-Z]')""")
c.execute(f"""CREATE TABLE own AS SELECT AppNo, nullif(trim(Country),'') country, PartyName FROM (SELECT *, row_number() OVER (PARTITION BY AppNo ORDER BY ProceedingSeq DESC) rn FROM {P} WHERE PartyType='Current Owner') WHERE rn=1""")
c.execute("""CREATE TABLE j AS SELECT l.mark, o.country, count(*) n_live_regs, count(DISTINCT coalesce(o.PartyName,l.OwnerName)) n_owners, min(l.RegDate) first_reg, any_value(coalesce(o.PartyName,l.OwnerName)) example_owner
 FROM live l JOIN own o USING(AppNo) WHERE o.country IS NOT NULL GROUP BY 1,2""")
c.execute("""CREATE TABLE r AS SELECT *, row_number() OVER (PARTITION BY country ORDER BY n_live_regs DESC, n_owners DESC, first_reg) rank FROM j""")
print('live word marks', c.execute("select count(*) from live").fetchone(), 'with owner country', c.execute("select sum(n_live_regs) from j").fetchone())
c.execute(f"COPY (SELECT country,rank,mark,n_live_regs,n_owners,first_reg,example_owner FROM r WHERE rank<=100 ORDER BY country,rank) TO '{OUT}' (HEADER)")
print(c.execute("select count(DISTINCT country) from r").fetchone(), c.execute("select country,count(*) from j group by 1 order by 2 desc limit 12").fetchall())
