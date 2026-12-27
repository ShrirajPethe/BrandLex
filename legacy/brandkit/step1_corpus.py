#!/usr/bin/env python3
"""Step 1: build the dictionary lexicon and the real brand-name table.

Writes data/processed/lexicon.csv and data/processed/brand_names.csv
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from bk import PROC  # noqa: E402
from bk.brands import build_brand_table
from bk.lexicon import build_lexicon, common_word_set, is_common, person_names
from bk.phon import Pronouncer


def main():
    t = time.time()
    pron = Pronouncer()
    lex = build_lexicon(pron)
    lex.to_csv(PROC / "lexicon.csv", index=False)
    print(f"lexicon: {len(lex):,} common English words ({(lex.zipf >= 2.5).sum():,} with Zipf >= 2.5)")

    common = common_word_set()
    sur, first = person_names()
    brands = build_brand_table(lambda w: is_common(w, common), sur, first)
    brands.to_csv(PROC / "brand_names.csv", index=False)
    print(f"brand rows: {len(brands):,}")
    print(brands.groupby(["source", "name_type"]).size().unstack(fill_value=0))
    pron.save()
    print(f"done in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
