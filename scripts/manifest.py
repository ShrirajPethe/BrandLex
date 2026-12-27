#!/usr/bin/env python3
"""Write the run manifest: outputs/run/sources_manifest.csv and outputs/run/run_summary.json.

Standard library only. Local project files are hashed. Registry datasets are listed as
registry entries only (no local copy is verified), so they are never marked as retrieved.
Generation counts come only from outputs/run/generation_counts.json; a missing count is
written as null, never estimated.
"""
import argparse
import csv
import hashlib
import json
import platform
import sys
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL_GLOBS = [
    "inputs/*", "research/*.md", "research/*.csv", "research/originals/*",
    "config/*.json", "scripts/*.py", "legacy/chatgpt/*.py",
    "legacy/brandkit/out/*.csv", "legacy/brandkit/models/*.json",
    "legacy/brandkit/results/*.csv", "legacy/brandkit/results/*.json",
    "outputs/*.csv", "outputs/*.json",
]
EXPECTED_RUN_FILES = ["generation_counts.json", "ranked_pool.csv", "shortlist.csv",
                      "top_100.csv", "top_30.csv", "domain_checks.csv"]
PACKAGES = ["pandas", "numpy", "nbformat", "pyarrow"]
MANIFEST_FIELDS = ["source", "url", "path", "size_bytes", "sha256", "license_note", "retrieval_status"]
GEN_ALIASES = {
    "attempted": ["attempted"],
    "deduped": ["deduped", "deduplicated"],
    "filtered": ["filtered"],
    "scored": ["scored"],
    "published": ["published"],
}


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def load_json(path):
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def registry_rows(root):
    path = root / "research/DATASET_REGISTRY.csv"
    if not path.exists():
        return []
    rows = []
    for r in read_csv(path):
        rows.append(dict(
            source=r.get("dataset", ""),
            url=r.get("url", ""),
            path="",
            size_bytes="",
            sha256="",
            license_note=r.get("access_or_license_note", ""),
            retrieval_status=f"registry_entry_only; no local copy verified; registry status: {r.get('status', '')}",
        ))
    return rows


def local_rows(root):
    seen, rows = set(), []
    for pattern in LOCAL_GLOBS:
        for path in sorted(root.glob(pattern)):
            if not path.is_file() or path in seen:
                continue
            seen.add(path)
            rel = path.relative_to(root).as_posix()
            rows.append(dict(
                source="local_file",
                url="",
                path=rel,
                size_bytes=path.stat().st_size,
                sha256=sha256(path),
                license_note="project file; upstream terms per DATASET_REGISTRY.csv where derived",
                retrieval_status="present_local",
            ))
    return rows


def run_csv_counts(run_dir):
    counts = {}
    for p in sorted(run_dir.glob("*.csv")):
        if p.name == "sources_manifest.csv":
            continue
        counts[p.name] = len(read_csv(p))
    return counts


def rdap_counts(run_dir):
    path = run_dir / "domain_checks.csv"
    if not path.exists():
        return None
    rows = read_csv(path)
    counts = {}
    for r in rows:
        counts[r.get("rdap_status", "")] = counts.get(r.get("rdap_status", ""), 0) + 1
    return {"rows": len(rows), "status_counts": counts,
            "note": "no_rdap_record = HTTP 404 from RDAP, not 'available'"}


def package_version(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None


def generation_counts(gen):
    out = {}
    for key, aliases in GEN_ALIASES.items():
        value = None
        if gen:
            for alias in aliases:
                if gen.get(alias) is not None:
                    value = gen[alias]
                    break
        out[key] = value
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=ROOT, help="Kit root (default: this kit)")
    ap.add_argument("--run-dir", type=Path, default=None, help="Run output dir (default: <root>/outputs/run)")
    a = ap.parse_args()
    root = a.root.resolve()
    run_dir = (a.run_dir or root / "outputs/run").resolve()
    run_dir.mkdir(parents=True, exist_ok=True)

    reg = registry_rows(root)
    loc = local_rows(root)
    rows = reg + loc
    manifest_path = run_dir / "sources_manifest.csv"
    with manifest_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=MANIFEST_FIELDS)
        w.writeheader()
        w.writerows(rows)

    gen = load_json(run_dir / "generation_counts.json")
    cfg = load_json(root / "config/discovery.json") or {}
    seed = (gen or {}).get("seed", cfg.get("seed"))
    summary = {
        "generated_utc": utc_now(),
        "run_dir": "outputs/run",
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": {p: package_version(p) for p in PACKAGES},
        "seed": seed,
        "seed_source": "generation_counts.json" if gen and "seed" in gen else "config/discovery.json",
        "generation_counts_file_present": gen is not None,
        "generation_counts": generation_counts(gen),
        "output_row_counts": run_csv_counts(run_dir),
        "rdap": rdap_counts(run_dir),
        "sources_manifest_rows": {"registry_entries": len(reg), "local_files": len(loc)},
        "expected_run_files_missing": [f for f in EXPECTED_RUN_FILES if not (run_dir / f).exists()],
        "null_meaning": "null means the producing stage did not write the value; it is not estimated",
    }
    summary_path = run_dir / "run_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"wrote {manifest_path} ({len(rows)} rows)")
    print(f"wrote {summary_path}")
    print("missing run files:", summary["expected_run_files_missing"])


if __name__ == "__main__":
    main()
