# Universal country-keyed name feature table (for later correlation work)
Script: scripts/country_features.py. Inputs read-only (corpus clean parquet, lexicon, etymology).

## Files
- name_country_features.parquet: 2,885,201 rows, one per name x country (420 country codes, 'UNK' where no source gave one). Tiers A (brand list/index) and B (trademark/product brand) only; domain-only and legal-name-only are excluded because they are not brand evidence. Columns: name_key, key_len, n_tokens, tier, in_* flags, is_dict, zipf, pos, concreteness, deep_family, is_compound, coined (single token, not dictionary, not a two-word compound), vowel_ratio, ends_vowel, starts_vowel, double_letter, max_cons_run, digraph_indic (kh/gh/bh/dh/th/ph/jh), has_digit, n_sources, country.
- country_profile.csv: per-country means of every feature (135 countries with >=100 names).
- country_feature_corr_spearman.csv: country-level Spearman correlations between the features (n=135 countries; descriptive).
- south_asia_vs_world.csv: each South Asian country against all other countries, as standardised differences (Cohen d-style; this is a plain effect size, no p-values).

## Early readings (descriptive, not tested)
- India (n=3,954 names, only 127 in tier A): slightly shorter names than the world (d -0.24), a bit more coined (d +0.16) and a little more dictionary (d +0.10). Indic digraphs are not elevated (d +0.02), so a "sounds Indian" signal is not visible in spelling.
- Pakistan, Bangladesh: clearly more coined and shorter than world.
- US names are long (mean 12 chars) because register entries include multi-word marks; compare tokens, not raw length.

## Limits
- India's brand evidence is thin: most names come from the US/Canada registers (owner country), no Indian register is available. Nepal (31), Afghanistan (34), Bhutan (3) and Maldives (2) are too small for conclusions.
- Country is a source-recorded owner/list country, not language of origin. A name listed under several countries appears once per country.
- Features are computed from spelling and the English lexicon, so Hindi/Urdu words are 'coined' by construction. An Indic lexicon would be needed to separate them.
- No correlations with outcomes (success, price) exist; no outcome labels in the data.


> **Superseded numbers:** every figure above was measured on corpus v3. The analyses were rerun on corpus v4 (Anglo sources merged) on 2026-12-19; the v4 figures are in the section below and in the CSV files in this folder.

## v4 rerun
India now 4,949 names (1,003 curated-list), Pakistan 759 (297), Bangladesh 313 (194), Sri Lanka 230 (110), Nepal 104 (70), Bhutan 21, Maldives 13, Afghanistan 64. India vs world (d): dictionary +0.11, coined +0.08, length -0.15. English world single-word mix (dictionary/compound/coined): NZ 12.5/22.7/64.8%, GB 11.0/17.7/71.3%, AU 10.0/20.0/70.0%, CA 8.6/23.2/68.3%, US 4.1/24.6/71.4%, IN 6.7/14.1/79.2%.
