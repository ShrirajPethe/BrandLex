"""S11. Clustering (a) separately: brand names and dictionary words of each language-region pair, and pronunciation dictionaries of each
English accent; (b) combined per language, with country/region/accent kept as a column. Every partition is compared with a structureless
copy of the same data (null) and refitted on random halves (stability). Reads existing files only; downloads nothing."""
import re, numpy as np, pandas as pd
from joblib import Memory
from scipy.stats import chi2_contingency
from sklearn.cluster import KMeans
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.manifold import TSNE
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.preprocessing import StandardScaler, normalize
from common import *
import s1_language_pairs as s1

KS = range(2, 9)
MEMO = Memory(f'{OUT}/cache/s11', verbose=0)     # finished partitions are reused if a run is interrupted
MIN_N = s1.MIN_N
s1.ROMANISED.add('zh')     # read Chinese from the Wiktionary lexicon; it has too few romanised keys to cluster, so it is reported as skipped
ACCENTS = {'American': ['General-American', 'US'], 'British': ['Received-Pronunciation', 'UK', 'British'], 'Australian': ['Australia', 'Australian'],
           'Canadian': ['Canada', 'Canadian'], 'New Zealand': ['New-Zealand'], 'Scottish': ['Scotland'], 'Irish': ['Ireland', 'Northern-Ireland'],
           'Indian / South Asian': ['India', 'South-Asia'], 'Philippine': ['Philippines'], 'Singapore': ['Singapore'],
           'South African': ['General-South-African', 'South-African', 'South-Africa']}


def clean_ipa(x):
    return re.sub(r'[\s/\[\]ˈˌ\.ˑ‿()\-]', '', x)


def embed(items, kind):
    """kind 'spelling': letter 2-3 grams -> SVD; 'sound': phoneme 1-3 grams -> SVD; 'shape': the 8 form measures."""
    if kind == 'shape':
        return StandardScaler().fit_transform(form_features(items)), None, None
    vec = TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 3) if kind == 'spelling' else (1, 3), min_df=3, sublinear_tf=True, lowercase=False)
    T = vec.fit_transform(items)
    Z = normalize(TruncatedSVD(min(30, T.shape[1] - 1), random_state=0).fit_transform(T))
    return Z, T, vec


def null_copy(items, kind, Z, rng):
    """Same size, same ingredients, no sequence/correlation structure: letters shuffled inside each word, or measures shuffled per column."""
    if kind == 'shape':
        return np.column_stack([rng.permutation(Z[:, j]) for j in range(Z.shape[1])])
    return embed([''.join(rng.permutation(list(w))) for w in items], kind)[0]


def fit(Z, k):
    return KMeans(k, n_init=4, random_state=0).fit(Z)


def sil(Z, lab):
    return silhouette_score(Z, lab, sample_size=min(3000, len(Z)), random_state=0)


@MEMO.cache
def cluster(items, kind, seed=0):
    rng = np.random.default_rng(seed)
    Z, T, vec = embed(items, kind)
    N = null_copy(items, kind, Z, rng)
    runs = [(k, fit(Z, k)) for k in KS]
    scores = [(sil(Z, m.labels_) - sil(N, fit(N, k).labels_), sil(Z, m.labels_), k, m) for k, m in runs]
    excess, s, k, m = max(scores, key=lambda x: x[0])
    ari = []
    for _ in range(3):
        o = rng.permutation(len(Z))
        a, b = fit(Z[o[:len(o) // 2]], k), fit(Z[o[len(o) // 2:]], k)
        ari.append(adjusted_rand_score(a.predict(Z), b.predict(Z)))
    stats = dict(n=len(items), k=k, silhouette=s, null_silhouette=s - excess, excess=excess, stability=float(np.mean(ari)))
    stats['verdict'] = ('clear groups' if s >= .25 and excess >= .05 and stats['stability'] >= .7 else
                        'weak but repeatable' if excess >= .02 and stats['stability'] >= .6 else 'no natural groups')
    return stats, m, Z, T, vec


def profile(items, kind, m, Z, T, vec):
    """Size, distinctive sequences, most central members and mean shape of each cluster."""
    items = np.array(items, dtype=object)
    F = form_features(items) if kind != 'sound' else None
    rows = []
    for c in range(m.n_clusters):
        idx = np.where(m.labels_ == c)[0]
        near = idx[np.argsort(((Z[idx] - m.cluster_centers_[c]) ** 2).sum(1))[:8]]
        r = dict(cluster=c + 1, n=len(idx), share_pct=100 * len(idx) / len(items), examples=' '.join(items[near]))
        if T is not None:
            d = np.asarray(T[idx].mean(0)).ravel() - np.asarray(T.mean(0)).ravel()
            r['typical_sequences'] = ' '.join(vec.get_feature_names_out()[np.argsort(d)[::-1][:6]].tolist()).replace('  ', ' ')
        if F is not None:
            f = F.iloc[idx].mean()
            r.update(mean_length=f.length, ends_vowel_pct=100 * f.ends_vowel, vowel_share_pct=100 * f.vowel_share)
        rows.append(r)
    return rows


def cramers(a, b):
    t = pd.crosstab(a, b)
    if min(t.shape) < 2:
        return np.nan, np.nan
    chi, p, *_ = chi2_contingency(t)
    return float(np.sqrt(chi / (t.values.sum() * (min(t.shape) - 1)))), float(p)


def brand_pairs():
    """(pair label, language, country, region, brand keys). Country pairs as in S1 plus Chinese; India-subcontinent regions by owner location."""
    n = names()
    single = n[n.country.fillna('').str.fullmatch('[A-Z]{2}')]
    out = [(f'{c}-{l}', l, c, '', sorted(single[single.country == c].name_key)) for c, l in s1.PAIRS + [('CN', 'zh'), ('TW', 'zh')]]
    reg = pd.read_parquet('outputs/regions/located_names.parquet')
    reg = reg[reg.main.str.fullmatch('[a-z]{3,20}', na=False)]
    lang = {'Hindi heartland': 'hi', 'Marathi-Konkani': 'mr', 'Kannada': 'kn', 'Tamil': 'ta', 'Telugu': 'te', 'Gujarati': 'gu', 'Punjabi': 'pa',
            'Bengali': 'bn', 'Malayali': 'ml', 'Sinhala': 'si', 'Sindhi-Baloch-Pashtun': 'ur', 'Nepali Himalaya': 'ne'}
    for (c, g), x in reg.groupby(['country', 'culture_group']):
        if g in lang:
            out.append((f'{c} {g}-{lang[g]}', lang[g], c, g, sorted(x.main.unique())))
    return out


def run():
    stats, prof, skipped = [], [], []
    pairs = brand_pairs()
    words = {}
    for l in sorted({p[1] for p in pairs}):
        words[l] = s1.vocab(l)

    def one(unit, label, lang, items, kind):
        st, m, Z, T, vec = cluster(items, kind)
        stats.append(dict(unit=unit, group=label, lang=lang, view=kind, **st))
        prof.extend(dict(unit=unit, group=label, view=kind, **r) for r in profile(items, kind, m, Z, T, vec))
        print(unit, label, kind, st['n'], st['k'], round(st['excess'], 3), round(st['stability'], 2), st['verdict'], flush=True)

    # (a) separate: brands of each pair, dictionary of each language
    used = set()
    for label, l, c, region, brands in pairs:
        if len(brands) < MIN_N:
            skipped.append(dict(group=label, unit='brands', n=len(brands), why=f'fewer than {MIN_N} brand names'))
            continue
        used.add(l)
        for kind in ('spelling', 'shape'):
            one('brands', label, l, brands, kind)
    for l in sorted(used):
        w, source = words[l]
        if len(w) < 800:
            skipped.append(dict(group=l, unit='dictionary', n=len(w), why='fewer than 800 words'))
            continue
        for kind in ('spelling', 'shape'):
            one('dictionary', f'{l} ({source})', l, w, kind)

    # (a) separate: pronunciation dictionary of each English accent
    a = pd.read_parquet(f'{G}/lexicons_accent/accent_pronunciations.parquet')
    a['word'] = a.word.str.lower()
    a = a[a.word.str.fullmatch('[a-z]{3,20}', na=False)]
    a['accent'] = a.accent_tag.map({t: k for k, v in ACCENTS.items() for t in v})
    a['p'] = a.ipa.map(clean_ipa)
    a = a.dropna(subset=['accent'])
    a = a[a.p.str.len() >= 2].drop_duplicates(['accent', 'word'])
    for acc in ACCENTS:
        x = a[a.accent == acc]
        if len(x) < 800:
            skipped.append(dict(group=acc, unit='accent dictionary', n=len(x), why='fewer than 800 words'))
            continue
        one('accent dictionary', acc, 'en', x.p.tolist(), 'sound')

    # (b) combined per language: every pair's brands (also the small ones) plus the dictionary; place kept as a column
    cross, members, points = [], [], []
    rng = np.random.default_rng(1)
    for l in sorted({p[1] for p in pairs}):
        w, source = words[l]
        B = [dict(name=b, type='brand', country=c, region=region, pair=label) for label, pl, c, region, brands in pairs if pl == l for b in brands
             if not (l == 'hi' and c == 'IN' and region)]          # IN-hi country list and Hindi-heartland list overlap: keep one
        B = pd.DataFrame(B)
        if len(B) < MIN_N or len(w) < 800:
            skipped.append(dict(group=l, unit='combined', n=len(B), why='too few brands or words'))
            continue
        D = pd.DataFrame({'name': w, 'type': 'dictionary word', 'country': 'dictionary', 'region': '', 'pair': source})
        C = pd.concat([B, D], ignore_index=True)
        C['accent'] = np.where((l == 'en') & (C.type == 'brand'), C.country.map({'US': 'American', 'GB': 'British', 'AU': 'Australian', 'CA': 'Canadian',
                                'NZ': 'New Zealand', 'IE': 'Irish', 'IN': 'Indian / South Asian', 'PH': 'Philippine', 'SG': 'Singapore',
                                'ZA': 'South African'}).fillna('not assigned'), 'not applicable')
        C['lang'] = l
        for kind in ('spelling', 'shape'):
            st, m, Z, T, vec = cluster(C.name.tolist(), kind)
            C[f'cluster_{kind}'] = lab = m.labels_ + 1
            stats.append(dict(unit='combined', group=l, lang=l, view=kind, **st))
            prof.extend(dict(unit='combined', group=l, view=kind, **r) for r in profile(C.name.tolist(), kind, m, Z, T, vec))
            isb = C.type == 'brand'
            share = isb.groupby(lab).mean()
            v_type, p_type = cramers(lab, C.type)
            big = C[isb].country.value_counts()
            keep = isb & C.country.isin(big[big >= 30].index)
            v_place, p_place = cramers(lab[keep], C.country[keep])
            cross.append(dict(lang=l, view=kind, n_brands=int(isb.sum()), n_words=int((~isb).sum()), k=m.n_clusters, verdict=st['verdict'],
                              brand_share_overall=100 * isb.mean(), brand_share_lowest=100 * share.min(), brand_share_highest=100 * share.max(),
                              v_brand_vs_word=v_type, p_brand_vs_word=p_type, places_compared=int(C[keep].country.nunique()),
                              v_between_places=v_place, p_between_places=p_place))
            print('combined', l, kind, st['verdict'], round(v_type, 3), v_place, flush=True)
            if l in ('en', 'de', 'zh', 'hi') and kind == 'spelling':
                s = np.r_[rng.choice(np.where(isb)[0], min(1500, isb.sum()), replace=False), rng.choice(np.where(~isb)[0], 1500, replace=False)]
                xy = TSNE(2, random_state=0, perplexity=30).fit_transform(Z[s])
                points.append(pd.DataFrame({'lang': l, 'x': xy[:, 0], 'y': xy[:, 1], 'type': C.type.values[s], 'cluster': lab[s]}))
        members.append(C)

    # (b) combined English accent dictionary, accent kept as a column; repeated on words both big accents transcribe
    big = a[a.accent.map(a.accent.value_counts()) >= 800]
    big = big.groupby('accent', group_keys=False).apply(lambda x: x.sample(min(5000, len(x)), random_state=0), include_groups=True)
    both = a[a.accent.isin(['American', 'British'])]
    both = both[both.word.map(both.word.value_counts()) == 2]
    both = both[both.word.isin(pd.Series(both.word.unique()).sample(min(6000, both.word.nunique()), random_state=0))]
    accent_cross = []
    for label, x in [('all accents with 800+ words', big), ('same words, American and British', both)]:
        st, m, Z, T, vec = cluster(x.p.tolist(), 'sound')
        v, p = cramers(m.labels_, x.accent.values)
        stats.append(dict(unit='combined accents', group=label, lang='en', view='sound', **st))
        prof.extend(dict(unit='combined accents', group=label, view='sound', **r) for r in profile(x.p.tolist(), 'sound', m, Z, T, vec))
        row = dict(data=label, n=len(x), accents=x.accent.nunique(), k=m.n_clusters, verdict=st['verdict'], v_cluster_vs_accent=v, p=p)
        if x.accent.nunique() == 2:
            lab = pd.DataFrame({'w': x.word.values, 'a': x.accent.values, 'c': m.labels_}).pivot(index='w', columns='a', values='c')
            row['pct_words_same_cluster'] = 100 * (lab.American == lab.British).mean()
        accent_cross.append(row)
        print(row, flush=True)

    X = pd.DataFrame(cross)
    P = pd.concat([X.p_brand_vs_word, X.p_between_places.dropna()])
    q = pd.Series(bh(P.to_numpy()))
    X['q_brand_vs_word'] = q.iloc[:len(X)].to_numpy()
    X.loc[X.p_between_places.notna(), 'q_between_places'] = q.iloc[len(X):].to_numpy()
    X.drop(columns=['p_brand_vs_word', 'p_between_places']).to_csv(f'{OUT}/s11_combined.csv', index=False)
    pd.DataFrame(stats).to_csv(f'{OUT}/s11_clusters.csv', index=False)
    pd.DataFrame(prof).to_csv(f'{OUT}/s11_profiles.csv', index=False)
    pd.DataFrame(skipped).to_csv(f'{OUT}/s11_skipped.csv', index=False)
    pd.DataFrame(accent_cross).to_csv(f'{OUT}/s11_accents.csv', index=False)
    pd.concat(points).to_csv(f'{OUT}/s11_map_points.csv', index=False)
    pd.concat(members).to_csv(f'{OUT}/s11_members.csv', index=False)


if __name__ == '__main__':
    run()
