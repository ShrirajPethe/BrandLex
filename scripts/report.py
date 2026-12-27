#!/usr/bin/env python3
"""Write outputs/run/evaluation.md from files in outputs/run.

Standard library only. Every number is computed from a file that exists; a stage whose
file is absent is reported as not run. Linguistic score, brand resemblance, domain status,
trademark risk and commercial evidence are kept in separate sections. Run manifest.py first
so that sources_manifest.csv and run_summary.json exist.
"""
import argparse
import csv
import json
import statistics
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_csv(path):
    if not path.exists():
        return None
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_json(path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def num_stats(rows, key):
    vals = []
    for r in rows or []:
        try:
            vals.append(float(r.get(key, "")))
        except (TypeError, ValueError):
            pass
    if not vals:
        return None
    return {"n": len(vals), "min": min(vals), "median": statistics.median(vals), "max": max(vals)}


def fmt_stats(s, nd=2):
    if not s:
        return "not available"
    return f"n={s['n']}, min={s['min']:.{nd}f}, median={s['median']:.{nd}f}, max={s['max']:.{nd}f}"


def counter_md(counter, label):
    if not counter:
        return f"No rows with a `{label}` value."
    lines = [f"| {label} | rows |", "|---|---|"]
    lines += [f"| {k or '(blank)'} | {v} |" for k, v in counter.most_common()]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--run-dir", type=Path, default=None)
    a = ap.parse_args()
    root = a.root.resolve()
    run_dir = (a.run_dir or root / "outputs/run").resolve()
    run_dir.mkdir(parents=True, exist_ok=True)

    summary = load_json(run_dir / "run_summary.json") or {}
    gen = load_json(run_dir / "generation_counts.json")
    manifest = read_csv(run_dir / "sources_manifest.csv")
    ranked = read_csv(run_dir / "ranked_pool.csv")
    run_shortlist = read_csv(run_dir / "shortlist.csv")
    domain = read_csv(run_dir / "domain_checks.csv")

    if run_shortlist is not None:
        shortlist, shortlist_src = run_shortlist, "outputs/run/shortlist.csv (this run)"
    else:
        shortlist = read_csv(root / "outputs/shortlist.csv")
        shortlist_src = "outputs/shortlist.csv (precomputed legacy file; NOT produced by this run)"

    has_gen_script = (root / "scripts/generate.py").exists()
    has_rank_script = (root / "scripts/rank.py").exists()
    generated_utc = datetime.now(timezone.utc).isoformat(timespec="seconds")

    L = []
    L.append("# BrandLex evaluation report")
    L.append("")
    L.append(f"Generated UTC: {generated_utc}. Source files: `outputs/run/` (plus the precomputed shortlist where stated).")
    L.append("")
    L.append("Scope: this report describes only files present in this run. A stage with no output file is reported as not run. No metric is estimated or filled in.")
    L.append("")

    L.append("## 1. Run status")
    L.append("")
    L.append("| Stage | Status |")
    L.append("|---|---|")
    L.append(f"| Candidate generation (`scripts/generate.py`) | {'script present; generation_counts.json ' + ('present' if gen else 'absent') if has_gen_script else 'NOT RUN: script not in kit'} |")
    L.append(f"| Ranking (`scripts/rank.py`) | {'script present; ranked_pool.csv ' + ('present' if (run_dir / 'ranked_pool.csv').exists() else 'absent') if has_rank_script else 'NOT RUN: script not in kit'} |")
    L.append(f"| Shortlist | {'present in outputs/run' if run_shortlist is not None else 'absent in outputs/run; ' + ('precomputed file used for reference below' if shortlist else 'no shortlist available')} |")
    L.append(f"| Bounded RDAP (.com) | {'domain_checks.csv present (' + str(len(domain)) + ' rows)' if domain is not None else 'not run in this output directory'} |")
    L.append(f"| Run manifest | {'present' if manifest is not None else 'absent'} |")
    missing = summary.get("expected_run_files_missing")
    if missing is not None:
        L.append("")
        L.append(f"Expected run files not present at manifest time: {', '.join(missing) if missing else 'none'}.")
    L.append("")

    L.append("## 2. Candidate counts (generation and filtering)")
    L.append("")
    if gen:
        counts = summary.get("generation_counts") or {}
        L.append("| Count | Value |")
        L.append("|---|---|")
        for key in ["attempted", "deduped", "filtered", "scored", "published"]:
            v = counts.get(key)
            L.append(f"| {key} | {v if v is not None else 'not reported'} |")
    else:
        L.append("Not measured. `outputs/run/generation_counts.json` is absent, so attempted, deduplicated, filtered, scored and published counts are not reported.")
    L.append("")
    if ranked is not None:
        L.append(f"Ranked pool rows in `outputs/run/ranked_pool.csv`: {len(ranked)}.")
        L.append("")

    L.append("## 3. Linguistic score (heuristic; separate from the others)")
    L.append("")
    L.append(f"Source: {shortlist_src}.")
    L.append("")
    if shortlist:
        L.append(f"- heuristic_score: {fmt_stats(num_stats(shortlist, 'heuristic_score'))}")
        L.append(f"- Family mix in this file:")
        L.append("")
        L.append(counter_md(Counter(r.get("family", "") for r in shortlist), "family"))
        L.append("")
        L.append("The score is a fixed-weight heuristic from the legacy brandkit exports. It is not validated against human ratings, not a sale or resale prediction and not a brandability guarantee.")
    else:
        L.append("Not available: no shortlist file.")
    L.append("")

    L.append("## 4. Existing-brand resemblance (collision proxy only)")
    L.append("")
    if shortlist:
        L.append(f"- nearest_brand_sim: {fmt_stats(num_stats(shortlist, 'nearest_brand_sim'), 1)}")
        L.append("- The shortlist excludes rows at or above the configured `max_nearest_brand_similarity` (88) before scoring. A higher value means closer to an existing brand in the legacy export.")
        L.append("- This is a similarity proxy. It is not a trademark search, clearance or legal opinion.")
    else:
        L.append("Not available: no shortlist file.")
    L.append("")

    L.append("## 5. Domain status (separate; RDAP .com only)")
    L.append("")
    if domain is not None:
        L.append(f"RDAP rows: {len(domain)}.")
        L.append("")
        L.append(counter_md(Counter(r.get("rdap_status", "") for r in domain), "rdap_status"))
        L.append("")
        L.append("- `registered`: an RDAP domain record was returned.")
        L.append("- `no_rdap_record`: HTTP 404 from the RDAP endpoint. This is not 'available'; it may be a missing record, a zone gap or an endpoint limitation.")
        L.append("- `unknown_*` and `unsupported_tld` rows are unresolved, not available.")
        L.append(f"- registrar_status values: {dict(Counter(r.get('registrar_status', '') for r in domain))}.")
        L.append(f"- Rate-limit or access stops (403/429/503) are not bypassed. A stop is recorded in the run log when it occurs.")
    else:
        L.append("Not run. No `domain_checks.csv` exists in `outputs/run`. Every domain status is unchecked; no availability is claimed.")
    L.append("")

    L.append("## 6. Trademark risk (separate; not screened)")
    L.append("")
    if shortlist:
        L.append(counter_md(Counter(r.get("trademark_status", "") for r in shortlist), "trademark_status"))
        L.append("")
    L.append("No trademark screen was performed. Trademark flags are class- and jurisdiction-specific and require a qualified search. No name in this report is cleared for use.")
    L.append("")

    L.append("## 7. Commercial evidence (separate; none)")
    L.append("")
    if shortlist:
        L.append(counter_md(Counter(r.get("commercial_status", "") for r in shortlist), "commercial_status"))
        L.append("")
    L.append("No commercial evidence was collected. No resale value, sale probability or market demand is estimated.")
    L.append("")

    L.append("## 8. Sources")
    L.append("")
    if manifest is not None:
        reg = [r for r in manifest if r.get("source") != "local_file"]
        loc = [r for r in manifest if r.get("source") == "local_file"]
        L.append(f"`outputs/run/sources_manifest.csv`: {len(reg)} registry entries (not retrieved by this run) and {len(loc)} local files (hashed).")
        L.append("")
        L.append(counter_md(Counter(r.get("retrieval_status", "").split(";")[0] for r in reg), "registry retrieval_status"))
    else:
        L.append("Not available: manifest.py has not been run.")
    L.append("")

    L.append("## 9. Limitations")
    L.append("")
    L.append("- Candidate generation is unmeasured unless `generation_counts.json` exists in this run.")
    if not has_gen_script or not has_rank_script:
        missing_scripts = [s for s, ok in [("scripts/generate.py", has_gen_script), ("scripts/rank.py", has_rank_script)] if not ok]
        L.append(f"- Not in this kit: {', '.join(missing_scripts)}. The 200,000-attempt generation and ranking stages cannot run from this kit as supplied.")
    L.append("- Heuristic scores are fixed-weight and unvalidated. No human preference data, held-out evaluation or calibration exists in this run.")
    L.append("- RDAP results (if any) are .com only and bounded to the first rows of the input. No registrar, premium-price or renewal data is captured.")
    L.append("- No trademark, legal, commercial or sale evidence is produced.")
    L.append("- Registry datasets are listed with license notes but were not retrieved or verified by this run.")
    L.append("")

    out = run_dir / "evaluation.md"
    out.write_text("\n".join(L), encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
