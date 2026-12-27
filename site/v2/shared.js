/* Content renderers shared by both styles. Data comes from data.js (window.BL). */
(function () {
  const D = window.BL;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const fmt = s => esc(s).replace(/\*\*(.+?)\*\*/g, '<b>$1</b>').replace(/`(.+?)`/g, '<code>$1</code>');
  const split = v => v.startsWith('none') ? [] : v.split(/,\s*(?![^()]*\))/).map(x => x.trim());
  const level = r => r.evidence.startsWith('Tested') ? 'Tested here' : /^(Law|Strong \(law)/.test(r.evidence) ? 'Law'
    : /^(Strong|Moderate)/.test(r.evidence) ? 'Published' : 'Weak or opinion';
  const chips = a => a.map(n => `<button type="button" class="chip" data-name="${esc(n)}">${esc(n)}</button>`).join('');
  const table = (head, rows) => `<div class="scroll"><table><tr>${head.map(h => `<th>${h}</th>`).join('')}</tr>${rows.map(r => `<tr>${r.map(c => `<td>${c}</td>`).join('')}</tr>`).join('')}</table></div>`;
  const refs = a => a.map(n => `<a href="#src${n}" data-src="${n}">${n}</a>`).join(' ');
  const opts = a => [...new Set(a)].map(v => `<option>${esc(v)}</option>`).join('');

  /* name -> where it appears */
  const index = new Map();
  const note = (name, where) => { const k = name.toLowerCase(); if (!index.has(k)) index.set(k, { name, where: new Set() }); index.get(k).where.add(where); };
  D.rules.forEach(r => r.groups.forEach(g => split(g.names).forEach(n => note(n.replace(/\s*\(.*\)$/, ''), r.id))));
  D.given.forEach(g => g.names.forEach(n => note(n, g.src + ': ' + g.topic)));

  const R = {
    esc, index,
    findings: () => `<div class="fold">${D.findings.map(f => `<details id="${f.id}"><summary><span class="code">${f.id}</span><span class="t">${f.title}</span><span class="verdict">${f.verdict}</span></summary><div class="doc">${f.html}</div></details>`).join('')}</div>`,
    answer: () => `<div class="doc">${D.front}</div>`,
    synthesis: () => `<div class="doc">${D.tail}</div>`,
    rules: () => `<form class="filters" onsubmit="return false"><input type="search" data-q="rule" placeholder="Search rules and example names" aria-label="Search rules">
      <select data-f="section" aria-label="Section"><option value="">All sections</option>${opts(D.rules.map(r => r.section))}</select>
      <select data-f="level" aria-label="Evidence"><option value="">All evidence</option>${opts(D.rules.map(level))}</select><output></output></form>
      <p class="caution">An example shows that a name has the feature, not that the feature made it succeed.</p>
      <div class="list">${D.rules.map(r => `<article class="rule" id="${r.id}" data-item data-section="${esc(r.section)}" data-level="${level(r)}"><span class="code">${r.id}</span><div>
      <h3>${fmt(r.title)}</h3><p class="ev"><span class="verdict">${level(r)}</span> ${fmt(r.evidence)}</p>
      ${r.groups.map(g => `<p class="ex"><span class="lab">${fmt(g.label)}</span>${split(g.names).length ? chips(split(g.names)) : `<span class="lab">${esc(g.names)}</span>`}</p>`).join('')}
      ${r.notes.map(n => `<p>${fmt(n)}</p>`).join('')}<p class="refs">Sources ${refs(r.sources)}</p></div></article>`).join('')}</div>`,
    tests: () => `<h3>Testing one name, in order</h3>${table(['Step', 'Question', 'Rules'], [
      [1, 'Do competitors need this word to say what the product is?', 'L1'], [2, 'Does it describe quality, purpose, ingredient or place?', 'L2, L8, L10'],
      [3, 'Can it come to mean "which company", not "what thing"?', 'L1, L7'], [4, 'How far is the dictionary meaning from the category?', 'L3, M1'],
      [5, 'Is there room to build your own associations?', 'M2, M3, L4, M6'], [6, 'Can people hear, say, spell and recall it?', 'F1 to F12, S1 to S13'],
      [7, 'Will it still fit new products and places?', 'M2, M5'], [8, 'Is it free and safe to use where you sell?', 'L4 to L6, L9, D1, D2']])}
      <h3>Where the evidence disagrees</h3>${table(['Question', 'One side', 'Other side', 'Rules'], D.disagree.map(r => r.map(esc)))}
      <h3>Keller's six criteria</h3>${table(['Criterion', 'Meaning', 'Rules'], D.keller.map(r => r.map(esc)))}`,
    given: () => `<div class="given">${D.given.map(g => `<section><h3>${esc(g.topic)}</h3><p>${esc(g.note)} <span class="lab">${g.src}</span></p><p>${chips(g.names)}</p></section>`).join('')}</div>`,
    names: () => `<form class="filters" onsubmit="return false"><input type="search" data-q="name" placeholder="Find any example name, e.g. kodak" aria-label="Find an example name"><output></output></form>
      <ul class="nameindex">${[...index.values()].sort((a, b) => a.name.localeCompare(b.name)).map(x => `<li data-item><b>${esc(x.name)}</b> <span>${[...x.where].map(w => /^[A-Z]\d+$/.test(w) ? `<a href="#${w}" data-rule="${w}">${w}</a>` : esc(w)).join(', ')}</span></li>`).join('')}</ul>`,
    reports: () => `<div class="fold">${D.reports.map(r => `<details id="${r.id}"><summary><span class="t">${r.title}</span></summary><p class="caution">${r.note}</p><div class="doc">${r.html}</div></details>`).join('')}</div>`,
    candidates: () => `<form class="filters" onsubmit="return false"><input type="search" data-c="q" placeholder="Search ${D.cands.length.toLocaleString('en-US')} candidate names" aria-label="Search candidates">
      <select data-c="fam" aria-label="Family"><option value="">All families</option>${opts(D.cands.map(c => c[1]))}</select>
      <select data-c="sort" aria-label="Sort by"><option value="7">By rank</option><option value="2">By brand-likeness</option><option value="3">By uncrowdedness</option><option value="4">By ease</option><option value="5">By travel</option></select>
      <label><input type="checkbox" data-c="clean"> No warning flags</label><label><input type="checkbox" data-c="unused"> No identical use found</label><output></output></form>
      <p class="caution">Scores are percentiles within the pool. Brand-likeness and crowding come from the study; ease and travel are untested rules of thumb. Not trademark clearance; domains were not checked.</p>
      <div class="scroll"><table class="cand"><thead><tr><th>Rank</th><th>Name</th><th>Family</th><th>Brand-like</th><th>Uncrowded</th><th>Ease</th><th>Travel</th><th>Score</th><th>Warnings</th></tr></thead><tbody></tbody></table></div><button type="button" class="more">Show 100 more</button>`,
    sources: () => `<form class="filters" onsubmit="return false"><input type="search" data-q="src" placeholder="Search ${D.sources.length} sources" aria-label="Search sources">
      <select data-f="kind" aria-label="Type"><option value="">All types</option>${opts(D.sources.map(s => s.kind))}</select><output></output></form>
      <p class="caution">Sources that came with the two reports were not opened or re-read. The type is judged from the web address.</p>
      <div class="scroll"><table><tr><th>#</th><th>Source</th><th>Type</th><th>Came from</th><th>Rules</th></tr>${D.sources.map(s => `<tr id="src${s.n}" data-item data-kind="${esc(s.kind)}"><td>${s.n}</td><td><a href="${esc(s.url)}" rel="noopener noreferrer">${esc(s.title)}</a></td><td>${esc(s.kind)}</td><td>${esc(s.origin)}</td><td>${esc(s.rules)}</td></tr>`).join('')}</table></div>`,
    bars(rows, max, unit, legend) {
      return (legend ? `<p class="legend">${legend.map((l, i) => `<span class="k k${i}"></span>${l}`).join('')}</p>` : '') +
        rows.map(r => `<div class="bar"><span>${r[0]}</span><span>${r.slice(1).map((v, i) => `<span class="row" title="${r[0]}: ${v}${unit}"><span class="fill k${i}" style="width:${v / max * 80}%"></span>${v}${unit}</span>`).join('')}</span></div>`).join('');
    },
    charts: () => `<div class="charts">${[3, 2, 1].map(k => `<div class="viz" data-viz="${D.viz.length - k}"></div>`).join('')}</div>`,
  };

  /* wire every block after it is in the page */
  R.wire = function (root, go) {
    window.BLV(root);
    root.querySelectorAll('form.filters').forEach(form => {
      const host = form.parentElement, out = form.querySelector('output');
      if (form.querySelector('[data-c]')) return candidates(host, form, out);
      const items = [...host.querySelectorAll('[data-item]')];
      const run = () => {
        const q = (form.querySelector('[data-q]').value || '').toLowerCase(); let n = 0;
        items.forEach(e => { const ok = (!q || e.textContent.toLowerCase().includes(q)) && [...form.querySelectorAll('[data-f]')].every(s => !s.value || e.dataset[s.dataset.f] === s.value); e.hidden = !ok; n += ok; });
        out.textContent = n + ' shown';
      };
      form.addEventListener('input', run); run();
    });
    root.addEventListener('click', e => {
      const t = e.target.closest('[data-name],[data-src],[data-rule]'); if (!t) return;
      e.preventDefault();
      if (t.dataset.name) go('names', null, t.dataset.name.replace(/\s*\(.*\)$/, ''));
      else if (t.dataset.src) go('sources', 'src' + t.dataset.src);
      else go('rules', t.dataset.rule);
    });
  };
  function candidates(host, form, out) {
    const get = k => form.querySelector(`[data-c=${k}]`), body = host.querySelector('tbody'), more = host.querySelector('.more'); let shown = 100;
    const run = () => {
      const q = get('q').value.toLowerCase(), fam = get('fam').value, k = +get('sort').value;
      const hit = D.cands.filter(c => (!q || c[0].includes(q)) && (!fam || c[1] === fam) && (!get('clean').checked || !c[8]) && (!get('unused').checked || c[9]));
      if (k !== 7) hit.sort((a, b) => b[k] - a[k] || a[7] - b[7]);
      body.innerHTML = hit.slice(0, shown).map(c => `<tr><td>${c[7]}</td><td><b>${esc(c[0])}</b></td><td>${esc(c[1])}</td><td>${c[2]}</td><td>${c[3]}</td><td>${c[4]}</td><td>${c[5]}</td><td>${c[6]}</td><td>${esc(c[8])}</td></tr>`).join('');
      out.textContent = `${Math.min(shown, hit.length)} of ${hit.length.toLocaleString('en-US')}`; more.hidden = hit.length <= shown;
    };
    form.addEventListener('input', () => { shown = 100; run(); });
    more.addEventListener('click', () => { shown += 100; run(); }); run();
  }
  /* open whatever holds an element, then bring it into view */
  R.reveal = function (id) {
    const el = document.getElementById(id); if (!el) return;
    el.hidden = false; const d = el.closest('details'); if (d) d.open = true;
    el.scrollIntoView({ block: 'start' }); el.classList.add('hit'); setTimeout(() => el.classList.remove('hit'), 1600);
  };
  R.find = function (name) {
    const i = document.querySelector('[data-q=name]'); i.value = name; i.dispatchEvent(new Event('input', { bubbles: true }));
    i.scrollIntoView({ block: 'start' });
  };
  window.BLR = R;
})();
