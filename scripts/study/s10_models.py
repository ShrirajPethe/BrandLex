"""S10. Model benchmark: (a) brand name vs English word, (b) renewal of US marks. Held-out scores, calibration, feature
importance, transfer between countries, structure (PCA, clusters) and errors. Needs the S7 cache; downloads nothing."""
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
from scipy import sparse
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.metrics import roc_auc_score, brier_score_loss, silhouette_score
from sklearn.model_selection import StratifiedGroupKFold, GroupKFold
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier, HistGradientBoostingClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.inspection import permutation_importance
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from wordfreq import top_n_list
from common import *
from s9_patterns import length_matched

RNG = np.random.default_rng(0)


def makers():
    return {'logistic regression': lambda: make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
            'naive Bayes': lambda: GaussianNB(),
            'nearest neighbours': lambda: make_pipeline(StandardScaler(), KNeighborsClassifier(51)),
            'random forest': lambda: RandomForestClassifier(200, min_samples_leaf=20, n_jobs=-1, random_state=0),
            'gradient boosting': lambda: HistGradientBoostingClassifier(max_depth=4, learning_rate=.05, max_iter=200, random_state=0)}


def cv(make, X, y, folds):
    p = np.zeros(len(y))
    for tr, te in folds:
        p[te] = make().fit(X[tr], y[tr]).predict_proba(X[te])[:, 1]
    per = [roc_auc_score(y[te], p[te]) for _, te in folds]
    return p, dict(auc=np.mean(per), auc_sd=np.std(per), brier=brier_score_loss(y, p))


def names_vs_words():
    N = names()
    brands = sorted(N.name_key)
    vocab = [w for w in top_n_list('en', 80000) if w.isascii() and w.isalpha() and 3 <= len(w) <= 20]
    vocab = list(RNG.permutation(vocab))
    # the typicality model learns from one half of the vocabulary and the comparison words come from the other: no leakage
    typical = Trigram(vocab[::2])
    words = length_matched([w for w in vocab[1::2] if w not in set(brands)], brands)
    keys = np.array(brands + words)
    y = np.r_[np.ones(len(brands)), np.zeros(len(words))].astype(int)
    F = form_features(keys)
    F['typicality'] = [typical.score(w) for w in keys]
    groups = pd.factorize(pd.Series(keys).str[:4])[0]   # names sharing a start stay in one fold
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=0).split(F, y, groups))
    X = F.to_numpy()
    text = CountVectorizer(analyzer=lambda w: [s[i:i + n] for s in [f'^{w}$'] for n in (2, 3, 4) for i in range(len(s) - n + 1)], min_df=3).fit_transform(keys)
    rows, preds = [], {}
    _, r = cv(makers()['logistic regression'], F[['length']].to_numpy(), y, folds)
    rows.append(dict(model='baseline: length only', **r))
    _, r = cv(makers()['logistic regression'], F[['typicality']].to_numpy(), y, folds)
    rows.append(dict(model='one measure: typicality', **r))
    for label, make in makers().items():
        preds[label], r = cv(make, X, y, folds)
        rows.append(dict(model=f'{label} (9 measures)', **r))
        print(rows[-1], flush=True)
    preds['letters'], r = cv(lambda: LogisticRegression(C=.3, max_iter=3000), text, y, folds)
    rows.append(dict(model='letter sequences 2-4', **r))
    both = sparse.hstack([text, sparse.csr_matrix(StandardScaler().fit_transform(X))]).tocsr()
    preds['combined'], r = cv(lambda: LogisticRegression(C=.3, max_iter=3000), both, y, folds)
    rows.append(dict(model='letter sequences + 9 measures', **r))
    _, r = cv(lambda: LogisticRegression(C=.3, max_iter=3000), both, RNG.permutation(y), folds)
    rows.append(dict(model='control: labels shuffled', **r))
    pd.DataFrame(rows).to_csv(f'{OUT}/s10_names_models.csv', index=False)
    print(pd.DataFrame(rows).round(3).to_string(index=False), flush=True)

    p = preds['combined']
    bins = pd.cut(p, np.linspace(0, 1, 11), include_lowest=True)
    pd.DataFrame({'p': p, 'y': y}).groupby(bins, observed=True).agg(predicted=('p', 'mean'), observed=('y', 'mean'), n=('y', 'size')).to_csv(f'{OUT}/s10_calibration.csv', index=False)

    tr, te = folds[0]
    gb = makers()['gradient boosting']().fit(X[tr], y[tr])
    imp = permutation_importance(gb, X[te], y[te], scoring='roc_auc', n_repeats=10, random_state=0)
    pd.DataFrame({'measure': F.columns, 'auc_drop': imp.importances_mean, 'sd': imp.importances_std}).sort_values('auc_drop', ascending=False).to_csv(f'{OUT}/s10_importance.csv', index=False)

    E = pd.DataFrame({'key': keys, 'y': y, 'p': p})
    pd.DataFrame({'words that look most like brands': E[E.y == 0].nlargest(20, 'p').key.values,
                  'brands that look most like words': E[E.y == 1].nsmallest(20, 'p').key.values}).to_csv(f'{OUT}/s10_errors.csv', index=False)

    # transfer: learn from names of one country, test on names only listed elsewhere (words split in half)
    one = N[~N.country.str.contains(';')]
    where = dict(zip(one.name_key, one.country))
    big = [c for c, k in one.country.value_counts().items() if k >= 400 and c not in ('UNK', 'FX')]
    c_of = pd.Series(keys).map(where).to_numpy()
    half = RNG.random(len(keys)) < .5
    T = []
    for a in big:
        tr = np.where(((y == 1) & (c_of == a) & half) | ((y == 0) & half))[0]
        m = LogisticRegression(C=.3, max_iter=3000).fit(both[tr], y[tr])
        for b in big:
            te = np.where(((y == 1) & (c_of == b) & ~half) | ((y == 0) & ~half))[0]
            T.append(dict(train=a, test=b, auc=roc_auc_score(y[te], m.predict_proba(both[te])[:, 1])))
    pd.DataFrame(T).pivot(index='train', columns='test', values='auc').to_csv(f'{OUT}/s10_transfer.csv')
    print(pd.DataFrame(T).pivot(index='train', columns='test', values='auc').round(3).to_string(), flush=True)

    Z = StandardScaler().fit_transform(F)
    pca = PCA(3).fit(Z)
    pd.DataFrame(pca.components_.T, index=F.columns, columns=['PC1', 'PC2', 'PC3']).to_csv(f'{OUT}/s10_pca_loadings.csv')
    sample = RNG.choice(len(Z), 8000, replace=False)
    pts = pca.transform(Z[sample])
    pd.DataFrame({'PC1': pts[:, 0], 'PC2': pts[:, 1], 'brand': y[sample]}).to_csv(f'{OUT}/s10_pca_points.csv', index=False)
    K = []
    for k in range(2, 8):
        lab = KMeans(k, n_init=10, random_state=0).fit_predict(Z[sample])
        K.append(dict(clusters=k, silhouette=silhouette_score(Z[sample], lab, sample_size=4000, random_state=0),
                      brand_share_min=pd.Series(y[sample]).groupby(lab).mean().min(), brand_share_max=pd.Series(y[sample]).groupby(lab).mean().max()))
    pd.DataFrame(K).to_csv(f'{OUT}/s10_clusters.csv', index=False)
    pd.DataFrame([dict(brands=len(brands), words=len(words), pc_variance=pca.explained_variance_ratio_.sum())]).to_csv(f'{OUT}/s10_summary.csv', index=False)
    print(pd.DataFrame(K).round(3).to_string(index=False), '\nPCA variance', pca.explained_variance_ratio_.round(3))


def renewal():
    import s6_register_survival as s6, s7_us_survival as s7
    m = s6.cohort(s6.features(s7.data()), s7.COHORT)
    m = m.iloc[RNG.choice(len(m), 200000, replace=False)]
    num = ['n_words', 'length', 'typicality', 'has_digit', 'is_surname', 'rare_letters', 'ends_vowel',
           'same_text_own_before', 'same_text_others_before', 'first_word_own_before', 'first_word_others_before']
    base = pd.concat([m[['year']].astype(float).reset_index(drop=True), pd.get_dummies(m.ocountry, dtype=float).reset_index(drop=True)], axis=1)
    name = pd.concat([m[num].astype(float).fillna(0).reset_index(drop=True), pd.get_dummies(m.kind, dtype=float).reset_index(drop=True)], axis=1)
    y = m.renewed.astype(int).to_numpy()
    folds = list(GroupKFold(5).split(base, y, pd.factorize(m.owner.fillna('?'))[0]))
    rows = []
    for features, X in [('year + owner country', base.to_numpy()), ('year + owner country + name', pd.concat([base, name], axis=1).to_numpy())]:
        for label, make in makers().items():
            if label == 'nearest neighbours':
                continue
            p, r = cv(make, X, y, folds)
            rows.append(dict(model=label, features=features, **r))
            print(rows[-1], flush=True)
    pd.DataFrame(rows).to_csv(f'{OUT}/s10_renewal_models.csv', index=False)


if __name__ == '__main__':
    import sys
    if 'renewal' not in sys.argv:
        names_vs_words()
    if 'names' not in sys.argv:
        renewal()
