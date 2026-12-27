#!/usr/bin/env python3
"""Collect brand/company names from Wikipedia list pages (CC BY-SA 4.0; attribution required).
 A) 'List of companies of <country>' pages (Category:Lists of companies by country)
 B) pages in Category:Lists of brands (product-type brand lists, mostly global)
Output: data/countries/wikipedia_brand_lists.csv  (country, list_kind, source_page, section, name, wiki_title)
Then ranks names by Wikipedia language-edition count (via Wikidata sitelinks) as a NOTABILITY proxy, not market/brand value.
Cached raw HTML in data/countries/wiki_cache/. Polite delay; retries."""
import re, sys, time, json, hashlib, datetime, requests, pandas as pd
from pathlib import Path
from urllib.parse import quote, unquote
from bs4 import BeautifulSoup
ROOT = Path(__file__).resolve().parent.parent; D = ROOT/"data/countries"; C = D/"wiki_cache"; C.mkdir(parents=True, exist_ok=True)
H = {"User-Agent": "research-script/1.0"}
def get(url, params=None, cache=None):
    f = C/(hashlib.md5((url+json.dumps(params or {}, sort_keys=True)).encode()).hexdigest()+".txt")
    if f.exists(): return f.read_text(encoding="utf-8")
    for k in range(4):
        try:
            time.sleep(1.2); r = requests.get(url, params=params, headers=H, timeout=60); r.raise_for_status()
            f.write_text(r.text, encoding="utf-8"); return r.text
        except requests.RequestException:
            time.sleep(8*(k+1))
    return ""
def members(cat):
    out, cont = [], {}
    while True:
        r = json.loads(get("https://en.wikipedia.org/w/api.php", dict(action="query", list="categorymembers", cmtitle=cat, cmlimit=500, format="json", **cont)) or "{}")
        out += [m["title"] for m in r.get("query", {}).get("categorymembers", []) if m["ns"] == 0]
        if "continue" in r: cont = r["continue"]
        else: return out
STOP = re.compile(r"^(see also|references|external links|notes|further reading|footnotes)$", re.I)
def parse(title):
    html = get("https://en.wikipedia.org/w/index.php", dict(title=title, action="render"))
    soup = BeautifulSoup(html, "lxml"); root = soup.find("div", class_="mw-parser-output") or soup
    sec, rows = "", []
    for el in root.find_all(["h2", "h3", "h4", "li", "tr"]):
        if el.name in ("h2", "h3", "h4"):
            sec = el.get_text(" ", strip=True).replace("[edit]", "").strip(); continue
        if STOP.match(sec): break
        if el.find_parent(class_=re.compile("navbox|reflist|references|toc|sidebar|hatnote")): continue
        cell = el if el.name == "li" else (el.find(["td", "th"]))
        if cell is None: continue
        a = cell.find("a", href=re.compile(r"^(https://en\.wikipedia\.org/wiki/|\./|/wiki/)[^:#]+$"))
        if not a: continue
        nm = a.get_text(strip=True)
        if 2 <= len(nm) <= 60: rows.append((sec, nm, unquote(re.sub(r"^(https://en\.wikipedia\.org/wiki/|\./|/wiki/)", "", a["href"])).replace("_", " ")))
    return rows
def run():
    pages = [(p, "country_companies", re.sub(r"^List of companies (of|in) (the )?", "", p)) for p in members("Category:Lists of companies by country") if p.startswith("List of companies")]
    pages += [(p, "product_brands", "") for p in members("Category:Lists of brands") if p.lower().startswith("list")]
    rows = []
    for i, (p, kind, ctry) in enumerate(pages):
        got = parse(p)
        rows += [dict(country=ctry, list_kind=kind, source_page=p, section=s, name=n, wiki_title=t) for s, n, t in got]
        if i % 25 == 0: print(i, len(pages), p, len(got), flush=True)
    df = pd.DataFrame(rows).drop_duplicates(["source_page", "wiki_title"]); df["retrieved"] = datetime.date.today().isoformat()
    df.to_csv(D/"wikipedia_brand_lists.csv", index=False); print("rows", len(df), "pages", len(pages))
run()
