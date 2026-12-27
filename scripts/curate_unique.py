#!/usr/bin/env python3
"""Curate a distinctive, brand-shaped shortlist from the brand-vs-dictionary analysis.

Every filter below comes from a measured difference in outputs/analysis (real brand words vs
length/frequency-matched dictionary words) -- see analysis_report.md. It is a heuristic shortlist,
NOT availability, trademark clearance or commercial value. Domain/trademark status stay unchecked.
"""
import re
from pathlib import Path
import numpy as np, pandas as pd
from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "outputs/analysis"
u = pd.read_csv(A / "unique_candidates_all.csv", keep_default_na=False, na_values=[""])
n0 = len(u)
steps = [("eligible unique dictionary words (analysis)", n0)]


def keep(mask, label):
    global u
    u = u[mask].copy()
    steps.append((label, len(u)))


# 1. shape: brand dictionary words are short (median 6 letters, 2 syllables)
keep(u.n_chars.between(4, 7) & u.n_syll.between(1, 3), "4-7 letters, 1-3 syllables")
# 2. frequency band: known but not utterly generic
keep(u.zipf.between(2.8, 4.6), "word frequency Zipf 2.8-4.6")
# 3. brands lean noun/verb (adjectives and adverbs under-represented)
keep(u.pos.isin(["n", "v"]), "noun or verb")
# 4. derived forms (affix/suffix etymologies) are 1.3-1.6 log2 under-represented among brands
et = u.w_etym_kinds.fillna("")
keep(~et.str.contains(r"\baffix\b|\bsuffix\b|\bprefix\b") & ~u.word.str.contains(r"(?:ing|ed|er|ers|est|ly|ness|ment|ions?|ful|less|ish|ity|ous|s)$"),
     "not a derived/inflected form")
# 5. tone: brands skew positive (valence) and concrete; require not-known-negative, prefer known-positive
keep(u.valence.isna() | (u.valence >= 5.0), "valence not negative (>=5.0 where known)")
# 6. collision proxy: not too close to a known brand in the corpus
keep(u.nearest_brand_sim <= 80, "nearest-brand similarity <= 80")
# 7. avoid places/people/cultural-term pitfalls we can detect from the lexicon categories
# semantic categories over-represented among real brands after length/frequency matching (log2 lift >= 0.3, n >= 20)
good_lex = {"noun.object", "verb.creation", "noun.time", "noun.animal", "verb.motion", "noun.plant", "noun.cognition",
            "verb.change", "noun.communication", "noun.artifact"}
keep(u.lexname.isin(good_lex), "semantic categories brands favour (object/animal/plant/motion/creation/time/cognition/...)")

r = lambda s: s.rank(pct=True)
u["distinctiveness"] = r(100 - u.nearest_brand_sim)
u["brand_shape_score"] = u.brand_likeness  # logistic membership model, group-CV AUC ~0.86 on dictionary words
u["imagery"] = (r(u.concreteness.fillna(u.concreteness.median())) * 0.5 + r(u.valence.fillna(u.valence.median())) * 0.5)
u["curation_score"] = (100 * (0.40 * r(u.brand_shape_score) + 0.25 * u.imagery + 0.20 * u.distinctiveness + 0.15 * r(u.profile_rarity))).round(2)
u = u.sort_values("curation_score", ascending=False).reset_index(drop=True)

# diversify: no near-variants (edit distance <=1 or shared 5-letter prefix), per-letter and per-lexname caps
sel, firsts, lex, ends = [], {}, {}, {}
for _, row in u.iterrows():
    w = row.word
    if firsts.get(w[0], 0) >= 14 or lex.get(row.lexname, 0) >= 40 or ends.get(w[-2:], 0) >= 6:
        continue
    if any(fuzz.ratio(w, s) >= 80 or (len(w) >= 5 and w[:5] == s[:5]) for s in sel):
        continue
    sel.append(w); firsts[w[0]] = firsts.get(w[0], 0) + 1; lex[row.lexname] = lex.get(row.lexname, 0) + 1; ends[w[-2:]] = ends.get(w[-2:], 0) + 1
    if len(sel) >= 300:
        break
out = u[u.word.isin(sel)].copy()
steps.append(("diversified shortlist (letter/category/ending caps, no near-variants)", len(out)))
out["origin"] = out.w_first_hop_family.fillna("")
out["etymology_note"] = out.w_etymology_text.fillna("").str.slice(0, 160)
cols = ["word", "curation_score", "brand_shape_score", "distinctiveness", "nearest_brand", "nearest_brand_sim", "pos", "lexname",
        "zipf", "n_chars", "n_syll", "concreteness", "valence", "origin", "etymology_note", "domain_status", "trademark_status"]
out = out[cols].reset_index(drop=True)
out.insert(0, "rank", out.index + 1)
out.to_csv(A / "unique_curated_300.csv", index=False)
pd.DataFrame(steps, columns=["step", "remaining"]).to_csv(A / "curation_funnel.csv", index=False)
print(pd.DataFrame(steps, columns=["step", "remaining"]).to_string(index=False))
print(out[["rank", "word", "curation_score", "nearest_brand", "nearest_brand_sim", "pos", "origin"]].head(40).to_string(index=False))
