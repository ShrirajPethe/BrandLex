"""Candidate generators. Each returns a DataFrame with columns name, strategy, detail.

Strategies (from the brand-name formation types seen in the real corpora):
  dictionary  - real words: 'arbitrary' (evocative categories) or 'suggestive' (WordNet neighbours of seeds)
  compound    - two short words joined (Dropbox, Coinbase)
  blend       - overlapping clips of two seeds (Pinterest = pin + interest)
  affix       - clipped stem + an ending that real coined names over-use (-ora, -ix, -io ...)
  coined      - new strings from a character model trained on real coined brand names
"""
import re

import numpy as np
import pandas as pd

VOW = set("aeiouy")


def _df(rows, strategy):
    return pd.DataFrame([{"name": n, "strategy": strategy, "detail": d} for n, d in rows])


def wordnet_neighbours(seeds, max_per_seed=120):
    """Words related to the seeds: synonyms, hypernyms, hyponyms, similar-to, derivations."""
    from nltk.corpus import wordnet as wn

    out = {}
    for s in seeds:
        found = []
        for syn in wn.synsets(s)[:6]:
            rel = [syn] + syn.hypernyms() + syn.hyponyms()[:25] + syn.similar_tos() + syn.also_sees() \
                + syn.part_meronyms() + syn.member_holonyms()
            for r in rel:
                for l in r.lemmas():
                    found.append(l.name())
                    found += [d.name() for d in l.derivationally_related_forms()]
        for w in found:
            w = w.lower()
            if w.isalpha() and 3 <= len(w) <= 10 and w not in out:
                out[w] = f"related to '{s}'"
            if len(out) > max_per_seed * len(seeds):
                break
    return out


def dictionary_candidates(lexfeat, seeds=None, evocative=("noun.object", "noun.plant", "noun.animal",
                                                          "verb.motion", "noun.location", "noun.time")):
    """Real words. With seeds: WordNet neighbours (suggestive). Always: evocative categories (arbitrary)."""
    rows = []
    pool = lexfeat[(lexfeat.zipf.between(2.5, 5.5)) & lexfeat.word.str.len().between(3, 10)]
    if seeds:
        nb = wordnet_neighbours(seeds)
        rows += [(w, d) for w, d in nb.items() if w in set(pool.word)]
    arb = pool[pool.lexname.isin(evocative)]
    rows += [(w, f"arbitrary ({lx})") for w, lx in zip(arb.word, arb.lexname)]
    df = _df(rows, "dictionary").drop_duplicates("name")
    return df


def compound_candidates(short_words, rng, n=6000, seeds=None):
    rows = set()
    sw = list(short_words)
    if seeds:
        for s in seeds:
            for w in sw:
                if w != s:
                    rows.add((s + w, f"{s}+{w}"))
                    rows.add((w + s, f"{w}+{s}"))
    else:
        while len(rows) < n:
            a, b = rng.choice(sw, 2, replace=False)
            rows.add((a + b, f"{a}+{b}"))
    return _df([r for r in rows if len(r[0]) <= 12], "compound")


def blend_candidates(seeds):
    """Portmanteaus: shared-letter overlaps and clip+clip joins of seed pairs."""
    rows = set()
    for a in seeds:
        for b in seeds:
            if a == b:
                continue
            for k in range(min(len(a), len(b)) - 1, 1, -1):  # overlap: a ends with b's start
                if a.endswith(b[:k]):
                    rows.add((a + b[k:], f"{a}~{b} (overlap '{b[:k]}')"))
            for i in range(3, len(a) + 1):
                for j in range(1, len(b) - 1):
                    s = a[:i] + b[j:]
                    if 4 <= len(s) <= 10 and (a[i - 1] in VOW) != (b[j] in VOW):
                        rows.add((s, f"{a[:i]}|{b[j:]}"))
    return _df(sorted(rows), "blend")


def brand_endings(letter_lifts, common, min_lift=5.0, min_n=15):
    """Endings real coined names over-use vs ordinary words (from results/letter_lifts.csv)."""
    t = letter_lifts[(letter_lifts.kind != "first letter") & (letter_lifts.lift >= min_lift)
                     & (letter_lifts.brand_n >= min_n)]
    classic = {"ix", "ex", "os", "is", "us", "ax", "ox"}
    return [e for e in t.part if e not in common and re.fullmatch(r"[a-z]{2,3}", e)
            and (e[-1] in "aoiy" or e in classic)]


def affix_candidates(bases, endings):
    """Stem cut at a consonant/vowel boundary of a real word + an over-used brand ending."""
    rows = set()
    for b in bases:
        stems = {b[:k] for k in range(3, min(len(b) - 1, 6) + 1) if (b[k - 1] in VOW) != (b[k] in VOW)}
        for st in stems:
            for e in endings:
                if (st[-1] in VOW) == (e[0] in VOW):  # avoid vowel-vowel / triple-consonant joins
                    continue
                s = st + e
                if 4 <= len(s) <= 10:
                    rows.add((s, f"{st}+-{e}"))
    return _df(sorted(rows), "affix")


def coined_candidates(brand_clm, rng, n=8000, min_len=4, max_len=8):
    rows = set()
    tries = 0
    while len(rows) < n and tries < n * 20:
        tries += 1
        s = brand_clm.sample(rng, min_len=min_len, max_len=max_len)
        if s:
            rows.add((s, "char model of real coined names"))
    return _df(sorted(rows), "coined")
