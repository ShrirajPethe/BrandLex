#!/usr/bin/env python3
"""Check whether name.<tld> is registered, using public RDAP (the registry lookup that replaced WHOIS).

Run this on your own computer (it needs normal internet access).
  python check_domains.py out/candidates.csv --top 50 --tlds com ai in

Result per domain:  registered | likely available (no RDAP record) | unknown (HTTP code / error)
A missing RDAP record is a strong hint, not a guarantee: confirm at a registrar before relying on it.
Note this says nothing about trademarks - search your trademark office (e.g. USPTO, IP India) separately.
"""
import argparse
import csv
import json
import pathlib
import time
import urllib.error
import urllib.request

ENDPOINTS = {"com": "https://rdap.verisign.com/com/v1/domain/{d}",
             "net": "https://rdap.verisign.com/net/v1/domain/{d}"}
FALLBACK = "https://rdap.org/domain/{d}"  # bootstrap service that redirects to the right registry


def rdap_status(domain, tld, timeout=20):
    url = ENDPOINTS.get(tld, FALLBACK).format(d=domain)
    req = urllib.request.Request(url, headers={"Accept": "application/rdap+json", "User-Agent": "brandkit/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read().decode("utf-8", "ignore"))
            return "registered", data.get("ldhName", domain)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return "likely available (no RDAP record)", ""
        return f"unknown (HTTP {e.code})", ""
    except Exception as e:  # network error, timeout, unsupported TLD
        return f"unknown ({type(e).__name__})", ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("csv_file", help="CSV with a 'name' column (e.g. output of generate.py)")
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--tlds", nargs="*", default=["com"])
    ap.add_argument("--delay", type=float, default=1.0, help="seconds between lookups (be polite)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()

    rows = list(csv.DictReader(open(a.csv_file, newline="", encoding="utf-8")))
    rows = [r for r in rows if not r.get("knockout")][: a.top]
    out = []
    for r in rows:
        for tld in a.tlds:
            dom = f"{r['name']}.{tld}"
            status, _ = rdap_status(dom, tld)
            out.append({"name": r["name"], "domain": dom, "status": status, "score": r.get("score", "")})
            print(f"{dom:28s} {status}")
            time.sleep(a.delay)
    dest = a.out or str(pathlib.Path(a.csv_file).with_name(pathlib.Path(a.csv_file).stem + "_domains.csv"))
    with open(dest, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["name", "domain", "status", "score"])
        w.writeheader()
        w.writerows(out)
    print(f"\nSaved {dest}")


if __name__ == "__main__":
    main()
