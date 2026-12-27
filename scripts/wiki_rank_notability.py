#!/usr/bin/env python3
"""Rank names from wikipedia_brand_lists.csv per country by Wikipedia language-edition count (Wikidata sitelinks).
This is a NOTABILITY proxy only (not brand value, revenue or market share). Writes
data/countries/wiki_notability.csv and outputs/countries/top_brands_by_country.csv (top 50, else top 25, else all if <25)."""
import json, time, requests, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; D = ROOT/"data/countries"; O = ROOT/"outputs/countries"; O.mkdir(parents=True, exist_ok=True)
H = {"User-Agent": "research-script/1.0"}
df = pd.read_csv(D/"wikipedia_brand_lists.csv", keep_default_na=False)
df = df[~df.wiki_title.str.match(r"^(List of|Lists of|Economy of|Category)", case=False)]
titles = sorted(set(df.wiki_title)); cache = D/"wiki_notability.csv"
done = pd.read_csv(cache, keep_default_na=False) if cache.exists() else pd.DataFrame(columns=["wiki_title", "qid", "n_wikipedias", "desc"])
todo = [t for t in titles if t not in set(done.wiki_title)]; print(len(titles), "titles;", len(todo), "to fetch", flush=True)
def j(url, p):
    for k in range(4):
        try:
            time.sleep(0.25); r = requests.get(url, params=p, headers=H, timeout=60); r.raise_for_status(); return r.json()
        except Exception: time.sleep(8*(k+1))
    return {}
out = []
for i in range(0, len(todo), 50):
    ch = todo[i:i+50]
    r = j("https://en.wikipedia.org/w/api.php", dict(action="query", titles="|".join(ch), prop="pageprops", ppprop="wikibase_item", redirects=1, format="json"))
    q = r.get("query", {}); m = {}
    for rd in q.get("redirects", []): m[rd["from"]] = rd["to"]
    t2q = {p["title"]: p.get("pageprops", {}).get("wikibase_item", "") for p in q.get("pages", {}).values()}
    qids = {t: t2q.get(m.get(t, t), "") for t in ch}
    ids = sorted({v for v in qids.values() if v})
    ent = j("https://www.wikidata.org/w/api.php", dict(action="wbgetentities", ids="|".join(ids), props="sitelinks|descriptions", languages="en", format="json")).get("entities", {}) if ids else {}
    for t in ch:
        e = ent.get(qids[t], {}); sl = [k for k in e.get("sitelinks", {}) if k.endswith("wiki") and k not in ("commonswiki", "specieswiki", "metawiki", "wikidatawiki", "mediawikiwiki")]
        out.append(dict(wiki_title=t, qid=qids[t], n_wikipedias=len(sl), desc=e.get("descriptions", {}).get("en", {}).get("value", "")))
    if (i//50) % 20 == 0:
        pd.concat([done, pd.DataFrame(out)]).to_csv(cache, index=False); print(i, len(todo), flush=True)
n = pd.concat([done, pd.DataFrame(out)]).drop_duplicates("wiki_title"); n.to_csv(cache, index=False)
m = df.merge(n, on="wiki_title", how="left").drop_duplicates(["country", "wiki_title"])
m["n_wikipedias"] = pd.to_numeric(m.n_wikipedias, errors="coerce").fillna(0).astype(int)
c = m[m.list_kind == "country_companies"].sort_values(["country", "n_wikipedias"], ascending=[True, False])
rows = []
for ctry, g in c.groupby("country"):
    k = 50 if len(g) >= 50 else (25 if len(g) >= 25 else len(g)); gg = g.head(k).copy()
    gg["rank"] = range(1, len(gg)+1); gg["list_size_basis"] = f"top{k} of {len(g)} listed"; rows.append(gg)
t = pd.concat(rows)[["country", "rank", "name", "wiki_title", "qid", "n_wikipedias", "desc", "section", "list_size_basis", "source_page", "retrieved"]]
t.to_csv(O/"top_brands_by_country.csv", index=False)
m[m.list_kind == "product_brands"].sort_values(["source_page", "n_wikipedias"], ascending=[True, False]).to_csv(O/"product_brand_lists_ranked.csv", index=False)
print("countries", t.country.nunique(), "rows", len(t))
