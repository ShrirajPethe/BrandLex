#!/usr/bin/env python3
"""Step 3: validate the scorer on real names, then build the general 'brandable dictionary'.

Outputs: results/validation.json
         out/brandable_words.csv   - every ordinary English word, scored as a brand name
         out/brandable_coined.csv  - new coined / affixed / compound names, scored
"""
import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import roc_auc_score  # noqa: E402
from sklearn.model_selection import StratifiedKFold  # noqa: E402

from bk import OUT, PROC, RESULTS, read_table  # noqa: E402
from bk import gen as G  # noqa: E402
from bk import models as M  # noqa: E402
from bk.features import CharLM, FeatureKit  # noqa: E402
from bk.lexicon import common_word_set, homophone_index, is_common  # noqa: E402
from bk.phon import Pronouncer  # noqa: E402
from bk.score import Scorer  # noqa: E402

T0 = time.time()


def log(m):
    print(f"[{time.time() - T0:6.0f}s] {m}", flush=True)


def oof_model_a(pos, neg, lex_words, seed=11):
    data = pd.concat([pos.assign(y=1), neg.assign(y=0)], ignore_index=True)
    y = data.y.values
    p = np.zeros(len(data))
    feats = [f for f in M.FEATS_A if f != "end_lift"]
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=seed).split(data, y):
        tab = M.ending_table(data.iloc[tr].loc[y[tr] == 1, "name"], lex_words)
        Xtr = np.column_stack([data.iloc[tr][feats].values, M.end_lift(data.iloc[tr].name, tab)]).astype(float)
        Xte = np.column_stack([data.iloc[te][feats].values, M.end_lift(data.iloc[te].name, tab)]).astype(float)
        lr, mu, sd = M._fit(Xtr, y[tr])
        p[te] = lr.predict_proba((Xte - mu) / sd)[:, 1]
    return data, p


def oof_model_b(L, seed=11):
    d = L.reset_index(drop=True)
    y = d.y.values
    p = np.zeros(len(d))
    for tr, te in StratifiedKFold(5, shuffle=True, random_state=seed).split(d, y):
        tab = M.lexname_table(d.iloc[tr])
        trd = M.prep_b(d.iloc[tr], tab).dropna(subset=M.NORMS_B)
        lr, mu, sd = M._fit(trd[M.FEATS_B].astype(float).values, trd.y.values)
        ted = M.prep_b(d.iloc[te], tab)
        for c in M.NORMS_B:
            ted[c] = ted[c].fillna(trd[c].mean())
        p[te] = lr.predict_proba((ted[M.FEATS_B].astype(float).values - mu) / sd)[:, 1]
    return p


def auc_table(df, y, cols):
    return {c: float(roc_auc_score(y, df[c].astype(float))) for c in cols}


def main():
    lex = read_table(PROC / "lexicon.csv")
    L = read_table(PROC / "features_lexicon.csv")
    B = read_table(PROC / "features_brands.csv")
    C = read_table(PROC / "features_control.csv")
    J = read_table(PROC / "features_control_joins.csv")
    pron = Pronouncer()
    common = common_word_set()
    kit = FeatureKit(pron, lex, lambda w: is_common(w, common), homophone_index(pron.cmu))
    sc = Scorer(kit, lex, B.name.tolist())
    log("resources ready")

    # ------------------------------------------------------------ validation A: coined + compound
    pos = B[B.name_type.isin(["coined", "compound"])]
    neg = pd.concat([C, J], ignore_index=True)
    data, oof = oof_model_a(pos, neg, L[L.is_brand == 0].word.tolist())
    comp = sc.components(data, exclude_self=True)
    comp["brand_fit"] = oof
    w = {k: v for k, v in sc.w.items() if k in comp}
    comp["score"] = 100 * sum(comp[k] * v for k, v in w.items()) / sum(w.values())
    cols = ["brand_fit", "pronounce", "spell", "length", "distinct", "devices", "score"]
    val = {"coined_vs_control": auc_table(comp, data.y.values, cols),
           "coined_vs_control_n": [int(data.y.sum()), int((1 - data.y).sum())]}
    top = comp.assign(y=data.y.values, name=data.name.values).sort_values("score", ascending=False)
    val["coined_top10pct_share_real"] = float(top.head(len(top) // 10).y.mean())
    val["coined_base_share_real"] = float(data.y.mean())
    log(f"validation A: {val['coined_vs_control']}")

    # ------------------------------------------------------------ validation B: dictionary words
    dict_keys = set(B.loc[B.name_type == "dictionary", "name"])
    Lv = L.merge(lex[["word"] + [c for c in ["pos", "n_senses"] if c not in L.columns]], on="word", how="left") \
        if "pos" not in L.columns else L.copy()
    Lv["y"] = Lv.word.isin(dict_keys).astype(int)
    pb = oof_model_b(Lv)
    fl = Lv.assign(name=Lv.word, is_dict=1, homophone_of=Lv.homophone_of.fillna(""))
    compb = sc.components(fl, exclude_self=True)
    compb["brand_fit"] = pb
    w = {k: v for k, v in sc.w.items() if k in compb}
    compb["score"] = 100 * sum(compb[k] * v for k, v in w.items()) / sum(w.values())
    val["dictionary_brand_vs_other"] = auc_table(compb, Lv.y.values, ["brand_fit", "spell", "length", "distinct",
                                                                       "devices", "score"])
    val["dictionary_n"] = [int(Lv.y.sum()), int(len(Lv))]
    (RESULTS / "validation.json").write_text(json.dumps(val, indent=1))
    log(f"validation B: {val['dictionary_brand_vs_other']}")

    # ------------------------------------------------------------ brandable dictionary: real words
    words = L[L.zipf.between(2.5, 5.5) & L.word.str.len().between(3, 10)].copy()
    words["name"] = words.word
    words["is_dict"] = 1
    sw = sc.score(words)
    sw = sw.merge(lex[["word", "pos", "lexname", "concreteness", "valence"]], left_on="name", right_on="word",
                  how="left").drop(columns=["word"])
    sw["used_by_real_company"] = sw.name.isin(dict_keys).astype(int)
    sw.sort_values("score", ascending=False).to_csv(OUT / "brandable_words.csv", index=False)
    log(f"scored {len(sw):,} dictionary words")

    # ------------------------------------------------------------ brandable dictionary: new names
    rng = np.random.default_rng(23)
    known = set(lex.word) | set(B.name)
    brand_clm = CharLM(B.loc[B.name_type == "coined", "name"].tolist(), order=3)
    ok = sw[(sw.knockout == "") & (sw.used_by_real_company == 0)]
    best_short = ok[ok.name.str.len().between(3, 6) & (ok.n_syll <= 2)] \
        .sort_values("score", ascending=False).name.head(150).tolist()
    evocative = ["noun.object", "noun.plant", "noun.animal", "verb.motion", "noun.phenomenon", "noun.location"]
    stems = ok[ok.name.str.len().between(4, 7) & ok.lexname.isin(evocative)] \
        .sort_values("score", ascending=False).name.head(120).tolist()
    lifts = pd.read_csv(RESULTS / "letter_lifts.csv", keep_default_na=False)
    endings = G.brand_endings(lifts, common)
    cands = pd.concat([
        G.coined_candidates(brand_clm, rng, n=8000),
        G.affix_candidates(stems, endings),
    ], ignore_index=True).drop_duplicates("name")  # compounds/blends need seeds: see generate.py
    cands = cands[~cands.name.isin(known) & cands.name.str.fullmatch(r"[a-z]{4,12}")]
    log(f"{len(cands):,} new candidates ({len(endings)} data-driven endings: {', '.join(endings[:20])} ...)")
    fc = kit.featurize(cands.name.tolist(), is_dict=[0] * len(cands))
    scd = sc.score(fc).merge(cands, on="name", how="left")
    scd.sort_values("score", ascending=False).to_csv(OUT / "brandable_coined.csv", index=False)
    meta = {"endings_used": endings, "n_candidates": int(len(scd)),
            "by_strategy": scd.strategy.value_counts().to_dict(),
            "knocked_out": int((scd.knockout != "").sum())}
    (RESULTS / "dictionary_build.json").write_text(json.dumps(meta, indent=1))
    pron.save()
    log("done")


if __name__ == "__main__":
    main()
