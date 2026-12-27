# Real brand names vs dictionary words: comparison and unique-name shortlist

Run date 2026-12-18. Executed locally and again on Colab (Pro, CPU runtime); both runs gave identical headline numbers
(2,259 / 55,648 word sets, ROC AUC 0.861, PR AUC 0.174, 9,326 eligible unique words).
Nothing here is availability, trademark clearance, or commercial value. Domain and trademark status are `unchecked` / `unscreened`.

## 1. Data (public, downloaded; nothing taken from local resources)

| Source | Use | Licence note |
|---|---|---|
| Simple Icons, YC OSS, S&P 500, Fortune 500 (2019), NASDAQ/NYSE/AMEX listings | real brand names: 16,354 rows after cleaning | check each source before redistribution |
| WordNet, CMUdict (via nltk data), wordfreq | dictionary lexicon 57,907 words: part of speech, semantic category, phonemes, frequency | WordNet/CMUdict attribution |
| Warriner VAD, Brysbaert concreteness, Kuperman AoA, iconicity, humour norms | valence, concreteness, age of acquisition | original norm licences |
| Wiktionary English extract (kaikki.org, 3.4 GB, 1,499,161 entries) | etymology templates, origin language, derivation type, senses | CC BY-SA 4.0 + GFDL, **attribution required** |
| LDNOOBW bad-word lists (7 languages), US census surnames, SSA baby names | offensive-word and person-name screens | list licences |

Brand sets: **2,259** dictionary-word brands (brand token is a real lexicon word), **7,494** coined or compound brands, and
**55,648** dictionary words used by no brand in the corpus. Etymology coverage: 99.9% of brand words, 98.2% of other words.

## 2. Method

1. Profile each word on surface form, phonology, part of speech, WordNet category, frequency, psycholinguistic norms and Wiktionary etymology.
2. Compare real-brand dictionary words with **all** dictionary words, and with **matched controls**: one non-brand word per brand word with the same length and
   frequency band (2,259 pairs). The matched comparison removes the obvious confound that brand words are short and common.
3. Fit a logistic brand-vs-dictionary model; report group cross-validation by first two letters.
4. Filter the unused dictionary words to a distinctive shortlist using only filters that came out of step 2.

## 3. Findings: real brands vs dictionary

### 3.1 Numeric profile (standardised mean difference; brand minus dictionary)

| Feature | Brand mean | All-dictionary mean | Matched-control mean | SMD vs all | SMD vs matched |
|---|---|---|---|---|---|
| Frequency (Zipf) | 3.53 | 1.97 | 3.51 | +1.31 | +0.02 |
| Length (letters) | 6.3 | 8.3 | 6.3 | -0.95 | 0.00 |
| Syllables | 2.11 | 2.87 | 2.07 | -0.77 | +0.05 |
| WordNet senses | 3.79 | 1.78 | 3.08 | +0.59 | +0.18 |
| Wiktionary senses | 10.5 | 3.6 | 7.8 | +0.82 | +0.28 |
| Valence | 5.64 | 4.99 | 5.08 | +0.57 | **+0.49** |
| Dominance | 5.51 | 5.15 | 5.21 | +0.42 | +0.34 |
| Concreteness | 3.52 | 3.06 | 3.29 | +0.45 | +0.23 |
| Arousal | 4.02 | 4.23 | 4.19 | -0.24 | -0.19 |
| Stress on first syllable | 0.82 | 0.64 | 0.79 | +0.42 | +0.08 |
| Double letter | 0.15 | 0.22 | 0.18 | -0.19 | -0.09 |

After controlling for length and frequency, real brand words still differ in being **more positive, more dominant/powerful, somewhat more concrete, more polysemous,
and less arousing**. The large raw gaps in length, syllables and frequency are mostly "brands are short, common words".

### 3.2 Part of speech and meaning (matched controls)

* Nouns 67.8% vs 58.4% (log2 lift +0.21); verbs 15.1% vs 13.2% (+0.19); adjectives 15.5% vs 24.9% (-0.69); adverbs 1.7% vs 3.4% (-0.97).
* WordNet categories over-represented among brands (log2 lift, n of brand words >= 20): objects +1.86, creation verbs +1.59, time +1.11, animals +1.08,
  motion verbs +0.96, plants +0.93, cognition +0.90. Under-represented: body -1.04, acts -0.71, states -0.60, persons -0.31.

### 3.3 Etymology and origin: the confound matters

| Origin (first hop) | Lift vs ALL dictionary | Lift vs MATCHED controls |
|---|---|---|
| Latin | -0.47 | **+0.48** |
| Greek | -0.54 | **+0.45** |
| Middle English | +0.39 | -0.09 |
| French | -0.27 | +0.03 |

Against the whole dictionary, brands look "Germanic/English" and un-Latinate. That is an artefact: short frequent words are English-inherited. Once length and frequency
are matched, brand words are **more** likely to have Latin, Greek, German, Dutch or Spanish roots than comparable ordinary words. Treat the unmatched origin table
(`compare_categorical_lifts_all_dictionary.csv`) as confounded and use the matched one.

Derivation type (matched): compound etymology +0.95 (3.4% vs 1.7%); learned borrowing +0.88; borrowed +0.29; inherited -0.11; affixed -0.65; suffixed -0.63.
Brand words are less often plain affix derivations (`-ness`, `un-`, `-ing`).

### 3.4 Coined and compound brands (surface form only)

| Set | n | Mean length | Ends in vowel | Contains k/z/x/q/j | Max consonant cluster |
|---|---|---|---|---|---|
| Dictionary-word brands | 2,259 | 6.3 | 35% | 14% | 1.6 |
| Non-brand dictionary | 55,648 | 8.3 | 37% | 15% | 1.8 |
| Coined brands | 4,627 | 6.6 | **48%** | **29%** | 1.5 |
| Compound brands | 2,867 | 8.4 | 31% | 25% | 2.2 |

Coined brands end in a vowel far more often and use rare letters about twice as often as ordinary words. Etymology was not computed for coined names (they are not in Wiktionary).

### 3.5 Brand-membership model

Logistic regression on length, syllables, frequency, norms, part of speech, first/last letter, onset/offset manner and first-hop origin.
Group CV by first two letters: **ROC AUC 0.861, PR AUC 0.174** against a 3.9% base rate (about 4.5x lift). Adding etymology changed AUC by 0.001, so origin adds
nothing detectable beyond length and frequency. Frequency has the largest coefficient (+1.43). This is a model of "looks like the brand words in this corpus", not of quality.

## 4. Unique-name finder

"Unique" here means: a dictionary word absent from the 16,354-name corpus, not near-identical to one (fuzzy ratio <= 80), and brand-shaped by the findings above.
It does **not** mean unused anywhere: the corpus is US-listed companies, YC start-ups and Simple Icons, a small slice of real brand usage.

Funnel (`curation_funnel.csv`):

| Step | Remaining |
|---|---|
| Eligible unused dictionary words | 9,326 |
| 4-7 letters, 1-3 syllables | 4,486 |
| Zipf 2.8-4.6 | 3,189 |
| Noun or verb | 2,084 |
| Not an affix/suffix/inflected form | 1,441 |
| Valence not negative (>= 5.0 where known) | 827 |
| Nearest-brand similarity <= 80 | 687 |
| Semantic categories brands favour | 260 |
| Diversified (no near-variants; letter, category, ending caps) | **175** |

Files: `unique_curated_300.csv` (175 rows despite the name), `unique_editor_picks.csv` (30 picked by analyst judgment from that pool),
`unique_candidates_all.csv` (all 9,326, with scores), `unique_top_1000.csv` (earlier ranking, not curated).

Analyst picks (judgment: concrete, positive imagery, short, not generic): petal, whisk, vanilla, apricot, cougar, swirl, flannel, anvil, dusk, chisel, wiggle, bulb, lagoon,
teak, quench, skillet, foliage, gearbox, flare, sundown, epoch, fanfare, nutmeg, raptor, twig, iceberg, bobcat, heyday, magpie, trophy.

## 5. Limits and honest caveats

* **Dictionary words are generic.** Even the curated list is mostly ordinary words; several picks (for example cougar, raptor, bobcat, anvil, iceberg, vanilla) are very likely
  already used by well-known companies outside this corpus. Treat every pick as unscreened. A distinctive name list needs the coined, blend and compound branches, not only plain words.
* The membership model ranks resemblance to existing brands. It is not preference data, not human-rated, and says nothing about sales.
* Brand corpus bias: US listings and start-ups; non-English and Indian brands are barely represented, so cross-cultural claims are not supported.
* Valence/concreteness norms cover only part of the lexicon (valence known for 1,409 brand words); missing values were kept, not imputed, in the filters.
* Etymology uses the first language in Wiktionary's inheritance/borrowing templates; it is a coarse family label, and "Middle English" often hides a deeper origin.
* Matching used length and a half-unit frequency band; other confounders (part of speech, polysemy) remain, and polysemy itself differs (+0.28 SMD).
* Domain, trademark and commercial evidence are unchecked. The earlier .com RDAP run (100 names, Verisign) covers a different, older list and is not repeated for these.

## 6. Reproduce

```
python legacy/brandkit/fetch_data.py && python legacy/brandkit/step1_corpus.py
python scripts/etym_extract.py          # needs data/kaikki/kaikki-English.jsonl (3.4 GB)
python scripts/brand_analysis.py && python scripts/curate_unique.py
```
Set `PYTHONUTF8=1` on Windows. Wiktionary extract cached on Drive at `BrandLex_persist/kaikki/`. Seed 42.
