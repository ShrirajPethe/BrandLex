"""S15. Quality control: recompute every significant number written in the report's prose (and STATUS.md) from the result tables.
Each row: the claim, the value found, and whether it holds. Writes outputs/study/qc_claims.csv; exits 1 if any claim fails."""
import os, sys, numpy as np, pandas as pd
from common import G

S = 'outputs/study'
R = lambda f: pd.read_csv(f'{S}/{f}.csv')
A = lambda f: pd.read_csv(f'outputs/apply/{f}.csv')
rows = []


def check(section, claim, found, ok):
    rows.append(dict(section=section, claim=claim, found=found, holds='yes' if ok else 'NO'))


def near(x, v, tol):
    return abs(x - v) <= tol


P, F = R('s1_pairs'), R('s1_features')
freq = P[P.word_source == 'everyday frequency list']
t = F[F.feature == 'typicality']
check('S1', '29 pairs analysed, 17 with a frequency list', f'{len(P)}, {len(freq)}', len(P) == 29 and len(freq) == 17)
check('S1', 'typicality lower in brands in every pair, all q<0.05', f'max d {t.d.max():.2f}, max q {t.q.max():.1e}', (t.d < 0).all() and (t.q < .05).all())
check('S1', '261 tests', len(F), len(F) == 261)
check('S1', 'median AUC 0.75 letters, 0.84 rule (frequency pairs)', f'{freq.auc_char.median():.3f}, {freq.auc_rule.median():.3f}', near(freq.auc_char.median(), .75, .006) and near(freq.auc_rule.median(), .84, .006))
e = P.dropna(subset=['pct_brands_more_english_than_local'])
more = e.pct_brands_more_english_than_local > e.pct_words_more_english_than_local
check('S1', 'more English-like in 11 of 12 pairs, Norway the exception', f'{more.sum()} of {len(e)}; exception {list(e[~more].pair)}', more.sum() == 11 and len(e) == 12 and list(e[~more].pair) == ['NO-nb'])
rom = P[P.word_source != 'everyday frequency list']
check('S1', 'romanised-pair letter AUC 0.76-0.98', f'letters {rom.auc_char.min():.2f}-{rom.auc_char.max():.2f}; rule {rom.auc_rule.min():.2f}-{rom.auc_rule.max():.2f}', near(rom.auc_char.min(), .76, .006) and near(rom.auc_char.max(), .98, .006))

c, sm = R('s2_classes_by_length'), R('s2_same_vs_other').iloc[0]
ratio = c.dict_classes / c.coined_classes
check('S2', 'dictionary names span 1.7-2.8x the classes at every length', f'{ratio.min():.2f}-{ratio.max():.2f}', near(ratio.min(), 1.7, .06) and near(ratio.max(), 2.8, .06))
check('S2', 'within 0.641 vs other 0.624', f'{sm.same_category:.3f} vs {sm.other_category:.3f}', near(sm.same_category, .641, .001) and near(sm.other_category, .624, .001))

fit, ag, sj = R('s3_fit'), R('s3_measure_agreement').iloc[0], R('s3_subjective')
check('S3', 'name features add about 1-2% of variance', ', '.join(f'{g:.3f}' for g in fit.gain), fit.gain.between(.005, .025).all())
check('S3', 'measure agreement 0.31', f'{ag.iloc[1]:.3f}', near(ag.iloc[1], .31, .006))
cw = sj[(sj.target == 'wiki_attention') & (sj.rating == 'concreteness')].iloc[0]
check('S3', 'concrete words and Wikipedia attention rho 0.29, n=380', f'{cw.rho:.3f}, n={cw.n}', near(cw.rho, .29, .006) and cw.n == 380)

s4 = R('s4_classical_languages')
check('S4', 'classical-language matches mostly under 4%', f'{100 * (s4.pct < 4).mean():.0f}% of cells under 4', (s4.pct < 4).mean() > .7)
acc = R('s4_accent')
check('S4', 'no accent difference (intervals include zero)', f'{(acc.diff_points.abs() <= acc.ci_points).sum()} of {len(acc)}', (acc.diff_points.abs() <= acc.ci_points).all())

co, k, k2, au = R('s6_cohort').iloc[0], R('s6_by_kind').set_index('kind').renewed_share, R('s6_by_kind_never_filed_before').set_index('kind')['mean'], R('s6_auc')
check('S6', '161,190 marks, 44% renewed', f'{int(co.n_main)}, {co.renewed_share:.3f}', co.n_main == 161190 and near(co.renewed_share, .44, .006))
check('S6', 'raw 50% dictionary vs 47% invented', f"{k['one dictionary word']:.3f} vs {k['one invented word']:.3f}", near(k['one dictionary word'], .50, .006) and near(k['one invented word'], .47, .006))
check('S6', 'never filed before: 46% vs 45%', f"{k2['one dictionary word']:.3f} vs {k2['one invented word']:.3f}", near(k2['one dictionary word'], .46, .006) and near(k2['one invented word'], .45, .006))
check('S6', 'AUC 0.56 to 0.59; name adds under 0.03', f'{au.auc.iloc[0]:.3f} to {au.auc.iloc[2]:.3f}', au.auc.iloc[2] - au.auc.iloc[0] < .03 and near(au.auc.iloc[2], .59, .006))

co7, k7, a7, o6, o7 = R('s7_cohort').iloc[0], R('s7_by_kind_never_filed_before').set_index('kind')['mean'], R('s7_auc'), R('s6_odds'), R('s7_odds')
check('S7', '860,824 marks, 31% renewed', f'{int(co7.n_main)}, {co7.renewed_share:.3f}', co7.n_main == 860824 and near(co7.renewed_share, .31, .006))
m = o6[o6.model == 'main: 1990-2003'].merge(o7[o7.model == 'main: 1990-2003'], on='feature', suffixes=('_ca', '_us'))
clear = m[(m.q_ca < .05) | (m.q_us < .05)]
same = ((clear.odds_ratio_ca - 1) * (clear.odds_ratio_us - 1) > 0).sum()
check('S7', '13 of 13 clear effects point the same way', f'{same} of {len(clear)}', same == len(clear) == 13)
check('S7', 'five times more marks than Canada', f'{co7.n_main / co.n_main:.1f}x', near(co7.n_main / co.n_main, 5, .5))
check('S7', 'never filed: dictionary and invented equal; AUC about 0.57', f"{k7['one dictionary word']:.3f} vs {k7['one invented word']:.3f}; {a7.auc.iloc[2]:.3f}", near(k7['one dictionary word'], k7['one invented word'], .005) and near(a7.auc.iloc[2], .57, .006))

s8 = R('s8_summary').iloc[0]
check('S8', '13,159 words, 36,050 US marks, agreement 0.80', f'{int(s8.words)}, {int(s8.us_marks_tested)}, {s8.us_ca_agreement:.3f}', s8.words == 13159 and s8.us_marks_tested == 36050 and near(s8.us_ca_agreement, .80, .006))
ef = R('s8_effects')
pl = ef[ef.rating == 'pleasant']
ren = pl[pl.outcome.str.contains('renew', case=False)]
check('S8', 'pleasant words: renewal not significant', ', '.join(f'{v:.1f}% (q={q:.2f})' for v, q in zip(ren['pct_change'], ren.q)), len(ren) > 0 and (ren.q > .05).all())
for who, v in [('(US)', 52.5), ('(Canada)', 32)]:
    x = pl[pl.outcome.str.contains(who, regex=False) & pl.outcome.str.contains('choosing')]
    check('S8', f'pleasant words chosen more {who}: about +{v:.0f}% per SD', f'{x['pct_change'].iloc[0]:.1f}', near(x['pct_change'].iloc[0], v, 1.5))

ng, gc = R('s9_ngram_summary'), R('s9_group_correlation').set_index('Unnamed: 0') if 'Unnamed: 0' in R('s9_group_correlation') else R('s9_group_correlation').set_index(R('s9_group_correlation').columns[0])
check('S9', 'three letters separate best', f"best {ng.letters[ng.auc.idxmax()]} letters", ng.letters[ng.auc.idxmax()] == 3)
g = gc.where(~np.eye(len(gc), dtype=bool))
check('S9', 'the two trademark registers are the closest pair', f"{g.loc['US trademarks', 'Canada trademarks']:.2f} vs max {np.nanmax(g.values):.2f}", near(g.loc['US trademarks', 'Canada trademarks'], np.nanmax(g.values), 1e-9))

nm, cal, cl, rm = R('s10_names_models').set_index('model').auc, R('s10_calibration'), R('s10_clusters'), R('s10_renewal_models')
check('S10', '25,228 names; letters 0.78 beat every 9-measure model', f"{nm['letter sequences 2-4']:.3f} vs best {nm.filter(like='(9 measures)').max():.3f}", nm['letter sequences 2-4'] > nm.filter(like='(9 measures)').max())
low, high = cal.iloc[:3], cal.iloc[-3:]
check('S10', 'calibration: overconfident at both ends (low end predicts too low, high end too high)', f'low observed-predicted {(low.observed - low.predicted).mean():+.3f}; high {(high.observed - high.predicted).mean():+.3f}', (low.observed > low.predicted).all() and (high.observed < high.predicted).all())
check('S10', 'no clusters: silhouette about 0.2', f'{cl.silhouette.min():.2f}-{cl.silhouette.max():.2f}', cl.silhouette.max() < .25)
a = rm.groupby('features').auc
check('S10', 'renewal: about 0.51 without the name, 0.57-0.58 with it', '; '.join(f'{k}: {v.min():.3f}-{v.max():.3f}' for k, v in a), near(a.max()['year + owner country'], .515, .005) and near(a.max()['year + owner country + name'], .58, .005))

s11, sk, cm = R('s11_clusters'), R('s11_skipped'), R('s11_combined')
b = s11[(s11.unit == 'brands') & (s11['view'] == 'spelling')]
check('S11', 'brand spelling: no natural groups in any of 35 pairs', f"{(b.verdict == 'no natural groups').sum()} of {len(b)}", len(b) == 35 and (b.verdict == 'no natural groups').all())
check('S11', '33 pairs have too few brands', int((sk.unit == 'brands').sum()), (sk.unit == 'brands').sum() == 33)
check('S11', 'between-country V at most 0.23', f'{cm.v_between_places.max():.3f}', near(cm.v_between_places.max(), .23, .006))
av = R('s11_accents').iloc[1].v_cluster_vs_accent
check('S11', 'same words: cluster follows accent V about 0.33', f'{av:.3f}', near(av, .33, .006))

sm, ov, D, agr = A('summary').iloc[0], A('overlap_old_new'), A('ranked_pool'), A('agreement_spearman').set_index('Unnamed: 0')
check('S12', '19,857 candidates, 24,468 brands, 23,397 words', f'{int(sm.candidates)}, {int(sm.train_brands)}, {int(sm.train_words)}', (sm.candidates, sm.train_brands, sm.train_words) == (19857, 24468, 23397) and len(D) == 19857)
check('S12', 'old and new agree weakly (about 0.2)', f"{agr.loc['heuristic_score', 'composite']:.2f}", near(agr.loc['heuristic_score', 'composite'], .2, .03))
check('S12', '0 of old top 30, 2 of top 100, 156 of 1,000', str(ov.shared_with_old_shortlist.tolist()), ov.shared_with_old_shortlist.tolist() == [0, 2, 156])
check('S12', '24 stable, 176 Pareto, spread 0.10', f'{int(sm.robust_top100)}, {int(sm.pareto)}, {sm.median_model_sd:.3f}', sm.robust_top100 == 24 and sm.pareto == 176 and near(sm.median_model_sd, .10, .006))
x = D.excluded_from_picks.fillna('').value_counts()
check('S12', 'excluded: 760 listed brands only; 2,880 flagged for review', f"{x.get('already a listed brand', 0)}, {int(D.review_flags.notna().sum())}", x.get('already a listed brand', 0) == 760 and D.review_flags.notna().sum() == 2880 and set(x.index) == {'', 'already a listed brand'})
check('S12', '7,278 with no identical filing or listed name', int(D.no_exact_use_found.sum()), D.no_exact_use_found.sum() == 7278)
lists = sorted(f[9:-4] for f in os.listdir(f'{G}/raw') if f.startswith('badwords_'))
check('S12', 'rude-word lists cover seven languages', ' '.join(lists), len(lists) == 7)

lk, cn, tr = R('s13_leakage'), R('s13_countries'), R('s13_trends')
check('S13', 'AUC 0.78; 0.84 without listed words; shuffled 0.50', ', '.join(f'{v:.3f}' for v in lk.auc), near(lk.auc[0], .78, .006) and near(lk.auc[2], .84, .006) and near(lk.auc[3], .50, .01))
pair = lambda p, q: cn[((cn.country_a == p) & (cn.country_b == q)) | ((cn.country_a == q) & (cn.country_b == p))].auc.iloc[0]
near4 = [pair(p, q) for i, p in enumerate(['US', 'AU', 'CA', 'NL']) for q in ['US', 'AU', 'CA', 'NL'][i + 1:]]
check('S13', 'US, AU, CA, NL lists hard to tell apart (0.50-0.63)', f'{min(near4):.2f}-{max(near4):.2f}', max(near4) <= .635)
check('S13', 'DE vs IT 0.82', f"{pair('DE', 'IT'):.3f}", near(pair('DE', 'IT'), .82, .006))
check('S13', 'country samples 160 to 1,200 names a side', f'{cn.per_side.min()}-{cn.per_side.max()}', cn.per_side.min() == 160)
inv = tr.pivot(index='year', columns='owners', values='invented')
check('S13', 'foreign filers jump to 84% invented; US drifts slowly', f"outside 2015 {inv['outside US'][2015]:.2f}, 2020 {inv['outside US'][2020]:.2f}; US range {inv.US.min():.2f}-{inv.US.max():.2f}", inv['outside US'][2020] > .8 and inv.US.max() - inv.US.min() < .1)

W = A('rating_power').set_index(['pair_spread_sd', 'true_share_choosing_higher_score', 'raters']).chance_of_detecting
for sd in (.5, 1.0):
    check('S14', f'spread {sd}: 15 raters detect 60% with 80%+; 10 detect 65%; 5 give about 1/3 at 60%; 40 miss 55%', f"{W[sd, .6, 15]:.2f}, {W[sd, .65, 10]:.2f}, {W[sd, .6, 5]:.2f}, {W[sd, .55, 40]:.2f}", W[sd, .6, 15] >= .8 and W[sd, .65, 10] >= .8 and .28 <= W[sd, .6, 5] <= .4 and W[sd, .55, 40] < .8)
check('S14', 'false-alarm rate of the test near 5%', f"{W.xs(.5, level=1).min():.3f}-{W.xs(.5, level=1).max():.3f}", W.xs(.5, level=1).between(.03, .075).all())

Q = pd.DataFrame(rows)
Q.to_csv(f'{S}/qc_claims.csv', index=False)
print(Q.to_string(index=False))
print('\nfailed:', int((Q.holds == 'NO').sum()), 'of', len(Q))
sys.exit(int((Q.holds == 'NO').any()))
