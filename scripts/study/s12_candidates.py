"""S12. Apply the study to the whole candidate pool (outputs/ranked_pool.csv, which is only read). Writes a new run folder outputs/apply/.
Dimensions, each a 0-100 percentile within the pool, higher = better:
  SUPPORTED by the study : brandlike (looks like brand names rather than English words; S10), uncrowded (same text filed/listed less; S2, S6, S7)
  HEURISTIC, not validated: ease (pronounce, spell, length rules of the old kit), travel (spelling natural in many languages, no rude match)
Reported but not in the composite: distinct_en/distinct_hi (S1), pleasant (human rating, rated words only; S8), familiarity.
None of this measures success, preference or legal availability. Downloads nothing."""
import os, numpy as np, pandas as pd, duckdb
from scipy import sparse
from scipy.stats import spearmanr
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from rapidfuzz import fuzz, process
from wordfreq import top_n_list
from common import *
from s9_patterns import length_matched

RUN = 'outputs/apply'
DIMS = ['brandlike', 'uncrowded', 'ease', 'travel']
WEIGHTS = dict(brandlike=.30, uncrowded=.30, ease=.25, travel=.15)
LANGS = ['en', 'es', 'fr', 'de', 'it', 'pt', 'nl', 'id', 'tr']      # spelling naturalness; Hindi (romanised) added below


def pct(x):
    return pd.Series(np.asarray(x, float)).rank(pct=True).to_numpy() * 100


def ngrams(w):
    s = f'^{w}$'
    return [s[i:i + n] for n in (2, 3, 4) for i in range(len(s) - n + 1)]


def brandlike(cands, boots=25):
    """Letter sequences + 9 measures. Every candidate is kept out of the training data. Returns mean score and its spread over refits."""
    rng = np.random.default_rng(0)
    out = set(cands)
    N = names()
    brands = sorted(set(N.name_key) - out)
    vocab = [w for w in top_n_list('en', 80000) if w.isascii() and w.isalpha() and 3 <= len(w) <= 20]
    vocab = list(rng.permutation(vocab))
    typical = Trigram(vocab[::2])
    words = length_matched([w for w in vocab[1::2] if w not in set(brands) and w not in out], brands)
    keys = brands + words
    y = np.r_[np.ones(len(brands)), np.zeros(len(words))]
    vec = CountVectorizer(analyzer=ngrams, min_df=3)
    T, Tc = vec.fit_transform(keys), vec.transform(cands)

    def form(k):
        F = form_features(k)
        F['typicality'] = [typical.score(w) for w in k]
        return F.to_numpy()
    F = form(keys)
    sc = StandardScaler().fit(F)
    X = sparse.hstack([T, sparse.csr_matrix(sc.transform(F))]).tocsr()
    Xc = sparse.hstack([Tc, sparse.csr_matrix(sc.transform(form(cands)))]).tocsr()
    P = []
    for _ in range(boots):
        i = rng.integers(0, len(y), len(y))
        P.append(LogisticRegression(C=.3, max_iter=2000).fit(X[i], y[i]).predict_proba(Xc)[:, 1])
    P = np.array(P)
    return P.mean(0), P.std(0), len(brands), len(words)


def register(cands):
    """How often the exact text was filed: US word marks (distinct owners) and Canadian marks."""
    c = duckdb.connect()
    c.register('cand', pd.DataFrame({'k': cands}))
    out = pd.DataFrame(index=pd.Index(cands, name='k'))
    for tag, path in [('us', f'{OUT}/cache/us_word_marks.parquet'), ('ca', f'{OUT}/cache/ca_word_marks.parquet')]:
        d = c.execute(f"""SELECT k, count(*) {tag}_filings, count(DISTINCT upper(trim(owner))) {tag}_owners FROM
            (SELECT lower(regexp_replace(mark, '[^A-Za-z]', '', 'g')) k, owner FROM read_parquet('{path}') WHERE NOT regexp_matches(mark, '[0-9]'))
            WHERE k IN (SELECT k FROM cand) GROUP BY k""").df().set_index('k')
        out = out.join(d)
    return out.fillna(0).astype(int)


def nearest(cands, corpus):
    best, who = np.zeros(len(cands)), np.empty(len(cands), object)
    corpus = np.array(corpus, object)
    for s in range(0, len(cands), 1000):
        part = cands[s:s + 1000]
        M = process.cdist(part, list(corpus), scorer=fuzz.ratio, workers=-1)
        for i, w in enumerate(part):
            M[i, corpus == w] = 0            # the name itself is reported separately as an exact match
        j = M.argmax(1)
        best[s:s + 1000], who[s:s + 1000] = M[np.arange(len(part)), j], corpus[j]
    return best, who


def languages(cands):
    wf = wordfreq()
    models = {l: Trigram(wf[wf.lang == l].sort_values('zipf', ascending=False).key.head(15000)) for l in LANGS}
    hi = world()
    models['hi'] = Trigram(hi[hi.lang == 'hi'].key.drop_duplicates())
    P = pd.DataFrame({l: pct([m.score(w) for w in cands]) for l, m in models.items()})
    used = wf[(wf.lang != 'en') & (wf.zipf >= 3) & wf.key.isin(set(cands)) & (wf.word.str.lower() == wf.key)]
    other = used.groupby('key').lang.agg(lambda x: ' '.join(sorted(set(x))[:8]))
    w = pd.read_parquet(f'{G}/lexicons/world_lexicon.parquet', columns=['lang', 'key', 'gloss'])
    ind = w[w.lang.isin(['hi', 'mr', 'ta', 'te', 'kn', 'ml', 'bn', 'gu', 'pa', 'ur', 'sa']) & w.key.isin(set(cands)) & w.gloss.notna()]
    indic = ind.drop_duplicates(['key', 'lang']).groupby('key').apply(lambda x: '; '.join(f'{r.lang}: {str(r.gloss)[:50]}' for r in x.head(3).itertuples()), include_groups=False)
    bad = set()
    for f in os.listdir(f'{G}/raw'):
        if f.startswith('badwords_'):
            bad |= {key(x) for x in open(f'{G}/raw/{f}', encoding='utf-8').read().split('\n')}
    bad = {b for b in bad if len(b) >= 4}
    rude = [next((b for b in bad if b == c or (len(b) >= 5 and b in c)), '') for c in cands]
    return P, pd.Series(cands).map(other).fillna(''), pd.Series(cands).map(indic).fillna(''), np.array(rude, object)


def composite(D, w):
    return D[DIMS].to_numpy() @ np.array([w[d] for d in DIMS])


def pareto(M):
    """True where no other row is at least as good on every column and better on one."""
    order = np.argsort(-M.sum(1), kind='stable')
    front, keep = np.zeros((0, M.shape[1])), np.zeros(len(M), bool)
    for i in order:
        if not len(front) or not ((front >= M[i]).all(1) & (front > M[i]).any(1)).any():
            keep[i] = True
            front = np.vstack([front, M[i]])
    return keep


def diverse(df, n, limit=80):
    """Best first, skipping near copies of names already chosen."""
    chosen = []
    for i, w in zip(df.index, df.name):
        if not process.extractOne(w, [c for _, c in chosen], scorer=fuzz.ratio, score_cutoff=limit):
            chosen.append((i, w))
            if len(chosen) == n:
                break
    return df.loc[[i for i, _ in chosen]]


def run():
    os.makedirs(RUN, exist_ok=True)
    pool = pd.read_csv('outputs/ranked_pool.csv')
    cands = pool.name.astype(str).tolist()
    assert len(set(cands)) == len(cands)
    D = pool[['name', 'family', 'pool_rank', 'shortlist_rank', 'heuristic_score', 'n_syll', 'n_chars', 'zipf', 'valence', 'potency', 'roundness', 'flags', 'lexname', 'phones']].copy()
    ety = pd.read_csv(f'{G}/processed/etymology.csv', usecols=['word', 'deep_family'], low_memory=False).dropna().drop_duplicates('word')
    D['origin_family'] = D.name.map(ety.set_index('word').deep_family).where(D.family == 'dictionary')

    p, sd, nb, nw = brandlike(cands)
    D['brand_model'], D['brand_model_sd'] = p, sd
    print('model trained on', nb, 'brand names and', nw, 'words', flush=True)
    R = register(cands).reset_index(drop=True)
    D = pd.concat([D, R], axis=1)
    every = set(pd.read_parquet('outputs/nlp_study/names_with_subgroups.parquet', columns=['name_key']).name_key)
    D['exact_curated_brand'] = D.name.isin(set(names().name_key))
    D['exact_any_listed_name'] = D.name.isin(every)
    D['nearest_listed_sim'], D['nearest_listed'] = nearest(cands, sorted(names().name_key))
    print('register and collisions done', flush=True)
    P, D['word_in_languages'], D['indic_meaning'], D['rude_match'] = languages(cands)

    D['brandlike'] = pct(D.brand_model)
    crowd = np.log1p(D.us_owners) + np.log1p(D.ca_owners) + D.exact_any_listed_name * 1.0 + (D.nearest_listed_sim - 70).clip(lower=0) / 10
    D['uncrowded'] = pct(-crowd)
    D['no_exact_use_found'] = (D.us_filings == 0) & (D.ca_filings == 0) & ~D.exact_any_listed_name     # in these files only; not clearance
    D['ease'] = pct(.45 * pool.pronounce + .35 * pool.spell + .20 * pool.length)
    natural = P[LANGS + ['hi']].mean(axis=1)
    D['travel'] = pct(natural) * np.where(D.rude_match == D.name, 0, 1)
    D['distinct_en'], D['distinct_hi'] = 100 - P.en, 100 - P.hi
    D['pleasant'] = D.valence
    D['familiarity'] = pct(D.zipf)

    D['composite'] = composite(D, WEIGHTS)
    D['brand_model_lo'], D['brand_model_hi'] = (D.brand_model - 1.96 * D.brand_model_sd).clip(0, 1), (D.brand_model + 1.96 * D.brand_model_sd).clip(0, 1)
    # Meaning and sensitive-string checks are REVIEW FLAGS, not verdicts: a low pleasantness rating, a medical or industry word, or a
    # rude string inside an ordinary word (connect, ballet, specialist) does not make a name unsuitable. Only an exact rude word is excluded.
    exact_rude = D.rude_match == D.name
    D['review_flags'] = [' | '.join(x for x in f if x) for f in zip(
        np.where((D.family == 'dictionary') & (D.valence < 4.5), 'rated below neutral in pleasantness', ''),
        np.where((D.family == 'dictionary') & D.lexname.isin(['noun.body', 'noun.state', 'noun.feeling']), 'body, state or feeling word', ''),
        np.where((D.rude_match != '') & ~exact_rude, 'contains the string "' + D.rude_match.astype(str) + '" (check)', ''))]
    D['meaning_rated'] = D.valence.notna()
    D['excluded_from_picks'] = np.select([exact_rude, D.exact_curated_brand], ['exact rude word', 'already a listed brand'], '')

    # sensitivity: 2,000 random weightings (uniform over all mixes) of the four dimensions
    rng = np.random.default_rng(1)
    W = rng.dirichlet(np.ones(len(DIMS)), 2000)
    M = D[DIMS].to_numpy()
    ok = (D.excluded_from_picks == '').to_numpy()
    ranks, top100, top1000 = [], np.zeros(len(D)), np.zeros(len(D))
    for w in W:
        s = np.where(ok, M @ w, -1)
        r = np.empty(len(D), int)
        r[np.argsort(-s, kind='stable')] = np.arange(1, len(D) + 1)
        ranks.append(r)
        top100 += r <= 100
        top1000 += r <= 1000
    ranks = np.array(ranks, np.int32)
    D['rank_low'], D['rank_median'], D['rank_high'] = np.percentile(ranks, [5, 50, 95], axis=0).astype(int)
    D['share_of_weightings_top100'], D['share_of_weightings_top1000'] = top100 / len(W), top1000 / len(W)
    D['pareto'] = False
    D.loc[ok, 'pareto'] = pareto(M[ok])
    for d in DIMS + ['distinct_en', 'distinct_hi', 'pleasant']:
        D[f'rank_{d}'] = D[d].rank(ascending=False, method='min')
    D = D.sort_values(['composite', 'name'], ascending=[False, True]).reset_index(drop=True)
    D['new_rank'] = np.arange(1, len(D) + 1)
    D['rank_change'] = D.pool_rank - D.new_rank           # positive = moved up
    picks = D[D.excluded_from_picks == '']
    D.to_csv(f'{RUN}/ranked_pool.csv', index=False)
    top1000 = diverse(picks, 1000, 85)
    top1000.to_csv(f'{RUN}/top_1000.csv', index=False)
    diverse(top1000, 100, 70).to_csv(f'{RUN}/top_100.csv', index=False)
    diverse(top1000, 30, 60).to_csv(f'{RUN}/top_30.csv', index=False)
    diverse(picks[picks.review_flags == ''], 100, 70).to_csv(f'{RUN}/top_100_unflagged.csv', index=False)
    diverse(picks[picks.no_exact_use_found], 100, 70).to_csv(f'{RUN}/top_100_no_exact_use.csv', index=False)
    D[D.pareto].to_csv(f'{RUN}/pareto.csv', index=False)
    diverse(picks.sort_values(['share_of_weightings_top100', 'composite'], ascending=False), 100, 70).to_csv(f'{RUN}/robust_100.csv', index=False)
    pd.concat([picks.nlargest(100, d).assign(dimension=d) for d in DIMS + ['distinct_en', 'distinct_hi']]).to_csv(f'{RUN}/top_by_dimension.csv', index=False)
    pd.concat([g.head(50) for _, g in picks.groupby('family')]).to_csv(f'{RUN}/top_by_family.csv', index=False)

    # comparisons
    cols = ['heuristic_score'] + DIMS + ['composite']
    pd.DataFrame(spearmanr(D[cols]).statistic, index=cols, columns=cols).to_csv(f'{RUN}/agreement_spearman.csv')
    old = pool.sort_values('pool_rank').name.tolist()
    short = pd.read_csv('outputs/shortlist.csv').name.tolist()
    new = top1000.name.tolist()
    pd.DataFrame([dict(top=n, shared_with_old_pool=len(set(picks.name.head(n)) & set(old[:n])), shared_with_old_shortlist=len(set(new[:n]) & set(short[:n])))
                  for n in (30, 100, 1000)]).to_csv(f'{RUN}/overlap_old_new.csv', index=False)
    show = ['name', 'family', 'pool_rank', 'new_rank', 'rank_change'] + DIMS
    inshort = D[D.shortlist_rank.notna()]
    pd.concat([inshort.nlargest(20, 'rank_change').assign(group='old shortlist, moved up most'),
               inshort.nsmallest(20, 'rank_change').assign(group='old shortlist, moved down most'),
               top1000.head(200)[top1000.head(200).shortlist_rank.isna()].head(30).assign(group='overlooked: new top 200, not in old shortlist')]
              )[['group'] + show + ['excluded_from_picks']].to_csv(f'{RUN}/movers.csv', index=False)
    base = D.composite.rank()
    rows = []
    for d in DIMS:
        w = {k: (0 if k == d else v) for k, v in WEIGHTS.items()}
        s = pd.Series(composite(D, w))
        rows.append(dict(dimension=d, weight=WEIGHTS[d], rank_correlation_without_it=spearmanr(base, s).statistic,
                         top100_kept_without_it=len(set(D.name.head(100)) & set(D.name.iloc[s.sort_values(ascending=False).index[:100]]))))
    pd.DataFrame(rows).to_csv(f'{RUN}/ablation.csv', index=False)
    pd.DataFrame([dict(candidates=len(D), old_shortlist=len(short), excluded_exact_rude=int((D.excluded_from_picks == 'exact rude word').sum()),
                       flagged_for_review=int((D.review_flags != '').sum()), flagged_in_top100=int((pd.read_csv(f'{RUN}/top_100.csv').review_flags.fillna('') != '').sum()),
                       excluded_listed_brand=int((D.excluded_from_picks == 'already a listed brand').sum()), pareto=int(D.pareto.sum()),
                       robust_top100=int((D.share_of_weightings_top100 >= .5).sum()), train_brands=nb, train_words=nw,
                       median_model_sd=float(D.brand_model_sd.median()), filed_in_us=int((D.us_filings > 0).sum()),
                       listed_name_any_tier=int(D.exact_any_listed_name.sum()),
                       no_exact_use=int(D.no_exact_use_found.sum()), top100_no_exact_use=int(pd.read_csv(f'{RUN}/top_100.csv').no_exact_use_found.sum()))]).to_csv(f'{RUN}/summary.csv', index=False)
    print(pd.read_csv(f'{RUN}/summary.csv').T.to_string())
    for f in ['overlap_old_new', 'ablation', 'agreement_spearman']:
        print(pd.read_csv(f'{RUN}/{f}.csv').round(3).to_string(index=False))
    print(D.head(25)[show + ['rank_low', 'rank_high', 'us_owners']].round(0).to_string(index=False))


if __name__ == '__main__':
    run()
