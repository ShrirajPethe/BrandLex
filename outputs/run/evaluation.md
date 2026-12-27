# BrandLex evaluation report

Generated UTC: 2026-12-18T07:12:59+00:00. Source files: `outputs/run/` (plus the precomputed shortlist where stated).

Scope: this report describes only files present in this run. A stage with no output file is reported as not run. No metric is estimated or filled in.

## 1. Run status

| Stage | Status |
|---|---|
| Candidate generation (`scripts/generate.py`) | script present; generation_counts.json present |
| Ranking (`scripts/rank.py`) | script present; ranked_pool.csv present |
| Shortlist | present in outputs/run |
| Bounded RDAP (.com) | not run in this output directory |
| Run manifest | present |

Expected run files not present at manifest time: domain_checks.csv.

## 2. Candidate counts (generation and filtering)

| Count | Value |
|---|---|
| attempted | 200000 |
| deduped | 83255 |
| filtered | not reported |
| scored | not reported |
| published | not reported |

Ranked pool rows in `outputs/run/ranked_pool.csv`: 73787.

## 3. Linguistic score (heuristic; separate from the others)

Source: outputs/run/shortlist.csv (this run).

- heuristic_score: not available
- Family mix in this file:

| family | rows |
|---|---|
| (blank) | 1000 |

The score is a fixed-weight heuristic from the legacy brandkit exports. It is not validated against human ratings, not a sale or resale prediction and not a brandability guarantee.

## 4. Existing-brand resemblance (collision proxy only)

- nearest_brand_sim: not available
- The shortlist excludes rows at or above the configured `max_nearest_brand_similarity` (88) before scoring. A higher value means closer to an existing brand in the legacy export.
- This is a similarity proxy. It is not a trademark search, clearance or legal opinion.

## 5. Domain status (separate; RDAP .com only)

Not run. No `domain_checks.csv` exists in `outputs/run`. Every domain status is unchecked; no availability is claimed.

## 6. Trademark risk (separate; not screened)

| trademark_status | rows |
|---|---|
| unscreened | 1000 |

No trademark screen was performed. Trademark flags are class- and jurisdiction-specific and require a qualified search. No name in this report is cleared for use.

## 7. Commercial evidence (separate; none)

| commercial_status | rows |
|---|---|
| unvalidated | 1000 |

No commercial evidence was collected. No resale value, sale probability or market demand is estimated.

## 8. Sources

`outputs/run/sources_manifest.csv`: 25 registry entries (not retrieved by this run) and 51 local files (hashed).

| registry retrieval_status | rows |
|---|---|
| registry_entry_only | 25 |

## 9. Limitations

- Candidate generation is unmeasured unless `generation_counts.json` exists in this run.
- Heuristic scores are fixed-weight and unvalidated. No human preference data, held-out evaluation or calibration exists in this run.
- RDAP results (if any) are .com only and bounded to the first rows of the input. No registrar, premium-price or renewal data is captured.
- No trademark, legal, commercial or sale evidence is produced.
- Registry datasets are listed with license notes but were not retrieved or verified by this run.
