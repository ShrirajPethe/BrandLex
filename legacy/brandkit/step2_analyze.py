#!/usr/bin/env python3
"""Step 2: featurise real names, test the published claims, train the two models.

Inputs : data/processed/lexicon.csv, data/processed/brand_names.csv, data/raw/*
Outputs: results/*.csv, results/summary.json, models/model_a.json, models/model_b.json,
         data/processed/features_*.csv
"""
import json
import pathlib
import re
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from wordfreq import zipf_frequency  # noqa: E402

from bk import PROC, RAW, RESULTS, read_table  # noqa: E402
from bk import models as M  # noqa: E402
from bk.brands import build_brand_table  # noqa: E402
from bk.features import FeatureKit  # noqa: E402
from bk.lexicon import common_word_set, homophone_index, is_common, person_names  # noqa: E402
from bk.phon import Pronouncer  # noqa: E402
from bk.stats import compare, logit_table  # noqa: E402

LABELS = {
    "n_chars": "Letters", "n_syll": "Syllables", "initial_plosive": "Starts with a plosive (p b t d k g)",
    "initial_k_sound": "Starts with a /k/ sound", "initial_letter_k": "Starts with the letter K",
    "starts_vowel": "Starts with a vowel sound", "ends_vowel": "Ends in a vowel sound",
    "non_initial_stress": "Stress falls after the 1st syllable", "fem_count": "Feminine-feature count (0-3)",
    "rep_syllable": "Repeats a syllable", "assonance": "Repeats a vowel sound",
    "inward": "Consonants move lips -> throat (inward)", "outward": "Consonants move throat -> lips (outward)",
    "frontness": "Vowel frontness (-1 back .. +1 front)", "share_plosive": "Share of consonants that are plosives",
    "share_sonorant": "Share of consonants that are m n l r w y", "rare_letters": "Count of j k q v x z",
    "letter_k": "Contains K", "letter_z": "Contains Z", "letter_x": "Contains X",
    "double_letter": "Has a double letter", "vowel_letter_ratio": "Share of letters that are vowels",
    "max_cons_run": "Longest consonant-letter run", "phono_lp": "Sound-sequence probability (English)",
    "char_lp": "Letter-sequence probability (English)", "illegal_clusters": "Clusters English never uses",
    "old20": "Distance from nearest 20 words (OLD20)", "potency": "Potency (big/heavy sounds)",
    "roundness": "Roundness (bouba vs kiki)", "spell_marks": "Spelling-ambiguity markers",
}
FEATS_CMP = list(LABELS)
WORDLIKE = ["dictionary", "compound", "person_name", "coined"]


def log(msg, t0=[time.time()]):
    print(f"[{time.time() - t0[0]:6.0f}s] {msg}", flush=True)


def main():
    lex = read_table(PROC / "lexicon.csv")
    brands = read_table(PROC / "brand_names.csv")
    brands[["token", "key", "core"]] = brands[["token", "key", "core"]].fillna("")
    pron = Pronouncer()
    common = common_word_set()
    cfn = lambda w: is_common(w, common)  # noqa: E731
    kit = FeatureKit(pron, lex, cfn, homophone_index(pron.cmu))
    log("resources ready")

    # ------------------------------------------------------------------ A1 composition
    comp = pd.crosstab(brands.source, brands.name_type)
    comp.loc["ALL (rows)"] = comp.sum()
    uniq = brands[brands.token != ""].drop_duplicates("key")
    comp.to_csv(RESULTS / "composition_counts.csv")
    (comp.div(comp.sum(1), axis=0) * 100).round(1).to_csv(RESULTS / "composition_pct.csv")

    # ------------------------------------------------------------------ feature tables
    bt = brands[(brands.token != "") & brands.name_type.isin(WORDLIKE)].copy()
    bt = bt[bt.key.str.fullmatch(r"[a-z]{3,12}")]
    srcs = bt.groupby("key").source.agg(lambda s: ",".join(sorted(set(s))))
    tok = bt.drop_duplicates("key").set_index("key").sort_index()
    tok["sources"] = srcs
    brand_keys = set(tok.index)

    L = lex[(lex.zipf >= 2.5) & (lex.in_cmu == 1) & lex.word.str.len().between(3, 12)].copy()
    fl = kit.featurize(L.word.tolist(), is_dict=[1] * len(L), langs=False)
    L = L.merge(fl.drop(columns=["phones", "zipf", "is_dict"]), left_on="word", right_on="name")
    L["is_brand"] = L.word.isin(brand_keys).astype(int)
    log(f"lexicon featurised: {len(L):,}")

    fb = kit.featurize(tok.index.tolist(), is_dict=(tok.name_type == "dictionary").astype(int).tolist())
    B = fb.merge(tok[["name_type", "sources", "core"]], left_on="name", right_index=True)
    log(f"brand tokens featurised: {len(B):,}")

    # English-like control strings: character model trained on ordinary words,
    # length-matched to the coined brand names (2 per name); plus random two-word joins.
    rng = np.random.default_rng(5)
    known = set(lex.word) | brand_keys  # membership only; sampling order below is fixed
    coined_len = B.loc[B.name_type == "coined", "n_chars"].values
    ctrl = []
    seen = set()
    for n in rng.permutation(np.repeat(coined_len, 2)):
        for _ in range(60):
            s = kit.clm.sample(rng, min_len=int(n), max_len=int(n), tries=40)
            if s and s not in known and s not in seen and zipf_frequency(s, "en") == 0:
                seen.add(s)
                ctrl.append(s)
                break
    short = np.sort(L.loc[(L.zipf >= 3.5) & L.word.str.len().between(3, 7), "word"].values)
    joins = set()
    n_comp = int((B.name_type == "compound").sum())
    while len(joins) < n_comp:
        a, b = rng.choice(short, 2, replace=False)
        if len(a + b) <= 12 and a + b not in known:
            joins.add(a + b)
    C = kit.featurize(ctrl, is_dict=[0] * len(ctrl), langs=False)
    J = kit.featurize(sorted(joins), is_dict=[0] * len(joins), langs=False)
    log(f"controls featurised: {len(C):,} strings, {len(J):,} joins")

    L.to_csv(PROC / "features_lexicon.csv", index=False)
    B.to_csv(PROC / "features_brands.csv", index=False)
    C.to_csv(PROC / "features_control.csv", index=False)
    J.to_csv(PROC / "features_control_joins.csv", index=False)

    # ------------------------------------------------------------------ A2 comparisons
    groups = {"lex": L[L.is_brand == 0], "brand": B, "coined": B[B.name_type == "coined"],
              "dictbrand": B[B.name_type == "dictionary"], "compound": B[B.name_type == "compound"],
              "control": C}
    cmp_ = compare(groups, FEATS_CMP, [("brand", "lex"), ("coined", "lex"), ("coined", "control"),
                                       ("dictbrand", "lex")], LABELS)
    cmp_.to_csv(RESULTS / "compare_features.csv", index=False)
    log("comparisons done")

    # multivariable: real brand names vs ordinary words, controlling for each other
    mv = pd.concat([B.assign(y=1), groups["lex"].assign(y=0)], ignore_index=True)
    mv_x = ["n_chars", "n_syll", "initial_plosive", "ends_vowel", "non_initial_stress", "rep_syllable",
            "inward", "frontness", "rare_letters", "double_letter", "old20", "phono_lp"]
    mvt = logit_table(mv, "y", mv_x)
    mvt["label"] = mvt.predictor.map(LABELS)
    mvt.to_csv(RESULTS / "brand_vs_word_logit.csv", index=False)

    # first letters and endings: lift in coined+compound brand names vs ordinary words
    nd = B[B.name_type.isin(["coined", "compound"])].name
    lw = groups["lex"].word
    rows = []
    for k, kind in ((1, "first letter"), (2, "last 2 letters"), (3, "last 3 letters")):
        pick = (lambda s: s[:1]) if k == 1 else (lambda s, k=k: s[-k:])
        cb, cl = nd.map(pick).value_counts(), lw.map(pick).value_counts()
        for e, c in cb.items():
            if c >= 15:
                rows.append({"kind": kind, "part": e, "brand_n": int(c), "brand_pct": 100 * c / len(nd),
                             "word_pct": 100 * cl.get(e, 0) / len(lw),
                             "lift": (c / len(nd)) / ((cl.get(e, 0) + 1) / len(lw))})
    pd.DataFrame(rows).sort_values(["kind", "lift"], ascending=[True, False]).to_csv(
        RESULTS / "letter_lifts.csv", index=False)

    # ------------------------------------------------------------------ A4 which dictionary words become brands
    dict_keys = set(B.loc[B.name_type == "dictionary", "name"])
    L["y"] = L.word.isin(dict_keys).astype(int)
    aucB, nB, posB = M.train_model_b(L)
    Lb = M.prep_b(L, M.lexname_table(L)).dropna(subset=M.NORMS_B)
    xb = ["zipf", "n_syll", "concreteness", "valence", "arousal", "aoa", "iconicity", "pos_v", "pos_a", "pos_r",
          "initial_plosive", "ends_vowel", "rare_letters"]
    orb = logit_table(Lb, "y", xb)
    orb.to_csv(RESULTS / "dictword_logit.csv", index=False)
    base = L.y.mean()
    lexn = L.groupby("lexname").agg(n=("y", "size"), brand_n=("y", "sum"))
    lexn["rate_pct"] = 100 * lexn.brand_n / lexn.n
    lexn["lift"] = lexn.rate_pct / (100 * base)
    lexn = lexn[lexn.n >= 150].sort_values("lift", ascending=False)
    sur, first = person_names()
    notname = L[(L.y == 1) & ~L.word.isin(sur | first)]
    ex = notname.sort_values("zipf", ascending=False).groupby("lexname").word.apply(lambda s: ", ".join(s.head(6)))
    lexn["examples"] = ex
    lexn.to_csv(RESULTS / "dictword_semantic_lift.csv")
    posl = L.groupby("pos").agg(n=("y", "size"), brand_n=("y", "sum"))
    posl["rate_pct"] = 100 * posl.brand_n / posl.n
    posl["lift"] = posl.rate_pct / (100 * base)
    posl.to_csv(RESULTS / "dictword_pos_lift.csv")
    bands = pd.cut(L.zipf, [2.5, 3, 3.5, 4, 4.5, 5, 5.5, 8], right=False)
    fb_ = L.groupby(bands, observed=True).y.agg(["size", "sum", "mean"]).rename(
        columns={"size": "n", "sum": "brand_n", "mean": "rate"})
    fb_["rate_pct"] = 100 * fb_.rate
    fb_.to_csv(RESULTS / "dictword_frequency_bands.csv")
    for col, q in (("concreteness", 5), ("valence", 5)):
        sub = L.dropna(subset=[col])
        t = sub.groupby(pd.qcut(sub[col], q), observed=True).y.agg(["size", "mean"])
        t["rate_pct"] = 100 * t["mean"]
        t.to_csv(RESULTS / f"dictword_{col}_quintiles.csv")
    log(f"model B: AUC {aucB:.3f} on {nB:,} words ({posB:,} used as names)")

    # ------------------------------------------------------------------ A5 model A
    pos = B[B.name_type.isin(["coined", "compound"])]
    neg = pd.concat([C, J], ignore_index=True)
    coefs, aucA, aucChar = M.train_model_a(pos, neg, groups["lex"].word.tolist())
    coefs.to_csv(RESULTS / "model_a_coefficients.csv", index=False)
    log(f"model A: AUC {aucA:.3f} (char n-gram reference {aucChar:.3f})")

    # ------------------------------------------------------------------ A6 YC outcomes
    yc = json.loads((RAW / "yc_all.json").read_text())
    ydf = pd.DataFrame([{"raw": x["name"], "status": x.get("status") or "", "batch": x.get("batch") or "",
                         "former": x.get("former_names") or []} for x in yc])
    ydf["year"] = pd.to_numeric(ydf.batch.str.extract(r"(\d{4})")[0], errors="coerce")
    norm = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())  # noqa: E731
    ydf["former_diff"] = [next((f for f in fs if norm(f) and norm(f) != norm(r)), "") for r, fs in
                          zip(ydf.raw, ydf.former)]
    ydf["renamed"] = (ydf.former_diff != "").astype(int)
    ybt = brands[brands.source == "yc"][["raw", "name_type", "key", "n_words"]].drop_duplicates("raw")
    ydf = ydf.merge(ybt, on="raw", how="left")
    ydf = ydf.merge(B.drop(columns=["name_type"]), left_on="key", right_on="name", how="left")
    ydf["inactive"] = (ydf.status == "Inactive").astype(int)
    ydf["exit"] = ydf.status.isin(["Acquired", "Public"]).astype(int)
    old = ydf[(ydf.year >= 2005) & (ydf.year <= 2019)].copy()
    for t in WORDLIKE + ["multiword", "initialism"]:
        old[f"type_{t}"] = (old.name_type == t).astype(int)
    yc_rows = []
    type_x = ["type_dictionary", "type_compound", "type_person_name", "type_multiword", "renamed"]
    for outcome in ("inactive", "exit"):
        tt = logit_table(old[old.name_type.isin(WORDLIKE + ["multiword"])], outcome, type_x, fe="year",
                         standardize=False)
        for r in tt.itertuples():
            if r.predictor != "renamed":
                yc_rows.append({"outcome": outcome, "predictor": r.predictor + " (vs coined)",
                                "odds_ratio": r.odds_ratio, "ci_lo": r.ci_lo, "ci_hi": r.ci_hi, "p": r.p,
                                "n": tt.attrs["n"], "events": tt.attrs["events"]})
        single = old[old.name_type.isin(WORDLIKE)]
        for x in ["n_chars", "n_syll", "fem_count", "ends_vowel", "non_initial_stress", "rep_syllable", "inward",
                  "initial_plosive", "phono_lp", "illegal_clusters", "old20", "rare_letters"]:
            tt = logit_table(single, outcome, [x, "renamed"], fe="year")
            r = tt.iloc[0]
            yc_rows.append({"outcome": outcome, "predictor": x, "odds_ratio": r.odds_ratio, "ci_lo": r.ci_lo,
                            "ci_hi": r.ci_hi, "p": r.p, "n": tt.attrs["n"], "events": tt.attrs["events"]})
    ycres = pd.DataFrame(yc_rows)
    ycres["label"] = ycres.predictor.map(lambda p: LABELS.get(p, p))
    ycres.to_csv(RESULTS / "yc_outcomes.csv", index=False)
    yc_desc = old.groupby("name_type").agg(n=("raw", "size"), inactive_pct=("inactive", "mean"),
                                           exit_pct=("exit", "mean"))
    yc_desc[["inactive_pct", "exit_pct"]] *= 100
    yc_desc.to_csv(RESULTS / "yc_by_type.csv")
    log("YC outcome models done")

    # ------------------------------------------------------------------ A7 renames
    rn = ydf[ydf.renamed == 1][["raw", "former_diff", "name_type", "n_words", "key", "status", "year"]].copy()
    ft = build_brand_table(cfn, sur, first, df=pd.DataFrame({"source": "yc_former", "raw": rn.former_diff}))
    rn = rn.reset_index(drop=True)
    rn["old_type"], rn["old_words"], rn["old_key"] = ft.name_type.values, ft.n_words.values, ft.key.values
    trans = pd.crosstab(rn.old_type, rn.name_type)
    trans.to_csv(RESULTS / "renames_transitions.csv")
    both = rn[(rn.old_key.str.fullmatch(r"[a-z]{3,12}", na=False)) & (rn.key.str.fullmatch(r"[a-z]{3,12}", na=False))]
    fo = kit.featurize(both.old_key.tolist(), langs=False, with_old20=False).drop_duplicates("name").set_index("name")
    fn = kit.featurize(both.key.tolist(), langs=False, with_old20=False).drop_duplicates("name").set_index("name")
    from scipy.stats import wilcoxon

    rsum = {"pairs": int(len(rn)), "pairs_single_token": int(len(both)),
            "words_before": float(rn.old_words.mean()), "words_after": float(rn.n_words.mean())}
    for x in ["n_chars", "n_syll", "ends_vowel", "is_dict"]:
        a = fo.loc[both.old_key, x].values.astype(float)
        b = fn.loc[both.key, x].values.astype(float)
        rsum[f"{x}_before"], rsum[f"{x}_after"] = float(a.mean()), float(b.mean())
        rsum[f"{x}_p"] = float(wilcoxon(a, b).pvalue) if np.any(a != b) else 1.0
    rsum["examples"] = [f"{o} -> {n}" for o, n in zip(rn.former_diff.head(400), rn.raw.head(400))
                        if len(o) < 22][:40]
    (RESULTS / "renames_summary.json").write_text(json.dumps(rsum, indent=1))
    log("renames done")

    # ------------------------------------------------------------------ summary
    summary = {
        "n_lexicon_all": int(len(lex)), "n_lexicon_analysis": int(len(L)),
        "n_brand_rows": int(len(brands)), "n_brand_unique_tokens": int(len(uniq)),
        "n_brand_wordlike_unique": int(len(B)), "n_control_strings": int(len(C)), "n_control_joins": int(len(J)),
        "brand_type_counts_unique": B.name_type.value_counts().to_dict(),
        "sources_rows": brands.source.value_counts().to_dict(),
        "model_a_auc": aucA, "model_a_auc_char": aucChar, "model_b_auc": aucB, "model_b_n": nB,
        "model_b_pos": posB, "dict_brand_base_rate_pct": 100 * float(base),
        "yc_n_2005_2019": int(len(old)), "yc_inactive_pct": 100 * float(old.inactive.mean()),
        "g2p_share_brands": float((B.phone_src == "g2p").mean()),
    }
    (RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, default=float))
    pron.save()
    log("all done")


if __name__ == "__main__":
    main()
