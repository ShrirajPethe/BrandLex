# BrandLex tutorial

How to go from the results to a few names worth checking. About 20 minutes. The same steps run as code in [TUTORIAL.ipynb](TUTORIAL.ipynb).

## 1. Setup
You need Python 3.12 or newer and pandas. For the notebook, also install Jupyter.
```bash
pip install pandas notebook
jupyter notebook TUTORIAL.ipynb
```
Run everything from the repository root.

## 2. Understand what you have
`outputs/apply/ranked_pool.csv` holds 19,857 candidate names. Each has four scores from 0 to 100 (a percentile within the pool):

| Score | Meaning | Evidence | Weight |
|---|---|---|---|
| `brandlike` | looks more like brand names than ordinary words | tested in the study | 30 |
| `uncrowded` | similar text is filed or listed less often | tested in the study | 30 |
| `ease` | pronunciation, spelling and length rules | rule of thumb, untested | 25 |
| `travel` | spelling looks natural in many languages | rule of thumb, untested | 15 |

`composite` is the weighted sum. The weights are a choice, not a finding.

## 3. Pick a starting list
| File | Use it when |
|---|---|
| `top_100.csv` | you want the main ranking |
| `top_100_unflagged.csv` | you want to skip names with a meaning warning |
| `top_100_no_exact_use.csv` | you want names with no identical US/Canada filing or listed name found |
| `robust_100.csv` | you want names that stay high when weights change |

All are in `outputs/apply/`.

## 4. Read one row
- `name`, `family` (dictionary, coined, affix, blend, compound)
- `new_rank`, then `rank_low` to `rank_high`: how far the rank moves under other weights. A wide range means the rank depends on what you value.
- `review_flags`: a prompt to look the word up, not a verdict.
- `us_filings`, `ca_filings`: identical text in those registers.
- `nearest_listed`: the closest listed name found.

## 5. Check names against the rules
[RULES_AND_EXAMPLES_V2.md](RULES_AND_EXAMPLES_V2.md) lists every rule with its sources and names from the stored data. Read it in this order:
1. **Legal screens (L)** can rule a name out.
2. **Pronounceability (F1)** and meaning checks (M5) come next.
3. **Sound rules (S)** tell you whether a name suits the impression you want, such as small and fast or big and strong. They do not make one name better in general.

Do not add the rules into one score. Some pull against each other: a short name (F2) against a feminine form (S6), and a respelling that may help memory (F5) but cost support (F4).

To rebuild the examples:
```bash
pip install pandas pyarrow cmudict wordfreq
python scripts/rule_examples.py
python scripts/rules_v2.py
```

## 6. Set your own priorities
Change the weights and re-sort. The notebook does this in one cell. Only 24 names stay in the top 100 under most of 2,000 random weightings, so expect the list to change a lot.

## 7. Narrow to a few
1. Choose your product and market first.
2. Take 20 to 30 names from the list that fits your priorities.
3. Say each one aloud, and ask someone to spell it after hearing it.
4. Look up each one in the languages your market speaks.
5. For the last few, check trademarks in your class and country with the official search or a lawyer, and check domains with a registrar.

"No identical use found" is not clearance, and "no record" for a domain is not "available".

## 8. Optional: ask people
1. Send 15 people (three per block, 1 to 5) only `outputs/apply/rating_study.html`, following [PARTICIPANT_GUIDE.md](PARTICIPANT_GUIDE.md).
2. Put their files in `outputs/apply/ratings/`.
3. Run:
```bash
python scripts/study/s14_rating.py analyse
```
4. Read `outputs/apply/human/preference.csv`. The `high vs low score` row is the main result.

This step needs numpy and scipy as well as pandas. After sending the page out, do not rebuild it until the answers are analysed.

`outputs/apply/ratings/` is excluded from git, so people's answers are not committed by accident.

## 9. Read the research
`outputs/study/BrandLex_Study_Report.html` explains every result and its limits.
