"""South Asian trademark owners (address) + their word marks from the public-domain USPTO dataset (HF illeatmyhat/uspto-trademarks).
Streams only needed columns over HTTP (DuckDB httpfs); rows filtered to owner country IN/PK/BD/LK/NP/BT/MV/AF.
Output: outputs/countries/uspto_south_asia_owners.parquet (serial_no, mark, status_cd, own_name, address parts, country)."""
import duckdb, time
B = "https://huggingface.co/datasets/illeatmyhat/uspto-trademarks/resolve/main/data"
c = duckdb.connect(); c.execute("INSTALL httpfs; LOAD httpfs; SET http_timeout=120000; SET http_retries=5; SET threads=4")
t = time.time()
o = ", ".join(f"'{B}/owner/data_{i}.parquet'" for i in range(3))
c.execute(f"""CREATE TABLE own AS SELECT serial_no, own_name, own_addr_1, own_addr_2, own_addr_city, own_addr_state_cd, own_addr_postal, own_addr_country_cd
  FROM read_parquet([{o}]) WHERE own_addr_country_cd IN ('IN','PK','BD','LK','NP','BT','MV','AF')""")
print('owners', c.execute("select count(*), count(distinct serial_no) from own").fetchone(), round(time.time() - t), 's', flush=True)
k = ", ".join(f"'{B}/case_file/data_{i}.parquet'" for i in range(3))
c.execute(f"""CREATE TABLE cf AS SELECT serial_no, registration_no, mark_id_char, mark_draw_cd, status_cd FROM read_parquet([{k}]) WHERE serial_no IN (SELECT serial_no FROM own)""")
print('case_file rows', c.execute("select count(*) from cf").fetchone(), round(time.time() - t), 's', flush=True)
c.execute("""COPY (SELECT cf.serial_no, cf.registration_no, cf.mark_id_char AS mark, cf.mark_draw_cd, cf.status_cd, own.own_name, own.own_addr_1, own.own_addr_2, own.own_addr_city, own.own_addr_state_cd, own.own_addr_postal, own.own_addr_country_cd AS country
  FROM cf JOIN own USING (serial_no) WHERE cf.mark_id_char IS NOT NULL) TO 'outputs/countries/uspto_south_asia_owners.parquet' (FORMAT parquet)""")
print(c.execute("select country, count(*), count(distinct upper(mark_id_char)) from cf join own using(serial_no) group by 1 order by 2 desc").fetchall(), round(time.time() - t), 's')
