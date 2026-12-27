"""Typed examples for the website, every one read from a result table. Names used in the rating study are never shown."""
import html, pandas as pd

S = lambda f: pd.read_csv(f'outputs/study/{f}.csv')
A = lambda f: pd.read_csv(f'outputs/apply/{f}.csv')


def build():
    used = set(A('rating_key_pairs')[['a', 'b']].values.ravel()) | set(A('rating_key_scores').name)
    D = A('ranked_pool')
    D = D[~D.name.isin(used)]
    top = D[D.excluded_from_picks.isna() & D.review_flags.isna()].sort_values('new_rank')
    fam = {f: top[top.family == f].name.iloc[0] for f in ('dictionary', 'coined', 'affix')}
    best = top.iloc[0]

    M = pd.read_csv('outputs/study/s11_members.csv', usecols=['name', 'type', 'pair'])
    B = M[(M.type == 'brand') & (M.pair == 'US-en') & ~M.name.isin(used)].drop_duplicates('name')
    ending = lambda e: ', '.join(B[B.name.str.endswith(e) & B.name.str.len().between(5, 8)].name.iloc[::23].head(3))
    G = S('s9_ngram_top').set_index(['gram', 'letters'])
    gram = lambda g: G.loc[(g, 2)]

    err = S('s10_errors')
    col = lambda c: ', '.join([w for w in err[c] if w not in used][:4])

    C = S('s2_name_closeness')
    C = C[~C.name_key.isin(used) & C.n_classes.notna()]
    d = C[C.name_key == 'titan'].iloc[0]
    coined = C[(C.brand_subgroup == "other_coined") & (~C.is_dict.astype(bool)) & (C.name_key.str.len() == len(d.name_key))]
    c = coined[coined.n_classes == coined.n_classes.median().round()].sort_values('name_key').iloc[0]

    kinds = ['one invented word', 'one dictionary word', 'phrase of dictionary words']
    ca, us = S('s6_by_kind').set_index('kind').renewed_share, S('s7_by_kind').set_index('kind').renewed_share

    W = S('s8_most_chosen_us')
    W = W[~W.word.isin(used)]
    chosen = W[W.valence > 6].head(3)

    P = S('s11_profiles')
    P = P[(P.unit == 'brands') & (P.group == 'US-en') & (P['view'] == 'shape')].sort_values('ends_vowel_pct')
    some = lambda r: ', '.join([w for w in r.examples.split() if w not in used][:4])

    flagged = D[D.name == 'connect']
    flag = [f'"{flagged.name.iloc[0]}" is flagged: {flagged.review_flags.iloc[0]}. It is an ordinary word, so it is flagged, not removed.'] if len(flagged) else []

    E = S('s1_pairs').set_index('pair')
    pre = M[(M.type == 'brand') & M.name.str.startswith('bang') & ~M.name.isin(used)].name.drop_duplicates().head(3)
    ex = {
        # scroll scenes
        's-hero': [f'{fam["coined"]}: a coined candidate', f'{fam["dictionary"]}: a dictionary candidate', f'{fam["affix"]}: built with an affix'],
        's-spell': [f'ends in -a: {ending("a")}', f'ends in -x: {ending("x")}'],
        's-english': [f'{n}: {E.loc[k].pct_brands_more_english_than_local:.0f}% of brand names, {E.loc[k].pct_words_more_english_than_local:.0f}% of words' for k, n in (('DE-de', 'Germany'), ('FR-fr', 'France'), ('NO-nb', 'Norway, the exception'))],
        's-crowd': [f'"{d.name_key}": {int(d.n_classes)} classes', f'"{c.name_key}": {int(c.n_classes)} class{"es" if c.n_classes != 1 else ""}'],
        's-renew': [f'{k}: {ca[k]:.0%} renewed in Canada, {us[k]:.0%} in the US' for k in kinds[:2]],
        's-open': [f'Is "{best["name"]}" better than a name you like? Unknown.'],
        # report sections
        'goal': [f'"{best["name"]}": brand-like {best.brandlike:.0f} of 100, uncrowded {best.uncrowded:.0f} of 100. Preferred by people: not measured.'],
        'data': [f'Coined: {fam["coined"]}', f'Dictionary: {fam["dictionary"]}', f'Affix: {fam["affix"]}'],
        'spelling': [f'Ending in -a: {gram("a$").brand_pct:.1f}% of brand names, {gram("a$").word_pct:.1f}% of words. Such as {ending("a")}.',
                     f'Ending in -x: {gram("x$").brand_pct:.1f}% of brand names, {gram("x$").word_pct:.1f}% of words. Such as {ending("x")}.'],
        'models': [f'Words the model mistakes for brands: {col(err.columns[0])}.', f'Brands it mistakes for words: {col(err.columns[1])}.'],
        'reuse': [f'"{d.name_key}" is registered in {int(d.n_classes)} classes; "{c.name_key}", also {len(d.name_key)} letters but not a dictionary word, in {int(c.n_classes)}. One pair, not the average.'],
        'renewal': [f'Filed as {k}: {ca[k]:.0%} renewed in Canada, {us[k]:.0%} in the US.' for k in kinds],
        'proxies': [f'"{r.word}" has been filed by {int(r.owners):,} different US owners.' for r in chosen.itertuples()],
        'families': [f'One group by shape ends in consonants: {some(P.iloc[0])}.', f'The other ends in vowels: {some(P.iloc[-1])}.'],
        'candidates': flag + [f'"{best["name"]}": no flag, brand-like {best.brandlike:.0f}, uncrowded {best.uncrowded:.0f}, ease {best.ease:.0f}, travel {best.travel:.0f}.'],
        'rate': ['Which would you choose as a brand name? (The real questions are not shown here.)', 'Did you see this name a few minutes ago?', 'How easy is it to say, from 1 to 7?'],
        'limits': [f'Is "{best["name"]}" free as a trademark? Not checked.', f'Is {best["name"]}.com available? Not checked.'],
        'method': [f'Kept in the same test fold because they share four letters: {", ".join(pre)}.'],
    }
    return ex


def box(lines):
    esc = html.escape
    return f'<p class="typed" aria-label="For example. {esc(" ".join(lines))}">' + ''.join(f'<span aria-hidden="true">{esc(x)}</span>' for x in lines) + '</p>'
