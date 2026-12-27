"""The 'normal dictionary': English common words with frequency, part of speech,
semantic category, and psycholinguistic ratings."""
import json
from collections import Counter, defaultdict

import pandas as pd

from . import PROC, RAW

NORM_COLS = ["concreteness", "valence", "arousal", "dominance", "aoa", "iconicity", "humor"]


def _norms():
    """Merge published word ratings into one table keyed by lowercase word."""
    conc = pd.read_csv(RAW / "brysbaert_concreteness.csv")[["Word", "Conc.M"]]
    conc.columns = ["word", "concreteness"]
    war = pd.read_csv(RAW / "warriner_vad.csv")[["Word", "V.Mean.Sum", "A.Mean.Sum", "D.Mean.Sum"]]
    war.columns = ["word", "valence", "arousal", "dominance"]
    aoa = pd.read_csv(RAW / "kuperman_aoa.csv")[["Word", "Rating.Mean"]]
    aoa.columns = ["word", "aoa"]
    icon = pd.read_csv(RAW / "winter_iconicity.csv")[["word", "rating"]]
    icon.columns = ["word", "iconicity"]
    hum = pd.read_csv(RAW / "engelthaler_humor.csv")[["word", "mean"]]
    hum.columns = ["word", "humor"]
    out = None
    for t in (conc, war, aoa, icon, hum):
        t = t.dropna(subset=["word"]).copy()
        t["word"] = t["word"].astype(str).str.lower().str.strip()
        t = t.groupby("word", as_index=False).mean(numeric_only=True)
        out = t if out is None else out.merge(t, on="word", how="outer")
    return out


def build_lexicon(pron, min_len=3, max_len=12):
    """Common (lower-case) WordNet lemmas + wordfreq Zipf frequency + CMU/g2p phones + norms."""
    from nltk.corpus import wordnet as wn
    from wordfreq import zipf_frequency

    rows = []
    for name in sorted(set(wn.all_lemma_names())):  # sorted: same order on every run
        if not name.isalpha() or not (min_len <= len(name) <= max_len):
            continue
        lems = [l for l in wn.lemmas(name) if l.name() == name]  # exact lower-case = common word
        if not lems:
            continue
        posw, lexw = Counter(), Counter()
        for l in lems:
            pos = l.synset().pos()
            pos = "a" if pos in ("a", "s") else pos
            w = l.count() + 1
            posw[pos] += w
            lexw[l.synset().lexname()] += w
        ph, src = pron.phones(name)
        rows.append(dict(word=name, zipf=zipf_frequency(name, "en"), pos=posw.most_common(1)[0][0],
                         lexname=lexw.most_common(1)[0][0], n_senses=len(lems), in_cmu=int(src == "cmu"),
                         phones=" ".join(ph)))
    lex = pd.DataFrame(rows)
    lex = lex.merge(_norms(), on="word", how="left")
    return lex.sort_values(["zipf", "word"], ascending=[False, True]).reset_index(drop=True)


def common_word_set():
    """Fast membership test for 'is this string an ordinary English word'."""
    from nltk.corpus import wordnet as wn

    cache = PROC / "common_words.json"
    if cache.exists():
        return set(json.loads(cache.read_text()))
    s = set()
    for name in wn.all_lemma_names():
        if name.isalpha() and any(l.name() == name for l in wn.lemmas(name)):
            s.add(name)
    cache.write_text(json.dumps(sorted(s)))
    return s


def is_common(word, common, zipf_min=2.0):
    """Dictionary word = common WordNet lemma (or inflection of one) with some real-world frequency."""
    from nltk.corpus import wordnet as wn
    from wordfreq import zipf_frequency

    if word in common or (wn.morphy(word) or "") in common:
        return zipf_frequency(word, "en") >= zipf_min
    return False


def person_names(min_surname_count=1000):
    """US Census 2000 surnames (>= min count bearers) and SSA top-1000 baby names 1880-2008."""
    sur = pd.read_csv(RAW / "surnames_census2000.csv", usecols=["name", "count"])
    sur = set(sur.loc[sur["count"] >= min_surname_count, "name"].astype(str).str.lower())
    first = set(pd.read_csv(RAW / "ssa_babynames.csv", usecols=["name"])["name"].astype(str).str.lower())
    return sur, first


def homophone_index(pron_dict, min_zipf=3.0):
    """Map stress-free pronunciation -> frequent spellings (for the 'radio test')."""
    from wordfreq import zipf_frequency

    from .phon import strip

    idx = defaultdict(set)
    for w, prons in pron_dict.items():
        if not w.isalpha() or zipf_frequency(w, "en") < min_zipf:
            continue
        for ph in prons[:2]:
            idx[" ".join(strip(p) for p in ph)].add(w)
    return idx
