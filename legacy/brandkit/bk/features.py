"""Turn any list of strings into the feature table the analysis and scorer use."""
import math
import re
from collections import Counter, defaultdict

import numpy as np
import pandas as pd

from .phon import Phonotactics, sound_features, strip

OTHER_LANGS = ["es", "pt", "fr", "de", "it", "nl", "tr", "id", "pl", "sv"]

SPELL_RULES = [
    ("ph", r"ph", "ph sounds like f"),
    ("ck_q", r"ck|q", "k sound spelled ck/q"),
    ("x", r"x", "x can be ks/gz/z"),
    ("soft_c", r"c(?=[eiy])", "soft c sounds like s"),
    ("dropped_vowel", r"[^aeiouy]r$|[^aeiouyr]l$", "dropped vowel ending, e.g. Flickr"),
    ("y_vowel", r"(?<=.)y(?=[^aeiou])", "y used as a vowel"),
    ("vowel_digraph", r"ee|ea|ie|ei|oo|ou|ai|ay|ey|oa|ue|ui|eu", "vowel pair with several spellings"),
    ("double", r"(.)\1", "double letter"),
]


class CharLM:
    """Character n-gram model with add-k smoothing (scoring) and sampling (generation)."""

    def __init__(self, words, order=3, k=0.05):
        self.o, self.k = order, k
        self.tab = defaultdict(Counter)
        for w in words:
            s = "^" * (order - 1) + w + "$"
            for i in range(order - 1, len(s)):
                self.tab[s[i - order + 1: i]][s[i]] += 1
        self._cum = {}

    def logprob(self, w):
        s = "^" * (self.o - 1) + w + "$"
        lp = 0.0
        for i in range(self.o - 1, len(s)):
            c = self.tab.get(s[i - self.o + 1: i])
            tot = sum(c.values()) if c else 0
            lp += math.log(((c[s[i]] if c else 0) + self.k) / (tot + self.k * 27))
        return lp / (len(s) - self.o + 1)

    def sample(self, rng, min_len=4, max_len=9, tries=50):
        for _ in range(tries):
            ctx, out = "^" * (self.o - 1), ""
            while len(out) <= max_len:
                if ctx not in self._cum:
                    c = self.tab[ctx]
                    keys = list(c)
                    self._cum[ctx] = (keys, np.cumsum([c[x] for x in keys], dtype=float))
                keys, cum = self._cum[ctx]
                ch = keys[int(np.searchsorted(cum, rng.random() * cum[-1], side="right"))]
                if ch == "$":
                    break
                out += ch
                ctx = (ctx + ch)[-(self.o - 1):]
            if min_len <= len(out) <= max_len:
                return out
        return None


def edge_clusters(w):
    """Consonant letters before the first vowel and after the last one (y counts as a vowel after position 0)."""
    start = re.match(r"(?:[^aeiou][^aeiouy]*)?", w).group(0)
    end = re.search(r"[^aeiouy]*$", w).group(0)
    return start, end


def trigrams(w):
    s = "^" + w + "$"
    return [s[i: i + 3] for i in range(len(s) - 2)]


def spelling_features(w):
    n = len(w)
    f = {"n_chars": n,
         "vowel_letter_ratio": sum(c in "aeiou" for c in w) / n,
         "max_cons_run": max((len(r) for r in re.findall(r"[^aeiouy]+", w)), default=0),
         "rare_letters": sum(c in "jkqvxz" for c in w),
         "letter_k": int("k" in w), "letter_z": int("z" in w), "letter_x": int("x" in w),
         "initial_letter_k": int(w[0] == "k"),
         "double_letter": int(bool(re.search(r"(.)\1", w))),
         "ends_a": int(w[-1] == "a"), "ends_o": int(w[-1] == "o"), "ends_iy": int(w[-1] in "iy")}
    marks = [label for _, rx, label in SPELL_RULES if re.search(rx, w)]
    f["spell_marks"] = len(marks)
    return f, marks


def old20(queries, lexicon, chunk=1500):
    """OLD20 (Yarkoni, Balota & Yap 2008): mean Levenshtein distance to the 20 nearest words."""
    from rapidfuzz.distance import Levenshtein
    from rapidfuzz.process import cdist

    lexset = set(lexicon)
    out = np.zeros(len(queries))
    for i in range(0, len(queries), chunk):
        q = queries[i: i + chunk]
        d = cdist(q, lexicon, scorer=Levenshtein.distance, dtype=np.uint8, workers=-1)
        part = np.partition(d, 21, axis=1)[:, :21].astype(float)
        part.sort(axis=1)
        for j, w in enumerate(q):
            row = part[j, 1:21] if w in lexset else part[j, :20]  # drop the word itself
            out[i + j] = row.mean()
    return out


def nearest_brand(queries, brands, chunk=2000, exclude_self=False):
    """Highest normalised similarity (0-100) to any existing brand name, and which one.

    exclude_self=True ignores an exact match (used when scoring real brand names
    for validation, so a name is compared with the *other* brands).
    """
    from rapidfuzz import fuzz
    from rapidfuzz.process import cdist

    best = np.zeros(len(queries))
    who = [""] * len(queries)
    for i in range(0, len(queries), chunk):
        q = queries[i: i + chunk]
        s = cdist(q, brands, scorer=fuzz.ratio, dtype=np.uint8, workers=-1)
        for j, w in enumerate(q):
            row = s[j]
            k = int(row.argmax())
            if exclude_self and brands[k] == w:
                row = row.copy()
                row[k] = 0
                k = int(row.argmax())
            best[i + j], who[i + j] = float(row[k]), brands[k]
    return best, who


class FeatureKit:
    """Everything needed to featurise strings, built once from the lexicon."""

    def __init__(self, pron, lex, common_fn, hom_index):
        base = lex[(lex.zipf >= 2.5) & (lex.in_cmu == 1)]
        self.pron = pron
        self.phono = Phonotactics([p.split() for p in base.phones])
        self.clm = CharLM(base.word.tolist(), order=3)
        self.lex_words = base.word.tolist()
        self.common_fn = common_fn
        self.hom = hom_index
        self.lex_logprob = np.array([self.phono.logprob(p.split()) for p in base.phones])
        self.lex_charlp = np.array([self.clm.logprob(w) for w in self.lex_words])
        # letter trigrams (with word-edge markers) that occur in ordinary English words
        self.tri = {t for w in lex.word.astype(str) for t in trigrams(w)}
        # consonant-letter clusters seen at the start / end of ordinary English words
        self.onsets = {edge_clusters(w)[0] for w in lex.word.astype(str)}
        self.codas = {edge_clusters(w)[1] for w in lex.word.astype(str)}

    def featurize(self, words, is_dict=None, with_old20=True, langs=True):
        from wordfreq import zipf_frequency

        rows = []
        for i, w in enumerate(words):
            w = w.lower()
            ph, src = self.pron.phones(w)
            f = {"name": w, "phones": " ".join(ph), "phone_src": src}
            sf, marks = spelling_features(w)
            f.update(sf)
            f.update(sound_features(ph))
            f["phono_lp"] = self.phono.logprob(ph)
            f["char_lp"] = self.clm.logprob(w)
            f["illegal_clusters"] = self.phono.illegal_clusters(ph)
            f["unseen_trigrams"] = sum(t not in self.tri for t in trigrams(w))
            on, co = edge_clusters(w)
            f["odd_edges"] = int(on not in self.onsets) + int(co not in self.codas)
            f["zipf"] = zipf_frequency(w, "en")
            f["is_dict"] = int(self.common_fn(w)) if is_dict is None else int(is_dict[i])
            key = " ".join(strip(p) for p in ph)
            hom = sorted(x for x in self.hom.get(key, ()) if x != w)
            f["homophone_of"] = ",".join(hom[:3])
            f["spell_issues"] = "; ".join(marks)
            if langs:
                other = [l for l in OTHER_LANGS if zipf_frequency(w, l) >= 3.0]
                f["word_in_langs"] = ",".join(other)
            rows.append(f)
        df = pd.DataFrame(rows)
        if with_old20 and len(df):
            df["old20"] = old20(df["name"].tolist(), self.lex_words)
        self.pron.save()
        return df
