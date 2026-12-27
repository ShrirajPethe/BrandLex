# BrandLex status (2026-12-25, milestone v1.0: computational research frozen)

**Project hibernated on 2026-12-25.** Computational research is complete (v1.0); collecting human ratings is skipped for now. No further audits, models or clustering on the existing data. Choosing a final brand waits for a target market and product.

If ratings are collected later: once `rating_study.html` has been sent out, do not run `run_study.py`, `s12_candidates.py` or `s14_rating.py build` until the answers are analysed against the current keys. The build only protects itself after a CSV is already in `outputs/apply/ratings/`.

## Is the goal satisfied?
**Partly.** It is satisfied for *describing and screening* names. It is not satisfied for saying which name is *better*; that needs people's answers, and no amount of further corpus analysis replaces them.

| Question | Answer | Confidence |
|---|---|---|
| What makes a brand name look different from ordinary words? | Less ordinary letter sequences. Held-out AUC 0.78; 0.84 when listed names are removed from the comparison words; shuffled control 0.50 | High |
| Is there an objective rule, applied to the candidates? | Yes, all 19,857 are scored (S12) | Rule: high. Ranking: preliminary |
| Do places differ? | Languages yes (e.g. DE vs IT 0.82). US, AU, CA, NL lists are hard to tell apart (AUC 0.50-0.63) | Medium-high |
| Has US naming changed? | Drifted slowly for US filers. The 2020 jump to invented words is foreign filers | High |
| India regions, religion, accent of brands | Not established | Inconclusive |
| Which name do people prefer, remember, trust? | Unknown: no responses yet | Not measured |
| Commercial success, legal availability | Not answerable with these data | - |

## Candidate results (S12)
- Dimensions: **brand-like** and **uncrowded** rest on the study; **ease** and **travel** are untested rules of thumb. Weights 30/30/25/15 are a choice.
- The new list is mostly different from the old: 0 of the old top 30, 2 of the old top 100, 156 of the old 1,000 remain in the new equivalents.
- Excluded from picks: 760 already listed brands only. 2,880 names carry **review flags** (rated below neutral, body/state/feeling word, or a rude string inside a longer word); a flag is a prompt to look, not a verdict. `top_100_unflagged.csv` drops them.
- Only 24 names stay in the top 100 under most of 2,000 random weightings, so **rank depends heavily on what you value**. 176 are Pareto-optimal.
- 7,278 candidates have no identical US or Canadian filing and no listed name. This is not trademark clearance. Domains are unchecked.
- Ease and travel favour spellings common in the sampled languages: an unfamiliar or culturally specific name scores lower without being worse.

## Research objectives
| Objective | State | What would close it |
|---|---|---|
| Describe how brand names differ from ordinary words, per language | **Satisfied** (frequency-list languages) | - |
| Objective, repeatable rule applied to all candidates | **Satisfied** | - |
| Collect, merge, clean, keep originals | **Satisfied** | - |
| Do name features predict popularity or renewal? | **Satisfied: only weakly** (1-2% of popularity; renewal AUC gain under 0.03) | - |
| Indian subcontinent and regions | **Inconclusive** (romanised dictionary headwords only; no Indian register) | Native-script or locally used word lists; Indian trademark data |
| Religion, accent of brand names | **Inconclusive / unverifiable** | Owner or speaker data; recorded brand pronunciations |
| Natural families (clusters) of names | **Satisfied: none found** in spelling | - |
| Preference, ease of saying, trust, distinctiveness | **Needs new evidence** | S14 ratings, 15+ raters |
| Immediate recognition | **Needs new evidence** | S14 parts 1-2 |
| Delayed memorability | **Needs new evidence** | S14 delayed check, returned a day or more later |
| Perceived suitability across languages | **Needs new evidence** (opinion only) | S14 part 3 |
| Actual cross-cultural validation | **Needs new evidence** | Separate first-language groups, 5+ raters each at the very least |
| Commercial success, legal availability, domains | **Not answerable here** | Market tests; authorised trademark and registrar checks |

## Plan and progress
| Step | State |
|---|---|
| Collect, merge, clean sources | Done |
| S1-S11 studies | Done (S5 waits for ratings) |
| S12 score and rank the pool, compare with old | Done |
| S13 missing data, leakage, place differences, trends | Done |
| Targeted literature review (abstracts only) | Done, short |
| S14 rating study: page, keys, analysis | **Ready, browser-tested; no responses yet** |
| S15 check of report numbers against tables | Done |
| Choose product category and market | **Needs you** |
| Trademark and domain checks on finalists | Not started; may cost money, needs your approval |
| LDA/ICA/factor/UMAP, sound or logo analysis, causal tests, sound-alike collisions, goods classes | Not done |

## To collect ratings
Follow `PARTICIPANT_GUIDE.md`. In short: send only `outputs/apply/rating_study.html` to 15 raters (three per block), put their CSV files in `outputs/apply/ratings/`, run `python scripts/study/s14_rating.py analyse`.

Simulated chance of detecting a real preference for the higher-scored name (only the 30 high-against-low pairs per block count):

| Raters | 60% choose it | 65% | 55% |
|---|---|---|---|
| 5 | about 0.34 | 0.60 | 0.10 |
| 15 | about 0.83 | 0.99 | 0.28 |
| 40 | 0.99+ | 1.00 | 0.5-0.64 |

An earlier version of this file said five raters were enough for 60%. That was wrong.

## Data
| Data | Size |
|---|---|
| Candidate pool | 19,857 (shortlist 1,000) |
| Curated one-word names | 25,228 |
| All listed names (including trademark-derived) | about 1.26 million rows |
| US word marks | 9,724,303 (renewal cohorts: 860,824) |
| Canada word marks | 1,190,030 (renewal cohort: 161,190) |
| Frequency word lists | 39 languages |
| Wiktionary lexicon (non-Latin, romanised) | about 777,000 rows |
| Accent pronunciations | about 202,000 rows |
| Human word ratings | 13,159 words with valence |

Sources and licences: `outputs/DATA_SOURCES.md`. Some are non-commercial or forbid redistribution; check before sharing data.

## Files
| What | Where (in `BrandLex_Colab_Kit\`) |
|---|---|
| **Main report with the candidate explorer** | `outputs/study/BrandLex_Study_Report.html` |
| All candidates, scores, rank ranges, notes | `outputs/apply/ranked_pool.csv` |
| Top 1,000 / 100 / 30 | `outputs/apply/top_1000.csv`, `top_100.csv`, `top_30.csv` |
| Top 100 with no identical use found | `outputs/apply/top_100_no_exact_use.csv` |
| Stable and Pareto sets | `outputs/apply/robust_100.csv`, `pareto.csv` |
| By dimension and family | `outputs/apply/top_by_dimension.csv`, `top_by_family.csv` |
| Old versus new | `outputs/apply/movers.csv`, `overlap_old_new.csv`, `ablation.csv`, `agreement_spearman.csv` |
| Rating study | `outputs/apply/rating_study.html`, `rating_key_*.csv`, `rating_power.csv` |
| Scroll report website (added after the v1.0 freeze, not in the zip) | `site/index.html`; rebuild with `python site/build_site.py` |
| Study tables | `outputs/study/*.csv` |
| Programs | `scripts/study/` (`python scripts/study/run_study.py`) |
| Original rankings, unchanged | `outputs/ranked_pool.csv`, `shortlist.csv`, `top_100.csv`, `top_30.csv` |

Google Drive copy: `G:\My Drive\BrandLex_persist\` (`STATUS.md`, `scripts/study/`, `outputs_study/`, `outputs_apply/`). Caches (about 1 GB, on I: only) rebuild themselves.

## Resume here when ratings arrive
1. Unpack or compare `milestones/brandlex_v1.0.zip` (manifest with SHA-256 inside).
2. Copy rating CSVs to `outputs/apply/ratings/` and run `python scripts/study/s14_rating.py analyse`.
3. Read `outputs/apply/human/`. The primary result is the `high vs low score` row of `preference.csv`; everything else is exploratory.
4. Do not rebuild the rating page or rerun S12 once ratings exist: the keys must match what raters saw.

## Reproduce
From `BrandLex_Colab_Kit\`, with Python 3.12 and the package versions in `milestones/brandlex_v1.0.manifest.json`:

```powershell
python scripts/study/run_study.py
```

It reruns S1-S14, rebuilds the report and checks its numbers (`outputs/study/qc_claims.csv`). It needs the collected data in `G:\My Drive\BrandLex_persist\` and the local caches; those inputs are not in the milestone zip. At this freeze only S12, the S14 build, the report and the check were rerun (S12 and S14 gave byte-identical files); S1-S11 and S13 were not rerun.

Participant instructions: `PARTICIPANT_GUIDE.md`. Scoring outputs from before the quality review: `outputs/apply_pre_qc/`.

## Is more investigation worth it?
Only the rating study. After that, the next spend is on the few names you actually like: category fit, sound-alike and class checks, then authorised trademark and domain checks.
