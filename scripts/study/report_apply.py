"""Report sections for the application phase (S12-S14), the literature review, the candidate explorer and the file inventory.
Imported by build_report.py. The written interpretation was checked against the run of 2026-12-25."""
import json, pandas as pd, numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

RUN = 'outputs/apply'
A = lambda f: pd.read_csv(f'{RUN}/{f}.csv')
link = lambda i, t: f'<a href="https://consensus.app/papers/details/w:{i}/">{t}</a>'

CONCLUSION = '''<h2>Is the research goal satisfied?</h2>
<p><b>Partly. It is satisfied for describing and screening names, not for saying which name is better.</b></p>
<table><tr><th>Part of the goal</th><th>State</th></tr>
<tr><td>What makes a brand name look different from ordinary words, per language</td><td>Answered</td></tr>
<tr><td>An objective, repeatable rule, applied to all candidates</td><td>Done (S12)</td></tr>
<tr><td>Differences between places</td><td>Answered for languages; English-speaking countries are nearly indistinguishable. Indian regions and religion: not established</td></tr>
<tr><td>Which name people prefer, find trustworthy or recognise at once</td><td><b>Needs new evidence: human ratings (S14 is ready)</b></td></tr>
<tr><td>Which name is remembered days later</td><td><b>Needs new evidence: the optional delayed check in S14</b></td></tr>
<tr><td>Which name works across cultures</td><td><b>Needs new evidence: separate first-language groups; one group's opinion about others is not validation</b></td></tr>
<tr><td>Which name succeeds commercially, or is legally free</td><td>Not answerable with these data</td></tr></table>
<p><b>Further investigation worth its cost:</b> the rating study only. More corpus analysis is past the point of diminishing returns.</p>'''


def literature():
    rows = [
        ('Easy-to-say names are judged more positively and more trustworthy', link('561b32b1-c6d8-4022-9f7f-d433d4fc40ac', 'Laham et al. 2011') + ', ' + link('5b9d5107-658c-4bd9-9e1f-9585ed9ba27c', 'Silva et al. 2017') + ', ' + link('2f4ceac5-f80e-46d1-bc8a-ef0b9b90529b', 'L\u00f6ffler et al. 2024'), 'Person and seller names, not brands. Supports keeping an ease dimension; our ease rule itself is untested'),
        ('Memory for unfamiliar brand names goes with fitting meaning, wordplay, initial plosives and unusual spelling; blends did worse', link('168f7c64-5a61-4102-bcbd-dcb3fc30c214', 'Lowrey et al. 2003'), 'Advertising copy tests. Not included in our score'),
        ('Preference for sound-meaning match carries across French, Spanish and Chinese speakers bilingual in English', link('5df68826-9763-4cfd-9353-99ec8517da7e', 'Shrum et al. 2012'), 'Depends on the product; we have no product brief, so sound symbolism is reported, not scored'),
        ('Front vowels and fricatives lean to "good, light"; back vowels and stops to "strong"', link('536e6739-3abb-45ce-afe0-1b9de053bff2', 'Motoki et al. 2022'), 'A framework; the potency and roundness columns are descriptive only'),
        ('Figurative versus abstract names: the effect depends on the logo', link('0ea1b910-f4a8-4ed9-b7ff-88fff20f4a36', 'Lencastre et al. 2023'), 'No universal winner'),
        ('Drug names became more unusually spelled over four decades, possibly from crowding', link('348d1d2c-a090-4b87-a2a1-9a414ed76ccf', 'Lambert 2026 (preprint, not peer reviewed)'), 'Same direction as our US trend, in one industry'),
        ('Survey of Vietnamese consumers: two to three syllables more memorable; local names more trusted', link('9d5918fd-1229-409d-9899-1703d41e5fc2', 'Le et al. 2025'), 'One small survey (89 people)')]
    return ('<h2>Targeted literature review</h2><p>Four searches in Consensus, up to three papers each; only abstracts were read. This is a pointer to evidence, not a systematic review.</p>'
            + pd.DataFrame(rows, columns=['What the paper reports', 'Source', 'How it bears on this study']).to_html(index=False, escape=False, border=0))


def sections(study, cap, table, img, R):
    D, sm, ov, ab, ag, mv = A('ranked_pool'), A('summary').iloc[0], A('overlap_old_new'), A('ablation'), A('agreement_spearman'), A('movers')
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.2))
    a1.scatter(D.pool_rank, D.new_rank, s=1, alpha=.15); a1.set_xlabel('old rank'); a1.set_ylabel('new rank'); a1.invert_xaxis(); a1.invert_yaxis()
    M = ag.set_index(ag.columns[0])
    a2.imshow(M, cmap='RdBu_r', vmin=-1, vmax=1); a2.set_xticks(range(len(M)), M.columns, rotation=45, ha='right'); a2.set_yticks(range(len(M)), M.index)
    for i in range(len(M)):
        for j in range(len(M)):
            a2.text(j, i, f'{M.values[i, j]:.2f}', ha='center', va='center', fontsize=7)
    g1 = img(fig)
    cols = ['name', 'family', 'composite', 'brandlike', 'uncrowded', 'ease', 'travel', 'rank_low', 'rank_high', 'pool_rank', 'review_flags']
    s12 = study('S12. Scoring and ranking all candidates', 'Preliminary',
        'Apply the findings to the 19,857-name pool and compare with the earlier heuristic ranking.',
        f'Two dimensions rest on the study: brand-likeness (letter sequences plus 9 measures, {int(sm.train_brands):,} brand names against {int(sm.train_words):,} words, every candidate kept out of training, 25 refits) and low crowding (exact filings in US and Canada word marks, listed names, nearest listed brand). Two are rules of thumb: ease of saying and spelling, and travel across 10 languages. Weights 30/30/25/15 are a choice, not a measurement, so 2,000 random weightings give a rank range (5th to 95th percentile). Excluded from picks: exact rude word, already a listed brand. Unpleasant ratings, body or state words and rude strings inside longer words are shown as review flags only, because they do not make a name unsuitable.',
        g1 + cap('Left: each candidate, old rank against new. Right: rank agreement between the old score and the new dimensions.', 'Shows how far the two methods differ and whether dimensions repeat each other.',
                 'Old and new agree weakly (about 0.2). The dimensions mostly pull in different directions.', 'The ranking depends strongly on what is valued.', 'That the new ranking is better: neither has been tested on people.')
        + '<h4>Overlap with the old lists</h4>' + table(ov) + '<h4>What each dimension contributes (ranking without it)</h4>' + table(ab)
        + '<h4>Top 30</h4>' + table(A('top_30')[cols], 1) + '<h4>Largest movers and overlooked names</h4>' + table(mv, 0),
        f'The new ranking is largely a different list: {int(ov.iloc[0].shared_with_old_shortlist)} of the old top 30 remain. Common dictionary words (ocean, snow, reef) fall because they are heavily filed and look like ordinary words. Only {int(sm.robust_top100)} names stay in the top 100 under most weightings.',
        f'Brand-likeness has held-out AUC 0.78; its refit spread for one name is about {sm.median_model_sd:.2f} (one standard deviation on a 0-1 scale). Rank ranges are wide. {int(sm.pareto)} names are Pareto-optimal (nothing beats them on all four).',
        'Use it to narrow a long list, then judge by hand and test with people.',
        'No product category, so no category fit. Crowding counts identical text only, not sound-alikes or classes, and is not clearance. Domains unchecked. Pleasantness flags cover rated words only; rude-word lists cover seven languages and match text, not use. Ease and travel favour spellings common in the sampled languages, so unfamiliar or culturally specific names score lower without being worse.',
        'Run the rating study (S14) on these scores.')
    ex = D.copy()
    ex['x'] = ex.excluded_from_picks.fillna('')
    data = [[r.name, r.family[0], round(r.brandlike), round(r.uncrowded), round(r.ease), round(r.travel), int(r.pool_rank), int(bool(r.no_exact_use_found)), r.x,
             int(r.us_owners), '' if pd.isna(r.indic_meaning) else r.indic_meaning, '' if pd.isna(r.word_in_languages) else r.word_in_languages, '' if pd.isna(r.review_flags) else r.review_flags] for r in ex.itertuples()]
    explorer = '''<h2>Candidate explorer (all names)</h2><p>Move the sliders to change what matters. Shows the best 100 that match. A score is not success, preference or clearance.</p>
<div id="ex"><label>Brand-like <input type="range" id="w0" min="0" max="100" value="30"></label> <label>Uncrowded <input type="range" id="w1" min="0" max="100" value="30"></label>
<label>Ease <input type="range" id="w2" min="0" max="100" value="25"></label> <label>Travel <input type="range" id="w3" min="0" max="100" value="15"></label><br>
<input id="q" placeholder="search a name"> <select id="fam"><option value="">all families</option><option value="d">dictionary</option><option value="c">coined</option><option value="a">affix</option></select>
<label><input type="checkbox" id="nu"> no exact use found</label> <label><input type="checkbox" id="inc"> include excluded</label> <label><input type="checkbox" id="hf"> hide review flags</label> <span id="cnt"></span><div id="rows"></div></div>
<script>(function(){const D=__DATA__,$=i=>document.getElementById(i),esc=s=>String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;');function draw(){const w=[0,1,2,3].map(i=>+$('w'+i).value),t=w.reduce((a,b)=>a+b,0)||1,q=$('q').value.toLowerCase().trim(),f=$('fam').value;
let r=D.filter(d=>(!q||d[0].includes(q))&&(!f||d[1]===f)&&(!$('nu').checked||d[7])&&($('inc').checked||q||!d[8])&&(!$('hf').checked||!d[12])).map(d=>[(w[0]*d[2]+w[1]*d[3]+w[2]*d[4]+w[3]*d[5])/t,d]).sort((a,b)=>b[0]-a[0]);$('cnt').textContent=r.length+' names';
$('rows').innerHTML='<table><tr><th>#</th><th>name</th><th>score</th><th>brand-like</th><th>uncrowded</th><th>ease</th><th>travel</th><th>old rank</th><th>US owners</th><th>notes</th></tr>'+r.slice(0,100).map(([s,d],i)=>`<tr><td>${i+1}</td><td><b>${d[0]}</b></td><td>${s.toFixed(1)}</td><td>${d[2]}</td><td>${d[3]}</td><td>${d[4]}</td><td>${d[5]}</td><td>${d[6]}</td><td>${d[9]}</td><td>${esc([d[8],d[12],d[10],d[11]&&('word in: '+d[11])].filter(Boolean).join(' | '))}</td></tr>`).join('')+'</table>'}
document.querySelectorAll('#ex input,#ex select').forEach(e=>e.oninput=draw);draw()})()</script>'''.replace('__DATA__', json.dumps(data, separators=(',', ':')).replace('</', '<\\/'))

    miss, leak, cn, tr = R('s13_missing.csv'), R('s13_leakage.csv'), R('s13_countries.csv'), R('s13_trends.csv')
    names_ = sorted(set(cn.country_a) | set(cn.country_b))
    H = pd.DataFrame(np.nan, index=names_, columns=names_)
    for r in cn.itertuples():
        H.loc[r.country_a, r.country_b] = H.loc[r.country_b, r.country_a] = r.auc
    order = H.mean().sort_values().index
    H = H.loc[order, order]
    fig, ax = plt.subplots(figsize=(8, 6.5)); im = ax.imshow(H, cmap='viridis', vmin=.5, vmax=.85); ax.set_xticks(range(len(H)), H.columns, rotation=90); ax.set_yticks(range(len(H)), H.index); fig.colorbar(im, label='AUC (0.5 = cannot tell apart)')
    g2 = img(fig)
    fig, axes = plt.subplots(1, 3, figsize=(11, 3.4))
    for ax, c in zip(axes, ['invented', 'ends_a_o_i', 'rare_letters']):
        for o, x in tr.groupby('owners'):
            ax.plot(x.year, x[c], label=o)
        ax.set_title(c); ax.set_xlabel('filing year')
    axes[0].legend()
    g3 = img(fig)
    s13 = study('S13. Validity checks, place differences and trends', 'Strongly supported',
        'Test whether earlier results survive stricter checks, separate places properly, and close the missing-data and time gaps.',
        'Missing share per column. Name-versus-word score with stricter grouping, with listed names removed from the words, and with shuffled labels. Country-versus-country classifiers on equal numbers of names. US word marks 1980-2025, one per owner and first word, up to 8,000 a year for US and foreign owners each.',
        '<h4>Leakage checks</h4>' + table(leak) + g2 + cap('How well a classifier tells one country\'s brand names from another\'s.', 'A direct test of whether place shows in the spelling.',
            'US, Australia, Canada and Netherlands lists are hard to tell apart (AUC 0.50 to 0.63); German, Italian, Japanese and Chinese lists are far apart.', 'Language of the market shows in names; English-speaking markets share a style.', 'Why: the lists also differ in industries.')
        + g3 + cap('Share of US word marks with each property, by filing year and owner location.', 'Splitting by owner separates a change in naming from a change in who files.',
            'Invented single words among foreign filers jump around 2020; US filers drift slowly.', 'The overall recent shift is mostly a change in who files.', 'That US naming taste changed for a particular reason.')
        + '<h4>Missing values</h4>' + table(miss, 1) + '<h4>Country pairs</h4>' + table(cn) + '<h4>Trends</h4>' + table(tr[tr.year % 5 == 0]),
        'S10 holds: stricter grouping barely changes it, shuffled labels give chance, and removing listed names from the comparison words raises it (so 0.78 was conservative). High missingness in curated names is structural: invented names have no dictionary attributes.',
        'Held-out scores; samples of 160 to 1,200 names a side for countries, so single pairs are uncertain.',
        'Score candidates against the target language, not against one universal style.',
        'Trademark filings are not all used brands. Sources give no goods class for US marks. Country lists differ in industry mix.',
        'None needed unless a specific market is chosen.')
    pw, key = A('rating_power'), A('rating_key_pairs')
    s14 = study('S14. Human rating study (ready, no responses yet)', 'Unverifiable with current evidence',
        'Measure preference, immediate and delayed recognition, ease of saying, trust, distinctiveness and perceived suitability across languages, to test the S12 scores.',
        '<code>outputs/apply/rating_study.html</code>, offline, about 20 minutes per rater, five blocks. Part 1: which of two names (60 pairs plus 6 repeats). Part 2: was this name in part 1 (immediate recognition, with unseen foils). Part 3: 1-7 ratings of 24 names on four scales. Optional, a day or more later: the same question about 20 other names (delayed recognition). Repeats show the sides swapped. A browser test of the page (saving, reload, block allocation, repeats, download, analysis) passed; it used scripted clicks, not people. The page holds no computed scores; the key is a separate file. Analyse with <code>python scripts/study/s14_rating.py analyse</code>.',
        table(key.kind.value_counts().rename_axis('pair type').reset_index(name='pairs')) + '<h4>Sample size for the preference test</h4>' + table(pw, 2),
        'No human result exists. Computed scores elsewhere in this report are predictions.', 'Power is simulated: only the 30 high-against-low-score pairs in each block count, answers vary by rater and by pair, 10% of answers are lost and 1 rater in 10 stops halfway; two-sided 5% test with errors clustered by rater and by pair. The spreads are assumptions until real data arrive. The other 30 pairs per block and the recognition and rating scales are exploratory, with no power claim.',
        'This is the one step that can show whether the scores mean anything to people.', 'Volunteers will not represent a market; each block needs its own raters.',
        'For an 80% chance of detecting a 60% preference use 15 raters (three per block); 10 raters suffice for 65%; 55% is out of reach even with 40. Five raters give only about a one-in-three chance at 60%.')
    return s12 + explorer + s13 + literature() + s14


def inventory():
    rows = [('Main report', 'outputs/study/BrandLex_Study_Report.html'), ('Status and plan', 'STATUS.md'), ('All candidates with scores and rank ranges', 'outputs/apply/ranked_pool.csv'),
            ('Top 1,000 / 100 / 30', 'outputs/apply/top_1000.csv, top_100.csv, top_30.csv'), ('Top 100 with no exact use found; top 100 with no review flag', 'outputs/apply/top_100_no_exact_use.csv, top_100_unflagged.csv'),
            ('Stable under most weightings; Pareto set', 'outputs/apply/robust_100.csv, pareto.csv'), ('Per dimension and per family', 'outputs/apply/top_by_dimension.csv, top_by_family.csv'),
            ('Comparison with the old ranking', 'outputs/apply/movers.csv, overlap_old_new.csv, agreement_spearman.csv, ablation.csv'),
            ('Rating study, keys, power', 'outputs/apply/rating_study.html, rating_key_*.csv, rating_power.csv'), ('Study tables', 'outputs/study/*.csv'),
            ('Programs', 'scripts/study/'), ('Original rankings (unchanged)', 'outputs/ranked_pool.csv, shortlist.csv, top_100.csv, top_30.csv'), ('Data sources and licences', 'outputs/DATA_SOURCES.md')]
    return '<h2>Data and file inventory</h2>' + pd.DataFrame(rows, columns=['What', 'Where']).to_html(index=False, border=0)
