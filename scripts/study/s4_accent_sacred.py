"""S4. Two checks on the finer pairs the user asked about.
(a) Accent: for brand names that are dictionary words with accent-tagged pronunciations, do accents disagree on the syllable count more or less
    than for matched ordinary words? (Invented names have no recorded pronunciations, so accent effects on them cannot be measured here.)
(b) Liturgical / classical languages as a lexical proxy for religious-cultural vocabulary (Sanskrit, Arabic, Hebrew, Latin, Greek not available):
    share of brand names that equal a word of that language, by country group. This describes words, NOT the religion of any owner."""
import re, numpy as np, pandas as pd
from common import *

PAIRS = [('General-American', 'Received-Pronunciation'), ('General-American', 'Australia'), ('Received-Pronunciation', 'Australia'),
         ('General-American', 'Canada'), ('Received-Pronunciation', 'New-Zealand')]
VOWEL = re.compile(r'[iyɨʉɯuɪʏʊeøɘɵɤoəɛœɜɞʌɔæɐaɶɑɒɚɝ]+')


def syl(ipa):
    return len(VOWEL.findall(ipa)) + len(re.findall('[̩]', ipa))


def accent():
    a = pd.read_parquet(f'{G}/lexicons_accent/accent_pronunciations.parquet')
    a['word'] = a.word.str.lower()
    a['s'] = a.ipa.map(syl)
    f = a.groupby(['word', 'accent_tag']).s.min().unstack()
    n = names()
    brand = set(n[n.is_dict].name_key)
    f['brand'] = f.index.isin(brand)
    f['len'] = f.index.str.len()
    rows = []
    for x, y in PAIRS:
        d = f.dropna(subset=[x, y])
        b = d[d.brand]
        pool = d[~d.brand]
        ctl = pd.concat([pool[pool['len'] == l].sample(min(3 * k, (pool['len'] == l).sum()), random_state=1) for l, k in b['len'].value_counts().items()])
        pb, pc = (b[x] != b[y]).mean(), (ctl[x] != ctl[y]).mean()
        se = np.sqrt(pb * (1 - pb) / len(b) + pc * (1 - pc) / len(ctl))
        rows.append(dict(accent_a=x, accent_b=y, n_brand_words=len(b), n_control=len(ctl), pct_differ_brand=100 * pb, pct_differ_control=100 * pc,
                         diff_points=100 * (pb - pc), ci_points=196 * se))
    n_with = len(brand & set(f.index))
    cover = dict(curated_names=len(n), dictionary_word_names=len(brand), with_any_accent_pronunciation=n_with)
    return pd.DataFrame(rows), pd.DataFrame([cover])


def sacred():
    w = world()
    w = w[w.key.str.len() >= 4]
    eng = set(wordfreq().query("lang == 'en'").key)
    sets = {l: set(w[w.lang == l].key) - eng for l in ['sa', 'ar', 'he']}
    la = pd.read_parquet(f'{G}/lexicons/shards_latin/la.parquet', columns=['key', 'pos'])
    sets['la'] = set(la[(la.pos != 'name') & (la.key.str.len() >= 4)].key) - eng
    n = names()
    n = n[(n.name_key.str.len() >= 4) & ~n.name_key.isin(eng) & n.country.fillna('').str.fullmatch('[A-Z]{2}')].copy()
    group = {'IN': 'India', 'NP': 'Nepal & Sri Lanka', 'LK': 'Nepal & Sri Lanka', 'PK': 'Pakistan & Bangladesh', 'BD': 'Pakistan & Bangladesh',
             'SA': 'Arab states', 'AE': 'Arab states', 'EG': 'Arab states', 'QA': 'Arab states', 'KW': 'Arab states', 'JO': 'Arab states',
             'IL': 'Israel', 'IT': 'Italy, Spain, France', 'ES': 'Italy, Spain, France', 'FR': 'Italy, Spain, France',
             'US': 'US, UK, Australia', 'GB': 'US, UK, Australia', 'AU': 'US, UK, Australia', 'JP': 'Japan & Korea', 'KR': 'Japan & Korea'}
    n['group'] = n.country.map(group)
    n = n.dropna(subset=['group'])
    rows = []
    for g, x in n.groupby('group'):
        for l, s in sets.items():
            p = x.name_key.isin(s).mean()
            rows.append(dict(group=g, language=l, n=len(x), pct=100 * p, ci=196 * np.sqrt(p * (1 - p) / len(x))))
    return pd.DataFrame(rows)


def run():
    a, c = accent()
    a.to_csv(f'{OUT}/s4_accent.csv', index=False)
    c.to_csv(f'{OUT}/s4_accent_coverage.csv', index=False)
    s = sacred()
    s.to_csv(f'{OUT}/s4_classical_languages.csv', index=False)
    print(c.to_string(index=False)); print(a.round(2).to_string(index=False))
    print(s.pivot(index='group', columns='language', values='pct').round(2)); print(s.groupby('group').n.first())


if __name__ == '__main__':
    run()
