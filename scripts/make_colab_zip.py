#!/usr/bin/env python3
"""Zip the BrandLex kit for upload to Colab.

Excludes outputs/run (run results), __pycache__ and .ipynb_checkpoints. Entries sit under
BrandLex_Colab_Kit/ so the notebook's extraction step finds CLAUDE.md at the expected path.
Standard library only. Default output is one folder above the kit.
"""
import argparse
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT.parent / "BrandLex_Colab_Kit_upload.zip"
EXCLUDE_DIR_NAMES = {"__pycache__", ".ipynb_checkpoints"}


def kit_files(root, out):
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root)
        if any(part in EXCLUDE_DIR_NAMES for part in rel.parts):
            continue
        if rel.parts[:2] == ("outputs", "run"):
            continue
        if rel.parts[0] == "data" or rel.parts[:4] in (("legacy", "brandkit", "data", "raw"), ("legacy", "brandkit", "data", "processed")):
            continue  # re-downloaded / restored from Drive on Colab; Wiktionary dump is 3.4 GB
        if p.resolve() == out:
            continue
        yield p, rel


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args()
    out = a.out.resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    prefix = ROOT.name
    count = 0
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p, rel in kit_files(ROOT, out):
            z.write(p, arcname=f"{prefix}/{rel.as_posix()}")
            count += 1
    with zipfile.ZipFile(out) as z:
        bad = z.testzip()
        names = z.namelist()
    if bad is not None:
        raise SystemExit(f"Corrupt member in {out}: {bad}")
    if not any(n == f"{prefix}/CLAUDE.md" for n in names):
        raise SystemExit("CLAUDE.md missing from archive")
    print(f"wrote {out}: {count} files, {out.stat().st_size / 1e6:.2f} MB, integrity OK")


if __name__ == "__main__":
    main()
