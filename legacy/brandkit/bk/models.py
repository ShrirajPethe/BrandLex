"""Two learned 'brand-likeness' models, trained only on real names.

Model A  (coined + compound names): real non-dictionary brand names vs an
         English-like control (random letter strings from an English character
         model + random two-word joins). Uses form features only - spelling
         and sound - and deliberately NOT pronounceability, so it cannot learn
         'odd-looking = brand'.
Model B  (dictionary words): ordinary English words that real companies use
         as their name vs all other ordinary words. Uses frequency, length,
         part of speech and published word ratings.
"""
import json
import math
from collections import Counter

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold

from . import MODELS

FEATS_A = ["n_chars", "n_syll", "ends_vowel", "non_initial_stress", "initial_plosive", "starts_vowel",
           "share_plosive", "share_fricative", "share_sonorant", "share_voiced_obs", "frontness",
           "share_rounded_v", "io_index", "rep_index", "rep_syllable", "rare_letters", "double_letter",
           "vowel_letter_ratio", "ends_a", "ends_o", "ends_iy", "letter_k", "letter_z", "letter_x", "end_lift"]
FEATS_B = ["zipf", "zipf_sq", "n_chars", "n_syll", "concreteness", "valence", "arousal", "aoa", "iconicity",
           "pos_v", "pos_a", "pos_r", "log_senses", "initial_plosive", "ends_vowel", "non_initial_stress",
           "rare_letters", "rep_syllable", "lexname_lift"]
NORMS_B = ["concreteness", "valence", "arousal", "aoa", "iconicity"]


# ---------------------------------------------------------------- endings
def ending_table(pos_words, ref_words, min_count=5):
    """Smoothed log-lift of 2- and 3-letter endings: brand names vs ordinary words."""
    tab = {}
    for k in (2, 3):
        cp = Counter(w[-k:] for w in pos_words if len(w) > k)
        cr = Counter(w[-k:] for w in ref_words if len(w) > k)
        npos, nref = sum(cp.values()), sum(cr.values())
        V = len(set(cp) | set(cr)) + 1
        for e in set(cp) | set(cr):
            if cp[e] + cr[e] >= min_count:
                tab[e] = math.log((cp[e] + 1) / (npos + V)) - math.log((cr[e] + 1) / (nref + V))
    return tab


def end_lift(words, tab):
    out = []
    for w in words:
        v = tab.get(w[-3:])
        out.append(v if v is not None else tab.get(w[-2:], 0.0))
    return np.array(out)


def _fit(X, y, C=1.0):
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1
    lr = LogisticRegression(C=C, class_weight="balanced", max_iter=3000)
    lr.fit((X - mu) / sd, y)
    return lr, mu, sd


def _save(path, feats, lr, mu, sd, extra=None):
    d = {"features": feats, "coef": lr.coef_[0].tolist(), "intercept": float(lr.intercept_[0]),
         "mu": mu.tolist(), "sd": sd.tolist()}
    d.update(extra or {})
    path.write_text(json.dumps(d))


def load(name):
    return json.loads((MODELS / f"{name}.json").read_text())


def predict(model, df):
    X = df[model["features"]].astype(float).values
    z = ((X - np.array(model["mu"])) / np.array(model["sd"])) @ np.array(model["coef"]) + model["intercept"]
    return 1 / (1 + np.exp(-z))


# ---------------------------------------------------------------- Model A
def train_model_a(pos, neg, lex_words, folds=5, seed=11):
    """pos/neg: feature DataFrames (column 'name' + form features)."""
    data = pd.concat([pos.assign(y=1), neg.assign(y=0)], ignore_index=True)
    y = data["y"].values
    feats_no_end = [f for f in FEATS_A if f != "end_lift"]
    aucs, aucs_char = [], []
    skf = StratifiedKFold(folds, shuffle=True, random_state=seed)
    for tr, te in skf.split(data, y):
        tab = ending_table(data.iloc[tr].loc[y[tr] == 1, "name"], lex_words)
        Xtr = np.column_stack([data.iloc[tr][feats_no_end].values, end_lift(data.iloc[tr]["name"], tab)])
        Xte = np.column_stack([data.iloc[te][feats_no_end].values, end_lift(data.iloc[te]["name"], tab)])
        lr, mu, sd = _fit(Xtr.astype(float), y[tr])
        aucs.append(roc_auc_score(y[te], lr.predict_proba((Xte - mu) / sd)[:, 1]))
        # Reference only: a character n-gram model (not used for scoring).
        from sklearn.feature_extraction.text import TfidfVectorizer

        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(1, 4), min_df=2)
        A = vec.fit_transform(data.iloc[tr]["name"])
        clf = LogisticRegression(C=2.0, class_weight="balanced", max_iter=3000).fit(A, y[tr])
        aucs_char.append(roc_auc_score(y[te], clf.predict_proba(vec.transform(data.iloc[te]["name"]))[:, 1]))
    tab = ending_table(pos["name"], lex_words)
    data["end_lift"] = end_lift(data["name"], tab)
    lr, mu, sd = _fit(data[FEATS_A].astype(float).values, y)
    _save(MODELS / "model_a.json", FEATS_A, lr, mu, sd,
          {"end_table": tab, "cv_auc": float(np.mean(aucs)), "cv_auc_sd": float(np.std(aucs)),
           "cv_auc_char_ngram": float(np.mean(aucs_char)), "n_pos": int(y.sum()), "n_neg": int((1 - y).sum())})
    coefs = pd.DataFrame({"feature": FEATS_A, "coef_per_sd": lr.coef_[0]}).sort_values("coef_per_sd")
    return coefs, float(np.mean(aucs)), float(np.mean(aucs_char))


def lexname_table(d, prior=50):
    """Smoothed log-lift of each WordNet semantic category (how often its words are used as names)."""
    base = d["y"].mean()
    g = d.groupby("lexname")["y"].agg(["sum", "size"])
    rate = (g["sum"] + prior * base) / (g["size"] + prior)
    return {k: float(np.log(v / base)) for k, v in rate.items()}


def prep_b(df, lex_tab):
    d = df.copy()
    d["lexname_lift"] = d["lexname"].map(lex_tab).fillna(0.0)
    d["zipf_sq"] = d["zipf"] ** 2
    for p in ("v", "a", "r"):  # reference category: noun
        d[f"pos_{p}"] = (d["pos"] == p).astype(int)
    d["log_senses"] = np.log1p(d["n_senses"])
    return d


# ---------------------------------------------------------------- Model B
def train_model_b(lexdf, folds=5, seed=11):
    """lexdf: lexicon words with features, norms, and y (1 = used as a company/brand name)."""
    cc0 = lexdf.dropna(subset=NORMS_B).reset_index(drop=True)
    y = cc0["y"].values
    aucs = []
    for tr, te in StratifiedKFold(folds, shuffle=True, random_state=seed).split(cc0, y):
        tab = lexname_table(cc0.iloc[tr])
        Xtr = prep_b(cc0.iloc[tr], tab)[FEATS_B].astype(float).values
        Xte = prep_b(cc0.iloc[te], tab)[FEATS_B].astype(float).values
        lr, mu, sd = _fit(Xtr, y[tr])
        aucs.append(roc_auc_score(y[te], lr.predict_proba((Xte - mu) / sd)[:, 1]))
    tab = lexname_table(cc0)
    lr, mu, sd = _fit(prep_b(cc0, tab)[FEATS_B].astype(float).values, y)
    _save(MODELS / "model_b.json", FEATS_B, lr, mu, sd,
          {"impute": {c: float(cc0[c].mean()) for c in NORMS_B}, "lexname_table": tab,
           "cv_auc": float(np.mean(aucs)), "cv_auc_sd": float(np.std(aucs)), "n_pos": int(y.sum()),
           "n_total": int(len(y))})
    coefs = pd.DataFrame({"feature": FEATS_B, "coef_per_sd": lr.coef_[0]}).sort_values("coef_per_sd")
    coefs.to_csv(MODELS.parent / "results" / "model_b_coefficients.csv", index=False)
    return float(np.mean(aucs)), int(len(y)), int(y.sum())


def predict_b(model, lexdf):
    d = prep_b(lexdf, model["lexname_table"])
    for c, v in model["impute"].items():
        d[c] = d[c].fillna(v)
    return predict(model, d)


def predict_a(model, df):
    d = df.copy()
    d["end_lift"] = end_lift(d["name"], model["end_table"])
    return predict(model, d)
