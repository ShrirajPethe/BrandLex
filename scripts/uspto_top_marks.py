#!/usr/bin/env python3
"""Top-100 live registered standard-character word marks per OWNER COUNTRY, from the public-domain USPTO case-file
rebuild on Hugging Face (illeatmyhat/uspto-trademarks), queried remotely with DuckDB (no full download).
Scope: marks registered AT THE USPTO only (US register), grouped by the country of the current owner. Not a world register.
Ranking heuristic (NOT brand value): distinct Nice classes covered by live registrations of that exact mark string, then
number of live registrations, then earliest registration. Status/dates are as of the dataset snapshot.
Output: outputs/countries/top_trademarks_by_owner_country.csv, data/countries/uspto_live_marks_by_country.parquet"""
import duckdb, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; O = ROOT/"outputs/countries"; D = ROOT/"data/countries"
import os
LOC = os.environ.get("USPTO_DIR")  # local copy (fast); else remote hf:// (slow)
B = (LOC + "/data/") if LOC else "hf://datasets/illeatmyhat/uspto-trademarks/data/"; L = (LOC + "/lookups/status_codes.csv") if LOC else "hf://datasets/illeatmyhat/uspto-trademarks/lookups/status_codes.csv"
c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs;"); c.execute("SET threads=4")
CF = f"'{B}case_file/*.parquet'"; LK = f"read_csv('{L}', all_varchar=true)"
c.execute(f"""CREATE TEMP TABLE live AS
 SELECT cf.serial_no, cf.registration_no, upper(trim(cf.mark_id_char)) AS mark, cf.registration_dt, cf.renewal_dt, cf.incontest_ack_in, cf.status_cd
 FROM {CF} cf JOIN {LK} s ON trim(s.code)=trim(cf.status_cd)
 WHERE s.live_dead_indicator='Live/Registered' AND cf.mark_draw_cd='4' AND cf.mark_id_char IS NOT NULL
   AND length(trim(cf.mark_id_char)) BETWEEN 3 AND 30""")
c.execute("DELETE FROM live WHERE NOT regexp_matches(mark, '[A-Z][A-Z][A-Z]')")
print("live word marks", c.execute("SELECT count(*) FROM live").fetchone(), flush=True)
print("diag: live-registered any draw:", c.execute(f"SELECT count(*) FROM '{B}case_file/*.parquet' cf JOIN read_csv('{L}', all_varchar=true) s ON trim(s.code)=trim(cf.status_cd) WHERE s.live_dead_indicator='Live/Registered'").fetchone(), "| draw=4 any status:", c.execute(f"SELECT count(*) FROM '{B}case_file/*.parquet' WHERE mark_draw_cd='4'").fetchone(), flush=True)
c.execute(f"""CREATE TEMP TABLE own AS
 SELECT serial_no, own_name, coalesce(nullif(trim(own_addr_country_cd),''), CASE WHEN own_addr_state_cd IS NOT NULL THEN 'US' END, nullif(trim(own_nalty_country_cd),'')) AS country,
        row_number() OVER (PARTITION BY serial_no ORDER BY try_cast(own_type_cd AS INT) DESC NULLS LAST, own_seq DESC) rn
 FROM '{B}owner/*.parquet' WHERE serial_no IN (SELECT serial_no FROM live)""")
c.execute("CREATE TEMP TABLE o1 AS SELECT * FROM own WHERE rn=1")
c.execute(f"""CREATE TEMP TABLE cls AS SELECT serial_no, count(DISTINCT intl_class_cd) AS n_classes
 FROM '{B}intl_class/*.parquet' WHERE serial_no IN (SELECT serial_no FROM live) GROUP BY 1""")
c.execute("""CREATE TEMP TABLE j AS SELECT l.*, o.own_name, o.country, coalesce(k.n_classes,0) n_classes FROM live l
 LEFT JOIN o1 o USING(serial_no) LEFT JOIN cls k USING(serial_no)""")
c.execute(f"COPY j TO '{(D/'uspto_live_marks_by_country.parquet').as_posix()}' (FORMAT PARQUET)")
df = c.execute("""SELECT country, mark, count(*) n_live_regs, count(DISTINCT own_name) n_owners, max(n_classes) max_classes_one_reg,
   min(registration_dt) earliest_reg, any_value(own_name ORDER BY n_classes DESC) example_owner, bool_or(incontest_ack_in) any_incontestable
   FROM j WHERE country IS NOT NULL GROUP BY 1,2""").fetchdf()
df = df.sort_values(["country","max_classes_one_reg","n_live_regs","earliest_reg"], ascending=[True,False,False,True])
df["rank"] = df.groupby("country").cumcount()+1
top = df[df["rank"]<=100]; top.to_csv(O/"top_trademarks_by_owner_country.csv", index=False)
print("countries", top.country.nunique(), "rows", len(top)); print(df.groupby("country").size().sort_values(ascending=False).head(15).to_dict())
