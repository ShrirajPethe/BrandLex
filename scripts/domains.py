#!/usr/bin/env python3
"""Bounded, opt-in RDAP queries. No purchases; absence is not availability."""
import argparse,csv,json,time,urllib.request,urllib.error
from pathlib import Path
from datetime import datetime, timezone
ROOT=Path(__file__).resolve().parents[1]
def get(url):
    req=urllib.request.Request(url,headers={"Accept":"application/rdap+json, application/json","User-Agent":"BrandLex-research/1.0"})
    with urllib.request.urlopen(req,timeout=15) as response: return json.load(response)
def now(): return datetime.now(timezone.utc).isoformat()
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,default=ROOT/"outputs/shortlist.csv")
    p.add_argument("--out",type=Path,default=ROOT/"outputs/domain_checks.csv")
    p.add_argument("--top",type=int,default=25)
    p.add_argument("--tlds",nargs="+",default=["com"])
    p.add_argument("--delay",type=float,default=2)
    a=p.parse_args()
    if a.top<1 or a.top>250 or a.delay<1: p.error("Top must be 1–250 and delay >=1s")
    try:
        service=get("https://data.iana.org/rdap/dns.json")["services"]
        mapping={t.lower():next((u for u in urls if u.startswith("https://")),None) for ts,urls in service for t in ts}
    except Exception as exc: raise SystemExit(f"RDAP bootstrap unavailable: {exc}; leave statuses unchecked.")
    with a.input.open(newline="",encoding="utf-8-sig") as f: rows=list(csv.DictReader(f))[:a.top]
    fields=["name","domain","rdap_status","http_code","checked_at_utc","endpoint","detail","registrar_status","trademark_status"]
    a.out.parent.mkdir(parents=True,exist_ok=True)
    seen=set()
    if a.out.exists():
        with a.out.open(newline="",encoding="utf-8") as f:
            seen={r["domain"] for r in csv.DictReader(f) if r["rdap_status"] in {"registered","no_rdap_record"}}
    new=not a.out.exists() or a.out.stat().st_size==0
    stopped=False
    with a.out.open("a",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields)
        if new: writer.writeheader()
        for r in rows:
            for tld in a.tlds:
                dom=r["name"]+"."+tld.lower().lstrip(".")
                if dom in seen: continue
                base=mapping.get(tld.lower().lstrip(".")); url=base.rstrip("/")+"/domain/"+dom if base else ""
                code=""; detail=""; status="unsupported_tld"
                if url:
                    try:
                        body=get(url); code=200
                        status="registered" if body.get("objectClassName")=="domain" and str(body.get("ldhName","")).lower()==dom.lower() else "unknown_response"
                    except urllib.error.HTTPError as e:
                        code=e.code; status="no_rdap_record" if code==404 else "unknown_http"
                        if code in {403,429,503}: stopped=True
                    except Exception as e: status="unknown_error"; detail=type(e).__name__
                writer.writerow(dict(name=r["name"],domain=dom,rdap_status=status,http_code=code,checked_at_utc=now(),endpoint=url,detail=detail,registrar_status="unchecked",trademark_status="unchecked"))
                f.flush(); print(dom,status,flush=True)
                if stopped: raise SystemExit("Stopped on access/rate-limit response. Do not bypass; resume later if permitted.")
                if url: time.sleep(a.delay)
if __name__=="__main__": main()
