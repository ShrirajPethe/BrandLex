"""Small statistics helpers: effect sizes with bootstrap CIs, logistic regressions."""
import numpy as np
import pandas as pd


def cohens_d(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    sp = np.sqrt(((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2))
    return (a.mean() - b.mean()) / sp if sp > 0 else 0.0


def boot_ci(a, b, stat, n=400, seed=7):
    rng = np.random.default_rng(seed)
    a, b = np.asarray(a, float), np.asarray(b, float)
    vals = []
    for _ in range(n):
        vals.append(stat(a[rng.integers(0, len(a), len(a))], b[rng.integers(0, len(b), len(b))]))
    return np.percentile(vals, [2.5, 97.5])


def compare(groups, feats, pairs, labels=None, n_boot=400):
    """groups: dict name -> DataFrame. pairs: list of (g1, g0). Returns a tidy table."""
    rows = []
    for f in feats:
        r = {"feature": f, "label": (labels or {}).get(f, f)}
        for g, df in groups.items():
            r[f"mean_{g}"] = df[f].mean()
            r[f"n_{g}"] = int(df[f].notna().sum())
        for g1, g0 in pairs:
            a, b = groups[g1][f].dropna().values, groups[g0][f].dropna().values
            d = cohens_d(a, b)
            lo, hi = boot_ci(a, b, cohens_d, n=n_boot)
            r[f"d_{g1}_vs_{g0}"] = d
            r[f"d_lo_{g1}_vs_{g0}"] = lo
            r[f"d_hi_{g1}_vs_{g0}"] = hi
            r[f"diff_{g1}_vs_{g0}"] = a.mean() - b.mean()
        rows.append(r)
    return pd.DataFrame(rows)


def logit_table(df, y, xs, fe=None, standardize=True):
    """Logistic regression -> odds ratios (per SD for continuous predictors) with 95% CI."""
    import statsmodels.api as sm

    d = df[[y] + xs + ([fe] if fe else [])].dropna().copy()
    X = d[xs].astype(float)
    if standardize:
        for c in xs:
            if X[c].nunique() > 2:
                X[c] = (X[c] - X[c].mean()) / X[c].std()
    if fe:
        X = pd.concat([X, pd.get_dummies(d[fe].astype(str), prefix="fe", drop_first=True, dtype=float)], axis=1)
    X = sm.add_constant(X, has_constant="add")
    m = sm.Logit(d[y].astype(float), X).fit(disp=0, maxiter=200)
    ci = m.conf_int()
    out = pd.DataFrame({"predictor": xs, "odds_ratio": np.exp(m.params[xs].values),
                        "ci_lo": np.exp(ci.loc[xs, 0].values), "ci_hi": np.exp(ci.loc[xs, 1].values),
                        "p": m.pvalues[xs].values})
    out.attrs["n"] = int(len(d))
    out.attrs["events"] = int(d[y].sum())
    return out
