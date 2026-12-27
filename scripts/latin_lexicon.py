"""Large Latin-script lexicons from Wiktionary extracts (kaikki.org, CC BY-SA). Streams each language JSONL (raw not kept), keeps single-token
headwords with pos, gloss, etymology source languages. One parquet shard per language (resume-safe) + sha256/size manifest per language.
Usage: python latin_lexicon.py OUT_DIR Lang1 Lang2 ...   (run several processes in parallel on different language lists)"""
import sys, os, json, re, hashlib, unicodedata, urllib.request, time
import pandas as pd
OUT = sys.argv[1]; SH = os.path.join(OUT, 'shards_latin'); os.makedirs(SH, exist_ok=True)
CODE = {'Afrikaans':'af','Malay':'ms','Welsh':'cy','Indonesian':'id','Vietnamese':'vi','Danish':'da','Irish':'ga','Tagalog':'tl','Czech':'cs','Catalan':'ca','Dutch':'nl','Swedish':'sv',
        'Romanian':'ro','Turkish':'tr','French':'fr','Portuguese':'pt','Italian':'it','Hungarian':'hu','Polish':'pl','German':'de','Spanish':'es','Latin':'la'}
def key(s):
    s = unicodedata.normalize('NFKD', s.lower()); return re.sub(r'[^a-z]', '', ''.join(c for c in s if not unicodedata.combining(c)))
for name in sys.argv[2:]:
    code = CODE[name]; f = f'{SH}/{code}.parquet'
    if os.path.exists(f): continue
    url = f'https://kaikki.org/dictionary/{name}/kaikki.org-dictionary-{name}.jsonl'; rows = []; h = hashlib.sha256(); size = 0; t0 = time.time(); buf = b''
    try:
        with urllib.request.urlopen(url, timeout=90) as r:
            while True:
                chunk = r.read(1 << 20)
                if not chunk: break
                h.update(chunk); size += len(chunk); buf += chunk
                *lines, buf = buf.split(b'\n')
                for ln in lines:
                    if not ln: continue
                    e = json.loads(ln); w = e.get('word')
                    if not w or ' ' in w or len(w) > 30 or e.get('pos') in ('character', 'symbol', 'punct'): continue
                    org = sorted({t['args'].get('2') for t in e.get('etymology_templates', []) if t.get('name') in ('inh', 'bor', 'der', 'lbor', 'slbor', 'ubor', 'calque', 'pclbor') and t.get('args', {}).get('2')})
                    gl = next((g for s in e.get('senses', []) for g in s.get('glosses', [])), None)
                    rows.append((code, w, e.get('pos'), (gl or '')[:100], ';'.join(org), key(w)))
    except Exception as ex:
        print(name, 'FAILED', type(ex).__name__, ex, 'after', size, flush=True); continue
    d = pd.DataFrame(rows, columns=['lang', 'word', 'pos', 'gloss', 'origin_langs', 'key']); d = d[d.key.str.len() >= 2]
    d.to_parquet(f, index=False)
    pd.DataFrame([(name, code, url, len(d), size, h.hexdigest(), round(time.time() - t0))], columns=['language', 'code', 'url', 'entries', 'bytes', 'sha256', 'seconds']).to_csv(f'{OUT}/latin_manifest_{code}.csv', index=False)
    print(name, len(d), size, round(time.time() - t0), 's', flush=True)
