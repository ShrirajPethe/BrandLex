# BrandLex Colab Kit
**Objective:** discover attractive, distinctive, pronounceable names for a personal venture or potentially marketable domains. Produce ranked CSV lists, not just a naming essay. Working project title; not checked for availability.

## Start here (Windows + Claude Code)
1. Extract the ZIP to a new folder (e.g. `C:\Users\USERNAME\Documents\BrandLex_Colab_Kit`).
2. Open PowerShell in the extracted **BrandLex_Colab_Kit** directory and run `claude`.
3. Paste the task in `RUN_IN_CLAUDE.md`. Claude should read `CLAUDE.md` automatically, discover the connected Colab MCP tools, and actually execute the notebook/pipeline on Colab. No speculative connector commands are required.
4. If the connector cannot send the ZIP/project files directly, upload the ZIP into Colab or Drive and open the included notebook. Do not send private candidate inventory to a public GitHub repository.
5. Download the final CSVs and run audit from Colab; preserve checkpoints in a private durable location you control.

## Immediate results included
From the supplied brandkit exports: 19,680 dictionary rows + 9,538 coined/affixed rows. The new offline shortlist has **1,000 unique names** selected from 19,857 eligible names (see `outputs/run_summary.json`). No fresh external corpus was downloaded in assembling this kit. All domain and trademark statuses are unchecked. These names are not verified as available or valuable.
- `outputs/shortlist.csv`: ranked and diversified selection.
- `outputs/ranked_pool.csv`: full eligible pool with component features and source.
- `outputs/top_*.csv`: up to 500 per available naming family.
- `inputs/chatgpt_baseline_candidates.csv`: original spelling-only experiment; not mixed with scores on an incompatible scale.

## Run modes
**Fast smoke test** (Python 3; standard library; no network):
```bash
python scripts/shortlist.py
```
**Full expansion** (Colab, internet and adequate runtime required):
```bash
python scripts/expand.py --install --coined 25000
```
This copies brandkit to runtime/ before downloading/training; does not modify the original. Downloads may fail or source schemas may drift. Read failure logs and repair explicitly, never fabricate results. The legacy data/processed directory is not bundled; a genuine rebuild is required for generate.py. Runtime is not measured on Colab.

**Optional careful RDAP lookup**, capped; confirm at a registrar separately:
```bash
python scripts/domains.py --input outputs/shortlist.csv --top 25 --tlds com
```
A genuine registry 404 is `no_rdap_record`, not certified available. 403/429/503 stop further lookups. No registration, purchased API access, or trademark clearance is performed. Append-mode resume skips definitive recorded responses; use a new output filename for a fresh status check.

## Directory map
- CLAUDE.md — project guardrails and acceptance contract
- RUN_IN_CLAUDE.md — exact execution brief
- notebooks/BrandLex_Colab.ipynb — manual fallback and notebook scaffold
- config/discovery.json — targets, filters, category seeds and shortlist controls
- scripts/shortlist.py — uniform scoring, provenance, deduplication and diversity
- scripts/expand.py — optional rebuild and batch generator
- scripts/domains.py — opt-in registry checks
- research/CONSOLIDATED_RESEARCH.md — reconciled prior findings and research roadmap
- research/DATASET_REGISTRY.csv — source registry and access constraints
- research/originals/ — supplied research notes and HTML (unchanged)
- legacy/brandkit/ — supplied original implementation, models, reports, CSVs
- legacy/chatgpt/ — original character generator
- inputs/ — earlier candidate CSV
- outputs/ — verified first-pass deliverables

No project code or candidate list has been published to GitHub. If desired, create a private repository explicitly and keep large corpora and candidate output out of version control by default.
