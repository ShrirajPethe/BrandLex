# Exploratory NLP study, first slice (measured on 2026-12-19; scripts/nlp_study.py)
Scope: single-token alphabetic names (3-20 letters) from brand tiers A (curated lists) and B (trademark/product registers). Inputs read-only.

## Subgroups (rule-based; names_with_subgroups.parquet)
Brand: dictionary / compound (two dictionary words) / person_name (US census surnames or SSA first names) / affix_coinage (-ify, -ly, -io, -ex, -ia ...) / other_coined.
Tier A counts: other_coined 10,141; compound 2,866; dictionary 2,565; person_name 1,885; affix_coinage 1,373. Tier B: other_coined 897,877; compound 195,049; affix 97,298; person 26,424; dictionary 19,218.
Dictionary words: part of speech x origin family x frequency band (dict_subgroup column).
Rules are crude (a name can fit several groups; first match wins in the order above).

## Char n-gram clusters (cluster_profiles.csv, 14 clusters over a 140k-name sample)
Clusters are driven mostly by initial letters and endings (n-gram TF-IDF is dominated by them), not by meaning. Some country skews are visible (e.g. BD 4.7x, GR 3.6x in the big catch-all cluster 12; BR 3.7x, IT 2.5x, IN 2.5x in the vowel-heavy "-a/-ia" cluster 7). These are skews of the data sources as well as of naming habits.

## Baseline model: which dictionary words become curated brands (model_dictionary_brandability.csv)
Positives: 2,565 dictionary words in tier A. Negatives: lexicon words in no brand tier, matched on frequency band and length (3 per positive where available). 5-fold GroupKFold on the 3-letter prefix.
Hand features (frequency, length, part of speech, concreteness, origin family) ROC AUC 0.751, PR AUC 0.617; char n-grams 0.747 / 0.587; both 0.802 / 0.666 (base rate 0.35, because negatives were sampled 1-3 per positive; not the real rate).
Direction (standardised coefficients): higher frequency, higher concreteness, nouns and Latin origin push up; no recorded etymology, adjectives, Middle English and longer words push down.
Caveat: negatives that are unlisted brands are counted as non-brands, so measured AUC is a lower bound-ish proxy of "curated-list membership", not brand quality.

## Defect found and fixed
The country column mixed ISO codes with spelled-out names (India vs IN counted as two). Now normalised to ISO-2 in scripts/country_features.py: 420 -> 243 labels; India 3,954 -> 4,714 names, India tier A 127 -> 731, Bangladesh 101 -> 303. A few non-country labels remain (e.g. Soviet Union, Czechoslovakia).
Stale files built before the fix: outputs/country_features/english_world_*.csv and outputs/corpus_analysis country tables (rerun pending). country_profile.csv, name_country_features.parquet and south_asia_vs_world.csv are regenerated.

## Not done yet
Phoneme and morpheme features, word embeddings, topic models, real multi-class subgroup classifier, per-region study, merged Anglo sources, visualiser pages.

---
# Phoneme + morpheme slice (scripts/phon_morph.py, measured 2026-12-19)
Method: phones from CMUdict, else g2p_en neural prediction of the spelling; morphemes from an unsupervised Morfessor Baseline model trained on lexicon words. Phone features: phones, syllables, initial stress, vowel-ending, manner-class shares, phone-bigram "phonotactic typicality" against English words. Morph features: number of morphs, first/last morph length, share of known words among morphs, ends in a learned suffix-like morph.
Files: brand_phon_morph.parquet (140k-name sample), phon_profile_by_subgroup.csv, phon_profile_by_country.csv, south_asia_phon_vs_world_d.csv, model_phon_morph.csv, learned_suffix_morphs.csv.

## Models (GroupKFold5 on 3-letter prefix)
Task 1, dictionary words, curated brand vs matched non-brand (n=7,339, base 0.35): hand 0.751 AUC; hand+char 0.802; phone/morph numeric alone 0.720; hand+phone/morph numeric 0.778; everything 0.810 (PR 0.678). So phoneme/morpheme add little beyond hand+char (+0.008).
Task 2, real coined curated brands vs char-trigram pseudo-words (50:50, n=16,000): length only 0.681; char n-grams 0.896; phone/morph numeric 0.752; phone n-grams 0.769; morph tokens 0.810; all 0.904. Caveat: pseudo-words come from English spelling statistics, so this partly measures "non-English-looking" rather than brand quality; it is a plausibility discriminator, not evidence of what sells.

## Descriptive findings
- Subgroups differ clearly: affix coinages average 3.0 syllables and 3.2 morphs; dictionary words 2.2 syllables, 1.4 morphs; compounds 97% known-morph coverage; person names 51% vowel-final (dictionary words 30%, compounds 23%).
- South Asia vs world (effect size d, tier A+B sample): India (n=552) fewer syllables (-0.16); Pakistan (88) -0.24; Sri Lanka (38) -0.39; Bangladesh (68) higher phonotactic typicality (+0.26) and more nasals (+0.23). Small samples; no tests run.

## Limits
- Phones come from an English reading of the spelling; Hindi/Urdu/Tamil names are mis-pronounced by construction. Real Indic phonology needs the Indic lexicons (download still running) and romanisation-aware G2P.
- Learned suffix list includes noise (single letters; word-like units such as ball, bird, book); treat as candidate suffixes only.
- A max_cluster (consonant cluster length) feature is disabled (constant 0) due to an unfinished implementation.


> **Superseded numbers:** every figure above was measured on corpus v3. The analyses were rerun on corpus v4 (Anglo sources merged) on 2026-12-19; the v4 figures are in the section below and in the CSV files in this folder.

## v4 rerun (corpus with Anglo sources)
Tier A subgroup counts: other_coined 14,226; compound 3,602; dictionary 3,038; person_name 2,561; affix_coinage 1,801.
Dictionary-brandability (n=8,292, 3,038 positives, base 0.37 approx. from matching): hand 0.760 AUC, char n-grams 0.752, hand+char 0.810, hand+char+phone/morph 0.816 (PR 0.700). Coined vs pseudo-word (n=16,000): char n-grams 0.901, morph tokens 0.814, phone n-grams 0.761, all 0.907. Same conclusions as v3: phone/morph features add little beyond char features.
South Asia phonology vs world (d): India (n=633) syllables -0.21; Pakistan (107) -0.25; Sri Lanka (47) -0.40; Bangladesh (75) phonotactic typicality +0.17, nasals +0.15.
