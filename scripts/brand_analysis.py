#!/usr/bin/env python3
"""Real brand names vs dictionary words: in-depth textual analysis, comparison, unique-name finder.

Inputs (all built from public FOSS data by legacy/brandkit/step1_corpus.py and scripts/etym_extract.py):
  legacy/brandkit/data/processed/brand_names.csv   real brands (Simple Icons, YC, S&P, Fortune, US listings)
  legacy/brandkit/data/processed/lexicon.csv       dictionary lexicon (WordNet POS/lexname, CMU phones, wordfreq, norms)
  legacy/brandkit/data/processed/etymology.csv     Wiktionary etymology/origin (optional but expected)
Outputs: outputs/analysis/*.csv, outputs/analysis/analysis_report.md
Brand-likeness here = statistical resemblance to real brand-name dictionary words. It is NOT availability,
trademark clearance, or commercial value.
"""
import re, sys, json, math
from pathlib import Path
import numpy as np, pandas as pd
from rapidfuzz import process, fuzz

ROOT = Path(__file__).resolve().parent.parent
PROC = ROOT / "legacy/brandkit/data/processed"
RAW = ROOT / "legacy/brandkit/data/raw"
OUT = ROOT / "outputs/analysis"
OUT.mkdir(parents=True, exist_ok=True)
SEED = 42

VOW = set("aeiouy")
SUFFIXES = ["ing", "ed", "er", "ers", "est", "ly", "ness", "tion", "sion", "ment", "ity", "ous", "ive", "ful", "less",
            "able", "ible", "al", "ic", "ish", "ize", "ise", "ify", "ate", "ant", "ent", "ance", "ence", "ry", "y", "s"]
PREFIXES = ["un", "re", "in", "im", "dis", "en", "em", "non", "over", "under", "out", "pre", "pro", "con", "com",
            "sub", "super", "inter", "trans", "de", "ex", "anti", "auto", "bio", "geo", "hyper", "mono", "multi", "omni"]
MANNER = {"P": "plosive", "B": "plosive", "T": "plosive", "D": "plosive", "K": "plosive", "G": "plosive",
          "F": "fricative", "V": "fricative", "TH": "fricative", "DH": "fricative", "S": "fricative", "Z": "fricative",
          "SH": "fricative", "ZH": "fricative", "HH": "fricative", "CH": "affricate", "JH": "affricate",
          "M": "nasal", "N": "nasal", "NG": "nasal", "L": "liquid", "R": "liquid", "W": "glide", "Y": "glide"}


def strip_stress(p):
    return re.sub(r"\d", "", p)


def phone_feats(ph):
    if not isinstance(ph, str) or not ph.strip():
        return dict(n_syll=np.nan, init_manner="", final_manner="", stress_first=np.nan, ends_vowel=np.nan)
    ps = ph.split()
    syl = [p for p in ps if p[-1].isdigit()]
    first_s = next((p[-1] for p in ps if p[-1].isdigit()), "")
    im = MANNER.get(strip_stress(ps[0]), "vowel")
    fm = MANNER.get(strip_stress(ps[-1]), "vowel")
    return dict(n_syll=len(syl), init_manner=im, final_manner=fm,
                stress_first=float(first_s == "1" and ps[0][-1].isdigit() or (syl and syl[0][-1] == "1")),
                ends_vowel=float(fm == "vowel"))


def surface_feats(w):
    n = len(w)
    v = sum(c in VOW for c in w)
    clusters = re.findall(r"[^aeiouy]{2,}", w)
    return dict(n_chars=n, vowel_ratio=v / n if n else np.nan,
                max_cluster=max((len(c) for c in clusters), default=0),
                rare_letters=sum(w.count(c) for c in "kzxqj"), double_letter=int(bool(re.search(r"(.)\1", w))),
                first_letter=w[:1], last_letter=w[-1:], last2=w[-2:], first2=w[:2],
                suffix=next((s for s in sorted(SUFFIXES, key=len, reverse=True) if w.endswith(s) and len(w) > len(s) + 2), ""),
                prefix=next((p for p in sorted(PREFIXES, key=len, reverse=True) if w.startswith(p) and len(w) > len(p) + 2), ""))


def load():
    br = pd.read_csv(PROC / "brand_names.csv", keep_default_na=False, na_values=[""], dtype=str)
    lex = pd.read_csv(PROC / "lexicon.csv", keep_default_na=False, na_values=[""], dtype={"word": str, "pos": str, "lexname": str, "phones": str})
    lex["word"] = lex.word.str.lower()
    eff = PROC / "etymology.csv"
    et = pd.read_csv(eff, keep_default_na=False) if eff.exists() else None
    return br, lex, et


def enrich(df, et):
    f = pd.DataFrame([surface_feats(w) for w in df.word])
    p = pd.DataFrame([phone_feats(x) for x in df.get("phones", pd.Series([""] * len(df)))])
    df = pd.concat([df.reset_index(drop=True), f, p.drop(columns=["n_syll"]) if "n_syll" in df else p], axis=1)
    if "n_syll" not in df:
        df["n_syll"] = p["n_syll"]
    if et is not None:
        e = et.rename(columns={"word": "word"}).drop_duplicates("word").set_index("word")
        for c in ["pos_all", "origin_families", "first_hop_family", "deep_family", "etym_kinds", "is_proper",
                  "is_form_of_only", "n_senses", "etymology_text"]:
            df["w_" + c] = df.word.map(e[c]) if c in e else np.nan
        df["has_etym"] = df.word.isin(e.index).astype(int)
    return df


def smd(a, b):
    a, b = a.dropna(), b.dropna()
    if len(a) < 5 or len(b) < 5:
        return np.nan
    sp = math.sqrt((a.var() + b.var()) / 2)
    return (a.mean() - b.mean()) / sp if sp else np.nan


def cat_lift(brand, base, col, min_n=15, multi=False):
    def counts(s):
        if multi:
            s = s.fillna("").astype(str).str.split("|").explode()
        s = s[s.astype(str) != ""]
        return s.value_counts(), len(s)
    cb, nb = counts(brand[col])
    cd, nd = counts(base[col])
    rows = []
    for k in set(cb.index) | set(cd.index):
        a, b = int(cb.get(k, 0)), int(cd.get(k, 0))
        if a + b < min_n:
            continue
        pb, pd_ = (a + .5) / (nb + 1), (b + .5) / (nd + 1)
        rows.append(dict(feature=col, value=k, brand_n=a, dict_n=b, brand_pct=round(100 * a / max(nb, 1), 2),
                         dict_pct=round(100 * b / max(nd, 1), 2), log2_lift=round(math.log2(pb / pd_), 3)))
    return pd.DataFrame(rows).sort_values("log2_lift", ascending=False)


def main():
    br, lex, et = load()
    print(f"brands {len(br):,}  lexicon {len(lex):,}  etymology {'yes' if et is not None else 'MISSING'}")
    # --- real-brand sets -------------------------------------------------------------------------
    brands_all = br[br.key.notna() & br.key.astype(str).str.fullmatch(r"[a-z]{3,14}")].drop_duplicates("key").copy()
    brand_keys = set(brands_all.key)
    # dictionary-type brands = brand tokens that are real lexicon words
    lexw = lex.drop_duplicates("word").set_index("word")
    brand_dict = brands_all[brands_all.key.isin(lexw.index)].copy()
    brand_dict = brand_dict.rename(columns={"key": "word"})[["word", "source", "name_type"]]
    brand_dict = brand_dict.join(lexw, on="word")
    nonbrand = lex[~lex.word.isin(brand_keys)].drop_duplicates("word").copy()
    brand_dict = enrich(brand_dict, et)
    nonbrand = enrich(nonbrand, et)
    # coined / compound brands (not in dictionary)
    cc = brands_all[~brands_all.key.isin(lexw.index) & brands_all.name_type.isin(["coined", "compound"])].copy()
    cc = cc.rename(columns={"key": "word"})
    ccf = pd.concat([cc.reset_index(drop=True), pd.DataFrame([surface_feats(w) for w in cc.word])], axis=1)
    print(f"dictionary-word brands {len(brand_dict):,} | non-brand dictionary words {len(nonbrand):,} | coined/compound brands {len(cc):,}")

    # matched controls: same length and frequency band, so differences are not just "brands are short and common"
    rng = np.random.default_rng(SEED)
    nb = nonbrand.assign(_b=(nonbrand.zipf.fillna(0) * 2).round() / 2)
    pools = {k: list(v.index) for k, v in nb.groupby(["n_chars", "_b"])}
    used, picks = set(), []
    for _, r_ in brand_dict.assign(_b=(brand_dict.zipf.fillna(0) * 2).round() / 2).iterrows():
        pool = [i for i in pools.get((r_.n_chars, r_._b), []) if i not in used]
        if pool:
            i = pool[rng.integers(len(pool))]; used.add(i); picks.append(i)
    matched = nonbrand.loc[picks]
    print(f"matched controls: {len(matched):,} for {len(brand_dict):,} brand words")
    matched.to_csv(OUT / "matched_controls.csv", index=False)

    # --- 1. numeric comparison --------------------------------------------------------------------
    num = ["n_chars", "n_syll", "vowel_ratio", "max_cluster", "rare_letters", "double_letter", "zipf", "n_senses",
           "concreteness", "valence", "arousal", "dominance", "aoa", "iconicity", "humor", "ends_vowel", "stress_first"]
    num = [c for c in num if c in brand_dict]
    rows = []
    for c in num + (["w_n_senses"] if "w_n_senses" in brand_dict else []):
        a, b = pd.to_numeric(brand_dict[c], errors="coerce"), pd.to_numeric(nonbrand[c], errors="coerce")
        rows.append(dict(feature=c, brand_mean=a.mean(), dict_mean=b.mean(), matched_mean=pd.to_numeric(matched[c], errors="coerce").mean(), std_diff_vs_matched=smd(a, pd.to_numeric(matched[c], errors="coerce")), brand_median=a.median(), dict_median=b.median(),
                         std_mean_diff=smd(a, b), brand_n=a.notna().sum(), dict_n=b.notna().sum()))
    numdf = pd.DataFrame(rows).sort_values("std_mean_diff", key=abs, ascending=False)
    numdf.to_csv(OUT / "compare_numeric.csv", index=False)

    # --- 2. categorical lifts ----------------------------------------------------------------------
    cats = ["pos", "lexname", "first_letter", "last_letter", "last2", "first2", "suffix", "prefix", "init_manner", "final_manner"]
    if et is not None:
        cats_multi = [("w_pos_all", True), ("w_origin_families", True), ("w_first_hop_family", False),
                      ("w_deep_family", False), ("w_etym_kinds", True)]
    else:
        cats_multi = []
    for nm, base in [("all_dictionary", nonbrand), ("matched_len_freq", matched)]:
        L = pd.concat([cat_lift(brand_dict, base, c, min_n=10 if nm.startswith("matched") else 15) for c in cats] +
                      [cat_lift(brand_dict, base, c, multi=m, min_n=10 if nm.startswith("matched") else 15) for c, m in cats_multi])
        L.to_csv(OUT / f"compare_categorical_lifts_{nm}.csv", index=False)

    # --- 3. coined/compound brand surface profile vs dictionary brands --------------------------------
    prof = []
    for nm, d in [("dictionary_brands", brand_dict), ("nonbrand_dictionary", nonbrand), ("coined_brands", ccf[ccf.name_type == "coined"]),
                  ("compound_brands", ccf[ccf.name_type == "compound"])]:
        prof.append(dict(set=nm, n=len(d), mean_len=d.n_chars.mean(), vowel_ratio=d.vowel_ratio.mean(), max_cluster=d.max_cluster.mean(),
                         rare_letter_rate=(d.rare_letters > 0).mean(), double_letter_rate=d.double_letter.mean(),
                         ends_vowel_rate=d.last_letter.isin(list("aeiouy")).mean()))
    pd.DataFrame(prof).to_csv(OUT / "profile_by_set.csv", index=False)

    # --- 4. brand-vs-dictionary model (membership), group CV by first2 -------------------------------
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    from sklearn.metrics import roc_auc_score, average_precision_score
    from sklearn.preprocessing import OneHotEncoder, StandardScaler
    from sklearn.compose import ColumnTransformer
    from sklearn.pipeline import Pipeline
    from sklearn.impute import SimpleImputer
    tr = pd.concat([brand_dict.assign(y=1), nonbrand.assign(y=0)], ignore_index=True)
    ncols = [c for c in ["n_chars", "n_syll", "vowel_ratio", "max_cluster", "rare_letters", "double_letter", "zipf", "concreteness",
                         "valence", "arousal", "aoa", "iconicity", "ends_vowel"] if c in tr]
    ccols = ["pos", "first_letter", "last_letter", "init_manner", "final_manner"] + (["w_first_hop_family"] if et is not None else [])
    for c in ccols:
        tr[c] = tr[c].fillna("NA").astype(str)
    pre = ColumnTransformer([("n", Pipeline([("i", SimpleImputer(strategy="median")), ("s", StandardScaler())]), ncols),
                             ("c", OneHotEncoder(handle_unknown="ignore", min_frequency=20), ccols)])
    mdl = Pipeline([("p", pre), ("m", LogisticRegression(max_iter=2000, C=0.5, class_weight="balanced"))])
    oof = np.zeros(len(tr))
    for a, b in GroupKFold(5).split(tr, tr.y, groups=tr.first2.fillna("")):
        mdl.fit(tr.iloc[a], tr.y.iloc[a]); oof[b] = mdl.predict_proba(tr.iloc[b])[:, 1]
    auc, ap = roc_auc_score(tr.y, oof), average_precision_score(tr.y, oof)
    mdl.fit(tr, tr.y)
    names = mdl.named_steps["p"].get_feature_names_out()
    coef = pd.Series(mdl.named_steps["m"].coef_[0], index=names).sort_values()
    coef.to_frame("coef").to_csv(OUT / "model_coefficients.csv")
    print(f"membership model (group CV by first-2 letters): ROC AUC {auc:.3f}, PR AUC {ap:.3f}, prevalence {tr.y.mean():.3f}")

    # --- 5. unique-name finder ----------------------------------------------------------------------------
    cand = nonbrand.copy()
    for c in ccols:
        cand[c] = cand[c].fillna("NA").astype(str)
    cand["brand_likeness"] = mdl.predict_proba(cand)[:, 1]
    keys = list(brand_keys)
    sims = np.zeros(len(cand)); nearest = [""] * len(cand)
    ws = cand.word.tolist()
    for i in range(0, len(ws), 2000):
        m = process.cdist(ws[i:i + 2000], keys, scorer=fuzz.ratio, dtype=np.uint8, workers=-1)
        j = m.argmax(1); sims[i:i + 2000] = m.max(1); nearest[i:i + 2000] = [keys[k] for k in j]
    cand["nearest_brand"], cand["nearest_brand_sim"] = nearest, sims
    bad = set()
    for f in RAW.glob("badwords_*.txt"):
        bad |= {x.strip().lower() for x in f.read_text(encoding="utf-8").splitlines() if x.strip()}
    sur = pd.read_csv(RAW / "surnames_census2000.csv")
    sur_set = set(sur.name.str.lower()) if "name" in sur else set()
    first = pd.read_csv(RAW / "ssa_babynames.csv")
    first_set = set(first.name.str.lower()) if "name" in first else set()
    cand["offensive_match"] = cand.word.isin(bad).astype(int)
    cand["person_name_overlap"] = cand.word.isin(sur_set | first_set).astype(int)
    cand["proper_only"] = pd.to_numeric(cand.get("w_is_proper", pd.Series(0, index=cand.index)), errors="coerce").fillna(0).astype(int)
    cand["form_of_only"] = pd.to_numeric(cand.get("w_is_form_of_only", pd.Series(0, index=cand.index)), errors="coerce").fillna(0).astype(int)
    # distinctiveness = rarity of its (origin family, POS, suffix) profile among dictionary words
    prof = cand.assign(_k=cand.w_first_hop_family.fillna("NA").astype(str) + "|" + cand.pos.astype(str)) if et is not None else cand.assign(_k=cand.pos.astype(str))
    freq = prof._k.map(prof._k.value_counts(normalize=True))
    cand["profile_rarity"] = -np.log2(freq)
    ok = cand[(cand.offensive_match == 0) & (cand.person_name_overlap == 0) & (cand.proper_only == 0) &
              (cand.form_of_only == 0) & (cand.n_chars.between(4, 10)) & (cand.n_syll.between(1, 3)) &
              (cand.nearest_brand_sim < 85) & (cand.zipf.fillna(0) >= 2.5)].copy()
    r = lambda s: s.rank(pct=True)
    ok["unique_score"] = (0.50 * r(ok.brand_likeness) + 0.25 * r(100 - ok.nearest_brand_sim) + 0.15 * r(ok.profile_rarity)
                          + 0.10 * r(-ok.zipf.fillna(0).sub(4).abs())).mul(100).round(2)
    ok = ok.sort_values("unique_score", ascending=False)
    cols = ["word", "unique_score", "brand_likeness", "nearest_brand", "nearest_brand_sim", "pos", "lexname", "zipf", "n_chars",
            "n_syll", "concreteness", "valence", "profile_rarity"] + [c for c in ["w_first_hop_family", "w_origin_families",
                                                                                   "w_etym_kinds", "w_etymology_text"] if c in ok]
    ok["domain_status"], ok["trademark_status"] = "unchecked", "unscreened"
    ok[cols + ["domain_status", "trademark_status"]].to_csv(OUT / "unique_candidates_all.csv", index=False)
    ok[cols + ["domain_status", "trademark_status"]].head(5000).to_csv(OUT / "unique_candidates_top5000.csv", index=False)
    ok[cols + ["domain_status", "trademark_status"]].head(1000).to_csv(OUT / "unique_top_1000.csv", index=False)
    json.dump(dict(brand_dict_n=len(brand_dict), nonbrand_dict_n=len(nonbrand), coined_compound_brands_n=len(cc),
                   membership_roc_auc_group_cv=auc, membership_pr_auc_group_cv=ap, prevalence=float(tr.y.mean()),
                   eligible_unique=len(ok), etymology_loaded=et is not None,
                   etym_coverage_brand_dict=float(brand_dict.get("has_etym", pd.Series([0])).mean()),
                   etym_coverage_nonbrand=float(nonbrand.get("has_etym", pd.Series([0])).mean())),
              open(OUT / "analysis_summary.json", "w"), indent=2)
    print(f"unique eligible {len(ok):,}; wrote {OUT}")


if __name__ == "__main__":
    main()
