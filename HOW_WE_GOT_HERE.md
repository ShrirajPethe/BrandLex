# How we got here

Read it in the showcase: [scroll story style](site/v2/story.html#how) or [atlas style](site/v2/atlas.html#how).

The path from a question to the results, step by step, with the program behind each step. Written from the project's own notes and programs. The work was frozen as v1.0 on 2026-12-25.

**The data is not all here.** Source datasets and several large tables are left out because of their terms or because they name private people ([DATA_AND_LICENCES.md](DATA_AND_LICENCES.md)). You can read every program and most result tables, but you cannot rerun the whole study from this repository.

## The question
What makes a word work as a brand name, and can we turn that into a repeatable way of ranking new names?

Five different things were kept apart from the start: looking like names companies chose, being liked by people, being legally usable, having a free domain, and selling well. The study measures the first. See [the consolidated research notes](research/CONSOLIDATED_RESEARCH.md).

## 1. Starting material
- Supplied research notes on naming, kept as received in `research/originals/`.
- An earlier scoring kit, [`legacy/brandkit/`](legacy/brandkit/README.md): real names compared with ordinary English words, two models, and a first scored dictionary. `run_all.py` runs its three steps.
- `scripts/shortlist.py` turned the kit's scored lists into the first candidate pool (19,857 names) and a shortlist of 1,000.
- `scripts/generate.py` and `scripts/rank.py` are a second, seeded generator and ranker; their run is in `outputs/run/`.

## 2. Collecting names and words
| What | Programs | Sources |
|---|---|---|
| Company and brand names by country, stock indices | `wiki_brand_lists.py`, `wiki_rank_notability.py`, `country_indices.py`, `wikidata_brands.py` | Wikipedia, Wikidata |
| Trademark register names | `uspto_top_marks.py`, `canada_top_marks.py` | USPTO, Canada register |
| Headquarters and owner locations | `wikidata_hq.py`, `wikidata_loc2.py`, `uspto_south_asia_owners.py` | Wikidata, USPTO |
| Word lists in many languages, accents | `world_lexicon.py`, `latin_lexicon.py`, `arabic_cjk_lexicon.py`, `accent_dict.py`, `etym_extract.py` | Wiktionary (kaikki.org), wordfreq |

All are in `scripts/`. Sizes, licences and what failed to download are in [outputs/DATA_SOURCES.md](outputs/DATA_SOURCES.md).

## 3. Merging and cleaning
`scripts/build_brand_corpus.py` merges the sources into one corpus without altering the originals. Each row keeps its source. Evidence levels stay separate: a name on a curated brand list is not the same as a legal company name or a web domain.

## 4. First analyses
| Question | Program | Tables |
|---|---|---|
| Brand names against dictionary words | `brand_analysis.py`, `corpus_analysis.py`, `brandable_words.py`, `curate_unique.py` | `outputs/analysis/`, `corpus_analysis/`, `brandable_words/` |
| Countries and English-speaking markets | `country_features.py`, `english_world.py` | `outputs/country_features/` |
| Sounds, word parts, models | `nlp_study.py`, `phon_morph.py` | `outputs/nlp_study/` |
| Indian subcontinent and regions | `indic_study.py`, `region_study.py`, `latin_study.py` | `outputs/indic_study/`, `regions/`, `latin_study/` |

`scripts/rerun_all.sh` lists the order.

## 5. The study, S1 to S15
`scripts/study/run_study.py` runs these and rebuilds the [full report](outputs/study/BrandLex_Study_Report.html).

| Step | Question | Program |
|---|---|---|
| S1 | How do brand names differ from everyday words, per language? | `s1_language_pairs.py` |
| S2 | How close are names to each other, within and across categories? | `s2_closeness_category.py` |
| S3 | Do name features predict popularity? | `s3_popularity.py` |
| S4 | Accents, and names from sacred or classical languages | `s4_accent_sacred.py` |
| S5 | Analysis of rating sheets (waits for ratings) | `s5_ratings.py` |
| S6, S7 | Which registered marks were renewed, in Canada and the US? | `s6_register_survival.py`, `s7_us_survival.py` |
| S8 | Do word ratings agree with what people file and keep? | `s8_preference_proxies.py` |
| S9 | Letter sequences, meanings and origins | `s9_patterns.py` |
| S10 | Model benchmark on held-out names | `s10_models.py` |
| S11 | Do names form natural families? | `s11_clusters.py` |
| S12 | Score and rank every candidate | `s12_candidates.py` |
| S13 | Missing data, leakage, place differences, trends | `s13_checks.py` |
| S14 | Human rating study: page, keys, analysis | `s14_rating.py` |
| S15 | Recompute the numbers quoted in the report | `s15_verify.py` |

## 6. What came out
| Question | Answer | Confidence |
|---|---|---|
| What makes a brand name look different from ordinary words? | Less ordinary letter sequences. Held-out AUC 0.78; shuffled control 0.50 | High |
| Do places differ? | Languages yes. US, Australian, Canadian and Dutch lists are hard to tell apart | Medium-high |
| Has US naming changed? | Slowly for US filers. The 2020 jump to invented words is foreign filers | High |
| Do name features predict popularity or renewal? | Only weakly | Measured |
| Natural families of names? | None found in spelling | Measured |
| India regions, religion, accent | Not established | Inconclusive |
| Which name do people prefer, remember or trust? | Unknown: no ratings collected | Not measured |

The candidates are ranked on four scores. *Brand-like* and *uncrowded* rest on the study; *ease* and *travel* are untested rules of thumb. The weights (30, 30, 25, 15) are a choice, and only 24 names stay in the top 100 under most other weightings.

## 7. Turning results into rules and pages
- `rule_examples.py`, `rules_v2.py`, `rules_v3.py`: the rules in three versions, with sources and example names.
- `build_rules_site.py`, `site/build_site.py`: version 1 pages.
- `build_showcase.py`, `showcase_charts.py`: the [showcase](site/v2/story.html) and its interactive charts.

## Limits
- This describes and screens names. It does not say which one is best.
- It is not trademark clearance, a domain check, a valuation or a sales forecast.
- The name lists lean towards technology, US-listed firms and English.
- At the v1.0 freeze only S12, the S14 page, the report and its number check were rerun; S1 to S11 and S13 were not.

The longer record, with open items, is in [STATUS.md](STATUS.md).
