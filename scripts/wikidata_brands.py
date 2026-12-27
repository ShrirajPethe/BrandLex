"""Wikidata (CC0) brands and South Asia companies via light SPARQL (no property paths; those time out)."""
import requests, time, sys, pandas as pd
OUT = sys.argv[1]; H = {"User-Agent": "research-script/1.0", "Accept": "application/sparql-results+json"}
v = lambda b, k: b.get(k, {}).get('value', '')
def sp(q):
    for i in range(4):
        try:
            r = requests.get("https://query.wikidata.org/sparql", params={"query": q}, headers=H, timeout=170); r.raise_for_status(); return r.json()["results"]["bindings"]
        except Exception as e: print('retry', i, repr(e)[:70]); time.sleep(8 * (i + 1))
    return []
rows = []
for off in range(0, 100000, 5000):
    r = sp(f"""SELECT ?b ?bLabel ?cLabel ?inc WHERE {{ ?b wdt:P31 wd:Q431289 . OPTIONAL{{?b wdt:P495 ?c}} OPTIONAL{{?b wdt:P571 ?inc}} SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }} LIMIT 5000 OFFSET {off}""")
    rows += r; print('brands', off, len(r), flush=True)
    if len(r) < 5000: break
b = pd.DataFrame([dict(qid=v(x, 'b').rsplit('/', 1)[-1], name=v(x, 'bLabel'), country_of_origin=v(x, 'cLabel'), inception=v(x, 'inc')) for x in rows]).drop_duplicates()
b = b[~b.name.str.match(r'^Q\d+$')]; b.to_csv(OUT + '/wikidata_brands.csv', index=False, encoding='utf-8-sig'); print('brands', len(b))
SA = {'India': 'Q668', 'Pakistan': 'Q843', 'Bangladesh': 'Q902', 'Sri Lanka': 'Q854', 'Nepal': 'Q837', 'Bhutan': 'Q917', 'Maldives': 'Q826', 'Afghanistan': 'Q889'}
out = []
for n, q_ in SA.items():
    for cls in ('Q4830453', 'Q783794', 'Q891723', 'Q43229', 'Q431289'):
        r = sp(f"""SELECT ?b ?bLabel ?inc ?sl WHERE {{ ?b wdt:P31 wd:{cls} . ?b wdt:P17 wd:{q_} . ?b wikibase:sitelinks ?sl . OPTIONAL{{?b wdt:P571 ?inc}} SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }} LIMIT 20000""")
        out += [dict(country=n, instance_of=cls, qid=v(x, 'b').rsplit('/', 1)[-1], name=v(x, 'bLabel'), inception=v(x, 'inc'), n_wikipedias=int(v(x, 'sl') or 0)) for x in r]
        time.sleep(1)
    print(n, len(out), flush=True)
d = pd.DataFrame(out).drop_duplicates(['country', 'qid']); d = d[~d.name.str.match(r'^Q\d+$')]
d.to_csv(OUT + '/wikidata_south_asia_orgs.csv', index=False, encoding='utf-8-sig'); print(d.country.value_counts().to_dict())
