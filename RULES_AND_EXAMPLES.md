# Rules, with examples from the stored names

Each rule shows names from the stored data that have the feature. **An example does not show that the feature made a name succeed.**

Listed brands come from the curated name lists, most widely listed first, with an Indian one where found. Their sounds come from the CMU dictionary (American English). Candidates are the study's new names; pronunciations of invented ones are machine guesses.

B rules are findings of this study. S, F, M and L rules are from published work, described in [research/BRANDABILITY_RULES.md](research/BRANDABILITY_RULES.md). The cut-offs used to match names are this project's choices, not published values.

## Found in this study

### B1. Brand names use less ordinary letter sequences than English words (AUC 0.78; 0.50 is guessing)
*Evidence: Tested in this study*

- **Candidates scoring most brand-like:** finumet, sonetil, cervix, palabus, stredigi, bulantab
- **Candidates scoring most word-like:** hissing, ranting, gassing, surging, hitting, beating

### B2. US brand names end in a, o or i (d=0.36) and use rare letters (d=0.41) more than English words
*Evidence: Tested; differs by language*

- **Ends a, o, i: listed US brands:** davita, crayola, funko, pepsi, aquafina, chata
- **Rare letters: listed US brands:** clorox, qualcomm, davita, sandisk, zoetis, ametek

### B3. Some letter pairs are much more common in brand names
*Evidence: Tested in this study (^ is the start, $ the end)*

- **a$: 12.0% of brands, 4.8% of words:** cipla, agora, nova, puma, aqua
- **o$: 7.9% of brands, 2.6% of words:** isro, lenovo, wipro, argo, bento
- **x$: 3.1% of brands, 0.5% of words:** amartex, phoenix, netflix, alex, clorox
- **i$: 4.8% of brands, 1.7% of words:** bisleri, maxi, audi, bianchi, mitsubishi
- **k$: 3.4% of brands, 1.5% of words:** zoracook, blink, block, autodesk, brunswick
- **ko: 1.5% of brands, 0.3% of words:** celkon, dakota, koala, kodak, nikon

### B4. Thing words become brands more often (1.42x); adjectives less (0.65x)
*Evidence: Tested in this study*

- **Object words used by companies:** china, box, mine, station, trump, block
- **Adjectives used by companies:** open, general, united, black

### B5. Pleasant words are chosen by more trademark owners (+53% per step of one standard deviation)
*Evidence: Tested in this study; association only*

- **Most chosen words (US):** sidewinder, sentinel, eclipse, millennium, titan, guardian, revolution, pinnacle

### B6. US renewal differs a little by name type: one dictionary word 39%, one invented word 34%, phrases 29%
*Evidence: Tested; after adjustment the gaps are small*

- **One dictionary word: listed brands:** lotus, marathon, max, nova
- **One invented word: listed brands:** havells, itc, ktm, starbucks

These are examples of each type, not marks known to have been renewed. After adjustment, one invented word renews slightly more often than one dictionary word.

### B7. Text that is filed or listed less often is less crowded
*Evidence: Tested (renewal effect small)*

- **No identical US or Canada filing: candidates:** sealant, videlit, omprode, sonetil, flanta, stimet
- **Filed many times: candidates:** fusion, genesis, apex, impact, halo, sentinel

## Sound

### S1. Front vowels suggest small, light, fast; back vowels big, heavy, strong
*Evidence: Moderate*

- **Front: listed brands:** algorithms, intel, caterpillar, maxi, nvidia
- **Front: candidates:** kradek, privis, fintenta, intecta
- **Back: listed brands:** microsoft, walmart, vodafone, argo, concord
- **Back: candidates:** postro, cogrol, carmare, cortisone

### S2. Voiced consonants sound strong or harsh; voiceless sound mild
*Evidence: Moderate*

- **Voiced: listed brands:** godrej, indigo, jumbo, nvidia, vivo
- **Voiced: candidates:** vermend, bromide, drivel, boredom
- **Voiceless: listed brands:** tesla, microsoft, smart, titan, cactus
- **Voiceless: candidates:** clanta, sustel, prelark, finumet

### S3. Fricatives sound smaller, faster and softer than stops
*Evidence: Weak*

- **Fricative: listed brands:** hermes, samsung, siemens, southern, sunrise
- **Fricative: candidates:** finsang, fiviver, finsen, vivelven
- **Stop: listed brands:** target, caterpillar, continental, concord, patagonia
- **Stop: candidates:** tectre, kradek, intecta, coterd

### S4. Round or spiky sound should match the product shape
*Evidence: Moderate as perception, weak for brands*

- **Round: listed brands:** jumbo, rainbow, vodafone, admiral, ball
- **Round: candidates:** vermend, mensema, soluble, bromide
- **Spiky: listed brands:** cactus, cartier, capri, epic, express
- **Spiky: candidates:** tectre, privis, stitra, ticti

### S5. A consonant or rhyme repeated aloud raises liking
*Evidence: Moderate*

- **Repeated onset: listed brands:** titan, continental, samsung, vivo, adidas
- **Repeated onset: candidates:** stanta, stinta, mensema, fintenta

Only repeated syllable onsets are checked here, not rhyme.

### S6. Feminine form (2+ syllables, later stress, vowel ending) raises warmth
*Evidence: Moderate*

- **Matches all three: listed brands:** ferrari, diana, accenture, adobe, apache
- **Matches all three: candidates:** femanta, retrara, calastra, fiviver

Weaker for practical or male-targeted products. Conflicts with F2 (short).

### S7. Consonant onset and vowel ending raise liking
*Evidence: Weak (pseudowords)*

- **Both: listed brands:** godrej, metro, delta, nike, tesla
- **Both: candidates:** clanta, postro, bantro, stanta

### S8. A nasal ending sounds masculine and less warm
*Evidence: Weak*

- **Ends in M, N or NG: listed brands:** orion, amazon, blackstone, elan, marathon
- **Ends in M, N or NG: candidates:** bitumen, frion, flogeon, kualken

### S9. An initial plosive helps memory of unfamiliar brands
*Evidence: Weak, small*

- **Starts with a stop: listed brands:** delta, target, blackstone, bosch, diana
- **Starts with a stop: candidates:** prelark, bantro, testro, cogrol

A study of 480 brands found no overall effect.

## Spelling and fluency

### F1. Easy to pronounce: more liking and trust
*Evidence: Strong in lab*

- **Familiar sound pattern, rated easy: candidates:** sustel, sealant, stinta, omprode, testro
- **Unusual start or end cluster (check aloud): candidates:** none: no stored name has this

A proxy. Confirm with three or more readers.

### F2. Short (at most 7 letters and 3 syllables): more warmth and trust, not memory
*Evidence: Moderate*

- **Short: listed brands:** arvind, metro, apple, nike, everest
- **Long: listed brands:** blackberrys, arcelormittal, progressive, blockbuster, astrazeneca

### F3. Familiar words are liked more; the memory effect depends on the task
*Evidence: Weak*

- **Common word (Zipf above 4.5): listed brands:** apple, smart, amazon, man, max
- **Invented or unseen (Zipf 0): listed brands:** cyient, unipro, yesway, aptiv, arcor

### F4. Respelled words reduce support for unfamiliar brands
*Evidence: Moderate*

- **Respelled: listed brands (nearest word):** klass (class), dealz (deals), kastle (castle), kross (cross), krystal (crystal), lynk (link)

Found by one spelling change, so some are coincidences or other languages.

### F5. Unusual spelling helps memory
*Evidence: Weak*

- **Respelled: listed brands (nearest word):** quik (quick), ryde (ride), tryp (trip), clik (click), fokus (focus)

Trade-off with F4: the same feature can cost liking and add memory.

### F6. Blended names are remembered less well
*Evidence: Weak*

- **Blends among listed brands (tagged by hand):** groupon (group + coupon), pinterest (pin + interest), microsoft (microcomputer + software), intel (integrated + electronics), netflix (internet + flicks), fedex (federal + express)

The stored data has no blend tag, so these origins are hand-written from general knowledge. Famous blends show the effect is small or can be overcome.

### F7. Distinctive form (few look-alikes, rare letters) helps recognition
*Evidence: Weak*

- **Rare letters j q x z k v: listed brands:** kirloskar, jazz, volkswagen, vox, aviva
- **Few look-alike words: candidates:** videlit, stredigi, bulantab, clicopt, metikil

### F8. Concrete, imageable words aid memory
*Evidence: Weak to moderate*

- **Concreteness 4.5 or more: listed brands:** man, penny, puma, rainbow, sunrise
- **Abstract (2 or less): listed brands:** progressive, pure, true, aspire, best

Invented names have no rating.

## Meaning

### M1. A name that suggests a benefit is recalled and liked early on
*Evidence: Moderate*

- **Suggestive, my judgement: listed brands:** paytm (pay), spicejet (flying), easemytrip (easy travel), lenskart (lens shopping), razorpay (payments), netflix (films online), facebook (faces, directory)

### M2. Do not tie the name to one narrow benefit
*Evidence: Weak*

- **Open meaning, my judgement:** apple (not about computers), amazon (not about books), titan (not about watches), orion (open)
- **Narrow, my judgement:** lenskart (lenses), spicejet (flights), toolsvilla (tools), autozone (car parts)

### M3. Neutral-to-positive words
*Evidence: Weak (imitation data)*

- **Rated 7 or more of 9: dictionary words used by companies:** party, hope, million, couple, star, wish
- **Rated 4 or less: dictionary words used by companies:** bill, attack, battle, surgery

### M4. Name type does not predict survival
*Evidence: Moderate null*

- **Invented: listed brands:** cipla, intel, walmart, lenovo
- **Dictionary: listed brands:** agora, elan, indigo, lotus
- **Compound: listed brands:** razorpay, everest, allstate, autozone
- **Person name: listed brands:** emami, ferrari, merck, orion

### M5. Check the meaning in every target language
*Evidence: Weak (advice)*

- **Flagged by the stored screen: candidates:** cervix (rated below neutral in pleasantness | body, state or feeling word), stupor (body, state or feeling word), bromide (rated below neutral in pleasantness), venter (body, state or feeling word), chattel (contains the string "chatte" (check))

A flag means look it up. It is not a verdict.

## Legal screens

### L1. A generic word for the goods cannot be registered
*Evidence: Strong*

- **Would fail IF sold as that thing:** coffee, bank, foods, software

Depends on the product.

### L2. Descriptive, place and praising words are weak
*Evidence: Strong*

- **Praise or description: listed brands:** best, ultra, super, smart, premier, royal
- **Place names: listed brands:** india, bombay, canada, pacific, everest

### L3. Invented or unrelated words are strongest
*Evidence: Strong*

- **Invented: listed brands:** kodak, xerox, wipro, sony, exxon, accenture
- **Real word unrelated to the goods: listed brands:** apple, puma, orion, indigo, lotus

### L4. Avoid crowded words and surnames
*Evidence: Strong*

- **Very common words: listed brands:** post, ball, club, level, match
- **Surnames or person names: listed brands:** emami, apa, merck, abb, bosch

### L5. No confusing look-alike or sound-alike
*Evidence: Strong*

- **Too close: candidate (nearest listed name):** clanta (anta), sustel (suse), postro (aposto), stanta (astana), stinta (stilta), testro (tesoro), flanta (anta), stimet (sitime)

Also search the official registers.

### L6. No deity, religious, emblem or official names (India)
*Evidence: Strong*

- **Would need review: listed brands:** shiva

A short hand-made list; a real check needs the official one.

## Not established

Looked for and not established by this study: Indian regional patterns, religion, accent, and which names people prefer or remember. No examples are given for those, because there is no finding to illustrate.
