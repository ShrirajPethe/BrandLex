"""Build the scroll report website: site/index.html, filled from the result tables. Run from the kit root:
python site/build_site.py"""
import json, re, shutil, sys, html as H
import numpy as np, pandas as pd
import examples

S = lambda f: pd.read_csv(f'outputs/study/{f}.csv')
A = lambda f: pd.read_csv(f'outputs/apply/{f}.csv')
GOLD, CORAL, TX, MU, GRID = '#e7bd64', '#ff8a6b', '#f5f4f7', '#a9a6a8', '#3a3026'


def svg(w, h, body, label):
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{H.escape(label)}">{body}</svg>'


def text(x, y, s, anchor='start', fill=MU, size=12):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="{fill}" font-size="{size}">{H.escape(str(s))}</text>'


def hbars(rows, lo, hi, label, fmt='{:.2f}', w=900, left=330):
    """rows: (name, value)."""
    b = ''
    for i, (name, v) in enumerate(rows):
        y = 8 + i * 27
        L = (w - left - 60) * (v - lo) / (hi - lo)
        b += text(left - 10, y + 13, name, 'end') + f'<rect x="{left}" y="{y}" width="{max(L, 2):.1f}" height="17" rx="4" fill="{GOLD}"/>' + text(left + L + 8, y + 13, fmt.format(v), fill=TX)
    return svg(w, 16 + 27 * len(rows), b, label)


def forest(rows, series, lo, hi, ticks, label, w=900, left=330, zero=0):
    """rows: (name, [(value, lo, hi) or None per series]); series: (label, colour)."""
    X = lambda v: left + (w - left - 20) * (min(max(v, lo), hi) - lo) / (hi - lo)
    step = 16 * len(series) + 12
    h = 46 + step * len(rows) + 22
    b = ''.join(f'<circle cx="{left + i * 190}" cy="14" r="5" fill="{c}"/>' + text(left + i * 190 + 12, 18, n, fill=TX) for i, (n, c) in enumerate(series))
    for t in ticks:
        b += f'<line x1="{X(t):.1f}" x2="{X(t):.1f}" y1="30" y2="{h - 22}" stroke="{TX if t == zero else GRID}" stroke-width="{1.4 if t == zero else 1}"/>' + text(X(t), h - 6, f'{t:+g}%' if t else '0', 'middle')
    for i, (name, vals) in enumerate(rows):
        y = 40 + i * step
        b += text(left - 12, y + step / 2 - 4, name, 'end')
        for j, v in enumerate(vals):
            if v:
                yy = y + 6 + j * 16
                b += f'<line x1="{X(v[1]):.1f}" x2="{X(v[2]):.1f}" y1="{yy}" y2="{yy}" stroke="{series[j][1]}" stroke-width="2"/><circle cx="{X(v[0]):.1f}" cy="{yy}" r="4.5" fill="{series[j][1]}"><title>{v[0]:+.1f}%</title></circle>'
    return svg(w, h, b, label)


def mix(c1, c2, t):
    a, b = [int(c1[i:i + 2], 16) for i in (1, 3, 5)], [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return '#' + ''.join(f'{round(x + (y - x) * t):02x}' for x, y in zip(a, b))


P, F = S('s1_pairs'), S('s1_features')
freq = P[P.word_source == 'everyday frequency list'].sort_values('auc_char', ascending=False)


def heat():
    feats = ['typicality'] + [f for f in F.feature.unique() if f != 'typicality']
    pairs = list(freq.pair)
    left, cw, ch = 150, (900 - 150) / len(pairs), 30
    b = ''.join(f'<text transform="translate({left + i * cw + cw / 2},72) rotate(-55)" fill="{MU}" font-size="11">{p}</text>' for i, p in enumerate(pairs))
    for j, f in enumerate(feats):
        y = 80 + j * ch
        b += text(left - 10, y + 19, f.replace('_', ' '), 'end', TX if f == 'typicality' else MU)
        for i, p in enumerate(pairs):
            x = F[(F.pair == p) & (F.feature == f)]
            if len(x):
                d = float(x.d.iloc[0])
                col = mix('#1c1814', CORAL if d > 0 else GOLD, min(abs(d) / 1.0, 1))
                b += f'<rect x="{left + i * cw + 1:.1f}" y="{y + 1}" width="{cw - 2:.1f}" height="{ch - 2}" rx="3" fill="{col}"><title>{p}, {f}: d = {d:+.2f}</title></rect>'
    b += f'<rect x="{left}" y="80" width="{900 - left}" height="{ch}" fill="none" stroke="{TX}"/>'
    return svg(900, 80 + ch * len(feats) + 6, b, 'Differences between brand names and words for nine measures in each language pair')


def english():
    e = P.dropna(subset=['pct_brands_more_english_than_local']).sort_values('pct_brands_more_english_than_local', ascending=False)
    X = lambda v: 120 + 750 * v / 100
    b = ''.join(f'<line x1="{X(t)}" x2="{X(t)}" y1="4" y2="{14 + 26 * len(e)}" stroke="{GRID}"/>' + text(X(t), 30 + 26 * len(e), f'{t}%', 'middle') for t in (0, 25, 50, 75, 100))
    for i, r in enumerate(e.itertuples()):
        y = 18 + i * 26
        a, c = r.pct_brands_more_english_than_local, r.pct_words_more_english_than_local
        b += text(108, y + 4, r.pair, 'end') + f'<line x1="{X(c):.1f}" x2="{X(a):.1f}" y1="{y}" y2="{y}" stroke="{MU}"/><circle cx="{X(c):.1f}" cy="{y}" r="6" fill="{GOLD}"><title>words {c:.0f}%</title></circle><circle cx="{X(a):.1f}" cy="{y}" r="6" fill="{CORAL}"><title>brands {a:.0f}%</title></circle>'
    return svg(900, 38 + 26 * len(e), b, 'Share of brand names and words that look more English than local'), e


def countries():
    c = S('s13_countries')
    n = sorted(set(c.country_a) | set(c.country_b))
    M = pd.DataFrame(np.nan, index=n, columns=n)
    for r in c.itertuples():
        M.loc[r.country_a, r.country_b] = M.loc[r.country_b, r.country_a] = r.auc
    o = list(M.mean().sort_values().index)
    cell = min(52, 800 / len(o))
    b = ''
    for i, a in enumerate(o):
        b += text(90, 46 + i * cell + cell / 2 + 4, a, 'end', TX) + text(100 + i * cell + cell / 2, 36, a, 'middle', TX)
        for j, z in enumerate(o):
            v = M.loc[a, z]
            if pd.notna(v):
                t = min(max((v - .5) / .33, 0), 1)
                b += f'<rect x="{100 + j * cell + 1:.1f}" y="{46 + i * cell + 1:.1f}" width="{cell - 2:.1f}" height="{cell - 2:.1f}" rx="3" fill="{mix("#1c1814", GOLD, t)}"><title>{a} vs {z}: {v:.2f}</title></rect>' + text(100 + j * cell + cell / 2, 46 + i * cell + cell / 2 + 4, f'{v:.2f}', 'middle', '#14100a' if t > .55 else TX, 11)
    return svg(100 + cell * len(o) + 4, 52 + cell * len(o), b, 'How distinguishable brand name lists of two countries are')


def lines(df, col, label):
    X = lambda y: 60 + 810 * (y - df.year.min()) / (df.year.max() - df.year.min())
    Y = lambda v: 250 - 230 * v
    b = ''.join(f'<line x1="60" x2="870" y1="{Y(t)}" y2="{Y(t)}" stroke="{GRID}"/>' + text(52, Y(t) + 4, f'{t:.0%}', 'end') for t in (0, .25, .5, .75, 1))
    b += ''.join(text(X(y), 274, y, 'middle') for y in range(1980, 2026, 5) if y >= df.year.min())
    for (name, x), col_ in zip(df.groupby('owners'), [GOLD, CORAL]):
        x = x.sort_values('year')
        b += f'<polyline fill="none" stroke="{col_}" stroke-width="2.5" points="' + ' '.join(f'{X(r.year):.1f},{Y(getattr(r, col)):.1f}' for r in x.itertuples()) + '"/>'
    b += ''.join(f'<circle cx="{80 + i * 160}" cy="14" r="5" fill="{c}"/>' + text(92 + i * 160, 18, f'{n} filers', fill=TX) for i, (n, c) in enumerate(zip(sorted(df.owners.unique()), [GOLD, CORAL])))
    return svg(900, 282, b, label)


def pct_or(d, feature):
    x = d[(d.model == 'main: 1990-2003') & (d.feature == feature)]
    return None if not len(x) else tuple((v - 1) * 100 for v in (x.odds_ratio.iloc[0], x.lo.iloc[0], x.hi.iloc[0]))


def renew():
    o6, o7 = S('s6_odds'), S('s7_odds')
    m = o6[o6.model == 'main: 1990-2003'].merge(o7[o7.model == 'main: 1990-2003'], on='feature', suffixes=('_ca', '_us'))
    clear = m[(m.q_ca < .05) | (m.q_us < .05)]
    same = int(((clear.odds_ratio_ca - 1) * (clear.odds_ratio_us - 1) > 0).sum())
    plain = {'n_words': 'each extra word', 'length': 'longer name (per step)', 'typicality': 'more ordinary spelling', 'has_digit': 'contains a digit', 'is_surname': 'is a surname'}
    rows = [(plain.get(f, f.replace('_', ' ')), [pct_or(o6, f), pct_or(o7, f)]) for f in clear.feature]
    top = max(abs(v) for _, vs in rows for t in vs for v in t)
    lim = int(np.ceil(top / 10) * 10)
    return forest(rows, [('Canada', GOLD), ('United States', CORAL)], -lim, lim, [t for t in range(-lim, lim + 1, max(10, lim // 4 // 10 * 10 or 10))], 'Change in odds of renewal by name property', left=390), f'{same} of {len(clear)}'


def ratings():
    e = S('s8_effects')
    outs = list(e.outcome.unique())
    short = [o for o in outs]
    cols = [GOLD, CORAL, '#8fc7b5', '#b9a7e6']
    rows = []
    for r in e.rating.unique():
        vals = []
        for o in outs:
            x = e[(e.outcome == o) & (e.rating == r)]
            vals.append(None if not len(x) else (x['pct_change'].iloc[0], x.lo.iloc[0], x.hi.iloc[0]))
        rows.append((r, vals))
    lo = min(v for _, vs in rows for t in vs if t for v in t)
    hi = max(v for _, vs in rows for t in vs if t for v in t)
    lo, hi = int(np.floor(lo / 20) * 20), int(np.ceil(hi / 20) * 20)
    body = forest(rows, [('', cols[i % 4]) for i in range(len(outs))], lo, hi, list(range(lo, hi + 1, 20)), 'Effect of word ratings on naming behaviour', left=170)
    # legend with the outcome names on its own lines, they are too long for one row
    legend = ''.join(f'<div style="font-size:13px;color:{MU}"><span style="color:{cols[i % 4]}">&#9679;</span> {H.escape(o)}</div>' for i, o in enumerate(short))
    body = re.sub(r'<circle cx="\d+" cy="14" r="5"[^>]*/><text[^>]*></text>', '', body)
    return legend + body


def main():
    sm = A('summary').iloc[0]
    D = A('ranked_pool')
    c2 = S('s2_classes_by_length')
    ratio = c2.dict_classes / c2.coined_classes
    lk = S('s13_leakage')
    eng_svg, e = english()
    yes = int((e.pct_brands_more_english_than_local > e.pct_words_more_english_than_local).sum())
    s11 = S('s11_clusters')
    br = s11[(s11.unit == 'brands') & (s11['view'] == 'spelling')]
    co6, co7 = S('s6_cohort').iloc[0], S('s7_cohort').iloc[0]
    models = S('s10_names_models')
    renew_svg, same = renew()
    W = A('rating_power')
    power = ''
    for n in sorted(W.raters.unique()):
        cells = ''
        for p in (.55, .60, .65):
            v = W[(W.raters == n) & (W.true_share_choosing_higher_score == p)].chance_of_detecting
            cells += f'<td>{v.min():.0%}' + (f' to {v.max():.0%}' if round(v.max() - v.min(), 2) >= .02 else '') + '</td>'
        power += f'<tr><td>{n}</td>{cells}</tr>'
    Y, M, N, X = '<span class="chip y">Satisfied</span>', '<span class="chip m">Inconclusive</span>', '<span class="chip n">Needs people</span>', '<span class="chip x">Not answerable</span>'
    obj = [('How do brand names differ from ordinary words?', Y, 'Less ordinary letter sequences, in every language with a word-frequency list.'),
           ('Is there a repeatable rule to screen names?', Y, f'Yes. All {int(sm.candidates):,} candidates are scored.'),
           ('Do names predict popularity or survival?', Y, 'Only weakly.'),
           ('Indian regions, religion, accent', M, 'The data cannot separate them.'),
           ('Which name do people prefer, trust, find easy?', N, 'No ratings yet.'),
           ('Which name is remembered, at once and days later?', N, 'Two separate checks in the rating study.'),
           ('Which name works across cultures?', N, 'Needs separate first-language groups; one group\'s opinion is not validation.'),
           ('Which name succeeds, or is legally free?', X, 'Needs market tests and authorised trademark and domain checks.')]
    stats = [(f'{int(P.n_brands.size)}', 'country and language pairs'), (f'{int(lk.brands.iloc[0]):,}', 'curated one-word brand names'), (f'{int(sm.candidates):,}', 'candidate names'),
             (f'{int(co7.n_main):,}', 'US marks in the renewal test'), (f'{int(co6.n_main):,}', 'Canadian marks in the renewal test'), (f"{int(S('s8_summary').words.iloc[0]):,}", 'words with human ratings')]
    pick = ['baseline: length only', 'one measure: typicality', 'logistic regression (9 measures)', 'letter sequences 2-4']
    am = models.set_index('model').auc
    bars = ''.join(f'<div class="bar"><span>{H.escape(n)}</span><i style="width:{max(3, (am[n] - .45) / .4 * 100):.0f}%"></i><span>{am[n]:.2f}</span></div>' for n in pick if n in am)

    rep = open('scripts/study/report_apply.py', encoding='utf-8').read()
    lit = open('outputs/study/BrandLex_Study_Report.html', encoding='utf-8').read()
    lit = lit[lit.index('<h2>Targeted literature review'):]
    lit = lit[lit.index('<table'):lit.index('</table>') + 8]

    ex = [[r.name, r.family[0], round(r.brandlike), round(r.uncrowded), round(r.ease), round(r.travel), int(bool(r.no_exact_use_found)),
           '' if pd.isna(r.excluded_from_picks) else r.excluded_from_picks, '' if pd.isna(r.review_flags) else r.review_flags] for r in D.itertuples()]
    top = ''.join(f'<div>{H.escape(n)}</div>' for n in A('top_30').name.head(12))
    fields = dict(
        names=f'{int(lk.brands.iloc[0]):,}', pairs=str(len(P)), auc=f'{lk.auc.iloc[0]:.2f}', eng_yes=str(yes), eng_n=str(len(e)), ratio_lo=f'{ratio.min():.1f}', ratio_hi=f'{ratio.max():.1f}',
        candidates=f'{int(sm.candidates):,}', pareto=str(int(sm.pareto)), stable=str(int(sm.robust_top100)), topnames=top, modelbars=bars,
        objectives=''.join(f'<tr><td>{q}</td><td>{s}</td><td>{a}</td></tr>' for q, s, a in obj),
        datastats=''.join(f'<div class="stat"><b>{v}</b><span>{k}</span></div>' for v, k in stats),
        heat=heat(), aucpairs=hbars(list(zip(freq.pair, freq.auc_char)), .5, 1, 'Separation score by language pair', left=90), english=eng_svg,
        ngram=hbars([(f'{int(r.letters)} letters', r.auc) for r in S('s9_ngram_summary').itertuples()], .5, .85, 'Separation by sequence length', left=100),
        models=hbars(list(zip(models.model, models.auc)), .45, .85, 'Model benchmark', left=330),
        classes=forest_classes(c2), renew=renew_svg, same_dir=same, ca_n=f'{int(co6.n_main):,}', us_n=f'{int(co7.n_main):,}', ratings=ratings(),
        nogroup=str(int((br.verdict == 'no natural groups').sum())), nogroup_n=str(len(br)), countries=countries(), trend=lines(S('s13_trends'), 'invented', 'Invented single words among US trademark filings by year'),
        power=power, literature=lit, date='2026-12-25', explorer=json.dumps(ex, separators=(',', ':')).replace('</', '<\\/'),
        engine=open('site/engine.js', encoding='utf-8').read())
    page = open('site/template.html', encoding='utf-8').read()
    wanted = set(re.findall(r'\{\{(\w+)\}\}', page))
    missing, unused = wanted - set(fields), set(fields) - wanted
    if missing or unused:
        sys.exit(f'template mismatch: missing {missing} unused {unused}')
    page = re.sub(r'\{\{(\w+)\}\}', lambda m: fields[m.group(1)], page)
    ex_lines = examples.build()
    # scroll scenes: after each caption's paragraph, in order; report sections: after the first paragraph
    scenes = iter(['s-hero', 's-spell', 's-english', 's-crowd', 's-open', 's-renew'])
    page = re.sub(r'(<div class="cap[^>]*data-w=.*?</p>)', lambda m: m.group(1) + examples.box(ex_lines[next(scenes)]), page, flags=re.S)
    for sec, lines_ in ex_lines.items():
        if not sec.startswith('s-'):
            page, n = re.subn(rf'(<section id="{sec}">(?:(?!</section>).)*?</(?:p|ul)>)', lambda m: m.group(1) + examples.box(lines_), page, count=1, flags=re.S)
            assert n == 1, sec
    open('site/index.html', 'w', encoding='utf-8').write(page)
    for src, dst in [('outputs/apply/rating_study.html', 'site/rate.html'), ('outputs/study/BrandLex_Study_Report.html', 'site/report.html'), ('PARTICIPANT_GUIDE.md', 'site/PARTICIPANT_GUIDE.md')]:
        shutil.copyfile(src, dst)
    print('site/index.html', round(len(page.encode()) / 1e6, 2), 'MB')


def forest_classes(c):
    w, h = 900, 300
    top = max(c.dict_classes.max(), c.coined_classes.max())
    bw = 780 / len(c)
    b = f'<circle cx="80" cy="14" r="5" fill="{CORAL}"/>' + text(92, 18, 'dictionary word', fill=TX) + f'<circle cx="260" cy="14" r="5" fill="{GOLD}"/>' + text(272, 18, 'invented name', fill=TX)
    for i, r in enumerate(c.itertuples()):
        x = 70 + i * bw
        for k, (v, col) in enumerate([(r.dict_classes, CORAL), (r.coined_classes, GOLD)]):
            hh = 220 * v / top
            b += f'<rect x="{x + 8 + k * (bw - 16) / 2:.1f}" y="{265 - hh:.1f}" width="{(bw - 20) / 2:.1f}" height="{hh:.1f}" rx="3" fill="{col}"/>' + text(x + 8 + k * (bw - 16) / 2 + (bw - 20) / 4, 259 - hh, f'{v:.0f}', 'middle', TX, 11)
        b += text(x + bw / 2, 284, f'{int(r.length)} letters' if str(r.length).replace('.0', '').isdigit() else r.length, 'middle')
    return svg(w, h, b, 'Average classes registered, dictionary words against invented names, by length')


if __name__ == '__main__':
    main()
