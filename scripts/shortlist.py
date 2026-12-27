#!/usr/bin/env python3
"""Build a source-traceable, diversified heuristic shortlist from brandkit scored exports.
Standard library only. Not a calibrated model, trademark search or registration check.
"""
import argparse, csv, json, math, re
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "legacy/brandkit/out"

def read_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)

def number(row, key, default=None):
    try:
        x = float(row.get(key, ""))
        return x if math.isfinite(x) else default
    except (TypeError, ValueError):
        return default

def truth(x):
    return str(x).strip().lower() in {"1", "1.0", "true", "yes"}

def write(path, rows, fields=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config", type=Path, default=ROOT/"config/discovery.json")
    p.add_argument("--extra", nargs="*", type=Path, default=[], help="Additional brandkit generate.py CSV exports, with its score components")
    p.add_argument("--out", type=Path, default=ROOT/"outputs")
    p.add_argument("--top", type=int)
    a=p.parse_args()
    cfg=json.loads(a.config.read_text()); limit=a.top or cfg["shortlist_size"]
    if limit < 1: p.error("--top must be positive")
    counts=Counter(); best={}; provenance=defaultdict(set)
    for path in [BASE/"brandable_words.csv", BASE/"brandable_coined.csv", *a.extra]:
        for row in read_rows(path):
            counts["input_rows"]+=1
            n=row.get("name","").lower().strip()
            if not re.fullmatch(r"[a-z]+", n):
                counts["invalid"]+=1; continue
            if not cfg["min_letters"] <= len(n) <= cfg["max_letters"]:
                counts["length"]+=1; continue
            if row.get("knockout","").strip():
                counts["legacy_knockout"]+=1; continue
            syll=number(row,"n_syll")
            if syll is None or not cfg["min_syllables"]<=syll<=cfg["max_syllables"]:
                counts["syllables_or_missing"]+=1; continue
            if cfg["exclude_known_dictionary_brand"] and truth(row.get("used_by_real_company","")):
                counts["known_dictionary_brand"]+=1; continue
            near=number(row,"nearest_brand_sim")
            if near is None or near>=cfg["max_nearest_brand_similarity"]:
                counts["similarity_or_missing"]+=1; continue
            components={k:number(row,k) for k in ["brand_fit","pronounce","spell","length","distinct","devices"]}
            if any(v is None or not 0<=v<=1 for v in components.values()):
                counts["invalid_components"]+=1; continue
            if components["pronounce"]<.5 or components["spell"]<.5:
                counts["fluency_filter"]+=1; continue
            family="dictionary" if truth(row.get("is_dict","")) else row.get("strategy","coined")
            if family not in {"dictionary","coined","affix","blend","compound"}: family="other"
            # Uniform re-score; do not compare brief-adapted legacy composite weights.
            weights={"brand_fit":.30,"pronounce":.20,"spell":.15,"length":.15,"distinct":.15,"devices":.05}
            score=100*sum(components[k]*w for k,w in weights.items())
            record=dict(row,name=n,family=family,heuristic_score=round(score,5),source_file=path.name,
                        domain_status="unchecked",trademark_status="unchecked",commercial_status="unvalidated")
            provenance[n].add(path.name)
            old=best.get(n)
            if old is None or score>old["heuristic_score"]: best[n]=record
    pool=sorted(best.values(),key=lambda r:(-r["heuristic_score"],r["name"]))
    for r in pool: r["source_files"]=";".join(sorted(provenance[r["name"]]))
    for i,r in enumerate(pool,1): r["pool_rank"]=i
    grouped=defaultdict(list)
    for r in pool: grouped[r["family"]].append(r)
    selected=[]; names=set(); prefix=Counter(); suffix=Counter()
    # Cap identical coined endings or prefixes to avoid shallow variants crowding the list.
    def take(r, cap=True):
        n=r["name"]; is_coin=r["family"]!="dictionary"
        if n in names: return False
        if cap and is_coin and (prefix[n[:3]]>=max(3,limit//75) or suffix[n[-3:]]>=max(3,limit//75)): return False
        selected.append(r); names.add(n)
        if is_coin: prefix[n[:3]]+=1; suffix[n[-3:]]+=1
        return True
    for family, fraction in cfg["per_family_fraction"].items():
        n=0
        for r in grouped[family]:
            if n>=int(limit*fraction): break
            n+=take(r)
    for cap in (True,False):
        for r in pool:
            if len(selected)>=limit: break
            take(r,cap)
    selected.sort(key=lambda r:r["pool_rank"])
    for i,r in enumerate(selected,1): r["shortlist_rank"]=i
    columns=["shortlist_rank","name","family","heuristic_score","pool_rank","brand_fit","pronounce","spell","length","distinct","devices","n_chars","n_syll","phones","zipf","concreteness","valence","lexname","nearest_brand","nearest_brand_sim","flags","detail","source_file","source_files","domain_status","trademark_status","commercial_status"]
    write(a.out/"ranked_pool.csv",pool)
    write(a.out/"shortlist.csv",selected,columns)
    for family,rows in grouped.items(): write(a.out/f"top_{family}.csv",rows[:min(500,limit)])
    audit={"input_counts":dict(counts),"unique_eligible":len(pool),"shortlist_count":len(selected),
           "eligible_families":dict(Counter(r["family"] for r in pool)),
           "shortlist_families":dict(Counter(r["family"] for r in selected)),
           "source_status":"supplied precomputed brandkit exports plus any explicit --extra files",
           "score_type":"fixed-weight heuristic; not human preference, sale probability or clearance",
           "config":cfg}
    (a.out/"run_summary.json").write_text(json.dumps(audit,indent=2),encoding="utf-8")
    print(json.dumps(audit,indent=2))
if __name__=="__main__": main()
