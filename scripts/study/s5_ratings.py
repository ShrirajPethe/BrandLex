"""S5. Analyse rating sheets placed in outputs/study/ratings/*.csv: Bradley-Terry strength per name, what features predict winning, and
rater consistency. Does nothing (and says so) until at least one ratings file exists."""
import glob, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.metrics import roc_auc_score
from common import *


def run():
    files = glob.glob(f'{OUT}/ratings/*.csv')
    if not files:
        print('S5 skipped: no ratings in outputs/study/ratings/'); return
    r = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    r['winner'] = np.where(r.choice == 'a', r.name_a, np.where(r.choice == 'b', r.name_b, ''))
    first = r[r.is_repeat == 0]
    rep = r[r.is_repeat == 1]
    j = rep.merge(first, left_on=['rater', 'name_a', 'name_b'], right_on=['rater', 'name_b', 'name_a'], suffixes=('_r', '_f'))
    consistency = float((j.winner_r == j.winner_f).mean()) if len(j) else np.nan
    d = first[first.choice != 'tie'].reset_index(drop=True)
    keys = sorted(set(d.name_a) | set(d.name_b))
    ix = {k: i for i, k in enumerate(keys)}
    X = np.zeros((len(d), len(keys)))
    for i, (a, b) in enumerate(zip(d.name_a, d.name_b)):
        X[i, ix[a]], X[i, ix[b]] = 1, -1
    y = (d.choice == 'a').astype(int)
    if y.nunique() < 2:
        print('S5: all choices on one side, nothing to fit'); return
    bt = LogisticRegression(C=0.5, fit_intercept=True, max_iter=2000).fit(X, y)
    pd.DataFrame({'name': keys, 'strength': bt.coef_[0]}).sort_values('strength', ascending=False).to_csv(f'{OUT}/s5_name_strength.csv', index=False)
    D = form_features(d.name_a) - form_features(d.name_b)
    D['known'] = d.known_a - d.known_b
    n = names().set_index('name_key')
    for g in ['dictionary', 'compound', 'person_name', 'affix_coinage']:
        D['is_' + g] = (d.name_a.map(n.brand_subgroup) == g).astype(int) - (d.name_b.map(n.brand_subgroup) == g).astype(int)
    m = LogisticRegression(max_iter=2000, fit_intercept=False)
    auc = np.nan
    if len(d) >= 60:
        auc = roc_auc_score(y, cross_val_predict(m, D, y, cv=GroupKFold(5), groups=d.name_a.str[:3], method='predict_proba')[:, 1])
    m.fit(D, y)
    pd.DataFrame({'feature': D.columns, 'coef': m.coef_[0]}).to_csv(f'{OUT}/s5_feature_preference.csv', index=False)
    pd.DataFrame([dict(raters=r.rater.nunique(), judgements=len(r), ties=int((r.choice == 'tie').sum()), repeat_consistency=consistency,
                       feature_model_auc=auc)]).to_csv(f'{OUT}/s5_summary.csv', index=False)
    print(pd.read_csv(f'{OUT}/s5_summary.csv'))


if __name__ == '__main__':
    run()
