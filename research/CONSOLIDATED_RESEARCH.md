# Consolidated research and empirical design
This reconciles the supplied ChatGPT framework, Gemini notes, Brandable.md, and the empirical report/brandkit. Original files are archived verbatim. Claims below are derived from those materials; not a fresh literature review or independently replicated result.

## The actual question
A dictionary optimizes linguistic description. A brandable dictionary optimizes standalone identity: controlled novelty, recall, pronounceability, spelling predictability, meaningful associations, versatility and distinctiveness in a specified sector. Separate (a) resemblance to names chosen by companies, (b) perceived quality under a brief, (c) lawful usability, (d) domain acquisition status, (e) demand and transaction outcomes. None implies the others.

## Reconciled evidence
| Feature | Earlier hypothesis | Supplied brandkit evidence | Use |
|---|---|---|---|
| Short names | 4–10 chars / 1–3 syllables | Ordinary words mean 7.5 letters; chosen words 6.4; coined brands 6.6 | soft preference; configurable filter for fast pass |
| Vowel endings | Smooth CV patterns | Coined 45% vs ordinary 25% vowel-sound endings | learn from phonemes, not letters |
| Strong initials | Plosives and K effect | Plosive initial 33% brand vs 35% word; adjusted OR about 1.10; K letter 4.3% coined vs 0.7% words | conditional weak effect; no hard gate |
| First or late stress | Gemini favors first; warmth research later | first stress 73% coined vs 67% words; late-stress YC association not multiple-testing robust | category-specific feature, not fixed law |
| Sound symbolism | Front vowels light/fast; back vowels large/strong | category fit is not ascertainable from marginal rates | optional brief alignment, not universal appeal |
| Positive/concrete words | Vivid metaphorical nouns | positivity top/bottom fifth 15.6%/2.4%; concreteness 14.6%/5.7% chosen | useful dictionary priors; missing norms explicit |
| Frequency | Goldilocks Zipf band | use peaks below most common words | flexible frequency and semantic filtering |
| Distinctive spelling | Novel spelling aids memory but radio test can suffer | uncommon letters approx .46 coined vs .22 words | jointly score memorability and spelling predictability |
| Startup outcome | Name can contribute to preference | supplied YC sample 2,035; no result survived multiple testing | do not infer startup/business success |
| Trademark distinctiveness | Fanciful/arbitrary/suggestive vs descriptive/generic | depends on goods/services and jurisdiction | category similarity is a research feature, not legal classification |
| Domain sales | commercial potential | no sales/unsold dataset in supplied brandkit | not estimated |

Supplied results/summary.json: 16,350 source rows; 10,148 unique wordlike brand tokens; 22,051 lexicon analysis words; 4,658 coined; 2,841 compound; 2,248 dictionary; 401 person names. Model A feature AUC .768, char n-gram .869; Model B AUC .725. Validation composite AUC .670 coined vs controls and .720 dictionary vs others. These are source-corpus distinctions, not market outcomes. ~68.5% brand pronunciations are G2P predictions. Bias: technology, US listed firms, classification errors, variable sources and English-like controls; no independent reproduction or leakage re-audit in this kit.

## Feature groups and candidate search
Character n-grams and relative length-normalized log-likelihood under brand vs ordinary-word models; phoneme n-grams; stress, syllables, vowel/consonant patterns; positional biphone probabilities; orthographic neighbors (OLD20: average edit distance to 20 closest words), homophones / G2P uncertainty, novel-but-intuitive spelling; frequency, valence, concreteness, WordNet categories, semantic ambiguity; roots/affixes/phonesthemes; semantic fit to category, with no universal cosine cutoff; multilingual meanings; exact and approximate brand overlap; name-family provenance. Treat numerical thresholds as adjustable engineering choices.

Candidate families: ordinary and rare dictionary words, concrete metaphorical words, compounds, blends, affixed and root-based words, foreign words with verified meanings, controlled spelling mutations, coined phonotactic forms, sound repetitions. Do not rank every generation family solely on English n-gram probability. The earlier character baseline produced 20,087 filtered candidates from 50k draws and ranked fragments such as bers/sted highly; a natural-looking string is not sufficient.

For root/phonestheme discovery, index prefixes/suffixes/internal substrings length 2–5; separate genuine etymological roots/affixes from phonesthemes. Embed WordNet glosses or words with justified sense handling; compare observed semantic coherence to frequency/length/support-matched baselines; remove morphological families, correct multiplicity and validate held-out terms. Example associations gl- (light), fl- (movement), lum (light), terr (earth), aer (air), nov (new), orb (circle). Source and language should be recorded, not inferred as verified. Preserve candidate construction and meaning confidence.

Useful controls: length/language/industry/source/year matching; frequency matched hard negatives, pronounceable pseudowords, ordinary words not observed as names (unlabeled, not necessarily negatives), historical splits and grouped brand/root variants. Benchmark baseline char LM, phoneme LM, interpretable logistic regression, CatBoost/LightGBM ranking only when target labels support it. Ablate features; inspect PR-AUC, ROC-AUC, effect sizes and calibration for the actual label. Pairwise human study: spelling-from-audio, pronunciation agreement, delayed recall, liking and category association. No claim of validated commercial advantage absent these outcomes.

## Model and domain plan
Prior legacy composite weights brand_fit .30, pronounce .20, spell .15, length .15, distinct .15, devices .05; brief-conditioned fit/meaning optional. The new uniform shortlist reuses only the six shared features. Separately record human ratings and market outcomes. Sale-price model conditional on observed sale, marketplace acceptance model with accepted/rejected submissions, survival/time-to-sale model with listing duration and unsold denominator. Report survivorship bias, censoring, commission and acquisition/renewal cost if making hypothetical economic analyses; do not estimate sell-through from sales-only data.

Domain states: unchecked, registered, no_rdap_record, unsupported/unknown/error, registrar-available/registered/premium only with verified registrar evidence; timestamp, endpoint. Zone files only show delegated domain records. Trademark screen: exact normalized mark, phonetic/edit similarity, Nice class and jurisdiction, source/date; manual legal clearance for shortlisted names. USPTO acquired-distinctiveness and Supplemental Register flags are imperfect label proxies, not definitive classification. WIPO/IP India use allowed workflows, not automated unauthorized searches.

## Literature to review (supplied references)
- Lowrey, Shrum & Dubitsky (2003), brand name memory, https://doi.org/10.1080/00913367.2003.10639137
- Lowrey & Shrum (2007), phonetic symbolism, https://doi.org/10.1086/518530
- Klink (2000), sound symbolism, https://doi.org/10.1023/A%3A1008184423824
- Özbal & Strapparava (2012), creative naming, https://aclanthology.org/P12-1074/
- Brand Pitt (2012), https://aclanthology.org/L12-1395/
- Generating Appealing Brand Names, https://arxiv.org/abs/1706.09335
- Does Brand Spelling Influence Memory?, https://doi.org/10.1016/j.jcps.2012.02.003
- Liability of difficult-to-pronounce names, https://doi.org/10.1016/j.obhdp.2021.04.009
- English Sublexical Toolkit, https://doi.org/10.3758/s13428-024-02395-3
- Phonesthemes and nonword brand names, https://doi.org/10.1002/jcpy.1396
- Pogacar et al. (2021), feminine brand names, https://doi.org/10.1177/0022242921993060
- Vitevitch & Luce (2004), phonotactic probability, https://pmc.ncbi.nlm.nih.gov/articles/PMC2553700/
- Wuggy pseudoword generator, https://research.tilburguniversity.edu/en/publications/wuggy-a-multilingual-pseudoword-generator/
- AI/NLP naming review, https://www.mdpi.com/2414-4088/8/7/56
The other source references remain in the original supplied report; confirm bibliographic details and scope before publishing.
