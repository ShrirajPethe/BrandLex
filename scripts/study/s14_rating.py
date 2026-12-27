"""S14. Human validation of the S12 scores (version 2 of the study page).
  python scripts/study/s14_rating.py build             make outputs/apply/rating_study.html, the hidden keys and the power table
  python scripts/study/s14_rating.py analyse [folder]  read rating CSVs (default outputs/apply/ratings); does nothing without files
Measured: preference (pairs); IMMEDIATE recognition (same sitting); DELAYED recognition (optional, a day or more later); 1-7 opinions on ease
of saying, trust, distinctiveness and PERCEIVED suitability across languages. A rater's opinion about other languages is not
cross-cultural validation; that needs separate groups of raters with different first languages. No response is ever invented."""
import os, sys, json, glob, numpy as np, pandas as pd
from scipy.stats import spearmanr, t as tdist

RUN = 'outputs/apply'
BLOCKS = 5
SCALES = {'pronounce': 'How easy is it to say?', 'trust': 'How trustworthy does a company with this name sound?',
          'distinct': 'How different is it from names and words you already know?',
          'crosscultural_perceived': 'In your opinion, would it work for people who speak other languages?'}
COMPUTED = ['composite', 'brandlike', 'uncrowded', 'ease', 'travel', 'distinct_en']
MIX = [('high vs low score', 150), ('new top 200 vs old top 200', 70), ('random, similar length', 80)]
PRIMARY = 'high vs low score'


def pairs():
    """300 study pairs, plus 60 more drawn the same way that are never shown as pairs: their names are the unseen foils."""
    rng = np.random.default_rng(7)
    D = pd.read_csv(f'{RUN}/ranked_pool.csv')
    D = D[D.excluded_from_picks.isna() & D.review_flags.isna() & D.name.str.len().between(4, 9)]
    q = D.composite.rank(pct=True)
    pools = {'high vs low score': (D[q >= .8], D[q <= .2]), 'new top 200 vs old top 200': (D[D.new_rank <= 300], D[D.pool_rank <= 300]),
             'random, similar length': (D, D)}
    used = set()

    def take(kind, n):
        a, b = pools[kind]
        out = []
        while len(out) < n:
            x = a.iloc[rng.integers(len(a))]
            y = b[(b.n_chars - x.n_chars).abs() <= 1]
            y = y.iloc[rng.integers(len(y))]
            if x['name'] in used or y['name'] in used or x['name'] == y['name']:
                continue
            used.update([x['name'], y['name']])
            out.append(dict(a=x['name'], b=y['name'], kind=kind, predicted=x['name'] if x.composite >= y.composite else y['name']))
        return out
    study, foil = [], []
    for kind, n in MIX:
        rows = take(kind, n)
        for i, r in enumerate(rows):
            r['block'] = i % BLOCKS + 1          # every block gets the same mix
        study += rows
        foil += take(kind, n // 5)
    return pd.DataFrame(study), sorted(w for r in foil for w in (r['a'], r['b'])), D


PAGE = r"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Name study</title>
<style>body{font:16px system-ui;background:#0b1220;color:#e6edf7;max-width:660px;margin:0 auto;padding:24px;text-align:center}button,select,input{font:inherit;background:#15213a;color:#e6edf7;border:1px solid #2b3d5f;border-radius:10px;padding:10px 16px;margin:5px}
button{cursor:pointer}.n{font-size:32px;min-width:240px;padding:28px 10px}.big{font-size:38px;margin:26px}.s button{min-width:44px}label{display:block;margin:8px;color:#93a4c1;font-size:14px}#save{margin-top:36px;font-size:13px;opacity:.8}</style>
<div id="v"></div>
<script>
const P=__PAIRS__,FOILS=__FOILS__,SC=__SCALES__,KEY='blstudy2';const v=document.getElementById('v');const $=i=>document.getElementById(i);
let S=null,stored=true,last=0;try{S=JSON.parse(localStorage.getItem(KEY))}catch(e){stored=false}
const save=()=>{try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){stored=false}};
function shuffle(a){a=a.slice();for(let i=a.length-1;i>0;i--){const j=Math.floor(Math.random()*(i+1));[a[i],a[j]]=[a[j],a[i]]}return a}
const flip=p=>Math.random()<.5?[p[0],p[1]]:[p[1],p[0]];
function wanted(){const m=location.hash.match(/b=([1-5])/);return m?+m[1]:1+Math.floor(Math.random()*5)}
function start(){const w=wanted();v.innerHTML=`<h2>Name study</h2><p>About 20 minutes, three short parts, plus an optional 3-minute memory check a day later. There are no right answers. You may stop at any time. Nothing is sent anywhere: at the end you download a file and give it to the person who asked you.</p>
<label>Nickname or code (not your real name) <input id="who" size="10"></label><label>Block <select id="bl">${[1,2,3,4,5].map(i=>`<option${i===w?' selected':''}>${i}</option>`).join('')}</select></label>
<label>Your first language <input id="first" placeholder="e.g. Marathi"></label><label>Other languages you speak <input id="lang" placeholder="e.g. Hindi, English"></label><label>Country or region you grew up in <input id="reg"></label><button id="go">I agree, start</button>`;
$('go').onclick=()=>{const g=i=>$(i).value.replace(/[,\n\r"=+@]/g,' ').trim();const b=+g('bl');const mine=P.filter(p=>p[2]===b);
const first=shuffle(mine).map(flip);const early=shuffle(first.slice(0,30)).slice(0,6);
const pl=first.map(p=>[p[0],p[1],0]).concat(early.map(p=>[p[1],p[0],1]));
const names=shuffle(mine.flatMap(p=>[p[0],p[1]]));const foils=shuffle(FOILS);
const seen=names.slice(0,20),later=names.slice(20,40),rate=shuffle(names.slice(40,56).concat(seen.slice(0,8)));
const mix=(o,n)=>shuffle(o.map(x=>[x,1]).concat(n.map(x=>[x,0])));
const session=Date.now().toString(36)+Math.random().toString(36).slice(2,7);
S={session,who:g('who')||'rater',block:b,first:g('first'),lang:g('lang'),reg:g('reg'),pl,mem:mix(seen,foils.slice(0,20)),late:mix(later,foils.slice(20,40)),rate,R:[],i:0,part:1,dim:0,done:0};save();show()}}
function row(task,a,b,dim,val){S.R.push([S.session,S.who,S.block,S.lang,S.first,S.reg,task,a,b,dim,val,Date.now()])}
function once(f){return()=>{const n=Date.now();if(n-last<250)return;last=n;f()}}
function csv(){return 'session,rater,block,languages,first_language,region,task,name,other,dimension,value,time_ms\n'+S.R.map(r=>r.join(',')).join('\n')+'\n'}
function download(){const l=document.createElement('a');l.href=URL.createObjectURL(new Blob([csv()],{type:'text/csv'}));l.download='namestudy_b'+S.block+'_'+S.session+'.csv';document.body.appendChild(l);l.click();l.remove()}
function page(html){v.innerHTML=html+`<div><button id="save">Stop here and download what I have done</button></div>`+(stored?'':'<p>This browser cannot keep your place: do not close the page before downloading.</p>');$('save').onclick=download}
function recog(list,task,title){const[n,old]=list[S.i];page(`<p>${title} — did you see this name in part 1? ${S.i+1} / ${list.length}</p><div class="big">${n}</div><button id="y">Yes, I saw it</button><button id="no">No</button>`);
for(const[id,x]of[['y',1],['no',0]])$(id).onclick=once(()=>{row(task,n,old,'said_old',x);S.i++;save();show()})}
function show(){if(!S)return start();
if(S.part===1){if(S.i>=S.pl.length){S.part=2;S.i=0;save();return show()}const[a,b,r]=S.pl[S.i];
page(`<p>Part 1 of 3 — which would you choose as a brand name? ${S.i+1} / ${S.pl.length}</p><div><button class="n" id="a">${a}</button><button class="n" id="b">${b}</button></div><button id="t">Can't decide</button>`);
for(const[id,w]of[['a',a],['b',b],['t','tie']])$(id).onclick=once(()=>{row(r?'repeat':'pref',a,b,'preference',w);S.i++;save();show()})}
else if(S.part===2){if(S.i>=S.mem.length){S.part=3;S.i=0;save();return show()}recog(S.mem,'memory_immediate','Part 2 of 3')}
else if(S.part===3){const keys=Object.keys(SC);if(S.i>=S.rate.length){S.part=4;S.i=0;S.done=Date.now();save();return show()}const n=S.rate[S.i],k=keys[S.dim];
page(`<p>Part 3 of 3 — name ${S.i+1} / ${S.rate.length}</p><div class="big">${n}</div><p>${SC[k]}</p><div class="s">${[1,2,3,4,5,6,7].map(x=>`<button data-x="${x}">${x}</button>`).join('')}</div><p><small>1 = not at all, 7 = very</small></p>`);
v.querySelectorAll('.s button').forEach(e=>e.onclick=once(()=>{row('rate',n,'',k,+e.dataset.x);S.dim=(S.dim+1)%keys.length;if(!S.dim)S.i++;save();show()}))}
else if(S.part===4){const hours=(Date.now()-S.done)/36e5;
if(S.i===0&&hours<20){v.innerHTML=`<h2>Thank you</h2><p><button id="d">Download my answers</button></p><p>Optional: open this same file again, in this same browser, tomorrow or later for a 3-minute memory check, then download again.</p><p><button id="n">Start a different person on this device</button></p>`;return ending()}
if(S.i>=S.late.length){S.part=5;save();return show()}recog(S.late,'memory_delayed','Memory check')}
else{v.innerHTML=`<h2>All done, thank you</h2><p><button id="d">Download my answers</button></p><p><button id="n">Start a different person on this device</button></p>`;ending()}}
function ending(){$('d').onclick=download;$('n').onclick=()=>{if(confirm('Have you downloaded the file? This clears the answers.')){S=null;localStorage.removeItem(KEY);start()}}}
show()</script>"""


def two_way(y, rater, pair):
    """Mean with a standard error allowing for answers being alike within a rater and within a pair (two-way cluster-robust)."""
    y = np.asarray(y, float)
    e, n = y - y.mean(), len(y)

    def v(g):
        _, i = np.unique(g, return_inverse=True)
        s = np.bincount(i, weights=e)
        G = len(s)
        return G / max(G - 1, 1) * (s ** 2).sum() / n ** 2, G
    (vr, gr), (vp, gp) = v(rater), v(pair)
    both = (e ** 2).sum() / n ** 2
    var = vr + vp - both
    if var <= 0:
        var = max(vr, vp)
    return y.mean(), np.sqrt(var), max(min(gr, gp) - 1, 1)


def power(P, sims=1000):
    """Simulate the primary test on the real block layout: choices vary by rater and by pair; 10% of answers lost, 1 rater in 10 stops halfway."""
    rng = np.random.default_rng(2)
    blocks = [np.where((P.block == b) & (P.kind == PRIMARY))[0] for b in range(1, BLOCKS + 1)]
    sd_rater = 0.3
    rows = []
    z = rng.standard_normal(200000)
    for sd_pair in (0.5, 1.0):
        for p in (.50, .55, .60, .65):
            lo, hi = -5.0, 5.0
            for _ in range(40):
                mu = (lo + hi) / 2
                lo, hi = (mu, hi) if (1 / (1 + np.exp(-(mu + z * np.hypot(sd_rater, sd_pair))))).mean() < p else (lo, mu)
            for raters in (5, 10, 15, 20, 30, 40):
                who = np.concatenate([np.full(len(blocks[i % BLOCKS]), i) for i in range(raters)])
                what = np.concatenate([blocks[i % BLOCKS] for i in range(raters)])
                half = np.concatenate([np.arange(len(blocks[i % BLOCKS])) >= len(blocks[i % BLOCKS]) // 2 for i in range(raters)])
                hit = 0
                for _ in range(sims):
                    keep = (rng.random(len(who)) > .10) & ~(half & (rng.random(raters) < .10)[who])
                    u, q = rng.normal(0, sd_rater, raters), rng.normal(0, sd_pair, len(P))
                    y = rng.random(keep.sum()) < 1 / (1 + np.exp(-(mu + u[who[keep]] + q[what[keep]])))
                    m, se, df = two_way(y, who[keep], what[keep])
                    hit += abs(m - .5) > tdist.ppf(.975, df) * se
                rows.append(dict(pair_spread_sd=sd_pair, true_share_choosing_higher_score=p, raters=raters, chance_of_detecting=hit / sims))
    return pd.DataFrame(rows)


def build():
    if glob.glob(f'{RUN}/ratings/*.csv') and os.path.exists(f'{RUN}/rating_study.html'):
        print('ratings are being collected; the page and its keys are left unchanged'); return
    P, foils, D = pairs()
    page = (PAGE.replace('__PAIRS__', json.dumps([[r.a, r.b, int(r.block)] for r in P.itertuples()])).replace('__FOILS__', json.dumps(foils))
            .replace('__SCALES__', json.dumps(SCALES)))
    open(f'{RUN}/rating_study.html', 'w', encoding='utf-8').write(page)
    os.makedirs(f'{RUN}/ratings', exist_ok=True)
    P.to_csv(f'{RUN}/rating_key_pairs.csv', index=False)
    used = set(P.a) | set(P.b) | set(foils)
    D[D.name.isin(used)][['name', 'family'] + COMPUTED].to_csv(f'{RUN}/rating_key_scores.csv', index=False)
    W = power(P)
    W.to_csv(f'{RUN}/rating_power.csv', index=False)
    print('pairs', len(P), P.kind.value_counts().to_dict(), 'foils', len(foils))
    print(W.pivot_table(index=['pair_spread_sd', 'true_share_choosing_higher_score'], columns='raters', values='chance_of_detecting').round(2).to_string())


def analyse(folder=f'{RUN}/ratings', out=f'{RUN}/human'):
    files = glob.glob(f'{folder}/*.csv')
    if not files:
        print('no rating files yet; nothing to analyse'); return
    r = pd.concat([pd.read_csv(f, dtype=str, keep_default_na=False) for f in files], ignore_index=True)
    # the same person may hand in a partial and then a fuller file: identical answers collapse, different sessions stay separate
    r = r.drop_duplicates(['session', 'task', 'name', 'other', 'dimension'])
    P = pd.read_csv(f'{RUN}/rating_key_pairs.csv')
    S = pd.read_csv(f'{RUN}/rating_key_scores.csv').set_index('name')
    os.makedirs(out, exist_ok=True)
    pid = lambda a, b: '|'.join(sorted((a, b)))
    key = {pid(x.a, x.b): (x.predicted, x.kind) for x in P.itertuples()}

    done = r.groupby(['session', 'rater', 'block', 'task']).size().unstack(fill_value=0).reset_index()
    done.to_csv(f'{out}/completion.csv', index=False)

    d = r[(r.task == 'pref') & (r.value != 'tie')].copy()
    d['pair'] = [pid(a, b) for a, b in zip(d['name'], d.other)]
    d = d[d.pair.isin(key)]
    d['kind'] = d.pair.map(lambda k: key[k][1])
    d['agree'] = d.value == d.pair.map(lambda k: key[k][0])
    rows = []
    for kind, x in [(PRIMARY, d[d.kind == PRIMARY])] + [(k, g) for k, g in d.groupby('kind') if k != PRIMARY] + [('all pairs', d)]:
        if not len(x):
            continue
        m, se, df = two_way(x.agree, x.session, x.pair)
        enough = x.session.nunique() >= 5
        half = tdist.ppf(.975, df) * se if enough else np.nan
        rows.append(dict(pairs=kind, role='primary' if kind == PRIMARY else 'exploratory', raters=x.session.nunique(), pairs_answered=x.pair.nunique(),
                         judgements=len(x), higher_score_chosen=m, lo=m - half, hi=m + half,
                         p=2 * tdist.sf(abs(m - .5) / se, df) if enough and se > 0 else np.nan))
    pd.DataFrame(rows).to_csv(f'{out}/preference.csv', index=False)

    first = r[r.task == 'pref'].assign(pair=lambda x: [pid(a, b) for a, b in zip(x['name'], x.other)])
    rep = r[r.task == 'repeat'].assign(pair=lambda x: [pid(a, b) for a, b in zip(x['name'], x.other)]).merge(first, on=['session', 'pair'], suffixes=('_2', '_1'))
    consistency = float((rep.value_2 == rep.value_1).mean()) if len(rep) else np.nan

    quality, memory = [], []
    for task, label in [('memory_immediate', 'immediate recognition'), ('memory_delayed', 'delayed recognition')]:
        m = r[r.task == task].copy()
        if not len(m):
            quality.append(dict(measure=label, raters=0)); continue
        m['value'], m['old'] = m.value.astype(int), m.other.astype(int)
        quality.append(dict(measure=label, raters=m.session.nunique(), hit_rate=m[m.old == 1].value.mean(), false_alarm_rate=m[m.old == 0].value.mean()))
        memory.append(m[m.old == 1].groupby('name').value.mean().rename(task))
    pd.DataFrame(quality).assign(repeat_consistency=consistency).to_csv(f'{out}/quality.csv', index=False)

    q = r[r.task == 'rate'].copy()
    names = pd.DataFrame(index=pd.Index([], name='name'))
    if len(q):
        q['z'] = q.value.astype(float)
        q['z'] -= q.groupby(['session', 'dimension']).z.transform('mean')      # remove each rater's habit of scoring high or low
        names = q.pivot_table(index='name', columns='dimension', values='z', aggfunc='mean')
    for s in memory:
        names = names.join(s, how='outer')
    if len(d):
        chosen = d.value.value_counts()
        shown = pd.concat([d['name'], d.other]).value_counts()
        names = names.join((chosen.reindex(shown.index).fillna(0) / shown).rename('preference'), how='outer')
    names = names.join(S, how='left')
    names.to_csv(f'{out}/by_name.csv')
    C = []
    for h in [c for c in list(SCALES) + ['memory_immediate', 'memory_delayed', 'preference'] if c in names]:
        for c in COMPUTED:
            x = names[[h, c]].dropna()
            if len(x) >= 30 and x[h].nunique() > 1:
                rho, p = spearmanr(x[h], x[c])
                C.append(dict(human=h, computed=c, names=len(x), rho=rho, p=p))
    if C:
        C = pd.DataFrame(C)
        o = np.argsort(C.p.to_numpy())
        adj = np.minimum.accumulate((C.p.to_numpy()[o] * len(C) / np.arange(1, len(C) + 1))[::-1])[::-1]
        C.loc[o, 'q'] = np.minimum(adj, 1)
        C.to_csv(f'{out}/human_vs_computed.csv', index=False)

    # cross-cultural check: only between groups of actual raters, never from one rater's opinion about others
    r['group'] = r.first_language.str.strip().str.lower()
    g = r.groupby('group').session.nunique()
    big = list(g[(g >= 5) & (g.index != '')].index)
    if len(big) >= 2:
        x = d.assign(group=r.loc[d.index, 'group'])
        x[x.group.isin(big)].groupby(['group', 'kind']).agree.agg(['mean', 'size']).to_csv(f'{out}/by_first_language.csv')
        status = 'compared across first-language groups: ' + ', '.join(big)
    else:
        status = 'not possible: needs at least two first-language groups of 5 or more raters each'
    open(f'{out}/cross_cultural_status.txt', 'w', encoding='utf-8').write(status + '\n')
    print(pd.DataFrame(rows).round(3).to_string(index=False), '\nrepeat consistency', consistency, '\ncross-cultural:', status)


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'analyse':
        analyse(*sys.argv[2:4])
    else:
        build()
