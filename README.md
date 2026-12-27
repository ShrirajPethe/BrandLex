<div align="center">
  <h1>BrandLex</h1>
  <a href="https://shrirajpethe.github.io/BrandLex/site/v2/story.html" target="_blank">
    <img src="https://img.shields.io/badge/LIVE%20SITE-Explore%20BrandLex-000000?style=for-the-badge&logo=vercel&logoColor=white&labelColor=6366F1" alt="Live Site" height="40" />
  </a>
</div>


<!-- # BrandLex -->

<!-- <div align="center">
  <a href="https://shrirajpethe.github.io/BrandLex/site/v2/story.html" target="_blank">
    <img src="https://img.shields.io/badge/Visit%20Live%20Site-%E2%86%92-111827?style=for-the-badge&labelColor=6366F1" alt="Visit Live Site" height="40" />
  </a>
</div> -->




A study of how brand names differ from ordinary words, and a screened, ranked list of candidate names.

**Status:** computational research complete (v1.0, 2026-12-25) and hibernated. No human ratings have been collected. See [STATUS.md](STATUS.md).

## Start here
**Read it online: <https://shrirajpethe.github.io/BrandLex/>**

| You want to | Online | In the repository |
|---|---|---|
| Showcase, scroll story | [open](https://shrirajpethe.github.io/BrandLex/site/v2/story.html) | `site/v2/` |
| Showcase, atlas | [open](https://shrirajpethe.github.io/BrandLex/site/v2/atlas.html) | `site/v2/` |
| Version 1 summary site | [open](https://shrirajpethe.github.io/BrandLex/site/index.html) | `site/index.html` |
| Findings, rules and sources pages | [open](https://shrirajpethe.github.io/BrandLex/site/rules/index.html) | `site/rules/` |
| How we got here, step by step | [open](https://shrirajpethe.github.io/BrandLex/HOW_WE_GOT_HERE.html) | [HOW_WE_GOT_HERE.md](HOW_WE_GOT_HERE.md) |
| Tutorial | [open](https://shrirajpethe.github.io/BrandLex/TUTORIAL.html) | [TUTORIAL.md](TUTORIAL.md), [TUTORIAL.ipynb](TUTORIAL.ipynb) |
| Every rule with examples, version 3 | [open](https://shrirajpethe.github.io/BrandLex/RULES_AND_EXAMPLES_V3.html) | [RULES_AND_EXAMPLES_V3.md](RULES_AND_EXAMPLES_V3.md) |
| Rules, version 2 and version 1 | [V2](https://shrirajpethe.github.io/BrandLex/RULES_AND_EXAMPLES_V2.html), [V1](https://shrirajpethe.github.io/BrandLex/RULES_AND_EXAMPLES.html) | |
| Sources | [open](https://shrirajpethe.github.io/BrandLex/site/rules/sources.html) | [research/SOURCES_V3.csv](research/SOURCES_V3.csv) |
| The full report | [open](https://shrirajpethe.github.io/BrandLex/outputs/study/BrandLex_Study_Report.html) | |
| The ranked names | | `outputs/apply/top_100.csv` |
| Data sources and licences | [open](https://shrirajpethe.github.io/BrandLex/DATA_AND_LICENCES.html) | [DATA_AND_LICENCES.md](DATA_AND_LICENCES.md) |

## What it can and cannot tell you
- It describes and screens names. On held-out names, letter sequences separate brand names from ordinary words with AUC 0.78 (0.50 with shuffled labels).
- It does not say which name people prefer, remember or trust. That needs ratings.
- It is not trademark clearance, a domain check, a valuation or a sales prediction.

## Quick start
```bash
pip install pandas notebook
jupyter notebook TUTORIAL.ipynb
```

## What runs from a clone
This public copy leaves out data that may not be redistributed, so it is for reading and using the results, not for rebuilding them.

| Step | Runs here? |
|---|---|
| `TUTORIAL.ipynb`, `scripts/shortlist.py` | Yes |
| `scripts/study/s14_rating.py analyse` | No. The rating key files are not published |
| `scripts/rule_examples.py`, `scripts/study/run_study.py` | No. Their inputs are not published |

## Layout
- `scripts/`, `config/`: programs and settings
- `outputs/`: result tables and reports
- `site/`, `tools/`: web pages
- `legacy/brandkit/`: the earlier scoring kit (code, models, outputs; its downloaded data is not included)
- `research/`, `inputs/`, `data/`: notes and small inputs
- `README_KIT.md`: the original kit README

## Licence
No licence file has been added yet, so all rights are reserved by default. Third-party data has its own terms: read [DATA_AND_LICENCES.md](DATA_AND_LICENCES.md) before reusing or republishing.
