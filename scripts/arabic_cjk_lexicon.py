"""Arabic, Japanese, Korean Wiktionary lexicons (kaikki.org, CC BY-SA), streamed, raw not kept. Keeps headword, romanization, pos, gloss, etymology languages.
Same shard format as world_lexicon.py (lexicons/shards/<code>.parquet). Usage: python arabic_cjk_lexicon.py OUT_DIR Arabic Japanese Korean"""
import sys, os, json, re, hashlib, unicodedata, urllib.request, time
import pandas as pd
OUT = sys.argv[1]; SH = os.path.join(OUT, 'shards'); CODE = {'Arabic': 'ar', 'Japanese': 'ja', 'Korean': 'ko'}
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
                h.update(chunk); size += len(chunk); buf += chunk; *lines, buf = buf.split(b'\n')
                for ln in lines:
                    if not ln: continue
                    e = json.loads(ln); w = e.get('word')
                    if not w or ' ' in w or len(w) > 20 or e.get('pos') in ('character', 'symbol', 'punct'): continue
                    rom = next((x['form'] for x in e.get('forms', []) if 'romanization' in x.get('tags', [])), None)
                    if rom is None: rom = next((t['args'].get('tr') for t in e.get('head_templates', []) if t.get('args', {}).get('tr')), None)
                    org = sorted({t['args'].get('2') for t in e.get('etymology_templates', []) if t.get('name') in ('inh', 'bor', 'der', 'lbor', 'slbor', 'ubor', 'calque', 'pclbor') and t.get('args', {}).get('2')})
                    gl = next((g for s in e.get('senses', []) for g in s.get('glosses', [])), None)
                    rows.append((code, w, rom, e.get('pos'), (gl or '')[:120], ';'.join(org), 'proper' if e.get('pos') == 'name' else ''))
    except Exception as ex:
        print(name, 'FAILED', type(ex).__name__, ex, flush=True); continue
    d = pd.DataFrame(rows, columns=['lang', 'word', 'romanization', 'pos', 'gloss', 'origin_langs', 'proper']); d.to_parquet(f, index=False)
    pd.DataFrame([(name, code, url, len(d), size, h.hexdigest(), round(time.time() - t0))], columns=['language', 'code', 'url', 'entries', 'bytes', 'sha256', 'seconds']).to_csv(f'{OUT}/world_lexicon_manifest_{code}.csv', index=False)
    print(name, len(d), size, round(time.time() - t0), 's', 'rom coverage', round(d.romanization.notna().mean(), 3), flush=True)
