# Which dictionary words get used as brand names (2026-12-23)
Script scripts/brandable_words.py. 1,727 dictionary words on a curated brand list vs 5,144 other dictionary words matched on frequency band and length
(proper nouns and pure inflections excluded). Files: features.csv (effect size d), origin_deep.csv, origin_first_hop.csv, model_blocks.csv (GroupKFold ROC AUC).
- Spelling and sound barely differ (AUC about 0.53). Meaning differs most (0.645): pleasant (d 0.55), in-control (0.38), concrete (0.29), noun not adjective.
- Origin: Greek 1.42x, French 1.21x, Latin 1.16x; no recorded origin 0.84x, Middle English 0.71x. All blocks together 0.668.
- Membership of a list is not quality or success. A word on no curated list may still be a brand (registers not counted), and valence/concreteness cover only 62-80% of words.
