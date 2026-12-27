"""Shared loading for the command-line tools (generate.py, score.py)."""
import warnings

import pandas as pd

from . import OUT, PROC, RESULTS, read_table
from .features import FeatureKit
from .lexicon import common_word_set, homophone_index, is_common
from .phon import Pronouncer
from .score import Scorer

warnings.filterwarnings("ignore")


class App:
    def __init__(self, weights=None):
        need = [PROC / "lexicon.csv", PROC / "features_lexicon.csv", PROC / "features_brands.csv"]
        missing = [str(p) for p in need if not p.exists()]
        if missing:
            raise SystemExit("Missing built data - run `python run_all.py` first:\n  " + "\n  ".join(missing))
        self.lex = read_table(PROC / "lexicon.csv")
        self.lexfeat = read_table(PROC / "features_lexicon.csv")
        self.brands = read_table(PROC / "features_brands.csv")
        self.pron = Pronouncer()
        self.common = common_word_set()
        self.is_common = lambda w: is_common(w, self.common)
        self.kit = FeatureKit(self.pron, self.lex, self.is_common, homophone_index(self.pron.cmu))
        self.scorer = Scorer(self.kit, self.lex, self.brands.name.tolist(), weights)
        bw = OUT / "brandable_words.csv"
        self.brandable_words = read_table(bw) if bw.exists() else None
        ll = RESULTS / "letter_lifts.csv"
        self.letter_lifts = pd.read_csv(ll, keep_default_na=False) if ll.exists() else None

    def featurize(self, names):
        names = [n.lower() for n in names]
        return self.kit.featurize(names, is_dict=[int(self.is_common(n)) for n in names])
