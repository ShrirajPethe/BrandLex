"""Shared loaders and statistics for the study programs (scripts/study). Run programs from the kit root."""
import os, re, unicodedata, functools, warnings
warnings.filterwarnings("ignore", message="This pattern is interpreted")
import numpy as np, pandas as pd

G = os.environ.get('BRANDLEX_STORE', 'G:/My Drive/BrandLex_persist')
OUT = 'outputs/study'
os.makedirs(OUT + '/cache', exist_ok=True)


def key(s):
    s = unicodedata.normalize('NFKD', str(s).lower())
    return re.sub(r'[^a-z]', '', ''.join(c for c in s if not unicodedata.combining(c)))


@functools.lru_cache(None)
def names():
    """Single-token names of evidence tier A (curated lists) with their countries."""
    n = pd.read_parquet('outputs/nlp_study/names_with_subgroups.parquet')
    n = n[(n.tier == 'A') & (n.n_tokens == 1) & n.name_key.str.fullmatch('[a-z]{3,20}')].copy()
    n['is_dict'] = n.is_dict.astype(bool)
    return n.drop_duplicates('name_key').reset_index(drop=True)


@functools.lru_cache(None)
def wordfreq():
    w = pd.read_parquet(f'{G}/lexicons/wordfreq_lexicon.parquet')
    return w[w.key.str.fullmatch('[a-z]{3,20}', na=False)]


@functools.lru_cache(None)
def world():
    w = pd.read_parquet(f'{G}/lexicons/world_lexicon.parquet', columns=['lang', 'key', 'pos'])
    return w[w.key.str.fullmatch('[a-z]{3,20}', na=False) & (w.pos != 'name')]


FEATURES = ['length', 'syllable_groups', 'vowel_share', 'ends_vowel', 'ends_a_o_i', 'rare_letters', 'double_letter', 'max_consonants']


def form_features(keys):
    s = pd.Series(list(keys), dtype=str)
    return pd.DataFrame({
        'length': s.str.len(), 'syllable_groups': s.str.count('[aeiouy]+'), 'vowel_share': s.str.count('[aeiouy]') / s.str.len(),
        'ends_vowel': s.str[-1].isin(list('aeiouy')).astype(float), 'ends_a_o_i': s.str[-1].isin(list('aoi')).astype(float),
        'rare_letters': s.str.contains('[xzqjkv]').astype(float), 'double_letter': s.str.contains(r'(.)\1').astype(float),
        'max_consonants': s.map(lambda x: max((len(m) for m in re.findall('[^aeiouy]+', x)), default=0)),
    })[FEATURES].astype(float)


class Trigram:
    """Add-k character trigram model; score() = mean log probability per character (how typical of the language)."""
    def __init__(self, words, k=0.1):
        from collections import Counter
        self.c, self.h, self.k = Counter(), Counter(), k
        for w in words:
            s = '^^' + w + '$'
            for i in range(2, len(s)):
                self.c[s[i - 2:i + 1]] += 1
                self.h[s[i - 2:i]] += 1

    def score(self, w):
        s = '^^' + w + '$'
        return float(np.mean([np.log((self.c[s[i - 2:i + 1]] + self.k) / (self.h[s[i - 2:i]] + 27 * self.k)) for i in range(2, len(s))]))


def d_ci(a, b):
    """Cohen's d (a minus b) with a 95% interval."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    na, nb = len(a), len(b)
    sp = np.sqrt(((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2))
    d = (a.mean() - b.mean()) / sp if sp > 0 else 0.0
    se = np.sqrt((na + nb) / (na * nb) + d * d / (2 * (na + nb)))
    return d, d - 1.96 * se, d + 1.96 * se


def bh(p):
    """Benjamini-Hochberg q values."""
    p = np.asarray(p, float)
    o = np.argsort(p)
    q = np.minimum.accumulate((p[o] * len(p) / np.arange(1, len(p) + 1))[::-1])[::-1]
    out = np.empty_like(q)
    out[o] = np.minimum(q, 1)
    return out
