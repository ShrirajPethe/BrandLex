#!/bin/bash
# Rerun every analysis on the current corpus. Run from the kit root.
set -e; export PYTHONUTF8=1; G="G:/My Drive/BrandLex_persist"; L=outputs/rerun_logs; mkdir -p $L
python scripts/corpus_analysis.py "$G" outputs/corpus_analysis > $L/corpus_analysis.log 2>&1; echo corpus_analysis ok
python scripts/country_features.py "$G" outputs/country_features > $L/country_features.log 2>&1; echo country_features ok
python scripts/english_world.py > $L/english_world.log 2>&1; echo english_world ok
python scripts/nlp_study.py "$G" outputs/nlp_study > $L/nlp_study.log 2>&1; echo nlp_study ok
python scripts/phon_morph.py "$G" outputs > $L/phon_morph.log 2>&1; echo phon_morph ok
python scripts/indic_study.py "$G" outputs/indic_study > $L/indic_study.log 2>&1; echo indic_study ok
python scripts/region_study.py "$G" > $L/region_study.log 2>&1; echo region_study ok
python scripts/latin_study.py > $L/latin_study.log 2>&1; echo latin_study ok
python scripts/build_viz_pages.py > $L/viz.log 2>&1; echo viz ok
python scripts/build_dashboard.py > $L/dashboard.log 2>&1; echo dashboard ok
python scripts/build_explorer.py > $L/explorer.log 2>&1; echo explorer ok
echo ALL_DONE
