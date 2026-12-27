#!/usr/bin/env python3
"""Download every public dataset the pipeline uses into data/raw/.

All sources are public files (mostly raw GitHub). Nothing here is synthetic.
Check each source's licence before redistributing the files commercially.

Usage:  python fetch_data.py            # download whatever is missing
        python fetch_data.py --force    # re-download everything
"""
import pathlib
import sys
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
GH = "https://raw.githubusercontent.com"
LDN = f"{GH}/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words/master"
NLTK = f"{GH}/nltk/nltk_data/gh-pages/packages"

SOURCES = {
    # --- brand / company name corpora (positives) ---------------------------
    "simple-icons.json": f"{GH}/simple-icons/simple-icons/16.41.0/data/simple-icons.json",
    "yc_all.json": f"{GH}/yc-oss/api/main/companies/all.json",
    "sp500.csv": f"{GH}/datasets/s-and-p-500-companies/main/data/constituents.csv",
    "fortune500_2019.csv": f"{GH}/cmusam/fortune500/master/csv/fortune500-2019.csv",
    "us_nasdaq.json": f"{GH}/rreichel3/US-Stock-Symbols/main/nasdaq/nasdaq_full_tickers.json",
    "us_nyse.json": f"{GH}/rreichel3/US-Stock-Symbols/main/nyse/nyse_full_tickers.json",
    "us_amex.json": f"{GH}/rreichel3/US-Stock-Symbols/main/amex/amex_full_tickers.json",
    # --- person names (to flag eponymous names) -----------------------------
    "surnames_census2000.csv": f"{GH}/fivethirtyeight/data/master/most-common-name/surnames.csv",
    "ssa_babynames.csv": f"{GH}/hadley/data-baby-names/master/baby-names.csv",
    # --- psycholinguistic word norms ----------------------------------------
    "warriner_vad.csv": f"{GH}/JULIELab/XANEW/master/Ratings_Warriner_et_al.csv",
    "brysbaert_concreteness.csv": f"{GH}/bodowinter/iconicity_ratings/main/additional_data/brysbaert_2014_concreteness.csv",
    "kuperman_aoa.csv": f"{GH}/bodowinter/iconicity_ratings/main/additional_data/kuperman_2012_AOA.csv",
    "winter_iconicity.csv": f"{GH}/bodowinter/iconicity_ratings/main/ratings/iconicity_ratings_cleaned.csv",
    "engelthaler_humor.csv": f"{GH}/bodowinter/iconicity_ratings/main/additional_data/engelthaler_hills_2018_humor.csv",
    # --- screening lists (offensive words in 7 languages) --------------------
    **{f"badwords_{l}.txt": f"{LDN}/{l}" for l in ["en", "es", "pt", "fr", "de", "it", "hi"]},
    # --- NLTK data (WordNet lexicon, CMU dict + tagger needed by g2p_en) ----
    "nltk_data/corpora/wordnet.zip": f"{NLTK}/corpora/wordnet.zip",
    "nltk_data/corpora/cmudict.zip": f"{NLTK}/corpora/cmudict.zip",
    "nltk_data/taggers/averaged_perceptron_tagger.zip": f"{NLTK}/taggers/averaged_perceptron_tagger.zip",
}


def main(force: bool = False) -> int:
    RAW.mkdir(parents=True, exist_ok=True)
    failed = []
    for name, url in SOURCES.items():
        dest = RAW / name
        if dest.exists() and dest.stat().st_size > 0 and not force:
            print(f"  have  {name}")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            with urllib.request.urlopen(url, timeout=120) as r:
                data = r.read()
            dest.write_bytes(data)
            print(f"  got   {name}  ({len(data):,} bytes)")
        except Exception as e:  # keep going; report at the end
            failed.append((name, str(e)))
            print(f"  FAIL  {name}: {e}")
    if failed:
        print(f"\n{len(failed)} download(s) failed - rerun, or fetch them by hand into {RAW}")
        return 1
    print(f"\nAll {len(SOURCES)} files present in {RAW}")
    return 0


if __name__ == "__main__":
    sys.exit(main(force="--force" in sys.argv))
