# Brandability rules reward fit, not magic

No published rule makes a name brandable in general, and no validated composite score turned up in this research. The firmest rules are legal (avoid generic and descriptive words, avoid confusing similarity) and perceptual (names that are easy to say earn more first-impression liking and trust). Sound symbolism works as a matching rule: it helps when a name's sounds suit the attribute you want to signal. Memorability often pulls against likeability, so a checker needs separate scores for liking, memory, meaning fit and legal risk. The rules below carry IDs and checks for matching against stored names, but their numeric thresholds are proposals for this project, not published cut-offs. Most academic sources were read as abstracts or search summaries, and the strength grades are a judgement, not a formal appraisal.

## How to read the rules

**Strong** means law, statute, large registry data or repeated controlled experiments. **Moderate** means several experiments or a large correlational study with boundary conditions. **Weak** means one study, pseudoword or non-brand evidence, or imitation data. Grades apply only to the outcome listed.

Checks use CMUdict-style ARPABET with stress digits (the stored `phones` column). A vowel is any phone ending in 0, 1 or 2, and syllables equal the vowel count. FRONT = IY IH EY EH AE. BACK = UW UH OW AO AA. STOPS = P T K B D G. FRICATIVES = F V TH DH S Z SH ZH HH. VOICED_OBS = B D G V DH Z ZH JH. VOICELESS_OBS = P T K F TH S SH CH. Strip stress digits before matching vowel sets. Pronunciations of coined names are machine guesses, so their sound checks inherit those errors. CMUdict is American English, so vowel and stress results can misread Indian English.

## Sound rules match meaning rather than make names better

The best-supported sound effect is vowel fit. **People preferred front-vowel names for a convertible and a knife, and back-vowel names for an SUV and a hammer** ([Lowrey & Shrum 2007](https://uploads.strikinglycdn.com/files/55a920cc-934e-4933-b75f-2fa2386a1fb6/Lowrey%20Shrum%202007%20JCR%20Phonetic.pdf?id=101104)), and the preference held across French, Spanish and Chinese bilinguals ([Shrum et al. 2012](https://consensus.app/papers/details/w:5df68826-9763-4cfd-9353-99ec8517da7e/?utm_source=claude_code)). Voiced consonants read as harsher than voiceless ones ([Pathak et al. 2020](https://consensus.app/papers/details/w:8537f123-dd9d-4ef9-9ef2-039aaeef1f05/?utm_source=claude_code)). Letter shape is a real confound: changing the visuals reversed a sound effect in one study ([Doyle et al. 2011](https://consensus.app/papers/details/w:ba1427e6-b89c-4faf-9d6f-482891c371b8/?utm_source=claude_code)).

| ID | Rule (outcome) | Strength | Check |
|---|---|---|---|
| S1 | Front vowels suggest small, light, fast; back vowels big, heavy, strong (attribute fit) | Moderate | front_share = FRONT/(FRONT+BACK). Front if >0.5, back if <0.5, else neutral. Report the primary-stress vowel too. N/A if no FRONT or BACK vowel |
| S2 | Voiced obstruents sound harsh, strong; voiceless sound mild (attribute fit) | Moderate | voiced_share = VOICED_OBS/(VOICED_OBS+VOICELESS_OBS). Harsh if >0.5, mild if <0.5 |
| S3 | Fricatives sound smaller, faster, softer than stops (attribute fit) | Weak (original not read) | Compare fricative count with stop count |
| S4 | Round versus angular sound ("bouba/kiki") (shape fit) | Moderate as perception, weak for brands | round = count(UW UH OW AO B D G M N L); spiky = count(P T K IY IH). Larger wins (heuristic composite) |
| S5 | Repetition heard aloud raises liking and choice | Moderate | Pass if a consonant phone repeats at two syllable onsets, two syllables share a stressed vowel plus following phones, or adjacent syllables differ by at most one phone |
| S6 | Feminine-form names raise warmth and attitudes; weaker for utilitarian or male-targeted products | Moderate | Score +1 for 2+ syllables, +1 for primary stress after syllable 1, +1 for vowel ending, -1 for stop ending |
| S7 | Consonant onset and vowel ending raise liking | Weak (pseudowords) | First phone is a consonant; last letter is a, e, i, o or u (score each separately) |
| S8 | Nasal endings sound masculine and lower warmth | Weak | Last phone is M, N or NG |
| S9 | Initial plosive aids memory of unfamiliar brands | Weak, small | First phone is in STOPS |

The evidence behind S5 to S8 has clear limits. Repetition needs the name spoken aloud and backfires when the form feels unnatural ([Argo et al. 2010](https://consensus.app/papers/details/w:2d572807-7769-46c1-aaf8-691eebe9d9a7/?utm_source=claude_code)). Feminine-form names performed better across six studies ([Pogacar et al. 2021](https://consensus.app/papers/details/w:81343b86-553e-4555-89c3-6c2e4a71bfca/?utm_source=claude_code)); the S6 score is a simplified proxy for their cues. S7 and S8 come from pseudoword and pronunciation studies ([Maschmann et al. 2024](https://consensus.app/papers/details/w:fddddcd5-c021-4b1d-af00-6d085802ab91/?utm_source=claude_code), [nasal-coda study](https://www.emerald.com/jpbm/article-abstract/doi/10.1108/JPBM-12-2024-5637/1361512/Nasal-codas-reduce-brand-warmth-and-preference-a?redirectedFrom=fulltext)). S3 rests on secondary summaries ([Oxford review](https://ora.ox.ac.uk/objects/uuid:39ccf1b1-1b79-497f-944c-a7e3f815ecbc/files/rpn89d721s)), and S4 on shape matching across 25 languages ([Cwiek et al. 2021](https://consensus.app/papers/details/w:16b79b5c-349d-41d9-8f79-905551b2a929/?utm_source=claude_code)). S9 is the popular "start with K" advice in its defensible form: a study of 480 brands found **no overall plosive effect**, only a small one for less familiar brands ([Lowrey et al. 2003](https://uploads.strikinglycdn.com/files/55a920cc-934e-4933-b75f-2fa2386a1fb6/Lowrey%20et%20al%202003%20JA%20Phonetic.pdf?id=101109)).

## Easy names win trust, unusual names sometimes win memory

Pronounceability is the best-replicated fluency effect. **Six experiments with 1,183 people found it raised liking and trust regardless of mood** ([Löffler et al. 2024](https://consensus.app/papers/details/w:2f4ceac5-f80e-46d1-bc8a-ef0b9b90529b/?utm_source=claude_code)). Short names also help: research covering 7,775 real brands links them to warmth and brand equity, but not to better memorability ([Mahmood et al. 2026](https://consensus.app/papers/details/w:fced7bfb-2f0a-4904-83ee-31490e270c74/?utm_source=claude_code)). A readable policy brief on invented names found recognition improved with length ([Zee et al. 2026](https://smit.research.vub.be/en/policy-brief-94-rightsizing-brand-names-the-effects-of-brand-name-length-on-brand-name-attitude-and)).

| ID | Rule (outcome) | Strength | Check |
|---|---|---|---|
| F1 | Easy to pronounce (liking, trust) | Strong in lab | Proposal: all onset and coda clusters occur in CMUdict, and one agreed pronunciation exists. Confirm with 3+ readers |
| F2 | Short (warmth, trust; not memory) | Moderate | Store letters, syllables, phonemes. Proposal for "short": at most 7 letters and 3 syllables |
| F3 | Familiar word (liking; memory depends on the task) | Weak | Zipf of whole name: 0 coined, <3 rare, 3-4.5 mid, >4.5 common |
| F4 | Respelled words lower support for unfamiliar brands | Moderate | Not a dictionary word but sounds like one with Zipf >=3.5. Edit distance 1 = minor, 2+ = severe |
| F5 | Unusual spelling aids memory | Weak | F4 match, or a letter pattern unseen in a reference lexicon |
| F6 | Blended names hurt memory | Weak | Name is tagged as a blend of two overlapping or clipped words |
| F7 | Distinctive form (few look-alikes, rare letters) aids recognition | Weak (ordinary words) | OLD20 (mean edit distance to 20 nearest words) in the top quartile, or contains j, q, x, z, k, v |
| F8 | Concrete, imageable words aid memory | Weak to moderate | Concreteness >=4 of 5; coined names get "no rating", not zero |

F4 and F5 are a genuine trade-off. Unconventional spellings read as a persuasion attempt and reduced support across eight studies ([Costello et al. 2023](https://consensus.app/papers/details/w:f8967fe7-38d6-434e-be51-2178806df3de/?utm_source=claude_code)), although minor misspellings can match correct ones ([Smith et al. 2025](https://consensus.app/papers/details/w:186513ec-88e9-46ea-be86-b043c199df27/?utm_source=claude_code)). The same 2003 brand study that deflated plosives found **unusual spelling helped memory (beta .16) and blending hurt it (beta -.14)** ([Lowrey et al. 2003](https://uploads.strikinglycdn.com/files/55a920cc-934e-4933-b75f-2fa2386a1fb6/Lowrey%20et%20al%202003%20JA%20Phonetic.pdf?id=101109)). F7 draws on word-memory experiments on rare letters ([Malmberg et al. 2002](https://consensus.app/papers/details/w:1fedcb3b-2ff4-432e-b600-9a83d90fb192/?utm_source=claude_code)) and fewer neighbours ([Justi et al. 2017](https://consensus.app/papers/details/w:74320c3e-a423-41ca-9194-8a3ada2d5cf7/?utm_source=claude_code)). F8 rests on older brand evidence ([Robertson 1987](https://zendy.io/title/10.1002/mar.4220040103)).

## Suggestive meaning helps, and name type does not predict survival

A benefit-suggesting name improves recall of the matching claim and **hurts recall of a later, unrelated one** ([Keller et al. 1998](https://consensus.app/papers/details/w:7c6d2e56-6008-49f5-9d38-2298c017a661/?utm_source=claude_code)). Descriptive and suggestive names were also liked and recalled more than arbitrary or coined ones ([Kohli et al. 2000](https://consensus.app/papers/details/w:723f2c82-9739-4467-a64f-4a7f00c98e7b/?utm_source=claude_code)). Established non-word brands such as KIA beat real-word brands in free recall ([Coane et al. 2015](https://consensus.app/papers/details/w:f4827c69-39c8-48fe-8ea4-ef1665f2abe4/?utm_source=claude_code)), but prior familiarity confounds that result.

| ID | Rule (outcome) | Strength | Check |
|---|---|---|---|
| M1 | Suggest a benefit (early recall, liking) | Moderate | Name or root relates to a stated benefit without naming the product; needs a human label |
| M2 | Do not lock the name to one narrow benefit (flexibility) | Weak | Parts match only one sector word list |
| M3 | Neutral-to-positive words | Weak (imitation data) | Valence of name or parts >=4 on the 1-9 Warriner scale; no extra credit above 5.5 |
| M4 | Name type is not a survival predictor | Moderate null | Label coined, dictionary, compound, multiword or person; apply no survival bonus |
| M5 | Check meaning in target languages | Weak (advice, little experiment) | Phonetic and exact match against offensive or vulgar terms, including Hindi; native-speaker review |

In the project's stored YC analysis of 1,989 companies, **no name type differed significantly from coined names in adjusted inactivity** (dictionary odds ratio 1.13, compound 1.21; `legacy/brandkit/results/yc_outcomes.csv`). The stored valence, concreteness and frequency results measure which dictionary words real brands adopted, not which names succeeded (`legacy/brandkit/results/dictword_logit.csv`). Outside evidence on eponymous names conflicts across outcomes: lower acquisition odds in US startups ([Guzman & Stern](https://www.nber.org/papers/w20954)) but higher profitability in small European firms ([Belenzon et al. summary](https://www.fuqua.duke.edu/duke-fuqua-insights/chatterji-eponymy)).

## Legal distinctiveness is the hard filter

The USPTO treats **fanciful, arbitrary and suggestive marks as strong, descriptive marks as weak, and generic terms as unregistrable** ([USPTO](https://www.uspto.gov/trademarks/basics/strong-trademarks)). Good words are scarce: 997 of the 1,000 most frequent English words appear in active US registrations ([Beebe & Fromer summary](https://law.nyu.edu/news/ideas/Barton-Beebe-Jeanne-Fromer-running-out-of-trademarks)). India's draft manual also rejects laudatory words, treats common surnames as non-distinctive and bars religiously offensive or legally protected names ([IP India draft, 2015 copy](https://www.jetro.go.jp/ext_images/world/asia/in/ip/pdf/manual_of_trade_marks_201503_en.pdf)). Indian courts weigh phonetic similarity even where spellings differ ([Cadila commentary](https://www.mondaq.com/india/trademark/1113710/how-much-do-phonetic-similarities-matter-in-trademark-disputes)).

| ID | Rule | Strength | Check |
|---|---|---|---|
| L1 | No generic term for the goods | Strong | Fail if name equals the category noun or a synonym |
| L2 | No descriptive, place or laudatory words | Strong | Flag sector descriptors, place names, good, best, ultra, perfect, quality |
| L3 | Prefer invented or arbitrary words | Strong | Not a dictionary word, or a dictionary word unrelated to the category |
| L4 | Avoid crowded words and surnames | Strong | Flag common words (proposal: Zipf >=4) and surname-list matches |
| L5 | No confusing look-alike or sound-alike | Strong | Proposal: flag stored `nearest_brand_sim` >=80 or an identical phonetic key; then search registers by class and country |
| L6 | No deity, religious, emblem or official names (India) | Strong | Blocklist match |

Every L check is a screen, not clearance. L1 to L3 depend on the goods, so a string alone cannot pass them.

## Conclusion

The practical design is a filter followed by a profile. L1, L2, L5, L6 and F1 can reject or flag a name. Everything else should report a feature against a stated goal, such as "small and fast", "trusted at first sight" or "remembered later". Adding the scores together would double-count and cancel: S6 rewards more syllables while F2 rewards fewer, and F5 rewards the respelling that F4 penalises.

For example matching, the stored `outputs/ranked_pool.csv` already has fields for phonemes, syllables, letters, frequency, OLD20, dictionary status, concreteness, valence and nearest brand. S1 to S9, F2, F3, F7 and F8 can run on those fields. F1, F4, F5, F6 and L6 need extra lexicons or tags. M1, M5 and the category-dependent L checks need a stated product category and human review, and the stored trademark status is unchecked. A matched example shows that a name has the feature, not that the feature made it succeed. No "under three syllables" ceiling has support, and nothing here replaces testing recall and pronunciation with the intended Indian or international audience.
