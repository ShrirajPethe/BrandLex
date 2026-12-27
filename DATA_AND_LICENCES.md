# Data, licences and what was left out

This is a working note, not legal advice. Full source list: [outputs/DATA_SOURCES.md](outputs/DATA_SOURCES.md).

## Attribution
| Data used | Terms |
|---|---|
| Company and brand names from Wikipedia; etymology and pronunciation from Wiktionary (via kaikki.org) | CC BY-SA 4.0: attribution and share-alike |
| Open Food Facts brand summary | ODbL 1.0: attribution and share-alike |
| Canada Trademarks Dataset (J. Sheff, Zenodo 4999655), CIPO | CC BY 4.0 |
| USPTO case files; USDA FoodData Central | US government, public domain |
| Wikidata; OpenStreetMap name-suggestion-index; Simple Icons | CC0 |
| WordNet (Princeton), CMUdict, wordfreq | their own permissive licences |
| Offensive-word lists (LDNOOBW) | CC BY 4.0 / CC BY-SA 4.0 as stated by that project |

`research/originals/` holds supplied research notes, including two AI-assisted reports with their citation lists. Linked works belong to their authors.

## Not published here
| Left out | Why |
|---|---|
| Downloaded source datasets (`legacy/brandkit/data/`, caches) | Third-party terms, several do not allow redistribution |
| Per-word rating columns (valence, pleasantness, concreteness, arousal, dominance, age of acquisition, iconicity, humour) | Taken from published norms. The Warriner norms are CC BY-NC-ND 3.0 |
| `example_owner` columns and the Canada marks visualiser | Owner names can belong to private people |
| South Asian owner address tables, ASX company list | Personal addresses; exchange terms not checked |
| Large per-name `.parquet` tables | Built from mixed sources |
| Rating key files | Raters must not see which name scored higher |

The full list of sources is in [outputs/DATA_SOURCES.md](outputs/DATA_SOURCES.md).

Pages and reports still show results calculated with the left-out data. No licence has been added for this repository, so all rights are reserved by default; third-party data keeps its own terms.
