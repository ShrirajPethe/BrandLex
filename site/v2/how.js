/* "How we got here", shared by both styles. Text mirrors HOW_WE_GOT_HERE.md. Load after shared.js. */
(function () {
  const R = window.BLR, repo = 'https://github.com/ShrirajPethe/BrandLex/blob/main/';
  const code = (names, dir) => names.split(' ').map(n => `<a class="how-file" href="${repo}${dir || 'scripts/'}${n}">${n}</a>`).join('');
  const table = (head, rows) => `<div class="scroll"><table><tr>${head.map(h => `<th>${h}</th>`).join('')}</tr>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</table></div>`;

  const steps = () => [
    ['Start', 'Starting material', `<p>Supplied research notes on naming, and an earlier scoring kit that compared real names with ordinary English words. Its scored lists became the first pool of 19,857 candidates and a shortlist of 1,000. A second, seeded generator was run beside it.</p>
      <p>${code('run_all.py', 'legacy/brandkit/')}${code('shortlist.py generate.py rank.py')}</p>`],
    ['Collect', 'Names and words', table(['What', 'From', 'Programs'], [
      ['Company and brand names, stock indices', 'Wikipedia, Wikidata', code('wiki_brand_lists.py wiki_rank_notability.py country_indices.py wikidata_brands.py')],
      ['Trademark register names', 'USPTO, Canada register', code('uspto_top_marks.py canada_top_marks.py')],
      ['Owner and headquarters locations', 'Wikidata, USPTO', code('wikidata_hq.py wikidata_loc2.py uspto_south_asia_owners.py')],
      ['Word lists in many languages, accents', 'Wiktionary, wordfreq', code('world_lexicon.py latin_lexicon.py arabic_cjk_lexicon.py accent_dict.py etym_extract.py')]])],
    ['Clean', 'One corpus, originals untouched', `<p>Each row keeps its source. A name on a curated brand list, a legal company name and a web domain stay separate levels of evidence.</p><p>${code('build_brand_corpus.py')}</p>`],
    ['Explore', 'First analyses', table(['Question', 'Programs'], [
      ['Brand names against dictionary words', code('brand_analysis.py corpus_analysis.py brandable_words.py curate_unique.py')],
      ['Countries and English-speaking markets', code('country_features.py english_world.py')],
      ['Sounds, word parts, models', code('nlp_study.py phon_morph.py')],
      ['Indian subcontinent and regions', code('indic_study.py region_study.py latin_study.py')]])],
    ['Test', 'The study, S1 to S15', table(['Step', 'Question', 'Program'], [
      ['S1', 'How do brand names differ from everyday words, per language?', 's1_language_pairs'],
      ['S2', 'How close are names to each other?', 's2_closeness_category'],
      ['S3', 'Do name features predict popularity?', 's3_popularity'],
      ['S4', 'Accents, and sacred or classical languages', 's4_accent_sacred'],
      ['S5', 'Rating sheets (waits for ratings)', 's5_ratings'],
      ['S6', 'Which Canadian marks were renewed?', 's6_register_survival'],
      ['S7', 'Which US marks were renewed?', 's7_us_survival'],
      ['S8', 'Do word ratings agree with what people file and keep?', 's8_preference_proxies'],
      ['S9', 'Letter sequences, meanings and origins', 's9_patterns'],
      ['S10', 'Model benchmark on held-out names', 's10_models'],
      ['S11', 'Do names form natural families?', 's11_clusters'],
      ['S12', 'Score and rank every candidate', 's12_candidates'],
      ['S13', 'Missing data, leakage, place differences, trends', 's13_checks'],
      ['S14', 'Human rating study: page, keys, analysis', 's14_rating'],
      ['S15', 'Recompute the numbers quoted in the report', 's15_verify']].map(([s, q, p]) => [s, q, code(p + '.py', 'scripts/study/')]))],
    ['Result', 'What came out', table(['Question', 'Answer', 'Confidence'], [
      ['What makes a brand name look different?', 'Less ordinary letter sequences. Held-out AUC 0.78; shuffled control 0.50', 'High'],
      ['Do places differ?', 'Languages yes. US, Australian, Canadian and Dutch lists are hard to tell apart', 'Medium-high'],
      ['Has US naming changed?', 'Slowly for US filers. The 2020 jump to invented words is foreign filers', 'High'],
      ['Do features predict popularity or renewal?', 'Only weakly', 'Measured'],
      ['Natural families of names?', 'None found in spelling', 'Measured'],
      ['India regions, religion, accent', 'Not established', 'Inconclusive'],
      ['Which name do people prefer or remember?', 'Unknown: no ratings collected', 'Not measured']])
      + '<p>Candidates are ranked on four scores. <b>Brand-like</b> and <b>uncrowded</b> rest on the study; <b>ease</b> and <b>travel</b> are untested rules of thumb. The weights (30, 30, 25, 15) are a choice, and only 24 names stay in the top 100 under most other weightings.</p>'],
    ['Share', 'Rules and pages', `<p>The rules in three versions with sources and example names, then these pages and their interactive charts.</p><p>${code('rule_examples.py rules_v2.py rules_v3.py build_rules_site.py build_showcase.py showcase_charts.py')}</p>`]
  ];

  R.how = () => `<p class="caution">Source datasets and several large tables are not published, because of their terms or because they name private people. Every program and most result tables are there to read, but the whole study cannot be rerun from the repository. <a href="../../DATA_AND_LICENCES.html">What was left out</a>.</p>
    <p>The question: what makes a word work as a brand name, and can that become a repeatable way of ranking new names? Looking like names companies chose, being liked, being legal to use, having a free domain and selling well were kept apart. This study measures the first.</p>
    <ol class="how">${steps().map(([tag, title, body]) => `<li><span class="how-tag">${tag}</span><h3>${title}</h3>${body}</li>`).join('')}</ol>
    <h3>Limits</h3><ul class="how-limits"><li>This describes and screens names. It does not say which one is best.</li><li>It is not trademark clearance, a domain check, a valuation or a sales forecast.</li><li>The name lists lean towards technology, US-listed firms and English.</li><li>At the v1.0 freeze only S12, the S14 page, the report and its number check were rerun.</li></ul>`;
})();
