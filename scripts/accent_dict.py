"""Accent- and dialect-aware English dictionary from the local Wiktionary (kaikki) English extract (CC BY-SA). Read-only input.
Args: KAIKKI_JSONL OUT_DIR. Outputs: accent_pronunciations.parquet (word, accent_tag, ipa), dialect_words.parquet (word, region, via, pos, gloss),
spelling_variants.parquet (word, variant_of, region tags)."""
import sys, json, os, re, pandas as pd
SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
REG = re.compile(r'(US|UK|British|American|Australia|Canad|Ireland|Irish|Scot|Wales|Welsh|New[ -]Zealand|South[ -]Africa|India|Singapore|Hong[ -]Kong|Malaysia|Philippin|Nigeria|Jamaica|Caribbean|Pakistan|Kenya|Cockney|Received|General|Northern|Southern|Midlands|Yorkshire|Geordie|Liverpool|Estuary|Hiberno|Newfoundland|Appalachia|African-American|Texas|Boston|New York|Aus)', re.I)
pr, dw, sv = [], [], []
n = 0
with open(SRC, encoding='utf-8') as f:
    for ln in f:
        e = json.loads(ln); w = e.get('word')
        if not w or ' ' in w or not w.isalpha(): continue
        n += 1
        for s in e.get('sounds', []):
            ipa = s.get('ipa')
            if ipa: 
                for t in (s.get('tags') or ['untagged']): pr.append((w, t, ipa))
        pos = e.get('pos')
        for s in e.get('senses', []):
            tags = [t for t in (s.get('tags') or []) + [c if isinstance(c, str) else c.get('name', '') for c in (s.get('categories') or [])] if REG.search(str(t))]
            if tags:
                gl = (s.get('glosses') or [''])[0][:100]
                for t in tags[:4]: dw.append((w, t, pos, gl))
            if s.get('alt_of') or s.get('form_of'):
                of = (s.get('alt_of') or s.get('form_of'))[0].get('word')
                rg = [t for t in (s.get('tags') or []) if REG.search(t)]
                if rg and of: sv.append((w, of, ';'.join(rg)))
pd.DataFrame(pr, columns=['word', 'accent_tag', 'ipa']).drop_duplicates().to_parquet(f'{OUT}/accent_pronunciations.parquet', index=False)
pd.DataFrame(dw, columns=['word', 'region_tag', 'pos', 'gloss']).drop_duplicates().to_parquet(f'{OUT}/dialect_words.parquet', index=False)
pd.DataFrame(sv, columns=['word', 'variant_of', 'region_tags']).drop_duplicates().to_parquet(f'{OUT}/spelling_variants.parquet', index=False)
print('entries', n, 'pron rows', len(pr), 'dialect rows', len(dw), 'spelling variants', len(sv))
