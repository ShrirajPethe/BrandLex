#!/usr/bin/env python3
"""Score names you already have.

Examples
  python score.py kodak zentrix lumora apple
  python score.py --file shortlist.txt --feel strong --out out/shortlist_scored.csv
  (file: one name per line, or a CSV with a 'name' column)
"""
import argparse
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402

from bk import OUT  # noqa: E402
from bk.app import App  # noqa: E402
from bk.score import FEEL, SHAPE  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("names", nargs="*")
    ap.add_argument("--file")
    ap.add_argument("--feel", choices=list(FEEL), default=None)
    ap.add_argument("--shape", choices=list(SHAPE), default=None)
    ap.add_argument("--out", default=str(OUT / "scored.csv"))
    a = ap.parse_args()

    names = list(a.names)
    if a.file:
        p = pathlib.Path(a.file)
        if p.suffix == ".csv":
            names += pd.read_csv(p, keep_default_na=False)["name"].astype(str).tolist()
        else:
            names += [x.strip() for x in p.read_text().splitlines() if x.strip()]
    clean = sorted({re.sub(r"[^a-z]", "", n.lower()) for n in names} - {""})
    if not clean:
        raise SystemExit("give names as arguments or with --file")
    app = App()
    f = app.featurize(clean)
    res = app.scorer.score(f, feel=FEEL[a.feel] if a.feel else None, shape=SHAPE[a.shape] if a.shape else None)
    res = res.sort_values("score", ascending=False)
    res.to_csv(a.out, index=False)
    app.pron.save()
    cols = ["name", "score", "brand_fit", "pronounce", "spell", "length", "distinct", "devices"] + \
        [c for c in ("fit",) if c in res] + ["knockout", "flags"]
    pd.set_option("display.width", 220)
    pd.set_option("display.max_colwidth", 70)
    print(res[cols].round(2).to_string(index=False))
    print(f"\nAll columns (phones, nearest brand, OLD20, ...) in {a.out}")


if __name__ == "__main__":
    main()
