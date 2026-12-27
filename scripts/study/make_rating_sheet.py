"""Build an offline rating sheet (HTML). Each screen shows two names; the rater picks the better brand name and can mark names already known.
Pairs are drawn within the same length so that length does not decide. 10% of pairs are repeated with sides swapped to measure consistency.
Usage: python scripts/study/make_rating_sheet.py [n_pairs] [seed]"""
import sys, json, numpy as np, pandas as pd
from common import *

N = int(sys.argv[1]) if len(sys.argv) > 1 else 300
rng = np.random.default_rng(int(sys.argv[2]) if len(sys.argv) > 2 else 11)
n = names()
n = n[n.name_key.str.len().between(4, 9)].copy()
bad = set()
for f in ['badwords_en.txt', 'badwords_hi.txt']:
    bad |= set(open(f'{G}/raw/{f}', encoding='utf-8').read().split())
n = n[~n.name_key.isin(bad)]
pool = pd.concat([g.sample(min(150, len(g)), random_state=5) for _, g in n.groupby('brand_subgroup')])
pairs = []
seen = set()
by_len = {l: g.name_key.tolist() for l, g in pool.groupby(pool.name_key.str.len())}
lens = list(by_len)
while len(pairs) < int(N * 0.9):
    a, b = rng.choice(by_len[rng.choice(lens)], 2, replace=False)
    if (a, b) not in seen and (b, a) not in seen:
        seen.add((a, b)); pairs.append([str(a), str(b), 0])
for i in rng.choice(len(pairs), N - len(pairs), replace=False):
    pairs.append([pairs[i][1], pairs[i][0], 1])
rng.shuffle(pairs)
PAGE = """<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Which is the better brand name?</title>
<style>body{font:16px system-ui;background:#0b1220;color:#e6edf7;max-width:640px;margin:0 auto;padding:24px;text-align:center}button{font:inherit;background:#15213a;color:#e6edf7;border:1px solid #2b3d5f;border-radius:12px;padding:12px 18px;cursor:pointer;margin:6px}
.n{font-size:34px;width:250px;padding:34px 8px}label{display:block;font-size:13px;color:#93a4c1}input[type=text]{font:inherit;padding:6px;border-radius:8px}</style>
<h2>Which is the better brand name?</h2><p>Go with your first impression. Keys: ← left, → right, ↓ can't decide.</p>
<p>Your initials or a nickname: <input type="text" id="who" size="8"></p><div id="p"></div><p id="c"></p>
<div style="display:flex;justify-content:center;flex-wrap:wrap"><div><button class="n" id="a"></button><label><input type="checkbox" id="ka"> I already know this brand</label></div>
<div><button class="n" id="b"></button><label><input type="checkbox" id="kb"> I already know this brand</label></div></div>
<p><button id="s">Can't decide</button><button id="u">Undo</button><button id="d">Download my ratings</button></p>
<script>const P=__PAIRS__;let R=[];try{R=JSON.parse(localStorage.getItem('bl_r')||'[]')}catch(e){}const $=i=>document.getElementById(i);
function show(){const i=R.length;$('c').textContent=i+' of '+P.length+' done';if(i>=P.length){$('a').textContent='Done';$('b').textContent='Download';return}$('a').textContent=P[i][0];$('b').textContent=P[i][1];$('ka').checked=$('kb').checked=false}
function pick(w){const i=R.length;if(i>=P.length)return;R.push([P[i][0],P[i][1],w,+$('ka').checked,+$('kb').checked,P[i][2],Date.now()]);try{localStorage.setItem('bl_r',JSON.stringify(R))}catch(e){}show()}
$('a').onclick=()=>pick('a');$('b').onclick=()=>pick('b');$('s').onclick=()=>pick('tie');$('u').onclick=()=>{R.pop();show()};
document.onkeydown=e=>{if(e.key==='ArrowLeft')pick('a');if(e.key==='ArrowRight')pick('b');if(e.key==='ArrowDown')pick('tie')};
$('d').onclick=()=>{const who=$('who').value.replace(/[^A-Za-z0-9]/g,'')||'rater';const csv='rater,name_a,name_b,choice,known_a,known_b,is_repeat,time_ms\\n'+R.map(r=>[who,...r].join(',')).join('\\n');
const l=document.createElement('a');l.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));l.download='ratings_'+who+'.csv';l.click()};show()</script>"""
os.makedirs(OUT + '/ratings', exist_ok=True)
open(f'{OUT}/rating_sheet.html', 'w', encoding='utf-8').write(PAGE.replace('__PAIRS__', json.dumps(pairs)))
print('pairs', len(pairs), 'repeats', sum(p[2] for p in pairs), 'names', len({x for p in pairs for x in p[:2]}))
