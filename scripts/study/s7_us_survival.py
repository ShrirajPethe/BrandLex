"""S7. The S6 renewal test repeated on US registrations (public-domain USPTO data, copy on Hugging Face: illeatmyhat/uspto-trademarks).
Word marks = typed or standard-character drawing (codes 1, 4). Renewed = a renewal date is recorded. Main cohort: registered 1990-2003
(10-year term). Older cohort: 1977-1988 (20-year term). Owner = the earliest recorded party (original applicant), so later reassignment
does not leak into the owner measures. Needed columns are downloaded once and cached; later runs are offline."""
import os, numpy as np, pandas as pd, duckdb
from common import *
import s6_register_survival as s6

CACHE = f'{OUT}/cache/us_word_marks.parquet'
B = 'https://huggingface.co/datasets/illeatmyhat/uspto-trademarks/resolve/main/data'
COHORT, OLDER = (1990, 2003), (1977, 1988)


# the source holds most cases twice; keep one row per serial number (latest renewal date if they differ)
DEDUP = "SELECT serial_no, max(mark) mark, max(filing_dt) filing_dt, max(registration_dt) registration_dt, max(renewal_dt) renewal_dt FROM {t} GROUP BY serial_no"


def build_cache():
    c = duckdb.connect(f'{os.environ.get("TEMP", "/tmp")}/brandlex_us.duckdb')
    c.execute("INSTALL httpfs; LOAD httpfs; SET http_timeout=180000; SET http_retries=6; SET threads=4; SET memory_limit='4GB'")
    case = ', '.join(f"'{B}/case_file/data_{i}.parquet'" for i in range(3))
    own = ', '.join(f"'{B}/owner/data_{i}.parquet'" for i in range(3))
    c.execute(f"""CREATE OR REPLACE TABLE cf AS SELECT serial_no, mark_id_char mark, filing_dt, registration_dt, renewal_dt
        FROM read_parquet([{case}]) WHERE mark_draw_cd IN ('1','4') AND mark_id_char IS NOT NULL""")
    print('case rows', c.execute('select count(*) from cf').fetchone()[0], flush=True)
    c.execute(f"""CREATE OR REPLACE TABLE ow AS SELECT serial_no, arg_min(own_name, rank) owner, arg_min(own_addr_country_cd, rank) owner_country
        FROM (SELECT serial_no, own_name, own_addr_country_cd, try_cast(own_type_cd AS INT)*1000 + own_seq AS rank FROM read_parquet([{own}])) GROUP BY 1""")
    c.execute(f"COPY (SELECT * FROM ({DEDUP.format(t='cf')}) LEFT JOIN ow USING (serial_no)) TO '{CACHE}' (FORMAT parquet)")
    c.close()
    os.remove(f'{os.environ.get("TEMP", "/tmp")}/brandlex_us.duckdb')


def data():
    if not os.path.exists(CACHE):
        build_cache()
    m = pd.read_parquet(CACHE)
    t = m.mark.str.lower().str.normalize('NFKD').str.encode('ascii', 'ignore').str.decode('ascii')
    m['k'] = t.str.replace(r'[^a-z0-9]+', ' ', regex=True).str.strip()
    m = m[m.k.str.len() > 0].drop(columns='mark')
    m['first'] = m.k.str.partition(' ')[0]
    m['when'] = pd.to_datetime(m.filing_dt, errors='coerce')
    m = m.sort_values(['when', 'serial_no'], kind='stable')
    dated = m.when.notna()
    d = pd.DataFrame({'k': m.k[dated], 'first': m['first'][dated], 'who': m.owner[dated].fillna('?').str.upper().str.strip()})
    for col, field in [('same_text', 'k'), ('first_word', 'first')]:
        own = d.groupby([field, 'who']).cumcount()
        m.loc[dated, col + '_own_before'] = np.log1p(own)
        m.loc[dated, col + '_others_before'] = np.log1p(d.groupby(field).cumcount() - own)
    del d
    m['year'] = pd.to_datetime(m.registration_dt, errors='coerce').dt.year
    m = m[m.year.between(*COHORT) | m.year.between(*OLDER)].copy()
    m['status'] = np.where(m.renewal_dt.notna(), 'Registered', 'Expunged')
    m['owner_country'] = m.owner_country.fillna('US').replace('', 'US')
    m['tokens'] = m.k.str.split()
    return m


def run():
    m = s6.features(data())
    main, old = s6.cohort(m, COHORT), s6.cohort(m, OLDER)
    base = 'C(year) + C(ocountry)'
    rows = []
    for label, frame, controls in [('main: 1990-2003', main, base), ('plus owner portfolio size', main, base + ' + portfolio'),
                                   ('one mark per owner and first word', main.drop_duplicates(['owner', 'first']), base),
                                   ('US owners only', main[main.ocountry == 'US'], 'C(year)'), ('owners outside the US', main[main.ocountry != 'US'], base),
                                   ('registered 1990-1996', main[main.year <= 1996], base), ('registered 1997-2003', main[main.year >= 1997], base),
                                   ('older cohort: 1977-1988', old, base)]:
        rows += s6.odds(frame, controls, label)
        print('fitted', label, len(frame), flush=True)
    R = pd.DataFrame(rows)
    R['q'] = bh(R.p)
    R.to_csv(f'{OUT}/s7_odds.csv', index=False)
    main.groupby('kind').renewed.agg(['size', 'mean']).rename(columns={'size': 'n', 'mean': 'renewed_share'}).to_csv(f'{OUT}/s7_by_kind.csv')
    clean = main[(main.same_text_own_before == 0) & (main.same_text_others_before == 0)]
    clean.groupby('kind').renewed.agg(['size', 'mean']).to_csv(f'{OUT}/s7_by_kind_never_filed_before.csv')
    pd.DataFrame(s6.aucs(main)).to_csv(f'{OUT}/s7_auc.csv', index=False)
    pd.DataFrame([dict(n_main=len(main), renewed_share=main.renewed.mean(), owners=main.owner.nunique(), n_older=len(old),
                       older_renewed_share=old.renewed.mean())]).to_csv(f'{OUT}/s7_cohort.csv', index=False)
    for f in ['s7_cohort', 's7_by_kind', 's7_by_kind_never_filed_before', 's7_auc']:
        print(pd.read_csv(f'{OUT}/{f}.csv').round(3).to_string(index=False))
    print(R.drop(columns='p').round(3).to_string(index=False))


if __name__ == '__main__':
    run()
