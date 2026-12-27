"""brandkit: research-backed scoring and generation of brandable names."""
import os
import pathlib

ROOT = pathlib.Path(os.environ.get("BRANDKIT_HOME", pathlib.Path(__file__).resolve().parent.parent))
RAW = ROOT / "data" / "raw"
PROC = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
MODELS = ROOT / "models"
OUT = ROOT / "out"
for _p in (PROC, RESULTS, MODELS, OUT):
    _p.mkdir(parents=True, exist_ok=True)

# Use the NLTK data fetched by fetch_data.py (WordNet, CMUdict, tagger).
try:
    import nltk

    nltk.data.path.insert(0, str(RAW / "nltk_data"))
except ImportError:  # pragma: no cover
    pass


def read_table(path):
    """Read a CSV keeping real words such as 'nan', 'null' or 'none' as text."""
    import pandas as pd

    return pd.read_csv(path, keep_default_na=False, na_values=[""])
