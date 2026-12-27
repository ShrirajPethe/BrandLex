Comparing brandable and dictionary naming rules.

Seeking research and dataset methods for brandable names.

Planning a dataset-driven pipeline for brandable names.

Weighing format choices for the research and code.

Choosing datasets and deciding how to build the scorer.

Hunting for real brand-name datasets to calibrate on.

Reviewing published research on sound symbolism in brand names.

Reviewing sound-symbolism studies on brand-name preference.

Reviewing the literature on consonant order and name fluency.

Reviewing trademark distinctiveness law and domain-name valuation research.

Comparing startup-name research with brand-name linguistics.

Reviewing brand-name formation methods and pseudoword generators.

Selecting phonotactic tools and lexical datasets for scoring.

Reviewing affective and trademark-label datasets for calibration.

Checking trademark-register datasets for distinctiveness labels.

Mapping candidate-generation strategies and the datasets to calibrate them.

Designing scoring features for brandable name candidates.

Listing repetition and femininity cues for name scoring.

Planning a brand-name analysis on real data.

Testing brandable-name rules against real brand-name data.

Checking which brand-name datasets can be downloaded.

Checking which word lists can serve as dictionary baselines.

Choosing word lists and features to separate brand names.

Planning feature analyses and comparisons on the brand-name corpus.

Planning the research report and scorer code.

Weighing an in-browser scorer against the Python pipeline.

Deciding against reading the user’s personal files and settling the demo plan.

Loading the artifact type list before building the report.

Choosing an artifact format and outlining the report steps.

Checking whether the library has a fitting animation.

Checking whether a search tool fits the brand-naming research.

Gathering brand-name datasets to check the rules against.

Planning brand-name datasets and download sources.

Checking lexical resources and tools for the name scorer.

Checking domain availability and trademark-clearance limits.

Checking what research supports brand-name scoring features.

Building the brandable-name scorer and dataset pipeline.

Selecting single-token brand names as corpus samples.

Choosing which brand-name sources to compare.

Classifying brand-name origins against dictionary and name lists.

Testing classification rules against lexicon membership and frequency.

Choosing separate models for coined and dictionary candidates.

Choosing a combined score and how to validate it.

Defining sound-symbolism metrics for vowel and consonant features.

Checking the sound-symbolism features against the brand-name dataset.

Settling on a brandable-dictionary pipeline and its outputs.

Fixing the final output format for the brandable dictionary.

Weighing the plan for the final dictionary output.

Gathering open datasets and word lists for the brandable-name pipeline.

Normalizing company names from the listing files.

Classifying brand tokens against lexicon and frequency rules.

Classifying brand tokens by lexicon membership and origin.

Defining feature rules for classifying brand-name tokens.

Sizing the Levenshtein neighbourhood computation across the lexicon.

Defining scoring rules and validation steps for the name scorer.

Defining the scorer’s components and generation strategies.

Defining generation strategies for the brandable-name scorer.

Building the HTML report from computed results to avoid transcription errors.

Searching for verified sources to cite.

Testing data sources and pipeline tools for the scorer.

Testing phonotactic scoring with letter and syllable features.

Planning the search for library assets and research sources.

Brandable names beat plain dictionary words on two separate axes, legal distinctiveness and linguistic form (sound, length, pronounceability, uniqueness), and both can be measured in code. I’ll check the published research, test it on real brand and word datasets, and build you a pipeline that scores and generates names.

I created the report as a dark-themed page, with charts and a searchable list of brandable names. The code is in **brandkit.zip**. I compared 10,148 real brand and company names with 22,051 ordinary English words, all from public datasets.

**What separates brandable names from dictionary words**

|  | Ordinary word | Word used as a brand | Coined brand |
|---|---|---|---|
| Letters | 7.5 | 6.4 | 6.6 |
| Ends in a vowel sound | 25% | 26% | 45% |
| Starts with K | 0.7% | 1.0% | 4.3% |
| j, k, q, v, x, z per name | 0.22 | 0.23 | 0.46 |

- **Which real words become brand names:**
    - **Positive words:** 15.6% of the most positive fifth are used, against 2.4% of the most negative fifth.
    - **Concrete words:** 14.6% of the most concrete fifth, against 5.7% of the most abstract.
    - **Familiar, but not everyday:** use peaks just below the most common words.
    - **Meaning:** natural objects, plants, animals and motion verbs are used 1.9–2.7× the average rate. Adverbs, acts and abstract states sit at 0.4–0.6×.
- **Distinct:** for the same length, brand names are much less like any other word.
- **Law:** a descriptive word earns protection only after secondary meaning builds up. An unrelated real word, like Apple for computers, qualifies for registration right away.

**Research that real names don’t show**

- Starting with p, b, t, d, k or g (33% of brand names against 35% of words), consonants moving from lips to throat, and repeated syllables are not over-used.
- Across 2,035 Y Combinator startups, name type didn’t predict survival. One weak hit matches published work: people prefer names that are longer, stressed late and end in a vowel sound.

**How the code finds names**

1. It generates candidates: real words, compounds, blends, word stems with endings common in brand names, and invented names modelled on real ones.
2. It removes names that are offensive in 7 languages, already taken, or hard to pronounce.
3. It scores the rest.
4. A separate script checks domains.

The part learned from data tells real names from look-alikes well: 0.77 for coined names and 0.72 for words, where 0.5 is chance. The research rules (pronounceable, spellable, distinct) don’t tell them apart, so treat those as quality filters.

**Unknowns**

- These patterns show what companies chose, not what works. Only a rating test or outcome data can show that.
- The names lean towards tech and US companies.
- There is no trademark search. I couldn’t run the domain checker here because it needs open internet, so run it on your machine.
- Without a brief, a few generic words (display, website) still rank high in the word list.
- Next data to add: for a legal label, the US trademark office’s filing records record a Section 2(f) acquired-distinctiveness entry and a Supplemental Register flag. I haven’t added it yet.

**Next step:** tell me what you’re naming, 2–4 words that describe it, and whether it should feel light or strong. I’ll run the generator and send back a shortlist.
