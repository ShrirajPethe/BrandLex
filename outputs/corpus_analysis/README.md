# Merged-corpus dictionary-vs-brand analysis (first pass, measured)
Script: scripts/corpus_analysis.py (+ family table computed inline, saved as family_brand_rate_lexicon_denominator.csv). Inputs read-only.
Scope: single-word keys, 3-20 letters a-z, from corpus/brand_corpus_clean.parquet (after the Tranco label fix).

Evidence tiers kept separate: A = curated brand list/stock index; B = live trademark register or product brand; C = domain label only; D = legal entity only.

## Findings
- Dictionary-word share by tier: A 13.6%, B 1.6%, C 0.3%, D 0.8% (tier_dict_share.csv). Curated brands are about 8x more dictionary-like than register entries, which are mostly coined or multi-word.
- Etymology (denominator = whole 57,907-word lexicon; family_brand_rate_lexicon_denominator.csv): share of words appearing in a curated brand list is 4.4% overall. Germanic-core families are highest (German 14.4%, PIE 14.0%, Germanic 10.3%), then Latin 7.8%, Greek 7.6%, French 6.3%, no recorded etymology 1.9%.
- Frequency: curated-brand dictionary words peak at Zipf band 3 (rarer everyday words), few at Zipf 6+.
- Country (tier A+B, countries with >=300 names): dictionary share GB 11.2%, AU 10.2%, CA 8.8%, US 4.2%, CN 0.4% (pinyin coinages). India 5.8% (n=2,363), Pakistan 2.3% (n=301). Other South Asian countries fall below the 300 cutoff, so they are not reported here.

## Caveats
- dict_brand_rate_by_family.csv uses only words already in the corpus as denominator, so it is inflated; ignore it (use the lexicon-denominator file).
- Trademark-register presence is weak brand evidence: 37.6% of lexicon words appear in some register. Use tier A for "brand" claims.
- Country = owner/list country as recorded per source, not the brand's origin language.
- Descriptive only; no significance tests or matched-control model re-run on the merged corpus yet.


> **Superseded numbers:** every figure above was measured on corpus v3. The analyses were rerun on corpus v4 (Anglo sources merged) on 2026-12-19; the v4 figures are in the section below and in the CSV files in this folder.

## v4 rerun
Dictionary-word share by tier (single words): A curated lists 12.0% (n=25,228; was 13.6% of 18,830), B trademark/product 1.5%, C domain-only 0.3%, D legal-only 0.8%. Tier A grew mostly from NSI and ASX names.
