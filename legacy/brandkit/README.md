# brandkit: find brandable names with real data

brandkit scores and generates brand names. It combines published naming research
with models trained on about 10,000 real brand and company names, compared
against about 22,000 ordinary English words. Everything is built from public
data and nothing in the training data is synthetic.

## Quick start

```bash
pip install -r requirements.txt
python run_all.py                      # download data + build everything (~3 min after downloads)

python generate.py --seeds tea leaf --feel light --top 40      # candidates for a brief
python score.py lumora kodak zentrix apple                      # score names you already have
python check_domains.py out/candidates.csv --top 30 --tlds com in ai   # .com/.in/.ai lookup (run on your own machine)
```

`generate.py` options:

| Option | Meaning |
|---|---|
| `--seeds w1 w2 ...` | Words about what you are naming. These drive compounds, blends, stems and WordNet neighbours. |
| `--feel light / neutral / strong` | Sound-symbolism target. Light means front vowels and fricatives (small, fast). Strong means back vowels and stops (big, solid). |
| `--shape sharp / neutral / round` | The bouba/kiki shape of the sound. |
| `--max-letters 10` | Hard length cap. |
| `--weights brand_fit=0.4 meaning=0.2` | Re-weights the score (see below). |
| `--out out/x.csv` | Full output, with every component, flag and phoneme. |

## What gets built

| File | What it is |
|---|---|
| `out/brandable_words.csv` | Every ordinary English word (Zipf 2.5-5.5, 3-10 letters) scored as a brand name, with semantic category and flags. This is the brandable dictionary of real words. |
| `out/brandable_coined.csv` | New coined and affixed names, scored. Coined ones come from a character model of real coined brands; affixed ones are a word stem plus an ending that real names over-use. |
| `results/*.csv` | Every analysis table: brand vs word features, the claims check, which dictionary words become names, letter and ending lifts, YC outcomes, renames. |
| `results/validation.json` | How well each score component separates real names from controls (AUC). |
| `models/model_a.json`, `models/model_b.json` | The two learned models, as plain coefficients, scaler and ending table. |

## Pipeline

1. `fetch_data.py` downloads 24 public files (list inside the script).
2. `step1_corpus.py` builds the lexicon (WordNet common words + wordfreq + CMUdict + word ratings). It then normalises about 16,000 company and brand names to their core name and classifies each one: dictionary, compound, coined, person name, initialism or multiword.
3. `step2_analyze.py` computes about 30 spelling and sound features for every name and word. It then:
   - compares brands with words (effect sizes with bootstrap CIs)
   - tests the published claims
   - models which dictionary words become names
   - trains Model A and Model B
   - looks at YC survival and renames
4. `step3_dictionary.py` validates the scorer out of fold, then builds the two brandable-dictionary files.

## How the score works

Knock-outs set the score to 0:
- The name is an offensive word in one of 7 languages.
- The name contains a strong English profanity (substrings like 'rape' in 'grape' are deliberately not knocked out).
- The name is an existing coined brand.
- The name has an unpronounceable letter or sound sequence.
- The name is longer than 14 letters.

| Component | Default weight | What it measures | Basis |
|---|---|---|---|
| brand_fit | 0.30 | Learned likelihood that the string looks like a real brand name. Model A covers coined/compound names; Model B covers dictionary words. | Trained on real names; cross-validated AUC is in `models/*.json` |
| pronounce | 0.20 | English sound-sequence probability, illegal clusters, unseen letter trigrams, odd word edges | Processing-fluency research (Alter & Oppenheimer 2006); Vitevitch & Luce phonotactics |
| spell | 0.15 | The "radio test": spelling-ambiguity markers, and homophones of common words (Lyft→lift) | Brand-name memory research (Lerman; Lowrey et al. 2003) |
| length | 0.15 | 4-7 letters and 2 syllables are best | Real brands are shorter than words; shorter domains are worth more (Lindenthal 2014) |
| distinct | 0.15 | Distance from existing brands, OLD20 from English words, crowding of very common words | Trademark likelihood-of-confusion logic; OLD20 (Yarkoni et al. 2008) |
| devices | 0.05 | Vowel ending, sound repetition, stress after the first syllable | Pogacar et al. 2021; Argo et al. 2010 |
| fit | 0.10 (only with --feel/--shape) | Sound-symbolism match to the brief | Klink 2000; Lowrey & Shrum 2007 |
| meaning | 0.10 (only with --seeds) | Whether the name was derived from the brief's seeds | Kohli et al. 2005 |

Only brand_fit is learned. The other weights are research-based priors you can change. The
validation shows that the rule components do **not** separate real names from
English-like nonsense. Real names break the rules often. They are quality filters, not
predictors.

## Extending it with more data

| Dataset | What it adds | Access |
|---|---|---|
| USPTO Trademark Case Files (12.7M filings, 1870-2024) | `supp_reg_in` (Supplemental Register) and `acq_dist_in` (Section 2(f)) flag marks the USPTO saw as descriptive. That gives a legal label for "dictionary-descriptive vs distinctive". | uspto.gov, Economic Research datasets (bulk, free) |
| Tranco top-sites list | Domains of the most-visited sites, as a "successful web name" positive class | tranco-list.eu |
| ICANN CZDS .com zone file | Every registered .com, as a baseline of names people chose | czds.icann.org (free, approval needed) |
| Domain sale prices (NameBio, DNJournal) | A market price for a name, the closest thing to a "brandability" outcome | namebio.com (licence terms apply) |
| UK Companies House basic data / India MCA company master | Millions of registered company names with dissolution dates, for survival models | download.companieshouse.gov.uk / data.gov.in |
| English Lexicon Project; Glasgow Norms | Lexical-decision speed (fluency); size and gender ratings (sound-symbolism labels) | elexicon.wustl.edu; Scott et al. 2019 |
| Your own rating study | The only causal test: show candidates to 100+ target users and measure recall, liking and spelling-from-audio | Prolific or similar |

## Known limits

- The brand corpora lean to tech and US-listed companies (Simple Icons, YC, US exchanges).
- About 68% of brand pronunciations come from the g2p model, not human transcriptions.
- The name-type classifier is rule-based. Surnames that are also words (Ford) count as dictionary words.
- YC outcome links are correlational, and most are null. Names change after pivots, and survivors rename more.
- No trademark search is done. `distinct` only compares against about 10,000 known names. Clear a shortlist with your trademark office or an attorney.
- `check_domains.py` was not run in the build environment. A missing RDAP record means "likely available", so confirm at a registrar.

Check each source's licence before redistributing the downloaded data.
