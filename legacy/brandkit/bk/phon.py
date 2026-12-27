"""Pronunciation lookup, English phonotactics, and sound-level features.

Pronunciations come from the CMU Pronouncing Dictionary (human transcriptions);
strings it does not contain (most coined names) go through the g2p_en neural
grapheme-to-phoneme model. Phones are ARPAbet; vowels carry stress digits.
"""
import json
import math
import re
import warnings
from collections import Counter

from . import PROC

VOWELS = {"AA", "AE", "AH", "AO", "AW", "AY", "EH", "ER", "EY", "IH", "IY", "OW", "OY", "UH", "UW"}
STOPS = {"P", "B", "T", "D", "K", "G"}
FRICATIVES = {"F", "V", "TH", "DH", "S", "Z", "SH", "ZH", "HH", "CH", "JH"}  # affricates counted here
NASALS = {"M", "N", "NG"}
LIQUIDS = {"L", "R"}
GLIDES = {"W", "Y"}
SONORANTS = NASALS | LIQUIDS | GLIDES
VOICED_OBS = {"B", "D", "G", "V", "DH", "Z", "ZH", "JH"}
VOICELESS_OBS = {"P", "T", "K", "F", "TH", "S", "SH", "CH", "HH"}
VOICELESS_STOPS = {"P", "T", "K"}
VOICED_STOPS = {"B", "D", "G"}
# Place of articulation, front (lips) -> back (velum), as used for the in-out effect.
PLACE = {**{p: 1 for p in ["P", "B", "M", "F", "V"]},
         **{p: 2 for p in ["T", "D", "N", "S", "Z", "TH", "DH", "L", "R", "SH", "ZH", "CH", "JH"]},
         **{p: 3 for p in ["K", "G", "NG"]}}
FRONT_V = {"IY", "IH", "EY", "EH", "AE"}
BACK_V = {"UW", "UH", "OW", "AO", "AA", "AW"}
ROUNDED_V = {"UW", "UH", "OW", "AO", "OY"}
FRONT_UNROUNDED_V = {"IY", "IH", "EY"}


def strip(p):
    return re.sub(r"\d", "", p)


class Pronouncer:
    """CMUdict first, g2p_en for everything else (results cached on disk)."""

    def __init__(self, cache_path=PROC / "g2p_cache.json"):
        import cmudict

        self.cmu = cmudict.dict()
        self.cache_path = cache_path
        self.cache = json.loads(cache_path.read_text()) if cache_path.exists() else {}
        self._g2p = None
        self._dirty = False

    def _model(self):
        if self._g2p is None:
            warnings.filterwarnings("ignore", category=SyntaxWarning)
            from g2p_en import G2p

            self._g2p = G2p()
        return self._g2p

    def phones(self, word):
        w = word.lower()
        if w in self.cmu:
            return self.cmu[w][0], "cmu"
        if w not in self.cache:
            self.cache[w] = [p for p in self._model().predict(w) if p.strip()]
            self._dirty = True
        return self.cache[w], "g2p"

    def save(self):
        if self._dirty:
            self.cache_path.write_text(json.dumps(self.cache))
            self._dirty = False


class Phonotactics:
    """English phonotactics learned from dictionary pronunciations.

    * biphone log-probability (a smoothed bigram model over phones, with word
      boundaries) - a standard 'wordlikeness' measure in the spirit of
      Vitevitch & Luce (2004)
    * legal onset / coda clusters (clusters seen at the start / end of at
      least `min_count` English words) - used to count unpronounceable clusters
    """

    def __init__(self, prons, min_count=3, k=0.01):
        self.k = k
        self.big, self.ctx = Counter(), Counter()
        on, co = Counter(), Counter()
        inv = set()
        for ph in prons:
            ph = [strip(p) for p in ph]
            inv.update(ph)
            seq = ["#"] + ph + ["#"]
            for a, b in zip(seq, seq[1:]):
                self.big[a, b] += 1
                self.ctx[a] += 1
            vi = [i for i, p in enumerate(ph) if p in VOWELS]
            if vi:
                on[tuple(ph[: vi[0]])] += 1
                co[tuple(ph[vi[-1] + 1:])] += 1
        self.V = len(inv) + 1
        self.onsets = {c for c, n in on.items() if n >= min_count} | {()}
        self.codas = {c for c, n in co.items() if n >= min_count} | {()}

    def logprob(self, ph):
        seq = ["#"] + [strip(p) for p in ph] + ["#"]
        lp = 0.0
        for a, b in zip(seq, seq[1:]):
            lp += math.log((self.big.get((a, b), 0) + self.k) / (self.ctx.get(a, 0) + self.k * self.V))
        return lp / (len(seq) - 1)

    def illegal_clusters(self, ph):
        p = [strip(x) for x in ph]
        vi = [i for i, x in enumerate(p) if x in VOWELS]
        if not vi:
            return 2
        bad = int(tuple(p[: vi[0]]) not in self.onsets) + int(tuple(p[vi[-1] + 1:]) not in self.codas)
        for a, b in zip(vi, vi[1:]):
            cl = tuple(p[a + 1: b])
            if cl and not any(cl[:s] in self.codas and cl[s:] in self.onsets for s in range(len(cl) + 1)):
                bad += 1
        return bad


def sound_features(ph):
    """Sound-level features of one pronunciation (list of ARPAbet phones)."""
    raw = list(ph)
    p = [strip(x) for x in raw]
    vi = [i for i, x in enumerate(p) if x in VOWELS]
    vows = [p[i] for i in vi]
    cons = [x for x in p if x not in VOWELS]
    nv, nc = len(vi), len(cons)
    f = {"n_phones": len(p), "n_syll": nv}
    sp = 0
    for k, i in enumerate(vi):
        if raw[i].endswith("1"):
            sp = k
            break
    f["non_initial_stress"] = int(nv >= 2 and sp >= 1)
    f["ends_vowel"] = int(bool(p) and p[-1] in VOWELS)
    first = p[0] if p else ""
    f["starts_vowel"] = int(first in VOWELS)
    f["initial_plosive"] = int(first in STOPS)
    f["initial_k_sound"] = int(first == "K")
    f["initial_fricative"] = int(first in FRICATIVES)
    f["initial_sonorant"] = int(first in SONORANTS)
    d = max(nc, 1)
    f["share_plosive"] = sum(x in STOPS for x in cons) / d
    f["share_fricative"] = sum(x in FRICATIVES for x in cons) / d
    f["share_sonorant"] = sum(x in SONORANTS for x in cons) / d
    obs = [x for x in cons if x in VOICED_OBS or x in VOICELESS_OBS]
    f["share_voiced_obs"] = sum(x in VOICED_OBS for x in obs) / max(len(obs), 1)
    f["frontness"] = (sum(v in FRONT_V for v in vows) - sum(v in BACK_V for v in vows)) / max(nv, 1)
    f["share_rounded_v"] = sum(v in ROUNDED_V for v in vows) / max(nv, 1)
    # In-out effect (Topolinski et al. 2014): consonant places wandering front -> back.
    places = [PLACE[x] for x in cons if x in PLACE]
    ins = sum(1 for a, b in zip(places, places[1:]) if b > a)
    outs = sum(1 for a, b in zip(places, places[1:]) if b < a)
    f["io_index"] = (ins - outs) / (ins + outs) if ins + outs else 0.0
    f["inward"] = int(len(places) >= 2 and places[-1] > places[0])
    f["outward"] = int(len(places) >= 2 and places[-1] < places[0])
    # Sound repetition (Argo, Popa & Smith 2010).
    f["rep_index"] = 1 - len(set(p)) / len(p) if p else 0.0
    f["assonance"] = int(any(c >= 2 for c in Counter(vows).values()))
    chunks, start = [], 0
    for i in vi:
        chunks.append(tuple(p[start: i + 1]))
        start = i + 1
    f["rep_syllable"] = int(len(chunks) != len(set(chunks)))
    # Sound-symbolism composites (heuristic, from Klink 2000; Lowrey & Shrum 2007;
    # Motoki et al.: front vowels / fricatives / voiceless = small, light, fast;
    # back vowels / stops / voiced = big, heavy, strong).  Range about -1..1.
    f["potency"] = ((-f["frontness"]) + (f["share_plosive"] - f["share_fricative"])
                    + (2 * f["share_voiced_obs"] - 1 if obs else 0)) / 3
    # Bouba/kiki roundness: sonorants, voiced stops, rounded vowels vs voiceless stops, front unrounded vowels.
    n = max(len(p), 1)
    f["roundness"] = (sum(x in SONORANTS or x in VOICED_STOPS for x in cons) + sum(v in ROUNDED_V for v in vows)
                      - sum(x in VOICELESS_STOPS for x in cons) - sum(v in FRONT_UNROUNDED_V for v in vows)) / n
    # Linguistic femininity count (Pogacar et al. 2021): 3+ syllables, non-initial stress, ends in a vowel.
    f["fem_count"] = int(nv >= 3) + f["non_initial_stress"] + f["ends_vowel"]
    return f
