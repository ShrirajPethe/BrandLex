"""Build outputs/study/BrandLex_Study_Report.html (offline) from the study CSVs. Figures and tables are regenerated on every run;
the written interpretation below was checked against the run of 2026-12-24: re-read it if the numbers change."""
import base64, io, datetime, pandas as pd, numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from common import OUT
import report_apply as ra

R = lambda f: pd.read_csv(f'{OUT}/{f}')


def img(fig):
    b = io.BytesIO()
    fig.savefig(b, format='png', dpi=130, bbox_inches='tight')
    plt.close(fig)
    return '<img src="data:image/png;base64,' + base64.b64encode(b.getvalue()).decode() + '">'


def cap(shows, why, finds, supports, cannot):
    return (f'<dl class="cap"><dt>Shows</dt><dd>{shows}</dd><dt>Why this chart</dt><dd>{why}</dd><dt>Pattern</dt><dd>{finds}</dd>'
            f'<dt>Supports</dt><dd>{supports}</dd><dt>Cannot establish</dt><dd>{cannot}</dd></dl>')


def table(d, digits=3):
    return d.to_html(index=False, float_format=lambda v: f'{v:.{digits}f}', border=0, na_rep='')


def study(title, verdict, objective, method, results, interp, evidence, practical, limits, action):
    items = [('Objective and relevance', objective), ('Method and assumptions', method), ('Results', results), ('Interpretation', interp),
             ('Evidence strength and uncertainty', evidence), ('Practical significance', practical), ('Limitations', limits), ('Recommended follow-up', action)]
    return f'<section><h2>{title} <span class="v v-{verdict.split()[0].lower()}">{verdict}</span></h2>' + ''.join(f'<h3>{a}</h3><div>{b}</div>' for a, b in items) + '</section>'


def main():
    F, P = R('s1_features.csv'), R('s1_pairs.csv')
    freq = P[P.word_source == 'everyday frequency list']
    Ff = F[F.pair.isin(freq.pair)]
    # S1 figures
    M = Ff.pivot(index='pair', columns='feature', values='d')
    M = M[['typicality', 'ends_a_o_i', 'rare_letters', 'ends_vowel', 'length', 'syllable_groups', 'vowel_share', 'max_consonants', 'double_letter']]
    fig, ax = plt.subplots(figsize=(9, 6.5))
    im = ax.imshow(M.values, cmap='RdBu_r', vmin=-1.5, vmax=1.5, aspect='auto')
    ax.set_xticks(range(M.shape[1]), M.columns, rotation=35, ha='right'); ax.set_yticks(range(M.shape[0]), M.index)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f'{M.values[i, j]:.1f}', ha='center', va='center', fontsize=7)
    fig.colorbar(im, label="effect size d (brands minus everyday words)")
    heat = img(fig)
    fig, ax = plt.subplots(figsize=(9, 4))
    s = freq.sort_values('auc_char')
    y = np.arange(len(s))
    ax.scatter(s.auc_char, y, label='letter patterns'); ax.scatter(s.auc_rule, y, label='8-measure rule', marker='s')
    ax.axvline(.5, color='grey', ls='--'); ax.set_yticks(y, s.pair); ax.set_xlim(.45, 1); ax.set_xlabel('ROC AUC (0.5 = guessing)'); ax.legend()
    aucfig = img(fig)
    e = P.dropna(subset=['pct_brands_more_english_than_local'])
    fig, ax = plt.subplots(figsize=(9, 3.6))
    x = np.arange(len(e))
    ax.bar(x - .2, e.pct_brands_more_english_than_local, .4, label='brand names'); ax.bar(x + .2, e.pct_words_more_english_than_local, .4, label='everyday words')
    ax.set_xticks(x, e.pair, rotation=45, ha='right'); ax.set_ylabel('% more English-like than local'); ax.legend()
    engfig = img(fig)
    cons = R('s1_consistency.csv')
    med = freq.auc_rule.median()
    s1 = study('S1. Brand names against everyday words, per country and language', 'Strongly supported',
        'Your first question: what separates a brand name from the ordinary words of the people it is sold to?',
        f'Brand = one-word names on curated lists attributed to exactly one country. Words = the unseen 40% of the 20,000 most used words of the language. A letter-pattern language model is trained on the other 60%. Classifiers use brand names that are not in the word list against words of the same length, with cross-validation that keeps words sharing three first letters together. Pairs under {80} brand names are not analysed. {len(freq)} pairs have a usage-frequency word list; Hindi, Japanese, Hebrew and the Indian regions only have romanised dictionary headwords.',
        heat + cap('Effect size of nine measures in each pair; blue means lower in brand names.', 'One view of which differences repeat across languages.',
                   'Only "typicality" (how normal the letter sequence is for that language) is negative everywhere. Length, syllables and vowel endings change sign between languages.',
                   'Brand names are built from less ordinary letter sequences than everyday words in every language tested.', 'Why, or that unusual letters make a name succeed.')
        + aucfig + cap('How well a computer separates brand names from words.', 'A single number per pair, comparable across languages.',
                       f'Median {freq.auc_char.median():.2f} from letter patterns and {med:.2f} from the eight-measure rule.', 'The difference is large and can be written as a transparent rule.', 'That any given name is good.')
        + engfig + cap('Share of names that fit English letter patterns better than the local language.', 'Tests whether local brands lean international.',
                       'Brand names lean English far more than everyday words do in 11 of 12 pairs; Norway is the exception.', 'Brand naming borrows an international (English-like) shape.', 'Whether this is chosen for export, fashion or because curated lists favour international brands.')
        + '<h4>Consistency across pairs (all 29, including romanised ones)</h4>' + table(cons) + '<h4>Per pair</h4>' + table(P.drop(columns=['lang'])) ,
        'What brands share is <b>not</b> length or sound count. They share being unlike ordinary text of the local language, and in most non-English markets, being more English-like. Vowel endings move in opposite directions: brands end in a/o/i more than words where the language rarely does (English, German, French), and less where it often does (Italian, Turkish).',
        'All 29 typicality effects survive Benjamini-Hochberg correction (q&lt;0.05) across 261 tests. Frequency-list pairs: strong. Romanised-headword pairs (including all Indian regions, letter-pattern AUC 0.76-0.98): <b>inconclusive</b>, because English-spelled names are compared with a transliteration scheme, which alone separates them.',
        'A candidate name can be checked automatically against the target language: low typicality is normal for brands, but it must still be pronounceable (not tested here).',
        'Curated lists over-represent large and international firms. Countries with fewer than 80 names (New Zealand, Ireland, Pakistan, Bangladesh, Sri Lanka, Nepal, Arab states, Korea, Mexico and others) are not analysed. Spelling is compared, not sound.',
        'Collect native-script or locally-used romanisation frequency lists for Indian languages; add pronunciation-based tests.')
    # S2
    g = R('s2_by_subgroup.csv'); L = R('s2_classes_by_length.csv'); sv = R('s2_same_vs_other.csv').iloc[0]
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.plot(L['length'], L.dict_classes, 'o-', label='dictionary-word names'); ax.plot(L['length'], L.coined_classes, 's-', label='invented names')
    ax.set_xlabel('letters'); ax.set_ylabel('mean number of goods/service classes'); ax.legend(); ax.set_ylim(0)
    s2 = study('S2. Closeness between names, and reuse across categories', 'Strongly supported',
        'Your plan item 1: how close are names to each other, and can the same word be a brand in several categories?',
        'Similarity = Damerau-Levenshtein, 0 to 1, between all 25,228 curated names. Categories = the 45 international goods and service classes of marks in the Canadian register whose text is exactly the name. Same-category and other-category neighbours are compared using equal-sized pools.',
        img(fig) + cap('Number of classes in which the word is registered, by name length.', 'Holding length fixed removes the obvious confounder (dictionary words are short).',
                       'Dictionary-word names span about 1.7 to 2.8 times as many classes at every length.', 'Your hunch: a common word can be a brand in many categories at once.', 'Legal availability; other countries\' registers.')
        + table(g) + '<h4>Nearest name in the same category against other categories</h4>' + table(R('s2_same_vs_other.csv')),
        f'Dictionary words are reused: registered in more classes and by far more owners than invented names. Names within a category are only marginally more alike than across categories ({sv.same_category:.3f} against {sv.other_category:.3f}).',
        'Reuse pattern: strong for Canada. Within-category similarity: statistically clear but practically negligible.',
        'An invented name is much less likely to collide. A dictionary word needs a class-by-class check.',
        'Only Canadian classes, and only names registered there. Exact text matches: similar marks are not counted. Similarity is spelling only, not sound or meaning. Older, well-known names have had longer to accumulate registrations.',
        'Per-name uniqueness is in s2_name_closeness.csv (compare names by their percentile among names of the same length). Add USPTO classes and a sound-alike measure.')
    # S3
    fit, co, sub, obj = R('s3_fit.csv'), R('s3_coefficients.csv'), R('s3_subjective.csv'), R('s3_by_subgroup.csv')
    fig, ax = plt.subplots(figsize=(8, 4))
    feats = co.feature.unique(); y = np.arange(len(feats))
    for k, (t, off) in enumerate([('wiki_attention', -.15), ('web_attention', .15)]):
        d = co[co.target == t].set_index('feature').loc[feats]
        ax.errorbar(d.coef, y + off, xerr=[d.coef - d.lo, d.hi - d.coef], fmt='o', label=t)
    ax.axvline(0, color='grey', ls='--'); ax.set_yticks(y, feats); ax.set_xlabel('change in popularity (standard deviations)'); ax.legend()
    s3 = study('S3. Do name features predict popularity?', 'Inconclusive for choosing names',
        'Your items 2 and 3: a wide, factual measure of what is popular, plus the subjective side.',
        'Two factual measures already held: number of Wikipedia language editions about the brand, and web-traffic rank of its domain. Linear regression with country controls and robust errors. Subjective side: published human ratings of dictionary words (pleasantness, concreteness, age learned).',
        img(fig) + cap('Effect of each name feature on two popularity measures with 95% intervals.', 'Shows size and uncertainty together.',
                       'Dictionary words and (on Wikipedia) person names sit above invented names; other effects are tiny.', 'Small associations exist.', 'That choosing a dictionary word causes popularity.')
        + '<h4>Variance explained</h4>' + table(fit, 4) + '<h4>Human ratings of the word against popularity</h4>' + table(sub) + '<h4>By subgroup</h4>' + table(obj, 1),
        'Name features explain about 1-2% of popularity beyond country. What the company does, its age and its spending are far bigger and are not in the data. Concrete words go with more Wikipedia attention (rank correlation 0.29, n=380); pleasantness barely matters.',
        'The smallness of the effect is well established here. The direction of the dictionary and person-name effects is preliminary (age of firm is a likely confounder). The two popularity measures agree only weakly (0.31), so "popularity" is not one thing.',
        'Do not rank candidate names by predicted popularity. Use features to filter, not to forecast.',
        'Survivors only: failed brands are absent. A domain can be popular for reasons unrelated to the brand. No sales, revenue or survey data.',
        'Add founding year as a control; obtain an outcome with failures (for example trademark abandonment against renewal, already in the registers) as a factual success measure.')
    # S4
    a, ac, cl = R('s4_accent.csv'), R('s4_accent_coverage.csv'), R('s4_classical_languages.csv')
    s4 = study('S4. Accent and classical-language (religion-adjacent) checks', 'Inconclusive',
        'You asked about accent and religion pairs.',
        'Accent: syllable-count disagreement between accents for dictionary-word brands against matched words. Religion is not observed, so the only factual proxy is whether a name equals a word of a classical or liturgical language (Sanskrit, Arabic, Hebrew, Latin). This describes words, not owners.',
        table(ac, 0) + table(a, 2) + '<h4>% of single-country names equal to a word of the language (English words removed)</h4>' + table(cl.pivot(index=['group', 'n'], columns='language', values='pct').reset_index(), 2),
        'No accent difference found: brand words behave like ordinary words. Classical-language matches are rare (mostly under 4%) and group counts are small.',
        'Null and small-sample. Invented names have no recorded accent pronunciations, so accent effects on them are <b>unverifiable with current evidence</b>. Religion itself is unverifiable.',
        'No naming rule can be drawn from accent or religion with this data.',
        'Spelling match only; small groups.', 'Test accent with a listening or rating study rather than dictionaries.')
    s5 = study('S5. Human preference ratings', 'Unverifiable until rated',
        'The only direct measure of "better".', 'rating_sheet.html shows 300 pairs of same-length names (30 repeated to measure consistency); s5_ratings.py fits a Bradley-Terry model and a feature model. Tested on random synthetic answers only.',
        'No human ratings yet.', 'None.', 'None.', 'This would be the first outcome that is about names rather than companies.',
        'One rater measures one person\'s taste. Several raters per language-region pair are needed.', 'Superseded by the S14 rating study, which also measures recognition and opinions.')
    # S6
    od, au, co6 = R('s6_odds.csv'), R('s6_auc.csv'), R('s6_cohort.csv').iloc[0]
    show = od[od.feature.str.contains('vs one|is_surname|has_digit|typicality|length|_before')]
    feats = list(od[od.model == 'main: 1990-2003'].feature)
    fig, ax = plt.subplots(figsize=(8.5, 6))
    y = np.arange(len(feats))
    for k, (mod, sub_) in enumerate(od.groupby('model', sort=False)):
        t = sub_.set_index('feature').reindex(feats)
        main_ = mod.startswith('main')
        ax.plot(t.odds_ratio, y + (0 if main_ else (k - 4) * .06), 'o' if main_ else '.', color='#1d4ed8' if main_ else '#9aa5b8', ms=7 if main_ else 5, zorder=3 if main_ else 2)
        if main_:
            ax.hlines(y, t.lo, t.hi, color='#1d4ed8')
    ax.axvline(1, color='grey', ls='--'); ax.set_yticks(y, feats, fontsize=8); ax.invert_yaxis(); ax.set_xlabel('odds of renewal (1 = no difference; numeric features per standard deviation)')
    s6 = study('S6. Which registered trademarks were renewed', 'Strongly supported',
        'A factual outcome with failures included: did the owner pay to keep the mark when its first term ended?',
        f'{int(co6.n_main):,} Canadian word marks registered 1990-2003 (15-year term, so the decision has happened); {100 * co6.renewed_share:.0f}% still registered, the rest expunged. Logistic regression with registration year and owner country, errors clustered by owner. Repeated eight other ways, including an older cohort, one mark per owner, and two half-periods.',
        img(fig) + cap('Change in the odds of renewal for each name property. Blue: main model with 95% interval; grey dots: eight other versions.', 'Shows size, uncertainty and whether the answer survives other choices.',
                       'Single invented words are renewed slightly more often than dictionary words or phrases; surnames more; names with digits less; names already used by the same or other owners more.', 'A few small, repeatable associations.', 'That changing a name would change its fate, or that renewal means commercial success.')
        + '<h4>Raw share renewed by kind of name</h4>' + table(R('s6_by_kind.csv')) + '<h4>Only names never filed before</h4>' + table(R('s6_by_kind_never_filed_before.csv'))
        + '<h4>Renewal by earlier use of the same text or first word</h4>' + table(R('s6_crowding.csv')) + '<h4>How well renewal can be predicted (owners never in both training and test)</h4>' + table(au),
        'Raw figures favour dictionary words (50% against 47%), but that is because such words have been filed before, which itself goes with renewal. Among never-filed names the two are almost equal (46% against 45%), and at equal other factors invented words are ahead by about 2 points. Earlier use by <i>other</i> owners goes with <b>more</b> renewal, not less: popular words may sit in busy, valuable markets. Uniqueness did not help survival.',
        'Direction is consistent across versions. Effects are small: the name adds under 0.03 to prediction accuracy (AUC 0.56 to 0.59, where 0.5 is guessing).',
        'A slight preference for a single invented word; avoid digits. Neither is strong enough to override how people react to the name.',
        'Canada only. Lapse can follow rebranding, mergers, product ending or cost. The owner name is the current one, so reassigned marks can blur the owner measures. "Invented" includes place names and words from languages other than English and French. Company size, spending and sales are not observed.',
        'Done in S7 on US registrations.')
    # S7
    us, co7, au7 = R('s7_odds.csv'), R('s7_cohort.csv').iloc[0], R('s7_auc.csv')
    a7 = od[od.model == 'main: 1990-2003'].set_index('feature')
    b7 = us[us.model == 'main: 1990-2003'].set_index('feature').reindex(a7.index)
    fig, ax = plt.subplots(figsize=(8.5, 6)); y = np.arange(len(a7))
    for t, off, lab in [(a7, -.15, 'Canada'), (b7, .15, 'United States')]:
        ax.errorbar(t.odds_ratio, y + off, xerr=[t.odds_ratio - t.lo, t.hi - t.odds_ratio], fmt='o', label=lab, ms=5)
    ax.axvline(1, color='grey', ls='--'); ax.set_yticks(y, a7.index, fontsize=8); ax.invert_yaxis(); ax.legend(); ax.set_xlabel('odds of renewal (1 = no difference)')
    same = int((np.sign(a7.odds_ratio - 1) == np.sign(b7.odds_ratio - 1))[((a7.q < .05) | (b7.q < .05))].sum()); tested = int(((a7.q < .05) | (b7.q < .05)).sum())
    cmp7 = pd.DataFrame({'feature': a7.index, 'Canada': a7.odds_ratio.values, 'United States': b7.odds_ratio.values})
    s7 = study('S7. The renewal test repeated on US registrations', 'Strongly supported',
        'Checks that S6 is not a peculiarity of Canada.',
        f'{int(co7.n_main):,} US word marks registered 1990-2003 (10-year term); {100 * co7.renewed_share:.0f}% renewed. Same programs and properties as S6; owner is the original applicant. Public-domain USPTO records; the downloaded copy held most cases twice and was reduced to one row per serial number.',
        img(fig) + cap('Change in the odds of renewal in each country, 95% intervals.', 'Direct replication view.',
                       f'{same} of {tested} effects that are clear in either country point the same way.', 'The small name effects are real and carry across two registers.', 'That they hold outside North America or cause renewal.')
        + table(cmp7) + '<h4>Raw share renewed by kind of name (US)</h4>' + table(R('s7_by_kind.csv')) + '<h4>Only names never filed before (US)</h4>' + table(R('s7_by_kind_never_filed_before.csv')) + '<h4>Prediction (US)</h4>' + table(au7),
        'The Canadian picture repeats: a single invented word does slightly better than a dictionary word at equal other factors; surnames better; digits, longer names and more words worse; earlier use by other owners goes with more renewal. Among never-filed names, dictionary and invented words are renewed equally often.',
        'Replicated on an independent register with about five times more marks. Effects remain small (prediction AUC about 0.57). Intervals are narrow because the sample is large; that is not the same as practical importance.',
        'Same as S6: mild preference for a short, single invented word without digits.',
        'Both countries share many owners and marks, so this is not a fully independent sample. North America only. Renewal is not sales or preference.',
        'Human ratings remain the missing outcome.')
    # S8
    e8, sm8 = R('s8_effects.csv'), R('s8_summary.csv').iloc[0]
    outs, rats = list(e8.outcome.unique()), list(e8.rating.unique())
    fig, ax = plt.subplots(figsize=(8.5, 5.5)); y = np.arange(len(rats))
    for i, o in enumerate(outs):
        t = e8[e8.outcome == o].set_index('rating').reindex(rats)
        ax.errorbar(t['pct_change'], y + (i - 1.5) * .18, xerr=[t['pct_change'] - t.lo, t.hi - t['pct_change']], fmt='o', ms=4, label=o)
    ax.axvline(0, color='grey', ls='--'); ax.set_yticks(y, rats); ax.invert_yaxis(); ax.legend(fontsize=8); ax.set_xlabel('% change per one standard deviation of the rating')
    top8 = pd.DataFrame({'United States': R('s8_most_chosen_us.csv').word.head(20), 'Canada': R('s8_most_chosen_canada.csv').word.head(20)})
    s8 = study('S8. Data proxies for preference', 'Strongly supported for choice; no detectable link with renewal',
        'Do the words people rate as pleasant (and other ratings) get chosen and kept as brand names?',
        f'{int(sm8.words):,} English dictionary words with published human ratings. Behaviour: number of different owners filing the word as a mark (US, Canada), renewal of {int(sm8.us_marks_tested):,} US single-word marks, presence on curated brand lists. Word frequency, length, part of speech and surname status held fixed. One rating at a time.',
        img(fig) + cap('How each rating goes with each behaviour, 95% intervals.', 'Puts choosing and keeping on one scale.', 'Pleasant and "in control" words are chosen much more; renewal sits on zero.', 'Businesses (and list curators) favour pleasant words.', 'That buyers prefer them or that they sell better.')
        + table(e8[['outcome', 'rating', 'n', 'pct_change', 'lo', 'hi', 'q']]) + '<h4>Words chosen far more often than their everyday frequency predicts</h4>' + table(top8),
        f'Namers strongly favour pleasant and powerful-sounding meanings, and the two countries agree on which words (rank correlation {sm8.us_ca_agreement:.2f}). Once a mark exists, these ratings do not tell you whether it will be renewed.',
        'Large samples, consistent across two registers and the brand lists. The countries share many owners, so agreement is partly one population. Renewal intervals are narrow enough to exclude large effects.',
        'For choosing a real word: pleasant meaning matches what namers do, and also means more competition for it.',
        'These are revealed choices of namers, not consumer preference. English words and English-language raters only; invented names have no ratings. Exact single-word matches only. Association, not cause. Wikipedia attention matched too few words to test.',
        'Consumer outcomes (ratings, search demand) for named products, or the rating study (S14).')
    # S9
    ng, top9, gc, gs = R('s9_ngram_summary.csv'), R('s9_ngram_top.csv'), R('s9_group_correlation.csv').set_index('Unnamed: 0'), R('s9_group_sizes.csv')
    sc, sp, wc, gp = R('s9_scripts.csv'), R('s9_script_pairs.csv'), R('s9_word_categories.csv'), R('s9_grammar_pairs.csv')
    fig, ax = plt.subplots(figsize=(7, 3.5)); ax.plot(ng.letters, ng.auc, 'o-'); ax.axhline(.5, color='grey', ls='--'); ax.set_ylim(.45, .85); ax.set_xlabel('sequence length (characters)'); ax.set_ylabel('AUC, brand name vs word')
    f1 = img(fig)
    fig, ax = plt.subplots(figsize=(6, 5)); im = ax.imshow(gc.values, vmin=0, vmax=1, cmap='viridis'); ax.set_xticks(range(len(gc)), gc.columns, rotation=40, ha='right', fontsize=8); ax.set_yticks(range(len(gc)), gc.index, fontsize=8)
    for i in range(len(gc)):
        for j in range(len(gc)):
            ax.text(j, i, f'{gc.values[i, j]:.2f}', ha='center', va='center', fontsize=8, color='white' if gc.values[i, j] < .6 else 'black')
    f2 = img(fig)
    lists = top9.groupby(['letters', 'direction'], sort=False).gram.apply(lambda g: '  '.join(g.head(10))).unstack().reset_index()
    pairs9 = sp.groupby('script', sort=False).gram.apply(lambda g: '  '.join(g.head(8))).reset_index()
    cat = lambda dim: wc[(wc.dimension == dim) & (wc.q < .05)].pivot_table(index='value', columns='outcome', values='times').reset_index().fillna('no clear difference')
    s9 = study('S9. Letter sequences, group similarity, meaning, word class and origin', 'Strongly supported for letter sequences; preliminary for scripts',
        'Which character sequences, meanings, word classes and origins go with brand names, and do groups resemble each other?',
        'Invented and compound names from curated lists against length-matched English words, sequences of 2-6 characters (^ start, $ end), each checked on the other half of the data. Group profiles correlate 2-3 letter use relative to English. Native-script names come mainly from food product labels (Open Food Facts), with some map entries for shops, banks and public services (OpenStreetMap name index); legal-form words removed. Meaning, word class and origin compare dictionary words at equal frequency and length.',
        f1 + cap('How well sequences of one length separate names from words.', 'Answers which length carries the signal.', 'Three letters is best; long sequences are too rare to help.', 'Short sound-spelling units mark names.', 'Why they do.') + table(ng)
        + '<h4>Most distinctive sequences</h4>' + table(lists)
        + '<h4>How alike groups are</h4>' + f2 + cap('Correlation of 2-3 letter profiles.', 'Compares all groups at once.', 'The two trademark registers are closest; country brand lists are only loosely alike.', 'Each country list has its own habits.', 'That language alone causes the differences; list make-up differs.') + table(gs)
        + '<h4>Native scripts</h4>' + table(sc) + table(pairs9)
        + '<h4>Meaning (times as likely, 1 = no difference)</h4>' + table(cat('meaning')) + '<h4>Word class</h4>' + table(cat('word_class'))
        + '<h4>Origin language family</h4>' + table(cat('origin')) + '<h4>How the word was formed</h4>' + table(cat('formation'))
        + '<h4>Word-class pairs in two-word US marks</h4>' + table(gp),
        'Names over-use open endings (-a, -i) and category stems (bank, tec, mart, energ) and avoid grammatical endings (-ed, -ing, -es, -ion, -ly). Nouns for animals, plants, places and events are favoured; adjectives and body words avoided. Word-class pattern barely changes renewal.',
        'Letter results replicate across halves. Category stems reflect the industries on the lists. Script results are mostly food labels plus map entries, so they describe those sectors and their wording (food, bank, police).',
        'Practical filter: a concrete noun or an invented form without grammatical endings matches what namers do.',
        'Lists mix industries and countries. Word class is the main class of each word, not its use in the name. Origin is the deepest recorded source and is missing for many words. No non-Latin results by meaning or origin.',
        'Category-balanced brand lists for non-English markets.')
    # S10
    mm, rm, im, cal, er = R('s10_names_models.csv'), R('s10_renewal_models.csv'), R('s10_importance.csv'), R('s10_calibration.csv'), R('s10_errors.csv')
    tf, cl, pts, load = R('s10_transfer.csv'), R('s10_clusters.csv'), R('s10_pca_points.csv'), R('s10_pca_loadings.csv')
    fig, ax = plt.subplots(figsize=(8, 4.5)); t = mm[::-1]
    ax.barh(t.model, t.auc, xerr=t.auc_sd); ax.axvline(.5, color='grey', ls='--'); ax.set_xlim(.45, .82); ax.set_xlabel('held-out AUC, name vs word')
    g1 = img(fig)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 4))
    a1.plot([0, 1], [0, 1], '--', color='grey'); a1.plot(cal.predicted, cal.observed, 'o-'); a1.set_xlabel('predicted probability of brand'); a1.set_ylabel('observed share')
    for v, lab in [(0, 'words'), (1, 'brand names')]:
        q = pts[pts.brand == v]; a2.scatter(q.PC1, q.PC2, s=3, alpha=.25, label=lab)
    a2.legend(markerscale=4); a2.set_xlabel('PC1'); a2.set_ylabel('PC2')
    g2 = img(fig)
    s10 = study('S10. Model benchmark', 'Strongly supported',
        'Does a more complex model separate names from words, or predict renewal, much better than a simple one?',
        f"{int(R('s10_summary.csv').brands[0]):,} curated names against as many length-matched English words; 5 folds, names sharing their first four letters kept together. The typicality measure learns from words not used in the comparison. Renewal: 200,000 US marks, owners kept in one fold.",
        g1 + cap('Held-out score of each model.', 'Same data and folds for all, with a length-only baseline and a shuffled-label control.', 'Letter sequences beat every 9-measure model; typicality alone does most of the work.', 'Spelling carries the signal; extra complexity adds little.', 'That these names are better, only that they look different.') + table(mm)
        + g2 + cap('Left: are the probabilities honest? Right: the two main directions of the 8 form measures plus typicality.', 'Calibration and structure in one view.', 'Predictions track reality, slightly overconfident at both ends; names and words overlap heavily.', 'The score can be used as a graded measure.', 'A clean boundary or natural name families.')
        + '<h4>What the tree model relies on (score lost when shuffled)</h4>' + table(im) + '<h4>Train on one country list, test on another</h4>' + table(tf)
        + '<h4>Principal component loadings</h4>' + table(load) + '<h4>Clusters</h4>' + table(cl) + '<h4>Errors</h4>' + table(er) + '<h4>Renewal models</h4>' + table(rm),
        'Simple and complex models are close. No clusters stand out (silhouette about 0.2). Learned habits carry across countries only partly.',
        'Held-out, with a shuffled control at chance. Country lists differ in make-up, which affects transfer.',
        'A letter-sequence score is enough for filtering candidates.',
        'English comparison words for all countries. Fixed model settings, no tuning search. Separating names from words is not predicting success.',
        'Apply the score to a candidate list.')
    # S11
    sc, cm, ac, sk, pf, mp = (R(f's11_{n}.csv') for n in ['clusters', 'combined', 'accents', 'skipped', 'profiles', 'map_points'])
    counts = sc.groupby(['unit', 'view', 'verdict']).size().unstack(fill_value=0).reset_index()
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.8), sharey=True, sharex=True)
    for ax, unit in zip(axes, ['brands', 'dictionary', 'combined']):
        for view, mk in [('spelling', 'o'), ('shape', 's')]:
            t = sc[(sc.unit == unit) & (sc['view'] == view)]
            ax.scatter(t.excess, t.stability, marker=mk, s=18, alpha=.7, label=view)
        ax.axvline(.02, color='grey', ls=':'); ax.axhline(.6, color='grey', ls=':'); ax.set_title(unit); ax.set_xlabel('silhouette above null')
    axes[0].set_ylabel('stability on random halves (ARI)'); axes[0].legend()
    g1 = img(fig)
    t = cm[cm['view'] == 'spelling'].sort_values('v_brand_vs_word')
    fig, ax = plt.subplots(figsize=(9, 5.5)); y = np.arange(len(t))
    ax.barh(y - .2, t.v_brand_vs_word, .4, label='brand name vs dictionary word'); ax.barh(y + .2, t.v_between_places.fillna(0), .4, label='between countries (where 2+ have 30+ brands)')
    ax.set_yticks(y, t.lang); ax.set_xlabel("Cramer's V: how strongly the cluster follows the column (0 none, 1 fully)"); ax.legend()
    g2 = img(fig)
    langs = list(mp.lang.unique())
    fig, axes = plt.subplots(2, 2, figsize=(9, 8))
    for ax, l in zip(axes.ravel(), langs):
        for typ in ['dictionary word', 'brand']:
            q = mp[(mp.lang == l) & (mp.type == typ)]; ax.scatter(q.x, q.y, s=3, alpha=.35, label=typ)
        ax.set_title(l); ax.set_xticks([]); ax.set_yticks([])
    for ax in axes.ravel()[len(langs):]:
        ax.axis('off')
    axes[0, 0].legend(markerscale=4)
    g3 = img(fig)
    cols = ['cluster', 'n', 'share_pct', 'typical_sequences', 'ends_vowel_pct', 'mean_length', 'examples']
    def prof(unit, group, view):
        x = pf[(pf.unit == unit) & (pf.group == group) & (pf['view'] == view)]
        return f'<h4>{unit}: {group}, by {view}</h4>' + table(x[cols].dropna(axis=1, how='all'), 1)
    nb = sc[sc.unit == 'brands']
    s11 = study('S11. Clusters: each language-region pair separately, then combined per language', 'Strongly supported',
        'Do brand names, or dictionary words, fall into natural families within a language-region or accent, and when pooled per language do the families separate brands from words or one place from another?',
        f'Separate runs: brand names of each pair with at least 80 names, the dictionary of each language (countries sharing a language share one word list, so it is clustered once), and the pronunciation list of each English accent with 800+ words. Combined runs: all brands of a language plus its dictionary, with country, region and accent as columns. Views: letter pairs and triples (reduced by SVD), 8 form measures, or sounds (IPA). K-means, 2 to 8 groups; the number kept is the one furthest above a structureless copy of the same data. "Clear" needs silhouette 0.25+, 0.05 above the copy and stability 0.7+; "weak but repeatable" needs 0.02 above and stability 0.6+. Cluster-by-column tests are corrected together (Benjamini-Hochberg). A brand\'s accent is assumed from its country; brand pronunciations are not recorded.',
        table(counts) + g1 + cap('One point per clustering run: how far above a structureless copy (right is more structure) and how repeatable (up is steadier).', 'A clustering method always returns groups; this shows which are more than that.',
            'Spelling runs sit near zero. Form-measure runs sit higher.', 'Letters give no natural families. Form-measure groups mostly reflect one yes/no property, such as ending in a vowel.', 'That no families exist under other features, such as meaning.')
        + prof('brands', 'DE-de', 'shape') + prof('brands', 'US-en', 'shape') + prof('dictionary', 'en (everyday frequency list)', 'spelling')
        + '<h4>Combined per language</h4>' + g2 + cap('How closely the clusters line up with brand/word and with country.', 'One comparable number per language.',
            'Large for Kannada, Marathi and Sinhala; small for European languages; between-country effects small to modest (largest 0.23, Spanish).', 'Which column, if any, the letter clusters follow.',
            'That owners in those regions name differently: the word lists there are romanised dictionary headwords, written by a different convention from brand spellings.') + table(cm)
        + g3 + cap('A 2-D layout (t-SNE) of spelling for 1,500 words and up to 1,500 brands.', 'Shows overlap that a single number hides.', 'Brands sit inside the dictionary cloud, not apart from it.',
            'Brand and word spellings overlap.', 'Cluster sizes or distances between far-apart islands: t-SNE does not preserve them.')
        + prof('combined', 'en', 'spelling') + prof('combined', 'kn', 'spelling')
        + '<h4>English accents (sounds)</h4>' + table(ac) + '<h4>Every run</h4>' + table(sc) + '<h4>Not run, and why</h4>' + table(sk),
        f'Brand spelling gave no natural groups in any of {int((nb["view"] == "spelling").sum())} pairs. Repeatable groups of brand names split mainly on vowel ending against consonant ending, some also on length. English dictionary spelling groups follow endings (-ing, -ed, -s, -ion, -ly). Accents did not form separate sound families, but on the same words the cluster a word falls in still follows the accent moderately (V about 0.33), which may partly be transcription habit.',
        'Each run is compared with its own null and refitted on halves. Thresholds are a judgement, so the raw numbers are listed. Small p values here come from large samples; read V.',
        'Do not sort candidate names into "types" by cluster. Score them individually (S1, S10).',
        'K-means only. Spelling and sound only, no meaning. Romanised word lists for non-Latin scripts. Accent word lists cover different words; the same-words test controls that for American against British, but not differences in transcription habits. ' + f"{int((sk.unit == 'brands').sum())} language-region pairs have too few brand names. There is no Chinese dictionary run: the word list has Chinese characters with almost no romanisation (378 distinct keys).",
        'Better brand lists for the skipped pairs; native-script brand names beside native-script dictionaries.')
    audit = '<h2>Framework audit: was each item done?</h2>' + table(R('framework_audit.csv'))
    master = pd.DataFrame([
        ('Brand names use less ordinary letter sequences than everyday words, in every tested language', 'Verified (frequency-list pairs)', 'd -0.7 to -1.8', 'High'),
        ('A transparent 8-measure rule separates brand names from words', 'Strongly supported', f'median AUC {med:.2f}', 'High'),
        ('Outside English-speaking markets brand names lean more English-like than words', 'Strongly supported', '11 of 12 pairs', 'High'),
        ('Dictionary-word names are reused across many more classes and owners', 'Strongly supported (Canada)', '1.7-2.8x classes at each length', 'High'),
        ('Length or syllable count distinguishes brands universally', 'Contradicted', 'sign differs by language', 'Useful negative'),
        ('Name features predict popularity', 'Preliminary and very weak', '1-2% of variance', 'Low'),
        ('Indian regional naming differs from regional language', 'Inconclusive', 'confounded by romanisation', 'Needs better lists'),
        ('Accent or religion shapes brand names', 'Inconclusive / unverifiable', 'no difference; small counts', 'Low'),
        ('Single invented words are renewed slightly more than dictionary words, at equal other factors', 'Verified in two registers (North America)', 'odds 0.89-0.92 for dictionary words', 'Low to medium: small'),
        ('Uniqueness in the register helps a mark survive', 'Contradicted', 'earlier use by others goes with more renewal, both countries', 'Useful negative'),
        ('The name is a major driver of renewal', 'Contradicted', 'AUC about 0.57-0.59', 'Useful negative'),
        ('Pleasant-rated words are chosen as brand names far more often', 'Strongly supported (US, Canada, brand lists)', '+32% to +65% per SD', 'High'),
        ('Pleasant-rated words make marks that are kept longer', 'Not found', 'renewal odds +3%, not significant', 'Useful negative'),
        ('A complex model is needed to tell brand names from words', 'Contradicted', 'letters 0.78, trees 0.74, simple 0.71', 'Keep it simple'),
        ('Brand names or dictionary words fall into natural spelling families', 'Contradicted', 'no brand spelling run above its null', 'Score names, do not type them'),
        ('Recent US naming turned sharply toward invented words', 'Contradicted for US filers', 'the jump is in foreign filers (84% invented from 2020)', 'Avoid a false trend'),
        ('Brand names of English-speaking countries differ by country', 'Contradicted', 'US vs AU 0.52, US vs CA 0.56 (0.5 is chance)', 'One English style'),
        ('The new candidate ranking predicts what people prefer', 'Unverifiable with current evidence', 'no human responses yet', 'Highest value gap'),
        ('Which name buyers prefer', 'Unverifiable with current evidence', 'only namer behaviour and word ratings', 'Highest value gap')],
        columns=['Conclusion', 'Status', 'Number', 'Decision value'])
    roi = pd.DataFrame([
        ('1', 'Run the rating study (S14), five or more raters', 'Very high: first direct evidence', 'about 20 minutes per rater', 'Volunteers are not a market'),
        ('2', 'Choose a product category and target market, then filter the ranked list', 'High for actual naming', 'a decision, no computation', 'Narrows the pool'),
        ('3', 'Trademark and domain checks on the final few, through authorised services', 'High before any use', 'may cost money; needs approval', 'Not legal advice'),
        ('4', 'Sound-alike collisions and goods classes', 'Medium', 'local, plus one download', 'Still not clearance'),
        ('stop', 'More dictionaries, clustering or model tuning', 'Low: diminishing returns reached', '-', '-')],
        columns=['Priority', 'Action', 'Expected information gain', 'Cost', 'Main risk'])
    css = 'body{font:15px/1.55 system-ui,Segoe UI,sans-serif;max-width:1000px;margin:0 auto;padding:24px;color:#1b2333;background:#fff}h1{margin-bottom:4px}h2{border-top:2px solid #dde3ee;padding-top:18px;margin-top:34px}h3{font-size:14px;text-transform:uppercase;color:#5a6781;margin:14px 0 4px}img{max-width:100%}table{border-collapse:collapse;font-size:12px;display:block;overflow-x:auto;margin:8px 0}th,td{border-bottom:1px solid #e3e8f2;padding:4px 8px;text-align:left}dl.cap{font-size:12.5px;background:#f4f6fb;border-radius:8px;padding:10px 14px}dl.cap dt{font-weight:700;float:left;clear:left;width:120px}dl.cap dd{margin-left:130px}.v{font-size:11px;border-radius:99px;padding:2px 10px;vertical-align:middle;background:#e8ecf5}.v-strongly,.v-verified{background:#d7f2e3}.v-inconclusive,.v-unverifiable{background:#fdeecb}'
    selected = ('<p><b>Used:</b> distributions and effect sizes, association, hypothesis tests with multiple-comparison correction, matched controls, grouped cross-validated classification, language modelling, nearest-neighbour similarity, regression with controls. '
                '<b>Deferred:</b> causal inference and counterfactuals (no intervention data), maps (too few names per region). Time trends use US filing dates (S13). '
                '<b>Excluded:</b> UMAP, LDA, ICA and factor analysis (no separate groups found to describe; SVD and t-SNE are used in S11). See the framework audit at the end.</p>')
    summary = f'''<h2>Executive summary</h2><ol>
<li><b>What do we know?</b> Across {len(freq)} country-language pairs, brand names are spelled unlike everyday words of the local language, and outside English markets they lean English. Common words used as brands get reused across many categories. Length, syllables and vowel endings are not universal markers. Brand names do not split into natural families by spelling. Owners pick pleasant-rated words far more often.</li>
<li><b>How confidently?</b> High for the spelling and reuse findings. Renewal (a factual outcome) shows only small name effects. Nothing yet about which name people prefer. Candidate scores are untested predictions.</li>
<li><b>Why does it matter?</b> Distinctiveness can now be measured for any candidate against its target language. Quality cannot.</li>
<li><b>What should we do?</b> Use the ranked list (S12) to narrow candidates, then let people choose (S14).</li>
<li><b>What next?</b> Human ratings by region. Nothing else at present.</li>
<li><b>Highest expected return:</b> the rating study (S14).</li></ol>'''
    html = (f'<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>BrandLex study report</title><style>{css}</style>'
            f'<h1>What makes a brand name distinct</h1><p>Built {datetime.date.today()} from local data. "Brand" means a name on a curated list, which is not evidence of success or legal status. Slang is out of scope.</p>'
            + ra.CONCLUSION + summary + '<h2>Data and evidence quality</h2><p>25,228 curated one-word names (Wikipedia, Wikidata, curated lists, stock indices); usage-frequency lists for 39 languages; Canadian register classes; public human ratings. Known problems: large and international brands over-represented; no failed brands; country attribution comes from the source list; no Indian trademark register; renewal of Canadian and US registrations is the only outcome with failures; no preference or sales outcome.</p>' + selected
            + s1 + s2 + s3 + s4 + s5 + s6 + s7 + s8 + s9 + s10 + s11 + ra.sections(study, cap, table, img, R) + '<h2>Cross-study synthesis</h2><p>S1 and S2 point the same way: invented, unusual strings are both typical of brands and collide less. S3 pulls the other way: dictionary and person names are associated with slightly more attention, yet they collide far more (S2). That is a trade-off between familiarity and ownability, and the data cannot say which matters more for a new name, because the popular dictionary-word brands may simply be older. S4 adds nothing actionable. S11 agrees with S10: there are no natural families of names, so distinctiveness is a matter of degree. S6 and S7 are the only tests with real failures: they find small effects, favours a single invented word, and shows that being the only user of a word does not by itself help a mark survive. S2 still matters for a different reason, avoiding conflicts.</p><h2>Master results and evidence</h2>'
            + table(master) + '<h2>Priorities by return on effort</h2>' + table(roi) + audit + ra.inventory()
            + '<h2>Reproduce</h2><p><code>python scripts/study/run_study.py</code> reruns S1-S14 and this report. Programs: scripts/study/. Tables: outputs/study/*.csv. Parameters (minimum 80 names, 20,000 words, seeds) are at the top of each program.</p>')
    open(f'{OUT}/BrandLex_Study_Report.html', 'w', encoding='utf-8').write(html)
    print('report', round(len(html) / 1e6, 2), 'MB')


if __name__ == '__main__':
    main()
