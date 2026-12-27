"""Composite brandability score: knock-out filters + weighted components.

Learned parts:   brand_fit (Model A for coined/compound names, Model B for
                 dictionary words) - trained on real names.
Research rules:  pronounceability, the 'radio test', length, distinctiveness,
                 sound devices, sound-symbolism fit - weights are priors you can
                 change in DEFAULT_WEIGHTS, not learned values.
"""
import re

import numpy as np
import pandas as pd

from . import RAW
from . import models as M
from .features import nearest_brand

DEFAULT_WEIGHTS = {"brand_fit": 0.30, "pronounce": 0.20, "spell": 0.15, "length": 0.15, "distinct": 0.15,
                   "devices": 0.05, "fit": 0.10, "meaning": 0.10}
FEEL = {"light": -1.0, "neutral": 0.0, "strong": 1.0}
SHAPE = {"sharp": -1.0, "neutral": 0.0, "round": 1.0}


def load_badwords():
    """{word: language} from the LDNOOBW lists (7 languages)."""
    words = {}
    for f in sorted(RAW.glob("badwords_*.txt")):
        lang = f.stem.split("_")[1]
        for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
            w = re.sub(r"[^a-z]", "", line.strip().lower())
            if len(w) >= 3:
                words.setdefault(w, lang)
    return words


def strong_badwords(bad, lexicon_words):
    """English entries (4+ letters) that never occur inside an ordinary English word.

    'fuck' is strong; 'rape' is not (grape), nor 'butt' (button) - avoids the Scunthorpe problem.
    """
    blob = "|" + "|".join(lexicon_words) + "|"
    return {b for b, lang in bad.items() if lang == "en" and len(b) >= 4 and b not in blob}


class Scorer:
    def __init__(self, kit, lex, brand_names, weights=None):
        self.kit = kit
        self.w = dict(DEFAULT_WEIGHTS, **(weights or {}))
        self.ma, self.mb = M.load("model_a"), M.load("model_b")
        self.lexinfo = lex.set_index("word")[["pos", "n_senses", "concreteness", "valence", "arousal", "aoa",
                                              "iconicity", "lexname"]]
        self.brands = sorted(set(brand_names))
        self.brandset = set(self.brands)
        self.bad = load_badwords()
        self.bad_strong = strong_badwords(self.bad, lex.word.astype(str).tolist())
        ref = kit.lex_logprob
        self.lp10, self.lp50 = np.percentile(ref, 10), np.percentile(ref, 50)

    # ---------------------------------------------------------------- components
    def _brand_fit(self, f):
        out = np.zeros(len(f))
        d = f["is_dict"].values == 1
        if d.any():
            need = [c for c in self.lexinfo.columns if c not in f.columns]
            sub = f[d].join(self.lexinfo[need], on="name") if need else f[d].copy()
            sub["pos"] = sub["pos"].fillna("n")
            sub["n_senses"] = sub["n_senses"].fillna(1)
            out[d] = M.predict_b(self.mb, sub)
        if (~d).any():
            out[~d] = M.predict_a(self.ma, f[~d])
        return out

    def components(self, f, feel=None, shape=None, meaning=None, exclude_self=False):
        c = pd.DataFrame(index=f.index)
        isd = f["is_dict"].values == 1
        c["brand_fit"] = self._brand_fit(f)
        q = np.clip((f["phono_lp"] - self.lp10) / (self.lp50 - self.lp10), 0, 1)
        base = (np.where(f["illegal_clusters"] == 0, 1.0, 0.3) * np.clip(1 - 0.3 * f["unseen_trigrams"], 0, 1)
                * np.clip(1 - 0.35 * f["odd_edges"], 0, 1) * np.where(f["max_cons_run"] >= 4, 0.6, 1.0))
        c["pronounce"] = np.where(isd, 1.0, base * (0.5 + 0.5 * q))
        hom = f["homophone_of"].fillna("").astype(str) != ""
        c["spell"] = np.where(isd, 1 - 0.5 * hom, np.clip(1 - 0.15 * f["spell_marks"] - 0.5 * hom, 0, 1))
        chars = f["n_chars"].map(lambda n: 1.0 if 4 <= n <= 7 else {3: .8, 8: .8, 9: .6, 10: .45, 11: .3}.get(n, .15))
        syl = f["n_syll"].map(lambda n: {2: 1.0, 1: .85, 3: .85, 4: .5}.get(n, .2))
        c["length"] = (chars + syl) / 2
        sim, who = nearest_brand(f["name"].tolist(), self.brands, exclude_self=exclude_self)
        c["nearest_brand"], c["nearest_brand_sim"] = who, sim
        d_brand = np.clip((95 - sim) / 25, 0, 1)
        d_form = np.where(isd, np.where(f["zipf"] >= 5.5, 0.6, 1.0), np.clip((f["old20"] - 2.0) / 1.5, 0, 1))
        c["distinct"] = (d_brand + d_form) / 2
        c["devices"] = 0.5 * f["ends_vowel"] + 0.25 * np.maximum(f["rep_syllable"], f["assonance"]) \
            + 0.25 * f["non_initial_stress"]
        w = dict(self.w)
        if feel is not None or shape is not None:
            parts = []
            if feel is not None:
                parts.append(1 - np.abs(np.clip(f["potency"] / 0.5, -1, 1) - feel) / 2)
            if shape is not None:
                parts.append(1 - np.abs(np.clip(f["roundness"] / 0.3, -1, 1) - shape) / 2)
            c["fit"] = np.mean(parts, axis=0)
        else:
            w.pop("fit")
        if meaning is not None:
            c["meaning"] = meaning
        else:
            w.pop("meaning")
        tot = sum(w.values())
        c["score"] = 100 * sum(c[k] * v for k, v in w.items()) / tot
        return c

    def knockouts(self, f, exclude_self=False):
        reasons, notes = [], []
        for r in f.itertuples():
            why, note = [], []
            if r.name in self.bad:
                why.append(f"offensive word ({self.bad[r.name]})")
            elif r.is_dict == 0:
                strong = [b for b in self.bad_strong if b in r.name]
                if strong:
                    why.append(f"contains '{strong[0]}'")
                else:
                    weak = [b for b in self.bad if len(b) >= 4 and b in r.name]
                    if weak:
                        note.append(f"contains '{weak[0]}' (offensive in {self.bad[weak[0]]}) - check")
            if r.name in self.brandset and not exclude_self:
                if r.is_dict == 0:
                    why.append("existing brand name")
                else:
                    note.append("already a company name somewhere - check your trademark class")
            if r.illegal_clusters >= 2 or r.n_syll == 0 or (r.is_dict == 0 and (
                    r.unseen_trigrams >= 3 or r.max_cons_run >= 5)):
                why.append("unpronounceable letter/sound sequence")
            if r.n_chars > 14:
                why.append("too long")
            reasons.append("; ".join(why))
            notes.append(note)
        return reasons, notes

    def score(self, f, feel=None, shape=None, meaning=None, exclude_self=False):
        f = f.reset_index(drop=True).copy()
        for col in ("homophone_of", "spell_issues", "word_in_langs"):
            if col in f:
                f[col] = f[col].fillna("").astype(str)
        c = self.components(f, feel, shape, meaning, exclude_self)
        out = pd.concat([f[["name"]].reset_index(drop=True), c.reset_index(drop=True)], axis=1)
        out["knockout"], notes = self.knockouts(f, exclude_self)
        out.loc[out.knockout != "", "score"] = 0.0
        flags = []
        for r, s, who, nt in zip(f.itertuples(), c["nearest_brand_sim"].values, c["nearest_brand"].values, notes):
            fl = list(nt)
            if 85 <= s < 100:
                fl.append(f"close to existing brand '{who}'")
            if str(r.homophone_of or ""):
                fl.append(f"sounds like '{r.homophone_of}'")
            if str(getattr(r, "word_in_langs", "") or ""):
                fl.append(f"is a word in: {r.word_in_langs}")
            if r.is_dict == 0 and r.spell_marks >= 2:
                fl.append(f"spelling: {r.spell_issues}")
            flags.append("; ".join(fl))
        out["flags"] = flags
        keep = ["n_chars", "n_syll", "is_dict", "phones", "zipf", "old20", "potency", "roundness",
                "unseen_trigrams", "odd_edges"]
        return pd.concat([out, f[keep].reset_index(drop=True)], axis=1)
