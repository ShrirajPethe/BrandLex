"""World-language lexicon from Wiktionary extracts (kaikki.org, CC BY-SA) + wordfreq frequency lists (FOSS).
Streams each JSONL (raw is NOT kept; url, size, sha256 recorded in the manifest) and keeps compact columns.
Args: OUT_DIR. Outputs: world_lexicon.parquet, wordfreq_lexicon.parquet, world_lexicon_manifest.csv"""
import sys, os, json, re, hashlib, unicodedata, urllib.request, time
import pandas as pd
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
LANGS = {'Hindi':'hi','Urdu':'ur','Bengali':'bn','Tamil':'ta','Telugu':'te','Marathi':'mr','Gujarati':'gu','Kannada':'kn','Malayalam':'ml',
         'Punjabi':'pa','Nepali':'ne','Sinhalese':'si','Sanskrit':'sa','Mandarin':'zh','Persian':'fa','Hebrew':'he','Swahili':'sw',
         'Odia':'or','Assamese':'as','Sindhi':'sd','Pashto':'ps','Kashmiri':'ks','Konkani':'kok','Dhivehi':'dv','Santali':'sat','Manipuri':'mni','Magahi':'mag'}
def key(s):
    s = unicodedata.normalize('NFKD', s.lower()); s = ''.join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r'[^a-z]', '', s)
man = []
SH = os.path.join(OUT, 'shards'); os.makedirs(SH, exist_ok=True)
for name, code in LANGS.items():
    if os.path.exists(f'{SH}/{code}.parquet'): continue
    rows = []
    url = f'https://kaikki.org/dictionary/{name}/kaikki.org-dictionary-{name}.jsonl'
    t0 = time.time(); h = hashlib.sha256(); n = 0; size = 0; buf = b''
    with urllib.request.urlopen(url, timeout=60) as r:
        while True:
            chunk = r.read(1 << 20)
            if not chunk: break
            h.update(chunk); size += len(chunk); buf += chunk
            *lines, buf = buf.split(b'\n')
            for ln in lines:
                if not ln: continue
                e = json.loads(ln); w = e.get('word'); 
                if not w: continue
                rom = next((f['form'] for f in e.get('forms', []) if 'romanization' in f.get('tags', [])), None)
                if rom is None:
                    rom = next((t['args'].get('tr') for t in e.get('head_templates', []) if t.get('args', {}).get('tr')), None)
                org = sorted({t['args'].get('2') for t in e.get('etymology_templates', []) if t.get('name') in ('inh','bor','der','lbor','slbor','ubor','calque','pclbor') and t.get('args', {}).get('2')})
                gl = next((g for s in e.get('senses', []) for g in s.get('glosses', [])), None)
                rows.append((code, w, rom, e.get('pos'), (gl or '')[:120], ';'.join(org), 'proper' if e.get('pos') in ('name',) else '')); n += 1
    man.append((name, code, url, n, size, h.hexdigest(), round(time.time() - t0)))
    pd.DataFrame(rows, columns=['lang','word','romanization','pos','gloss','origin_langs','proper']).to_parquet(f'{SH}/{code}.parquet', index=False)
    pd.DataFrame(man, columns=['language','code','url','entries','bytes','sha256','seconds']).to_csv(f'{OUT}/world_lexicon_manifest_{code}.csv', index=False)
    print(name, n, size, flush=True)
import glob  # every shard, so ar/ja/ko from arabic_cjk_lexicon.py are kept
d = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(f'{SH}/*.parquet'))], ignore_index=True)
d['key'] = [key(r if r else '') if r else (key(w) if w.isascii() else '') for r, w in zip(d.romanization, d.word)]
d.to_parquet(f'{OUT}/world_lexicon.parquet', index=False)
if os.environ.get('SKIP_WORDFREQ'): print('done', len(d)); sys.exit(0)
# wordfreq: broad world coverage (frequency only)
import wordfreq, unidecode
wl = []
for L in sorted(wordfreq.available_languages('best')):
    for w in wordfreq.top_n_list(L, 50000, wordlist='best'):
        wl.append((L, w, round(wordfreq.zipf_frequency(w, L, wordlist='best'), 2), key(unidecode.unidecode(w))))
pd.DataFrame(wl, columns=['lang','word','zipf','key']).to_parquet(f'{OUT}/wordfreq_lexicon.parquet', index=False)
print('done', len(d), len(wl))
