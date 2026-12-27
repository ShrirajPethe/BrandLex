# Indic lexicon/phonology study (scripts/indic_study.py, measured 2026-12-19)
Inputs: Wiktionary romanised Indic headwords for 13 languages (world_lexicon.parquet), English lexicon, 36 other languages (wordfreq keys) and tone-stripped Mandarin pinyin.

## What the lexicon says (lexicon_char_stats.csv; per character of the raw romanisation)
Aspirate digraphs (kh gh ch jh th dh ph bh): Gujarati 4.3%, Nepali 4.0%, Bengali 3.9%, Marathi 3.9% vs Tamil 0.0%, Sinhala 0.6%, Urdu 1.5%, Kannada/Malayalam/Telugu ~1.7%. Retroflex marks: Marathi 8.0%, Kannada 7.2%, Tamil 6.8%, Gujarati 6.2%. Long vowels: Punjabi 16.6%, Hindi 15.5%, Urdu 15.5%. So Dravidian languages lack aspirates, which is the single clearest spelling split.

## Spelling-shape classifier (naive Bayes, char 1-4grams, 16 classes; nb_sanity.csv)
On a random 80/20 split of lexicon words: Indic vs (English + other languages + pinyin) ROC AUC 0.96; Indo-Aryan vs Dravidian accuracy 0.80; 16-way accuracy 0.545 (languages share most words). Priors: English .25, foreign .25, pinyin .15, Indic .35 spread over 13 languages (a chosen assumption).
A first version without the foreign/pinyin classes looked equally good on the lexicon (AUC 0.985) but on brand names it only detected "does not look English" (Kodak and Nike scored 1.0 Indic; China ranked highest by country). Adding competing classes helped (US now lowest) but does not fix it.

## Applied to 1.3M brand names (brand_indic_scores.parquet, indic_likeness_by_country.csv, spot_check_known_names.csv)
Spot check on 20 names: Indian-origin names amul, bharat, dabur, ganga, haldiram, surya, tata score Indic; zomato, swiggy, flipkart, zepto, parle, infosys do not; non-Indian kodak, toyota, samsung wrongly score Indic. Treat p_indic as a weak, noisy spelling-shape signal, NOT origin detection. Country means (tier A+B, n>=200): Thailand 0.36, Pakistan 0.35, India 0.27, US 0.15 (lowest of the large ones).
The reliable signal is the exact lexical match: 199 South Asian names (41 curated-list) equal a romanised Indic word and are not English dictionary words (Hindi 124, Sanskrit 62, Urdu 56, Punjabi 44, Gujarati 39, Telugu 39). Samples in south_asia_exact_indic_word_brands_sample.csv (e.g. kalyani, kurkure, vedanta, ajanta, arvind, pokhara). India's tier-A names with the highest score include avantha, yatra, piramal, murugappa, mahindra (india_tierA_most_indic_like.csv).
Dravidian-vs-Indo-Aryan split of a name (p_dravidian) is likewise noisy; it is the starting point for the later state-level region step, not a result.

## Limits
Wiktionary headwords are not brand vocabulary and romanisation schemes differ per language; names are matched on tone/diacritic-stripped keys, so short keys collide with other languages. No significance tests.


> **Superseded numbers:** every figure above was measured on corpus v3. The analyses were rerun on corpus v4 (Anglo sources merged) on 2026-12-19; the v4 figures are in the section below and in the CSV files in this folder.

## v4 rerun
Classifier sanity unchanged (Indic vs others AUC 0.960; family accuracy 0.80; 16-way 0.545). Exact lexical matches: 203 South Asian names (49 curated-list) match a romanised Indic word that is not English (hi 127, sa 63, ur 56, pa 45, te 40, gu 39). Country mean P(indic): Thailand 0.35, Pakistan 0.35, Indonesia 0.34, Peru 0.32. The spot check is identical to v3 (kodak, toyota, samsung wrongly Indic; zomato, swiggy, flipkart missed), so the score stays a weak signal.
