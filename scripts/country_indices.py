#!/usr/bin/env python3
"""Per-country headline stock index + constituents from Wikipedia (CC BY-SA 4.0, attribution required).
Output: data/countries/index_constituents.csv, outputs/countries/index_coverage.csv
Constituent lists are as shown on the page on retrieval date; not a market-cap ranking unless stated."""
import io, re, sys, datetime, requests, pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "research-script/1.0"}
IDX = [  # country, index name, wikipedia title, target N
 ("United States","S&P 500","List_of_S%26P_500_companies",50),("India","NIFTY 50","NIFTY_50",50),
 ("United Kingdom","FTSE 100","FTSE_100_Index",50),("Germany","DAX","DAX",40),("France","CAC 40","CAC_40",40),
 ("Japan","Nikkei 225","Nikkei_225",50),("China","SSE 50","SSE_50_Index",50),("Hong Kong","Hang Seng","Hang_Seng_Index",50),
 ("South Korea","KOSPI 200","KOSPI",50),("Australia","S&P/ASX 50","S%26P/ASX_50",50),("Canada","S&P/TSX 60","S%26P/TSX_60",50),
 ("Switzerland","SMI","Swiss_Market_Index",20),("Spain","IBEX 35","IBEX_35",35),("Italy","FTSE MIB","FTSE_MIB",40),
 ("Netherlands","AEX","AEX_index",25),("Sweden","OMXS30","OMX_Stockholm_30",30),("Norway","OBX","OBX_Index",25),
 ("Denmark","OMXC25","OMX_Copenhagen_25",25),("Finland","OMXH25","OMX_Helsinki_25",25),("Belgium","BEL 20","BEL_20",20),
 ("Austria","ATX","Austrian_Traded_Index",20),("Poland","WIG20","WIG20",20),("Brazil","Ibovespa","Ibovespa",50),
 ("Mexico","S&P/BMV IPC","S%26P/BMV_IPC",35),("Singapore","STI","Straits_Times_Index",30),("South Africa","FTSE/JSE Top 40","FTSE/JSE_Top_40_Index",40),
 ("Turkey","BIST 30","BIST_30",30),("Israel","TA-35","TA-35_Index",35),("Taiwan","TAIEX","TAIEX",50),("Thailand","SET50","SET50_Index",50),
 ("Malaysia","FBM KLCI","FTSE_Bursa_Malaysia_KLCI",30),("Indonesia","IDX30","IDX30",30),("Philippines","PSEi","PSEi",30),
 ("Egypt","EGX 30","EGX_30",30),("Saudi Arabia","TASI","Tadawul_All_Share_Index",50),("New Zealand","NZX 50","S%26P/NZX_50_Index",50),
 ("Ireland","ISEQ 20","ISEQ_20",20),("Portugal","PSI","PSI_20",20),("Greece","FTSE/ATHEX Large Cap","FTSE/Athex_Large_Cap",25),
 ("Russia","MOEX","MOEX_Russia_Index",50),("Argentina","S&P Merval","MERVAL",20),("Chile","IPSA","S%26P_CLX_IPSA",30),("UAE","ADX/DFM","ADX_General_Index",20),
]
KEYS = re.compile(r"^(company|name|constituent|security|issuer|stock|equity|firm|company name)", re.I)
import time
def fetch(title):
    for k in range(4):
        try:
            time.sleep(2.0)
            r = requests.get(f"https://en.wikipedia.org/w/index.php?title={title}&action=render", headers=UA, timeout=60); r.raise_for_status()
            return pd.read_html(io.StringIO(r.text))
        except requests.RequestException:
            if k == 3: raise
            time.sleep(10 * (k + 1))
rows, cov = [], []
for country, idx, title, n in IDX:
    got, err = None, ""
    try:
        for t in fetch(title):
            t.columns = [" ".join(map(str, c)) if isinstance(c, tuple) else str(c) for c in t.columns]
            cols = [c for c in t.columns if KEYS.match(c.strip())]
            if cols and len(t) >= 8:
                s = t[cols[0]].astype(str).str.replace(r"\[.*?\]", "", regex=True).str.strip()
                s = s[s.str.len().between(2, 60) & ~s.str.lower().isin(["nan", "total", "company"])]
                if got is None or len(s) > len(got): got = s.drop_duplicates().tolist()
    except Exception as e: err = type(e).__name__
    got = got or []
    for i, nm in enumerate(got[:n], 1):
        rows.append(dict(country=country, index=idx, position_on_page=i, company=nm, source=f"wikipedia:{title}", retrieved=datetime.date.today().isoformat()))
    cov.append(dict(country=country, index=idx, found=len(got), kept=min(len(got), n), target=n, note=err or ("OK" if len(got) >= n else "fewer than target")))
(ROOT/"data/countries").mkdir(parents=True, exist_ok=True); (ROOT/"outputs/countries").mkdir(parents=True, exist_ok=True)
pd.DataFrame(rows).to_csv(ROOT/"data/countries/index_constituents.csv", index=False)
c = pd.DataFrame(cov); c.to_csv(ROOT/"outputs/countries/index_coverage.csv", index=False); print(c.to_string(index=False))
