# BrandLex data sources (status as of 2026-12-18)

"Licence" is what the source states or what I believe it to be; **verify before redistributing**. Nothing here is a purchase, scrape of a restricted portal, or private data.

## Used: real brand / company names
| Source | What | Size used | Licence / note |
|---|---|---|---|
| Simple Icons (GitHub) | recognisable brand names | 3,477 | CC0 data list; logos have separate brand rights |
| Y Combinator directory (yc-oss API) | start-up names, batch, status | 6,417 | public API; unclear data licence |
| S&P 500 list; Fortune 500 (2019); US exchange listings (GitHub datasets) | listed US company names | 6,456 rows | public datasets |
| **Wikipedia "List of companies of <country>"** (172 countries) | company names by country, section "Notable firms" | 12,210 rows | CC BY-SA 4.0, attribution required |
| **Wikipedia "Category: Lists of brands"** (product-type lists) | brand names by product type (cars, shoes, ...) | 6,906 rows | CC BY-SA 4.0 |
| Wikipedia index pages (NIFTY 50, FTSE 100, DAX, ...) | headline stock index constituents, 27 countries | 915 rows | CC BY-SA 4.0 |
| Wikidata sitelink counts | notability proxy (number of Wikipedia language editions) | 17,694 titles | CC0 |

## Used: dictionary / linguistics
| Source | What | Licence / note |
|---|---|---|
| WordNet (via nltk) | senses, part of speech, semantic category | Princeton WordNet licence, attribution |
| CMUdict, g2p_en | pronunciation | CMUdict BSD-style |
| wordfreq | word frequency (Zipf) | Apache 2.0 code; data mixes sources (check) |
| Warriner VAD, Brysbaert concreteness, Kuperman age of acquisition, Winter iconicity, Engelthaler humour | psycholinguistic norms | research licences; cite originals |
| LDNOOBW lists (7 languages) | offensive-word knock-out | CC BY-SA 4.0 |
| US Census surnames, SSA baby names | person-name overlap | US public data |
| Wiktionary via kaikki.org (`kaikki-English.jsonl`, 3.4 GB) | etymology, origin, senses for 63,281 matched words | CC BY-SA 4.0 + GFDL, attribution required |

## Used: checks
| Source | What | Note |
|---|---|---|
| Verisign RDAP (rdap.verisign.com) | .com registered / no-record for 100 names | "no RDAP record" is not "available" |

## Not yet used (candidates)
| Source | What it would add | Status |
|---|---|---|
| USPTO Trademark Case Files dataset | US trademark filings, owners, classes, descriptive-vs-distinctive flags | page reachable; bulk-file host did not respond; not downloaded |
| UK IPO / IP Australia open data | trademark bulk data | portals reachable; usable bulk file not confirmed |
| EUIPO open data | EU trademarks | request returned HTTP 403; not used |
| IP India | Indian marks | no known bulk source |
| WIPO Global Brand Database | worldwide marks | restricted; not scraped |
| Tranco top sites | most-visited sites, by domain ending | not downloaded |
| Brand rankings (Interbrand, Kantar BrandZ, Brand Finance) | brand value | copyrighted; not machine-readable freely |
| ICANN CZDS .com zone file | registered .com names | needs approval |

## Known gaps
- Index lists missing for: Japan, Poland, Brazil, Mexico, Turkey, Israel, Taiwan, Thailand, Indonesia, Philippines, Egypt, Saudi Arabia, Russia, Argentina, Chile, UAE; South Korea has 10 of 50.
- Country company lists are Wikipedia "notable firms": editor-chosen, uneven by country. Ranking is by Wikipedia language-edition count (notability), not revenue or brand value.
- Stock-index constituents are companies, not necessarily brandable names; kept in a separate table (`data/countries/index_constituents.csv`).
- Trademark top 100 per country: built for the US register only (`outputs/countries/top_trademarks_by_owner_country.csv`, 217 owner countries, 91 with a full 100). Ranking is a heuristic (classes covered), marks include person and entertainment names.

---
# Added from your two research write-ups (2026-12-18)
Status key: **probed-OK** = I confirmed it responds from here; **in progress** = job running; **listed** = taken from your text, not verified by me; **restricted** = terms forbid bulk/scraping, not used.
Facts below marked "probed" are my own measurements; everything else is as stated in your pasted notes (several figures there, such as 2026 record counts, I have not verified).

| Priority | Source | Status | Size / note (probed unless stated) | Licence caution |
|---|---|---|---|---|
| 1 | **USPTO case files, Hugging Face rebuild** `illeatmyhat/uspto-trademarks` | probed-OK, ungated; done on Colab (4.88M live word marks; downloaded case_file, owner, intl_class ~1.5 GB to Colab disk) | 4.75 GB total, 13 tables, last modified 2026-12-02; case_file ~730 MB, owner ~750 MB; status lookup confirms 700/702/800 = Live/Registered | card says US-government work; unofficial mirror, not the USPTO's own file |
| 2 | Automating Abercrombie labels (Zenodo 13846292) | listed | data.zip 5 GB (per your notes) | **CC BY-NC**: non-commercial only |
| 3 | NameBio sales | restricted | free keyword stats only | ToS bans systematic extraction; do not scrape |
| 4 | Open Food Facts (HF parquet) | probed-OK | food.parquet 7.9 GB (+ beauty, petfood), updated 2026-12-18 | ODbL, attribution + share-alike; query remotely, avoid full download |
| 5 | USDA FoodData Central branded foods | page reachable | CSV zip ~432 MB (per your notes) | public domain |
| 6 | IP Australia (IP RAPID / IPGOD) | data.gov.au reachable | weekly CSV (per notes) | CC BY |
| 7 | CIPO / Sheff Canada dataset (Zenodo 4999655) | Zenodo reachable | CSV zip ~560 MB (per notes) | CC BY 4.0 |
| 8 | UK Companies House free snapshot | listed | ~2.7 GB, live companies only | OGL v3.0 |
| 9 | SEC EDGAR submissions.zip | listed | ~1.5 GB, `formerNames` | 10 requests/s limit |
| 10 | Crunchbase 2013 snapshot | listed | needs free registration | CC-BY |
| 11 | OSM Name Suggestion Index | GitHub reachable | JSON | BSD-3 |
| 12 | Wikidata (SPARQL) | probed-OK, but sparse (market cap for India only 12 firms; brand items thin) | | CC0 |
| 13 | Tranco 1M | not fetched | | free |
| 14 | PseudoLex, ELP/BLP, Glasgow, ASJP/Blasi, WikiPron, Epitran, HurtLex | listed | small | check each |
| 15 | GLEIF LEI + ISIN, OpenFIGI | GLEIF reachable; OpenFIGI root 404 (use documented endpoint) | for linking brand owner to listed ticker | free |
| 16 | Y Combinator OSS | probed-OK (2.3 MB JSON) | already used | |
| 17 | Amazon Reviews 2023 | probed-OK, ungated | 912 files, large; metadata only needed | research use |
| 18 | FDA NDC / Drugs@FDA | my URL returned 404; use openFDA download | coined drug names | public domain |
| 19 | FuelEconomy vehicles.csv | returned 503 at probe time, retry | ~22 MB | public domain |
| — | WIPO Global Brand DB, EUIPO TMview, Madrid Monitor | restricted | | bulk/automated use prohibited or ID-gated; not used |
| — | UK IPO bulk | returned 410; your notes say bulk stopped 2018 | | |
| — | Brand Genome guideline PDFs (HF) | gated (auto-approve), cc-by-nc-nd | | needs login/terms; not used |
| — | BrandBucket, Atom (Squadhelp), Kantar, Interbrand, Brand Finance | restricted/copyright | | do not scrape |
| — | Your own rating study (Prolific) | not started | | the only causal test; needs your approval and budget |

## What these add that the current work lacks
- **Outcome labels** (your ranking points 1-3): legal distinctiveness (USPTO flags `supp_reg_in`, `acq_dist_in`), survival (renewal, cancellation), prices (NameBio, restricted), human ratings (not run). So far we only show what companies chose.
- Our "coined" and "dictionary" classes remain rule-based until validated against these.

## Pulled 2026-12-18 on Colab (raw on Drive `raw_next/`, summaries in `outputs/countries/next_sources/`)
| Source | Result | Licence |
|---|---|---|
| USDA FoodData Central branded foods | 35,744 distinct brand names (`brand_summary_usda.csv`) | public domain |
| Open Food Facts (HF parquet) | 410,764 distinct brand strings, noisy, user-entered (`brand_summary_off.csv`) | ODbL (attribution, share-alike) |
| Canada Trademarks Dataset (Zenodo 4999655) | 14 CSVs downloaded (CA_TM_main etc.), 559 MB zip on Drive; not yet analysed | CC BY 4.0 + CIPO attribution |
| IP Australia IPGOD2021 trade-mark-application | Downloaded, but columns are statistical (no mark text); superseded release. Needs the newer IP RAPID release for names | CC BY |

## Merged corpus and more sources (2026-12-18, run 2)
- **Merged corpus** (`G:\My Drive\BrandLex_persist\corpus\`, script `scripts/build_brand_corpus.py`): `brand_corpus_union.parquet` has every source row with the raw name untouched, plus source, country, licence and provenance (5,799,627 rows from 9 sources). `brand_corpus_clean.parquet` has one row per normalised key (2,645,888), with source/country lists, trademark counts and kind flags. Inputs are read-only. Stock-index rows stay separate (`in_stock_index`).
- Wikidata brands (CC0): 7,880 rows. Wikidata South Asia organisations (CC0): 5,322 rows (India 3,737). Wikidata queries with property paths time out, so I used light queries (`scripts/wikidata_brands.py`).
- Tranco top-1M: downloaded to Drive `raw_more/`; brand tokens not derived yet.
- Companies House basic data (OGL v3): 5,693,357 UK legal-entity names in a parquet (company names, not brands). Not yet merged into the brand corpus.
- SEC EDGAR: `company_tickers.json` returns 403 for a generic user-agent. SEC requires a contact in the user-agent, so it is skipped until you say which contact to use.
- **Defunct brands:** kept, flagged `defunct_flag` (`top_brands_by_country_v2.csv`: 171 countries, 187 defunct rows). Non-brand entities (agencies, football clubs, films and similar) are excluded.
- **Visualiser:** `tools/BrandLex_Viz.html` (also on Drive). `scripts/viz.py` embeds a CSV or parquet into it; examples in `outputs/viz/`. It loads Chart.js and PapaParse from a CDN, so it needs internet.
- **Corpus v3 (Tranco and Companies House merged):** union 12,492,984 rows, 8,657,294 normalised names. Tranco gives one domain label per top-1M domain (`.co.uk`-style suffixes handled). Companies House names are flagged `in_legal_entity` and are legal names, not brands. Use `in_brand_list`, `in_trademark_register` or `in_domain_list` to filter, and don't treat `in_legal_entity` alone as a brand.

## Anglo-world broadening + accent dictionaries (Dec 18 2026)
| Source | What | Licence | Where |
|---|---|---|---|
| OSM name-suggestion-index v6 (jsDelivr dist/nsi.min.json, sha256 17d78139...523f) | 48,483 brand/operator items (31,451 unique names), with location scope (AU 641, NZ 434, IE 414, GB 1,538, ZA 433, CA 1,071, US 3,160, IN 412, SG 180; 1,919 world-wide). Chains/retail brands, not legal names | CC0 | outputs/countries/anglo_sources/nsi_brands.csv (+Drive countries/) |
| ASX listed companies CSV (asx.com.au, 2,066 rows, retrieved 2026-12-18) | AU stock-exchange full list; treated as stock-index kind, kept separate from brand lists | public listing, check ASX terms before redistribution | anglo_sources/asx_listed_companies.csv |
| Wiktionary English (kaikki, already on Drive) via scripts/accent_dict.py | accent-tagged IPA (US/UK/RP/AU/CA/IE/NZ/ZA/IN etc.), regional/dialect word senses, regional spelling variants | CC BY-SA 4.0 | Drive lexicons_accent/ |
| Wiktionary Indic + Mandarin/Persian/Hebrew/Swahili (kaikki) and wordfreq lists via scripts/world_lexicon.py | world-language lexicon with romanization | CC BY-SA 4.0 / wordfreq | Drive lexicons/ (written at job end) |
Not merged into the corpus yet. Not found/skipped: BEEP and Unisyn (licence not FOSS-clear), IP Australia IP RAPID (URL not located).

### Status 2026-12-19
- Accent dictionary built (Drive lexicons_accent/): accent_pronunciations.parquet (316,266 rows; General-American 33k, Received-Pronunciation 31k, US 18k, UK 18k, Australia 7k, Canada 7k, New-Zealand 5k, Scotland 3k; no Ireland/South Africa/India tags in the top set), dialect_words.parquet (raw, noisy), dialect_words_clean.parquet (171,076 rows; still contains some category noise such as "Villages in Australia"), spelling_variants.parquet (8,629).
- World lexicon download resumable (scripts/world_lexicon.py, per-language shards in Drive lexicons/shards/); wordfreq lists are written only at the end of that job.
- FUTURE TODO (user, 2026-12-19): define cultural and state regions for the Indian subcontinent, then attach each region's language dictionary.

### World lexicon finished 2026-12-19 (Drive lexicons/)
world_lexicon.parquet: 292,178 Wiktionary entries for 17 languages (hi 39,513; zh 75,844; sw 21,723; fa 20,350; he 18,182; sa 15,065; ta 13,878; te 23,342; bn 11,376; ml 11,688; ur 10,507; pa 10,749; gu 7,626; mr 5,970; kn 2,747; ne 2,337; si 1,281). Romanization present for ~99-100% of Indic/Persian/Hebrew entries; Mandarin and Swahili have none (the Latin key is empty for Mandarin; Swahili is already Latin). Per-language shards + manifests (url, bytes, sha256) in lexicons/shards and world_lexicon_manifest_*.csv. wordfreq_lexicon.parquet: 1,722,996 top-frequency words for 39 languages (ja, ko, zh skipped: need MeCab/other tokenizers). Wiktionary CC BY-SA 4.0, wordfreq data per its licence.

### Corpus v4 (2026-12-19): Anglo sources merged
scripts/build_brand_corpus.py now adds osm_nsi (63,657 rows after exploding location scopes, kind brand_list) and ASX_all (2,066 rows, kind stock_index_constituent). Union 12,558,707 rows (was 12,492,984); clean keys 8,733,641 (was 8,705,416); multi-source keys 378,819 (was 374,408); trademark-and-brand-list 18,917 (was 14,279). The union file keeps the raw `country` column untouched and adds `country_iso` (ISO-2 via pycountry, 194 spelled-out names mapped); the clean file's `countries` now uses ISO-2. Previous parquet files kept on Drive in corpus_prev/. Analysis tables built before this (country_features, nlp_study, indic_study, viz pages) were computed on the previous corpus and are not yet rerun.

### Regions (2026-12-19)
Wikidata headquarters (P159) and admin parents (P131) for 5,324 South Asian organisations/brands: outputs/countries/more_sources/wikidata_hq_locations.csv (3,190 rows). Canadian trademark owner addresses for 479 South Asian-owned marks: outputs/countries/ca_south_asia_owner_addresses.parquet. Taxonomy and aliases: scripts/subcontinent_regions.py (my own definition, 48 regions). Study outputs: outputs/regions/ (README to be written; key result: 54.4% of Indic-word matches fall in the owner's own regional language vs 41.1% under 1000 label shuffles). Explorer: outputs/viz/BrandLex_Explorer.html (Drive outputs_viz/).

### Owner locations v2 (2026-12-19)
USPTO trademark owner addresses (public domain; Hugging Face illeatmyhat/uspto-trademarks, owner + case_file tables, streamed, filtered to owner country IN/PK/BD/LK/NP/BT/MV/AF): outputs/countries/uspto_south_asia_owners.parquet, 141,872 rows, 80,727 standard-character marks used (69% placed in a region by script subcontinent_regions.py). Wikidata P740/P131 second pass: outputs/countries/more_sources/wikidata_loc2.csv (277 rows). Region study rerun on ~13k located records: own-language share 45.4% vs 35.9% shuffled (p<0.001). Previous-run tables kept as outputs/regions/prev_*.csv.

### Latin-script lexicons (2026-12-19)
22 Wiktionary extracts via kaikki.org (CC BY-SA), single-token headwords only, streamed (raw not kept): af ms cy id vi da ga tl cs ca nl sv ro tr fr pt it hu pl de es la; 3.0M headwords. Shards Drive lexicons/shards_latin/, per-language url/size/sha256 in lexicons/latin_manifest_*.csv. Script scripts/latin_lexicon.py; study scripts/latin_study.py -> outputs/latin_study/. Not downloaded: Finnish (4.6 GB), Norwegian (no file). Latin first attempt hit a DNS error, retried once successfully.

### Arabic, Japanese, Korean (2026-12-19)
kaikki.org Wiktionary extracts (CC BY-SA), streamed: Arabic 231,120 entries (868 MB, romanised 100%), Japanese 182,055 (388 MB, romaji for 59%), Korean 52,985 (208 MB, 99.7%). Shards in Drive lexicons/shards/{ar,ja,ko}.parquet; world_lexicon.parquet re-merged (777,138 rows, 30 languages). Script scripts/arabic_cjk_lexicon.py. Study: scripts/latin_study.py now includes them.

### Study suite (2026-12-24)
No new downloads. scripts/study/ (run_study.py reruns S1-S5 and the report) uses held data only, including Nice classes parsed from raw_next/canada_trademarks_csv.zip (cached in outputs/study/cache/ca_mark_classes.parquet). Report: outputs/study/BrandLex_Study_Report.html. Ratings: outputs/study/rating_sheet.html -> put downloaded CSVs in outputs/study/ratings/.

### US renewal test (2026-12-24)
USPTO case_file and owner tables (public domain; Hugging Face illeatmyhat/uspto-trademarks), needed columns only, typed/standard-character marks. Source holds most cases twice; deduplicated to 9,724,303 serial numbers. Cache outputs/study/cache/us_word_marks.parquet (local, regenerable, not copied to Drive). Script scripts/study/s7_us_survival.py.

### Preference proxies, S8 (2026-12-24)
No new downloads. Uses human word-rating norms already in processed/lexicon.csv (check each norm's licence before any commercial use) with the S6/S7 mark caches. Script scripts/study/s8_preference_proxies.py.

### Letter, group, meaning and origin patterns, S9 (2026-12-24)
No new downloads: names_with_subgroups, brand_corpus_union raw names (Open Food Facts and OSM name-suggestion-index for native scripts), wordfreq, lexicon, etymology. Script scripts/study/s9_patterns.py.

## S12-S14 (2026-12-25)
No new data downloaded. Uses the US and Canada mark caches, curated name lists, word lists and ratings listed above. Literature pointers came from Consensus searches (abstracts only); links are in the report.

Milestone v1.0 (2026-12-25): no new data was collected for the quality review. Rude-word lists (seven languages) now only flag names; an exact rude word alone excludes.
