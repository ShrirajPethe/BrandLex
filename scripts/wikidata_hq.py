"""Headquarters locations (P159) and their administrative parents (P131) from Wikidata for South Asian organisations/brands.
Light direct queries only (no transitive paths). Generic User-Agent. Output: outputs/countries/more_sources/wikidata_hq_locations.csv"""
import pandas as pd, urllib.request, urllib.parse, json, time, sys
O = 'outputs/countries/more_sources/'
a = pd.read_csv(O + 'wikidata_south_asia_orgs.csv', keep_default_na=False, dtype=str); b = pd.read_csv(O + 'wikidata_brands.csv', keep_default_na=False, dtype=str)
b = b[b.country_of_origin.str.contains('India|Pakistan|Bangladesh|Sri Lanka|Nepal|Bhutan|Maldives|Afghanistan|^(IN|PK|BD|LK|NP|BT|MV|AF)$')]
q = pd.concat([a[['qid', 'name']], b[['qid', 'name']]]).drop_duplicates('qid'); q = q[q.qid.str.match(r'^Q\d+$')]; print(len(q), 'qids')
rows = []
for i in range(0, len(q), 60):
    ids = ' '.join('wd:' + x for x in q.qid.iloc[i:i + 60])
    sp = f"""SELECT ?org ?hqLabel ?admLabel ?adm2Label WHERE {{ VALUES ?org {{ {ids} }} ?org wdt:P159 ?hq . OPTIONAL {{ ?hq wdt:P131 ?adm . OPTIONAL {{ ?adm wdt:P131 ?adm2 }} }} SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}"""
    for t in range(3):
        try:
            r = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': sp, 'format': 'json'}).encode(), headers={'User-Agent': 'BrandLexResearch/0.1 (academic naming study)', 'Accept': 'application/sparql-results+json'})
            js = json.load(urllib.request.urlopen(r, timeout=90)); break
        except Exception as e: print('retry', i, type(e).__name__, getattr(e, 'code', ''), getattr(getattr(e, 'headers', None), 'get', lambda k: '')('Retry-After')); time.sleep(20); js = None
    if js:
        for x in js['results']['bindings']: rows.append((x['org']['value'].split('/')[-1], x.get('hqLabel', {}).get('value', ''), x.get('admLabel', {}).get('value', ''), x.get('adm2Label', {}).get('value', '')))
    print(i, len(rows), flush=True); time.sleep(3)
df = pd.DataFrame(rows, columns=['qid', 'hq', 'admin1', 'admin2']).merge(q, on='qid'); df.to_csv(O + 'wikidata_hq_locations.csv', index=False); print(len(df), df.qid.nunique())
