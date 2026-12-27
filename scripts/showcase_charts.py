"""Data for the interactive charts in site/v2, one spec per figure of the study report.
Each spec reads the same CSV that the report's PNG was drawn from (see scripts/study/build_report.py
and report_apply.py). Used by scripts/build_showcase.py; drawn by scripts/showcase/charts.js.
"""
import numpy as np
import pandas as pd

S = lambda f: pd.read_csv(f'outputs/study/{f}.csv')
A = lambda f: pd.read_csv(f'outputs/apply/{f}.csv')


def vals(x, digits=3):
    return [None if pd.isna(v) else round(float(v), digits) for v in x]


def series(name, x, digits=3, **more):
    return dict(name=name, v=vals(x, digits), **more)


def heat(rows, cols, frame, domain, title, legend, digits=2, diverging=False):
    return dict(type='heat', rows=[str(r) for r in rows], cols=[str(c) for c in cols], v=[vals(r) for r in frame],
                domain=domain, title=title, legend=legend, digits=digits, diverging=diverging)


def specs():
    out = []
    # 1-3: S1
    F, P = S('s1_features'), S('s1_pairs')
    freq = P[P.word_source == 'everyday frequency list']
    M = F[F.pair.isin(freq.pair)].pivot(index='pair', columns='feature', values='d')
    M = M[['typicality', 'ends_a_o_i', 'rare_letters', 'ends_vowel', 'length', 'syllable_groups', 'vowel_share', 'max_consonants', 'double_letter']]
    out.append(heat(M.index, M.columns, M.values, [-1.5, 1.5], 'Effect of nine measures in each country and language',
                    'effect size d, brand names minus everyday words', 1, True))
    s = freq.sort_values('auc_char', ascending=False)
    out.append(dict(type='dots', title='Telling brand names from everyday words', rows=list(s.pair), ref=.5, domain=[.45, 1], digits=2,
                    xlabel='ROC AUC (0.5 = guessing)', series=[series('letter patterns', s.auc_char), series('8-measure rule', s.auc_rule)]))
    e = P.dropna(subset=['pct_brands_more_english_than_local'])
    out.append(dict(type='bars', title='Names that fit English better than the local language', rows=list(e.pair), digits=1, unit='%',
                    xlabel='% more English-like than local', series=[series('brand names', e.pct_brands_more_english_than_local, 1),
                                                                    series('everyday words', e.pct_words_more_english_than_local, 1)]))
    # 4: S2
    L = S('s2_classes_by_length')
    out.append(dict(type='lines', panels=[dict(title='Goods and service classes per name, by length', x=[int(v) for v in L['length']], xlabel='letters',
                    ylabel='mean number of classes', zero=True, digits=1,
                    series=[series('dictionary-word names', L.dict_classes, 1), series('invented names', L.coined_classes, 1)])]))
    # 5: S3
    co = S('s3_coefficients')
    feats = list(co.feature.unique())
    ser = []
    for t in ['wiki_attention', 'web_attention']:
        d = co[co.target == t].set_index('feature').reindex(feats)
        ser.append(series(t, d.coef, lo=vals(d.lo), hi=vals(d.hi)))
    out.append(dict(type='dots', title='Name features and popularity, with 95% intervals', rows=feats, ref=0, digits=3,
                    xlabel='change in popularity (standard deviations)', series=ser))
    # 6: S6
    od = S('s6_odds')
    feats = list(od[od.model == 'main: 1990-2003'].feature)
    ser = []
    for mod, sub in od.groupby('model', sort=False):
        t = sub.set_index('feature').reindex(feats)
        main = mod.startswith('main')
        ser.append(series(mod, t.odds_ratio, **(dict(lo=vals(t.lo), hi=vals(t.hi)) if main else dict(minor=True))))
    out.append(dict(type='dots', title='Canada: odds of renewal for each name property', rows=feats, ref=1, digits=2,
                    xlabel='odds of renewal (1 = no difference)', series=ser))
    # 7: S7
    a7 = od[od.model == 'main: 1990-2003'].set_index('feature')
    us = S('s7_odds')
    b7 = us[us.model == 'main: 1990-2003'].set_index('feature').reindex(a7.index)
    out.append(dict(type='dots', title='Renewal in Canada and the United States, 95% intervals', rows=list(a7.index), ref=1, digits=2,
                    xlabel='odds of renewal (1 = no difference)',
                    series=[series(n, t.odds_ratio, lo=vals(t.lo), hi=vals(t.hi)) for n, t in [('Canada', a7), ('United States', b7)]]))
    # 8: S8
    e8 = S('s8_effects')
    rats = list(e8.rating.unique())
    ser = []
    for o in e8.outcome.unique():
        t = e8[e8.outcome == o].set_index('rating').reindex(rats)
        ser.append(series(o, t['pct_change'], 1, lo=vals(t.lo, 1), hi=vals(t.hi, 1)))
    out.append(dict(type='dots', title='Word ratings against choosing and keeping the word', rows=rats, ref=0, digits=1,
                    xlabel='% change per one standard deviation of the rating', series=ser))
    # 9-10: S9
    ng = S('s9_ngram_summary')
    out.append(dict(type='lines', panels=[dict(title='Brand name against word, by sequence length', x=[int(v) for v in ng.letters],
                    xlabel='sequence length (characters)', ylabel='AUC', ref=.5, domain=[.45, .85], digits=3, series=[series('AUC', ng.auc)])]))
    gc = S('s9_group_correlation').set_index('Unnamed: 0')
    out.append(heat(gc.index, gc.columns, gc.values, [0, 1], 'How alike groups are (2-3 letter profiles)', 'correlation'))
    # 11-12: S10
    mm = S('s10_names_models')
    out.append(dict(type='bars', title='Held-out score of each model', rows=list(mm.model), digits=3, ref=.5, domain=[.45, .82],
                    xlabel='held-out AUC, name against word', series=[series('AUC', mm.auc, err=vals(mm.auc_sd, 4))]))
    cal, pts = S('s10_calibration'), S('s10_pca_points')
    groups = [dict(name=n, x=vals(pts[pts.brand == v].PC1, 2), y=vals(pts[pts.brand == v].PC2, 2)) for v, n in [(0, 'words'), (1, 'brand names')]]
    out.append(dict(type='multi', items=[
        dict(type='lines', panels=[dict(title='Are the probabilities honest?', x=vals(cal.predicted), numeric=True, xlabel='predicted probability of brand',
             ylabel='observed share', diagonal=True, domain=[0, 1], digits=3, series=[series('observed share', cal.observed)])]),
        dict(type='scatter', panels=[dict(title='Two main directions of form', groups=groups)], xlabel='PC1', ylabel='PC2')]))
    # 13-15: S11
    sc, cm, mp = S('s11_clusters'), S('s11_combined'), S('s11_map_points')
    panels = []
    for unit in ['brands', 'dictionary', 'combined']:
        g = []
        for view in ['spelling', 'shape']:
            t = sc[(sc.unit == unit) & (sc['view'] == view)]
            g.append(dict(name=view, x=vals(t.excess), y=vals(t.stability), labels=[f'{r.group}: {r.verdict}' for r in t.itertuples()]))
        panels.append(dict(title=unit, groups=g, vline=.02, hline=.6))
    out.append(dict(type='scatter', panels=panels, shared=True, size=4, xlabel='silhouette above null', ylabel='stability (ARI)'))
    t = cm[cm['view'] == 'spelling'].sort_values('v_brand_vs_word', ascending=False)
    out.append(dict(type='bars', title='What the letter clusters follow, per language', rows=list(t.lang), digits=2,
                    xlabel="Cramer's V (0 none, 1 fully)",
                    series=[series('brand name against dictionary word', t.v_brand_vs_word),
                            series('between countries (2+ with 30+ brands)', t.v_between_places)]))
    panels = []
    for lang in mp.lang.unique():
        g = []
        for typ in ['dictionary word', 'brand']:
            q = mp[(mp.lang == lang) & (mp.type == typ)]
            g.append(dict(name=typ, x=vals(q.x, 1), y=vals(q.y, 1)))
        panels.append(dict(title=str(lang), groups=g))
    out.append(dict(type='scatter', panels=panels, bare=True, xlabel='', ylabel=''))
    # 16: S12
    D, ag = A('ranked_pool'), A('agreement_spearman')
    M = ag.set_index(ag.columns[0])
    out.append(dict(type='multi', items=[
        dict(type='scatter', panels=[dict(title='Every candidate: old rank against new', groups=[dict(name='candidates',
             x=[int(v) for v in D.pool_rank], y=[int(v) for v in D.new_rank], labels=list(D['name']))])], reverse=True, size=1.3,
             xlabel='old rank', ylabel='new rank'),
        heat(M.index, M.columns, M.values, [-1, 1], 'Rank agreement between old score and new dimensions', 'rank correlation', 2, True)]))
    # 17-18: S13
    cn, tr = S('s13_countries'), S('s13_trends')
    names = sorted(set(cn.country_a) | set(cn.country_b))
    H = pd.DataFrame(np.nan, index=names, columns=names)
    for r in cn.itertuples():
        H.loc[r.country_a, r.country_b] = H.loc[r.country_b, r.country_a] = r.auc
    order = H.mean().sort_values().index
    H = H.loc[order, order]
    out.append(heat(order, order, H.values, [.5, .85], "Telling one country's brand names from another's", 'AUC (0.5 = cannot tell apart)'))
    panels = []
    for c in ['invented', 'ends_a_o_i', 'rare_letters']:
        wide = tr.pivot(index='year', columns='owners', values=c)
        panels.append(dict(title=c, x=[int(v) for v in wide.index], xlabel='filing year', digits=3,
                           series=[series(str(o), wide[o], 4) for o in wide.columns]))
    out.append(dict(type='lines', panels=panels))
    return out
