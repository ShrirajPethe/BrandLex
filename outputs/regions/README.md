# Subcontinent region study (state at 2026-12-23)
Question: does a name equal a word of its owner's own regional language more often than chance?
Run: `python scripts/region_study.py "G:/My Drive/BrandLex_persist"` (needs the files listed in DATA_SOURCES.md).

## Result (latest run)
- Placed records: CIPO 467/479, USPTO 55,868/80,727 (69%), Wikidata HQ 2,974/3,190, Wikidata P740/P131 247/277.
  De-duplicated by name and region: 12,558 rows, 1,189 of them exact Indic-word matches.
- Own-language share 45.4% vs 35.9% with region labels shuffled (1,000 shuffles, p<0.001). Earlier runs: 54.4/41.1, 51.1/39.3.
- Lift: Hindi heartland 1.99 (n=335), Malayali 1.70, Telugu 1.53, Sindhi-Baloch-Pashtun 1.47, Bengali 1.35, Punjabi 1.31;
  Tamil 0.94, Gujarati 0.91, Nepali 0.87, Sinhala 0.81, Marathi-Konkani 0.66 (n=270), Kannada 0.59 (n=88).
  Northeast, Odia and Kashmir (n<=8) are too small to read.

## Limits
An owner address or headquarters is not where a name comes from. Short words match several languages (the chi-square is
inflated by this). The taxonomy and place aliases are hand-made. No dictionary for Balochi, Dzongkha, Maithili, Bhojpuri,
Rajasthani, Tulu or Dogri. `prev_*.csv` are earlier runs, kept for comparison.

## Open items (none started)
Add IP India data if obtainable; split Maharashtra and Karnataka; download Finnish (4.6 GB); outcome labels;
SEC (needs a contact for the User-Agent); RDAP and trademark screening (needs explicit go-ahead).
