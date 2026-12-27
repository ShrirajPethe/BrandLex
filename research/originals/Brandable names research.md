# Brand names run shorter, rarer and vowel-ended. The words that become brands are positive, concrete things.

I measured 10,148 real brand and company names against 22,051 ordinary English words, then turned the patterns into a scorer and name generator you can run.

The names come from Y Combinator, the S&P 500, the Fortune 500, US exchange listings and Simple Icons. The words are WordNet common words, with frequency, pronunciation and published ratings.

**45% vs 25%**Share of coined brand names that end in a vowel sound, against ordinary words.

**6.6× more**Coined names start with K far more often than words do (4.3% vs 0.7%). Starts with X and Z run 33× and 11× the word rate.

**15.6% vs 2.4%**Share of the most positive words used as a company name, against the most negative.

**AUC 0.77**How well the learned model tells real coined names from English-like strings, measured out of fold.

### How real names differ from ordinary words

All brand names (10,148)Coined names (4,658)

Dots show the effect size (Cohen's d) with a 95% bootstrap interval. 0 means the same as ordinary words; right of 0 means brands have more of it. Hover a dot for the raw numbers.

Table view

| Feature | Words | All brands | Coined | d all | d coined |
| --- | --- | --- | --- | --- | --- |

[Rules](#rules)[Legal axis](#legal)[Research vs data](#claims)[Dictionary words](#dictionary)[Coined names](#coined)[Startups](#startups)[Pipeline](#pipeline)[Brandable dictionary](#explorer)[Datasets](#data)[Limits](#limits)[Sources](#sources)

## Eight rules, each with its evidence

Each rule is tagged with its source: our data, published experiments, trademark law, or a documented case.

- **If you use a real word, pick a positive, concrete word people know but don't say every minute.** Good sources are plants, natural objects, animals, places and motion. Words in the most positive fifth are used as names 6.4× as often as those in the most negative fifth. The most concrete fifth is used 2.5× as often as the most abstract. Data
- **If the word describes your product, it is legally weak.** Generic and descriptive words get little or no protection. Suggestive words, arbitrary words (Apple for computers) and coined words are protectable from the start. Law
- **If you coin a name, aim for 4-8 letters and 2-3 syllables, end on a vowel sound, and stress the first syllable.** Coined brand names average 6.6 letters against 7.5 for words, and 45% end in a vowel sound against 25%. Data
- **If you want it to stand out, add one rarer letter such as K, Z, X or V.** Coined names carry about twice the j, k, q, v, x and z letters that words do (0.46 against 0.22 per name). At equal length, real names sit much further from other words. Data
- **If it fails the radio test, expect misspellings.** Some names sound like a common word but are spelled differently (Lyft and lift, Flickr and flicker). Others have several plausible spellings. Both kinds lose people who only hear them. Research
- **Match sound to feel.** For big, solid or strong, use back vowels (o, u, ah) and stops. For light, fast or small, use front vowels (i, e) and fricatives (f, s, z). Pick the attribute buyers value in your category. Research
- **If you want warmth, as in consumer and hedonic products, use a vowel ending, more syllables and later stress.** These read as linguistically feminine and warmer. The effect weakens for utilitarian products and male users. Research
- **If you sell across languages, check the meaning in every market language.** Mitsubishi sells the Pajero as the Montero in Spanish-speaking markets because of what pajero means there. Case

### Ordinary word, word used as a brand, coined name

| Feature | Ordinary word | Word used as a brand | Coined brand |
| --- | --- | --- | --- |
| Letters (mean) | 7.5 | 6.4 | 6.6 |
| Syllables (mean) | 2.5 | 2.1 | 2.5 |
| Ends in a vowel sound | 25% | 26% | 45% |
| Stress on the 1st syllable | 67% | 82% | 73% |
| Starts with K | 0.7% | 1.0% | 4.3% |
| j k q v x z letters per name | 0.22 | 0.23 | 0.46 |
| Has a double letter | 20% | 15% | 14% |
| Distance from nearest 20 words (OLD20) | 2.88 | 2.51 | 3.00 |

The ordinary-word column holds 22,051 WordNet common words (Zipf ≥ 2.5) that no company in the corpora uses. The middle column holds 2,248 names that are ordinary words, and the coined column holds 4,658 invented, blended or foreign names. In a model that holds length equal, each extra standard deviation of distance from other words multiplies the odds of being a brand by 7.5. Brand names are short, yet unlike any word.

## In law, a dictionary word is only as strong as its distance from your product

US courts sort marks on a five-step spectrum that comes from the 1976 case Abercrombie & Fitch v. Hunting World. The same word can sit on different steps for different products.

**Generic***Names the product itself, like "cell phone" for phones*Never protected

**Descriptive***Describes a feature, like "fast-acting"*Protected only after it gains a secondary meaning

**Suggestive***Hints and needs imagination, like Orange Crush for soda*Protectable from the start

**Arbitrary***A real word with an unrelated meaning, like Apple for computers*Protectable from the start

**Fanciful***An invented word, like Kodak*Strongest, but starts with no meaning

A dictionary word is brandable when its meaning is unrelated (arbitrary) or only hinted (suggestive). Coined names are the strongest legally, but they start empty, so marketing has to fill them. In an experiment, meaningful names were liked more at first, while meaningless ones gained faster with repeated exposure.

**A machine label for this axis exists.** The USPTO Trademark Case Files dataset covers 12.7 million filings from 1870 to 2024. It flags marks on the Supplemental Register (`supp_reg_in`) and marks with an acquired-distinctiveness claim under Section 2(f) (`acq_dist_in`). Both flags mean the office judged the mark descriptive, which turns "descriptive or distinctive" into a label a model can be trained on.

## What research predicts, and what 10,148 real names show

### What 16,350 real names are made of

CoinedDictionary wordCompoundTwo or more wordsOther: person's name, initials, digits

Startups and brand icons lean coined. Big listed companies lean multi-word and initials. Hover a block for its exact share.

### Published claims checked against the data

| Claim and source | Real names vs ordinary words | Verdict |
| --- | --- | --- |
| Plosive starts (p, b, t, d, k, g) are over-used in top brands. Vanden Bergh, Adler & Oliver 1987 | 33% of brand names start with a plosive, against 35% of words. With length held equal, the odds ratio is 1.10 (1.03-1.16). | Weak. Not more common in raw counts; slightly favoured with length held equal. |
| The "K effect": K is over-used as a first letter. Lowrey, Shrum & Dubitsky 2003; Pathak et al. 2020 | The letter K starts 4.3% of coined names, against 0.7% of words. The /k/ sound starts 9.9% of brand names, against 8.8% of words. | Holds for the spelling, barely for the sound. |
| Ending in a vowel reads warmer, and such names do better. Pogacar et al. 2021 | 45% of coined names end in a vowel sound, against 25% of words and 28% of English-like control strings. | Consistent. This is the strongest pattern in coined names. |
| Stress after the first syllable reads warmer. Pogacar et al. 2021 | Rarer in brand names (22% against 33%). Among YC startups it goes with lower odds of becoming inactive: OR 0.67 (0.51-0.88), p = 0.004. | Mixed. It is one nominal hit among 28 tests. |
| Sound repetition, as in Coca-Cola, raises liking when the name is heard. Argo, Popa & Smith 2010 | Repeated syllables are rare in both groups: 1.0% of coined names, against 0.7% of words. | Not visible in real single-word names. |
| Inward names, whose consonants move from lips to throat, are liked more. Topolinski et al. 2014, 2015 | 32% of brand names are inward, against 35% of words. 22% are outward, against 18%. | Not visible; slightly the opposite. |
| Easy-to-pronounce names do better. Alter & Oppenheimer 2006 | Coined names use less English-typical sound sequences than English-like control strings (d = -0.44). Pronounceability shows no link to YC survival. | Real names are not tuned for English fluency. |
| Short names signal growth and are worth more. Guzman & Stern 2015; Lindenthal 2014 | Brand names average 7.0 letters, against 7.5 for words. Renamed YC startups went from 1.22 to 1.12 words per name. | Consistent. |
| Back vowels convey big and heavy; front vowels convey small and light. Klink 2000; Yorkston & Menon 2004; Lowrey & Shrum 2007 | Brand names lean to back vowels: frontness +0.17, against +0.28 for words. The research is about fit to the product, and base rates cannot test fit. | Use it as a fit rule, not a base rate. |
| Firms named after their founders grow less. Guzman & Stern 2015; Belenzon, Chatterji & Daley 2017 | YC startups with a person's name: OR 1.77 (0.89-3.53) for becoming inactive, from only 38 firms. | Same direction, but too few firms to tell. |

## Which ordinary words become company names

Of 22,051 common English words, 8.7% appear as the one-word name of a company or brand in these corpora. Which ones become names is far from random.

### By positivity

### By concreteness

### By frequency

Bars show the share of words in each group that a company uses as its name. Positivity comes from Warriner et al. ratings, concreteness from Brysbaert et al. (both split into fifths), and frequency is wordfreq Zipf. Words used every minute (Zipf 5.5+) fall back, which suggests crowding.

### By meaning category: most and least used

Bars show the rate compared with the average word. The dashed line is 1× (same as average).

By part of speech, verbs run 1.34×, nouns 1.16×, adjectives 0.59× and adverbs 0.40× the average word. Once positivity and concreteness are held equal, part of speech adds nothing.

### All at once

| Feature (per SD unless yes/no) | Odds ratio | 95% CI |
| --- | --- | --- |

These are logistic-regression odds ratios on words that have all ratings (10,002 words, 1,221 of them used as names). Model B adds meaning category to these features and ranks words used as names above the rest with a 5-fold cross-validated AUC of 0.72.

## Coined names carry a letter fingerprint

I compared 4,658 coined and 2,841 compound names with ordinary words to see which first letters and endings they over-use. A bar of 1× means the same rate as ordinary words.

### First letters: most and least over-used

### Endings: vowel endings brands favour, and endings they avoid

Endings that real coined names over-use, such as -ora, -ata and -ya, also feed the generator's "stem + ending" strategy. Endings that brands avoid are the grammar of ordinary words: -ing, -ed, -ion, -ly.

### What Model A learned

Model A uses only spelling and sound features. It is not allowed to use pronounceability, so it cannot learn that "odd-looking means brand". It separates real coined and compound names from 9,227 English-like strings and 2,841 random two-word joins with an AUC of 0.77. A character n-gram model reaches 0.87, so some style is still uncaptured.

Bars show the coefficient per standard deviation: right pushes toward "brand", left away. "Brand-style ending" is the learned log-lift of the name's last two or three letters.

## Name type barely predicts whether a startup survives

The sample is 2,035 YC companies from the 2005–2019 batches, of which 32% are now inactive. Each row is a logistic regression with batch-year fixed effects and a control for renamed companies.

| Predictor | Becoming inactive, OR (95% CI) | Acquired or public, OR (95% CI) |
| --- | --- | --- |

**No result survives a multiple-testing correction.** One nominal hit, stress after the first syllable, matches the warmth research but needs replication. Within YC, the type of name is not what decides survival.

### When startups rename, they drop extra words

Former nameCurrent name

2,965 YC companies list a different former name. Two-or-more-word names fell from 16.5% to 10.3%, and dictionary-word names rose from 23.4% to 27.2%. Examples: Nou Data → Amiato · Pair → Couple · Cube → SlidePay · Your Ad Optimizer → Optilly/Installmonetizer · ZenPayroll → Gusto · Dealupa → Zipio · EveryArt → CleverDeck · makegameswithus → Make School · Zonks → Grouper · BackLift → Brace · Kyte → BarSense · AnyPerk → Fond · Popset → Loom · Wave → Sendwave.

## The programmatic way: generate, knock out, score, check

**Generate**

Real words come in two kinds: WordNet neighbours of your seeds (suggestive) and words from evocative categories (arbitrary). Then compounds, blends, a stem plus a brand ending, and a character model trained on real coined names.

**Knock out**

Removes offensive words in 7 languages, existing coined brands, unpronounceable letter or sound sequences, and names over 14 letters.

**Featurise**

Pronunciation comes from CMUdict, or g2p for unknown strings. About 30 features follow: length, stress, sounds, English phonotactics, OLD20, homophones, spelling ambiguity, and meaning in 10 other languages.

**Score**

A learned brand_fit is combined with the research rules below. With a brief, it also adds sound-symbolism fit and meaning.

**Check**

Look up domains through RDAP. Clear trademarks with your office (USPTO, IP India). Run a 5-minute radio test with real people.

| Component | Weight | What it measures | Basis |
| --- | --- | --- | --- |
| brand_fit | 0.30 | Learned likelihood that the string looks like a real brand name. Model A covers coined names and Model B covers dictionary words. | Trained on real names, cross-validated |
| pronounce | 0.20 | English sound-sequence probability, illegal clusters, unseen letter trigrams and odd word edges | Fluency research; Vitevitch & Luce phonotactics |
| spell | 0.15 | The radio test: spelling-ambiguity markers, and homophones of common words | Brand-name memory research |
| length | 0.15 | 4–7 letters and 2 syllables score best | Data (brands are shorter); domain prices |
| distinct | 0.15 | Distance from about 10,000 existing names, OLD20, and crowding of very common words | Trademark confusion logic; Yarkoni et al. 2008 |
| devices | 0.05 | Vowel ending, sound repetition, and stress after the first syllable | Pogacar et al. 2021; Argo et al. 2010 |
| fit (brief only) | 0.10 | Sound-symbolism match to the light-or-strong and sharp-or-round target you set | Klink 2000; Lowrey & Shrum 2007 |
| meaning (brief only) | 0.10 | Whether the name was built from your seed words | Kohli et al. 2005 |

### Does each part separate real names from look-alikes?

Bars show the AUC, where 0.5 means chance. The dashed line marks 0.5.

Real coined names against English-like strings

Words used as names against other words

**Only the learned brand_fit separates real names from look-alikes.** Pronounce, spell and distinct do not, because real names break these rules often. Treat them as quality filters that make a name easier to say, spell and own, not as predictors. Among the top 10% of composite scores, 71% are real names, against 38% of the whole pool. The composite's overall AUC is 0.67 for coined names and 0.72 for words.

Run it on your machine

```
pip install -r requirements.txt
python run_all.py
python generate.py --seeds tea leaf --feel light --top 40
python score.py lumora kodak zentrix
python check_domains.py out/candidates.csv --top 30 --tlds com in ai
```

The seed words above only illustrate the syntax. Use 2–4 words about what you are naming, and add `--shape round` or `--weights brand_fit=0.4` to steer.

## The brandable dictionary

These are the top 400 real words and the top 400 new names from the general run, with no brief and after knock-outs. Scores run from 0 to 100. Flags are things to check, not rejections. A real word that a company already uses is kept but flagged, because trademark rights depend on the product class.

[ ] Hide flagged

Full lists: out/brandable_words.csv and out/brandable_coined.csv in the code bundle.

## Datasets: used here, and worth adding

| Dataset | Size | What it gives | Status |
| --- | --- | --- | --- |
| [Y Combinator directory (yc-oss)](https://github.com/yc-oss/api) | 6,417 companies | Names, batch, status and former names | Used |
| [Simple Icons](https://github.com/simple-icons/simple-icons) | 3,477 brands | Recognisable product and brand names | Used |
| [S&P 500](https://github.com/datasets/s-and-p-500-companies), [Fortune 500 (2019)](https://github.com/cmusam/fortune500), [US exchange listings](https://github.com/rreichel3/US-Stock-Symbols) | 6,456 rows | Large and listed company names | Used |
| [WordNet](https://wordnet.princeton.edu/), [wordfreq](https://github.com/rspeer/wordfreq), [CMUdict](https://github.com/cmusphinx/cmudict) + [g2p_en](https://github.com/Kyubyong/g2p) | 57,907 common words | Dictionary membership, part of speech, meaning category, frequency in 40+ languages, pronunciations | Used |
| [Word ratings](https://github.com/bodowinter/iconicity_ratings): concreteness (Brysbaert), age of acquisition (Kuperman), iconicity (Winter), humour (Engelthaler & Hills); [valence and arousal (Warriner)](https://github.com/JULIELab/XANEW) | 5k–40k words each | Psycholinguistic predictors of which words become names | Used |
| [US Census surnames](https://github.com/fivethirtyeight/data/tree/master/most-common-name), [SSA baby names](https://github.com/hadley/data-baby-names), [LDNOOBW lists](https://github.com/LDNOOBW/List-of-Dirty-Naughty-Obscene-and-Otherwise-Bad-Words) | 7 languages for the offensive-word lists | Person-name check and offensive-word knock-outs | Used |
| [USPTO Trademark Case Files](https://www.uspto.gov/ip-policy/economic-research/research-datasets/trademark-case-files-dataset) | 12.7M filings | Descriptive-versus-distinctive labels (2(f), Supplemental Register) and registration outcomes | Add next |
| [Tranco top sites](https://tranco-list.eu/) | 1M domains | Names of the most-visited websites, as a success class | Add |
| ICANN CZDS .com zone file (czds.icann.org) | Every registered .com | A baseline of names people actually bought | Add (free, needs approval) |
| Domain sales: NameBio, DNJournal | Hundreds of thousands | Price as a market outcome for a name | Add (check licence) |
| UK Companies House, India MCA company master (data.gov.in) | Millions | Company names with dissolution dates, for survival models | Add |
| English Lexicon Project; Glasgow Norms | 40k words and nonwords; 5.5k words | Fluency (reaction times), plus size and gender ratings for sound-symbolism labels | Add |
| Your own rating study (Prolific or similar) | 100+ target users | The only causal test: recall, liking and spelling-from-audio | Run before launch |

## What this can't tell you yet

- **Causality.** Every pattern here shows what namers chose, not what works. Only experiments or outcome data can show what works, and the YC outcome tests were mostly null.
- **Corpus bias.** Tech and US-listed names dominate. Consumer packaged goods, Indian brands and brands from non-English markets are thin.
- **Pronunciations.** 68% of brand names were pronounced by the g2p model rather than taken from a dictionary, so odd spellings may be mis-pronounced.
- **Name types are rule-based.** A surname that is also a word, such as Ford, counts as a dictionary word, and Google counts as one because WordNet lists it.
- **No trademark search.** The distinct score only compares against about 10,000 known names, so clear a shortlist with a trademark office or an attorney.
- **Domain check not run here.** check_domains.py uses public RDAP and runs on your own machine. A missing record means a name is likely available, not certainly.

## Sources

1. [Klink 2000, Creating brand names with meaning: the use of sound symbolism. Marketing Letters](https://link.springer.com/article/10.1023/A%3A1008184423824)
2. [Yorkston & Menon 2004, A sound idea. Journal of Consumer Research](https://linguist62n.stanford.edu/yorkston.pdf)
3. [Lowrey & Shrum 2007, Phonetic symbolism and brand name preference. JCR](https://ideas.repec.org/a/oup/jconrs/v34y2007i3p406-414.html)
4. [Shrum et al. 2012, Sound symbolism effects across languages. IJRM](https://ideas.repec.org/a/eee/ijrema/v29y2012i3p275-279.html)
5. [Pogacar et al. 2021, Is Nestlé a lady? The feminine brand name advantage. Journal of Marketing](https://journals.sagepub.com/doi/10.1177/0022242921993060)
6. [Pogacar et al. 2015, Sound patterns in top brand names. Marketing Letters](https://doi.org/10.1007/s11002-014-9288-z)
7. [Argo, Popa & Smith 2010, The sound of brands. Journal of Marketing](https://econbiz.de/Record/the-sound-of-brands-argo-jennifer/10014157751)
8. [Topolinski et al. 2014, Oral approach-avoidance. JPSP](https://repub.eur.nl/pub/69550) and [2015, A novel articulation effect for brand names](https://doaj.org/article/7b2bedf466974c5bb0656f516b32bc44)
9. [Alter & Oppenheimer 2006, Processing fluency and stock prices. PNAS (Princeton summary)](https://www.princeton.edu/news/2006/05/29/study-stock-performance-tied-ease-pronouncing-companys-name)
10. [Kohli & LaBahn, on the naming process (summarises Vanden Bergh et al. 1987)](https://www.researchgate.net/profile/Chiranjeev_Kohli/publication/228542871_Observations_Creating_effective_brand_names_A_study_of_the_naming_process/links/00b7d52a20054e2ca0000000.pdf)
11. [Lowrey, Shrum & Dubitsky 2003, Brand-name linguistic characteristics and memory. Journal of Advertising](https://katalog.lib.cas.cz/KNAV/EdsRecord/edsjsr,edsjsr.10.2307.4622164)
12. [Pathak et al. 2020, Initial phonemes of popular brand names (the K effect). Journal of Brand Management](https://www.psy.ox.ac.uk/publication/1081184)
13. [Lerman & Garbarino 2002, Recall and recognition of word and nonword brand names](https://www.bohrium.com/paper-details/recall-and-recognition-of-brand-names-a-comparison-of-word-and-nonword-name-types/812456365703299073-7792)
14. [Kohli, Harich & Leuthesser 2005, Evaluation of new brand names. Journal of Business Research](https://www.infona.pl/resource/bwmeta1.element.elsevier-94f6a995-c500-31f3-887c-fb9057468394)
15. [Guzman & Stern 2015, Where is Silicon Valley? Science](https://reap.mit.edu/assets/Guzman-Stern-Science-Where-is-Silicon-Valley-INTEGRATED.pdf)
16. [Belenzon, Chatterji & Daley, on eponymous firms (NBER)](https://www.nber.org/papers/w24901.pdf)
17. [Lindenthal, domain name value and demand (Cambridge)](https://www.cam.ac.uk/research/news/overcrowded-internet-domain-space-is-stifling-demand-suggesting-a-future-not-com-boom)
18. [Abercrombie classification (Cornell LII)](https://www.law.cornell.edu/wex/abercrombie_classification)
19. [USPTO Trademark Case Files variable tables](https://www.uspto.gov/sites/default/files/documents/vartable_2017.pdf)
20. [Vitevitch & Luce 2004, Phonotactic probability calculator](https://pmc.ncbi.nlm.nih.gov/articles/PMC2553700)
21. [OLD20 (Yarkoni, Balota & Yap 2008), as used in later work](https://pmc.ncbi.nlm.nih.gov/articles/PMC3431195)
22. [Keuleers & Brysbaert 2010, Wuggy pseudoword generator](https://research.tilburguniversity.edu/en/publications/wuggy-a-multilingual-pseudoword-generator/)
23. [Özbal & Strapparava 2012, Automation of creative naming. ACL](https://aclanthology.org/P12-1074/)
24. [Brysbaert, Warriner & Kuperman 2014, Concreteness ratings](https://experts.mcmaster.ca/scholarly-works/57343)
25. [Motoki et al., Connotative meanings of sound symbolism in brand names](https://discovery.dundee.ac.uk/ws/files/75726010/Paper_Conceptual_Framework.pdf)
26. [Mitsubishi Pajero sold as Montero (Gear Patrol)](https://www.gearpatrol.com/cars/mitsubishi-confirms-montero-pajero-return/)

This page was generated by make_report.py from the pipeline's result files. Rerun the pipeline and the script to refresh every number.