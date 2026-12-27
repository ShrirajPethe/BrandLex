"""Second Wikidata location pass for organisations with no headquarters (P159): location of formation (P740) or the org's own P131.
POST queries, generic User-Agent, small batches. Output: outputs/countries/more_sources/wikidata_loc2.csv (qid, place, admin1, name)"""
import pandas as pd, urllib.request, urllib.parse, json, time
O = 'outputs/countries/more_sources/'
a = pd.read_csv(O + 'wikidata_south_asia_orgs.csv', keep_default_na=False, dtype=str); b = pd.read_csv(O + 'wikidata_brands.csv', keep_default_na=False, dtype=str)
b = b[b.country_of_origin.str.contains('India|Pakistan|Bangladesh|Sri Lanka|Nepal|Bhutan|Maldives|Afghanistan')]
q = pd.concat([a[['qid', 'name']], b[['qid', 'name']]]).drop_duplicates('qid'); q = q[q.qid.str.match(r'^Q\d+$')]
done = set(pd.read_csv(O + 'wikidata_hq_locations.csv', dtype=str, keep_default_na=False).qid); q = q[~q.qid.isin(done)]; print(len(q), 'qids without HQ', flush=True)
rows = []
for i in range(0, len(q), 60):
    ids = ' '.join('wd:' + x for x in q.qid.iloc[i:i + 60])
    sp = f"""SELECT ?org ?placeLabel ?admLabel WHERE {{ VALUES ?org {{ {ids} }} {{ ?org wdt:P740 ?place }} UNION {{ ?org wdt:P131 ?place }} OPTIONAL {{ ?place wdt:P131 ?adm }} SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}"""
    js = None
    for t in range(3):
        try:
            r = urllib.request.Request('https://query.wikidata.org/sparql', data=urllib.parse.urlencode({'query': sp, 'format': 'json'}).encode(), headers={'User-Agent': 'BrandLexResearch/0.1 (academic naming study)', 'Accept': 'application/sparql-results+json'})
            js = json.load(urllib.request.urlopen(r, timeout=90)); break
        except Exception as e: print('retry', i, getattr(e, 'code', type(e).__name__)); time.sleep(20)
    if js:
        for x in js['results']['bindings']: rows.append((x['org']['value'].split('/')[-1], x.get('placeLabel', {}).get('value', ''), x.get('admLabel', {}).get('value', '')))
    print(i, len(rows), flush=True); time.sleep(3)
pd.DataFrame(rows, columns=['qid', 'place', 'admin1']).merge(q, on='qid').to_csv(O + 'wikidata_loc2.csv', index=False); print('done', len(rows))
