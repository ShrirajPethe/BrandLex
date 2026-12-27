/* Interactive charts. Specs come from data.js (window.BL.viz); every colour is a page variable,
   so the charts follow whichever theme the page is using. */
(function () {
  const V = window.BL.viz;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const COL = ['--s1', '--s2', '--ink', '--muted'];
  const col = i => `var(${COL[i % COL.length]})`;
  const num = (v, d) => v == null ? '–' : Number(v).toFixed(d);
  const span = a => { const v = a.filter(x => x != null); return [Math.min(...v), Math.max(...v)]; };
  const scale = (d0, d1, r0, r1) => v => r0 + (v - d0) / ((d1 - d0) || 1) * (r1 - r0);
  function ticks(a, b, n = 5) {
    const step0 = (b - a) / n, mag = 10 ** Math.floor(Math.log10(step0 || 1)), step = [1, 2, 2.5, 5, 10].map(m => m * mag).find(s => s >= step0), out = [];
    for (let v = Math.ceil(a / step) * step; v <= b + step / 1e6; v += step) out.push(+v.toFixed(10));
    return out;
  }
  const text = (x, y, s, extra = '') => `<text x="${x}" y="${y}" ${extra}>${esc(s)}</text>`;
  const mark = (i, x, y, r, extra = '') => {
    const f = `style="fill:${col(i)}" ${extra}`, k = i % 4;
    return k === 0 ? `<circle cx="${x}" cy="${y}" r="${r}" ${f}/>` : k === 1 ? `<rect x="${x - r}" y="${y - r}" width="${2 * r}" height="${2 * r}" ${f}/>`
      : k === 2 ? `<path d="M${x} ${y - r * 1.3}L${x + r * 1.3} ${y}L${x} ${y + r * 1.3}L${x - r * 1.3} ${y}Z" ${f}/>` : `<path d="M${x} ${y - r * 1.2}L${x + r * 1.2} ${y + r}L${x - r * 1.2} ${y + r}Z" ${f}/>`;
  };

  /* one tooltip for the whole page */
  let tip;
  function show(e, html) {
    if (!tip) { tip = document.createElement('div'); tip.className = 'viz-tip'; tip.setAttribute('role', 'status'); document.body.append(tip); }
    tip.innerHTML = html; tip.hidden = false;
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = Math.max(6, Math.min(innerWidth - w - 6, e.clientX + 14)) + 'px';
    tip.style.top = (e.clientY + h + 24 > innerHeight ? e.clientY - h - 12 : e.clientY + 16) + 'px';
  }
  const hide = () => { if (tip) tip.hidden = true; };
  addEventListener('scroll', hide, { passive: true });

  function legend(host, names, off, draw, shapes = true) {
    const p = document.createElement('p'); p.className = 'viz-legend';
    names.forEach((n, i) => {
      const b = document.createElement('button'); b.type = 'button'; b.setAttribute('aria-pressed', !off.has(i));
      b.title = 'Show or hide';
      b.innerHTML = `<svg width="14" height="14" aria-hidden="true">${shapes ? mark(i, 7, 7, 5) : `<rect x="2" y="2" width="10" height="10" style="fill:${col(i)}"/>`}</svg>${esc(n)}`;
      b.onclick = () => { off.has(i) ? off.delete(i) : off.add(i); b.setAttribute('aria-pressed', !off.has(i)); draw(); };
      p.append(b);
    });
    host.append(p);
  }
  function frame(host, spec) {
    const bar = document.createElement('div'); bar.className = 'viz-bar';
    if (spec.title) bar.innerHTML = `<b>${esc(spec.title)}</b>`;
    host.append(bar);
    const plot = document.createElement('div'); plot.className = 'viz-plot';
    return { bar, plot };
  }
  function sorter(bar, names, draw) {
    const s = document.createElement('select'); s.setAttribute('aria-label', 'Sort rows');
    s.innerHTML = '<option value="">Original order</option>' + names.map((n, i) => `<option value="${i}">Sort by ${esc(n)}</option>`).join('');
    s.onchange = () => draw(); bar.append(s); return s;
  }
  const order = (spec, by) => {
    const o = spec.rows.map((_, i) => i);
    if (by !== '') o.sort((a, b) => (spec.series[by].v[b] ?? -1e9) - (spec.series[by].v[a] ?? -1e9));
    return o;
  };
  const watch = (el, draw) => { let w = 0; new ResizeObserver(() => { const n = Math.round(el.clientWidth); if (n && n !== w) { w = n; requestAnimationFrame(draw); } }).observe(el); };

  function wrap(s, max) {
    const out = [''];
    s.split(' ').forEach(w => { const last = out[out.length - 1]; if (last && (last + ' ' + w).length > max) out.push(w); else out[out.length - 1] = last ? last + ' ' + w : w; });
    return out;
  }

  /* ---------- rows: dot plots with intervals, and horizontal bars ---------- */
  function rows(host, spec, kind) {
    const { bar, plot } = frame(host, spec), off = new Set();
    const names = spec.series.map(s => s.name);
    const sort = sorter(bar, names.filter((_, i) => !spec.series[i].minor), draw);
    if (names.length > 1) legend(host, names, off, draw, kind === 'dots');
    host.append(plot);
    function draw() {
      const W = Math.max(plot.clientWidth, 300); if (!plot.clientWidth) return;
      const o = order(spec, sort.value), live = spec.series.map((s, i) => i).filter(i => !off.has(i));
      const major = live.filter(i => !spec.series[i].minor);
      const each = kind === 'bars' ? 11 : 9;
      let rh = Math.max(24, (kind === 'bars' ? live.length : major.length) * each + 8);
      const left = Math.min(W * .5, Math.max(...spec.rows.map(r => String(r).length)) * 6.9 + 16);
      const tall = Math.max(...spec.rows.map(r => wrap(String(r), Math.floor((left - 10) / 6.6)).length));
      rh = Math.max(rh, tall * 12 + 6);
      const H = o.length * rh + 44;
      let all = []; live.forEach(i => { const s = spec.series[i]; all = all.concat(s.v, s.lo || [], s.hi || []); });
      if (spec.ref != null) all.push(spec.ref);
      let [a, b] = spec.domain || span(all.length ? all : [0, 1]);
      if (!spec.domain) { const pad = (b - a) * .06 || .1; if (kind === 'bars') { a = Math.min(0, a); b += pad; } else { a -= pad; b += pad; } }
      const x = scale(a, b, left, W - 44);
      let g = ticks(a, b, W < 500 ? 4 : 7).map(t => `<line x1="${x(t)}" x2="${x(t)}" y1="0" y2="${H - 40}" class="grid"/>` + text(x(t), H - 24, +t.toFixed(3), 'text-anchor="middle" class="tick"')).join('');
      o.forEach((r, k) => {
        const y0 = k * rh;
        g += `<g class="row" data-r="${r}"><rect x="0" y="${y0}" width="${W}" height="${rh}" class="hit"/>`;
        const parts = wrap(String(spec.rows[r]), Math.floor((left - 10) / 6.6));
        parts.forEach((s, n) => { g += text(left - 8, y0 + rh / 2 + 4 + (n - (parts.length - 1) / 2) * 12, s, 'text-anchor="end"'); });
        live.forEach(i => {
          const s = spec.series[i], v = s.v[r]; if (v == null) return;
          const slot = kind === 'bars' ? live.indexOf(i) : Math.max(0, major.indexOf(i));
          const n = kind === 'bars' ? live.length : Math.max(1, major.length);
          const y = y0 + rh / 2 + (slot - (n - 1) / 2) * each;
          if (kind === 'bars') {
            const base = x(Math.max(a, 0));
            g += `<rect x="${base}" y="${y - 4.5}" width="${Math.max(1, x(v) - base)}" height="9" rx="2" style="fill:${col(i)}"/>`;
            if (s.err) g += `<line x1="${x(v - s.err[r])}" x2="${x(v + s.err[r])}" y1="${y}" y2="${y}" style="stroke:var(--ink)" stroke-width="1.5"/>`;
            if (live.length === 1 || o.length <= 8) g += text(x(v) + 6, y + 4, num(v, spec.digits), 'class="tick"');
          } else if (s.minor) {
            g += `<circle cx="${x(v)}" cy="${y0 + rh / 2 + ((i % 5) - 2) * 2}" r="2" style="fill:var(--muted)" opacity=".65"/>`;
          } else {
            if (s.lo && s.lo[r] != null) g += `<line x1="${x(s.lo[r])}" x2="${x(s.hi[r])}" y1="${y}" y2="${y}" style="stroke:${col(i)}" stroke-width="2"/>`;
            g += mark(i, x(v), y, 4);
          }
        });
        g += '</g>';
      });
      if (spec.ref != null) g += `<line x1="${x(spec.ref)}" x2="${x(spec.ref)}" y1="0" y2="${H - 40}" class="ref"/>`;
      g += text((left + W - 44) / 2, H - 5, spec.xlabel || '', 'text-anchor="middle" class="tick"');
      plot.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(spec.title || spec.xlabel)}">${g}</svg>`;
    }
    plot.addEventListener('pointermove', e => {
      const row = e.target.closest('.row'); if (!row) return hide();
      const r = +row.dataset.r, u = spec.unit || '';
      show(e, `<b>${esc(spec.rows[r])}</b>` + spec.series.map((s, i) => off.has(i) || s.v[r] == null ? '' :
        `<span><i style="background:${s.minor ? 'var(--muted)' : col(i)}"></i>${esc(s.name)}: <b>${num(s.v[r], spec.digits)}${u}</b>${s.lo && s.lo[r] != null ? ` (${num(s.lo[r], spec.digits)} to ${num(s.hi[r], spec.digits)})` : s.err ? ` ± ${num(s.err[r], spec.digits)}` : ''}</span>`).join(''));
    });
    plot.addEventListener('pointerleave', hide);
    watch(plot, draw);
  }

  /* ---------- heat maps: click a column name to sort ---------- */
  function heat(host, spec) {
    const { bar, plot } = frame(host, spec);
    const [lo, hi] = spec.domain, mid = (lo + hi) / 2;
    const fill = v => {
      if (v == null) return 'var(--bg)';
      const t = spec.diverging ? Math.min(1, Math.abs(v - mid) / ((hi - lo) / 2)) : Math.max(0, Math.min(1, (v - lo) / (hi - lo)));
      return `color-mix(in srgb, var(${spec.diverging && v < mid ? '--s1' : '--s2'}) ${Math.round(t * 68)}%, var(--bg))`;
    };
    const key = document.createElement('p'); key.className = 'viz-key';
    const stops = spec.diverging ? [lo, lo / 2, mid, hi / 2, hi] : [lo, lo + (hi - lo) * .25, mid, lo + (hi - lo) * .75, hi];
    key.innerHTML = `<span>${esc(spec.legend)}</span>` + stops.map(v => `<span><i style="background:${fill(v)}"></i>${+v.toFixed(2)}</span>`).join('') + '<span>Click a column name to sort.</span>';
    host.append(key, plot);
    let by = null;
    function draw() {
      if (!plot.clientWidth) return;
      const left = Math.max(...spec.rows.map(r => r.length)) * 6.6 + 12;
      const top = Math.min(130, Math.max(...spec.cols.map(c => c.length)) * 4.8 + 24);
      const cw = Math.max(34, Math.min(80, (plot.clientWidth - left - 62) / spec.cols.length)), ch = 24;
      const o = spec.rows.map((_, i) => i);
      if (by != null) o.sort((a, b) => (spec.v[b][by] ?? -1e9) - (spec.v[a][by] ?? -1e9));
      const W = left + cw * spec.cols.length + 60, H = top + ch * o.length + 4;
      let g = spec.cols.map((c, j) => `<g class="colh${by === j ? ' on' : ''}" data-c="${j}" tabindex="0" role="button" aria-label="Sort by ${esc(c)}">` +
        text(left + j * cw + cw / 2, top - 8, c, `transform="rotate(-35 ${left + j * cw + cw / 2} ${top - 8})"`) + '</g>').join('');
      o.forEach((r, k) => {
        g += text(left - 6, top + k * ch + 16, spec.rows[r], 'text-anchor="end"');
        spec.cols.forEach((_, j) => {
          const v = spec.v[r][j];
          g += `<g class="cell" data-r="${r}" data-c="${j}"><rect x="${left + j * cw}" y="${top + k * ch}" width="${cw - 2}" height="${ch - 2}" rx="3" style="fill:${fill(v)}"/>` +
            (v == null ? '' : text(left + j * cw + cw / 2 - 1, top + k * ch + 15, num(v, spec.digits), 'text-anchor="middle" class="val"')) + '</g>';
        });
      });
      plot.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(spec.title)}">${g}</svg>`;
    }
    const pick = e => { const h = e.target.closest('.colh'); if (!h) return; by = by === +h.dataset.c ? null : +h.dataset.c; draw(); };
    plot.addEventListener('click', pick);
    plot.addEventListener('keydown', e => { if (e.key === 'Enter') pick(e); });
    plot.addEventListener('pointermove', e => {
      const c = e.target.closest('.cell'); if (!c) return hide();
      const r = +c.dataset.r, j = +c.dataset.c;
      show(e, `<b>${esc(spec.rows[r])} × ${esc(spec.cols[j])}</b><span>${num(spec.v[r][j], 2)} (${esc(spec.legend)})</span>`);
    });
    plot.addEventListener('pointerleave', hide);
    watch(plot, draw);
  }

  /* ---------- lines, with a crosshair that reads every series ---------- */
  function lines(host, spec) {
    const grid = document.createElement('div'); grid.className = 'viz-grid'; host.append(grid);
    const names = spec.panels[0].series.map(s => s.name), off = new Set(), draws = [];
    if (names.length > 1) legend(host, names, off, () => draws.forEach(d => d()));
    host.append(grid);
    spec.panels.forEach(p => {
      const cell = document.createElement('div'), { plot } = frame(cell, p);
      cell.append(plot); grid.append(cell);
      let geo;
      function draw() {
        const W = plot.clientWidth; if (!W) return;
        const H = 260, L = 46, R = 14, T = 8, B = 42;
        const live = p.series.filter((_, i) => !off.has(i));
        const xd = p.diagonal ? [0, 1] : span(p.x);
        let [a, b] = p.domain || span(live.flatMap(s => s.v).concat(live.length ? [] : [0, 1]));
        if (!p.domain) { const pad = (b - a) * .08 || .1; a = p.zero ? 0 : a - pad; b += pad; }
        const x = scale(xd[0], xd[1], L, W - R), y = scale(a, b, H - B, T);
        let g = ticks(a, b).map(t => `<line x1="${L}" x2="${W - R}" y1="${y(t)}" y2="${y(t)}" class="grid"/>` + text(L - 6, y(t) + 4, +t.toFixed(3), 'text-anchor="end" class="tick"')).join('');
        g += (p.x.length <= 8 && !p.numeric ? p.x : ticks(xd[0], xd[1], W < 350 ? 4 : 6)).map(t => text(x(t), H - B + 16, +(+t).toFixed(2), 'text-anchor="middle" class="tick"')).join('');
        if (p.ref != null) g += `<line x1="${L}" x2="${W - R}" y1="${y(p.ref)}" y2="${y(p.ref)}" class="ref"/>`;
        if (p.diagonal) g += `<line x1="${x(0)}" y1="${y(0)}" x2="${x(1)}" y2="${y(1)}" class="ref"/>`;
        p.series.forEach((s, i) => {
          if (off.has(i)) return;
          const pts = s.v.map((v, k) => v == null ? null : [x(p.x[k]), y(v)]).filter(Boolean);
          g += `<polyline points="${pts.map(q => q.join(',')).join(' ')}" fill="none" style="stroke:${col(i)}" stroke-width="2"/>`;
          if (pts.length < 20) g += pts.map(q => mark(i, q[0], q[1], 3.5)).join('');
        });
        g += text((L + W - R) / 2, H - 6, p.xlabel, 'text-anchor="middle" class="tick"');
        if (p.ylabel) g += text(12, (T + H - B) / 2, p.ylabel, `text-anchor="middle" class="tick" transform="rotate(-90 12 ${(T + H - B) / 2})"`);
        g += `<line class="cross" y1="${T}" y2="${H - B}" visibility="hidden"/>`;
        plot.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="${esc(p.title)}">${g}</svg>`;
        geo = { x };
      }
      plot.addEventListener('pointermove', e => {
        if (!geo) return;
        const svg = plot.firstChild, px = e.clientX - svg.getBoundingClientRect().left;
        let k = 0; p.x.forEach((v, i) => { if (Math.abs(geo.x(v) - px) < Math.abs(geo.x(p.x[k]) - px)) k = i; });
        const line = svg.querySelector('.cross'); line.setAttribute('x1', geo.x(p.x[k])); line.setAttribute('x2', geo.x(p.x[k])); line.setAttribute('visibility', 'visible');
        show(e, `<b>${esc(p.xlabel)}: ${+(+p.x[k]).toFixed(3)}</b>` + p.series.map((s, i) => off.has(i) ? '' : `<span><i style="background:${col(i)}"></i>${esc(s.name)}: <b>${num(s.v[k], p.digits)}</b></span>`).join(''));
      });
      plot.addEventListener('pointerleave', () => { hide(); const l = plot.querySelector('.cross'); if (l) l.setAttribute('visibility', 'hidden'); });
      draws.push(draw); watch(plot, draw);
    });
  }

  /* ---------- scatter on canvas: hover for the nearest point, drag with a mouse to zoom ---------- */
  const redraws = new Set();
  new MutationObserver(() => redraws.forEach(d => d())).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  function scatter(host, spec) {
    const bar = document.createElement('div'); bar.className = 'viz-bar';
    const note = document.createElement('span'); note.textContent = 'Drag to zoom.'; bar.append(note);
    const reset = document.createElement('button'); reset.type = 'button'; reset.textContent = 'Reset zoom'; reset.hidden = true; bar.append(reset);
    host.append(bar);
    const names = spec.panels[0].groups.map(g => g.name), off = new Set(), draws = [], zoom = [];
    if (names.length > 1) legend(host, names, off, () => draws.forEach(d => d()));
    const grid = document.createElement('div'); grid.className = 'viz-grid'; host.append(grid);
    const all = k => span(spec.panels.flatMap(p => p.groups.flatMap(g => g[k])));
    spec.panels.forEach((p, n) => {
      const cell = document.createElement('div'), { plot } = frame(cell, p), cv = document.createElement('canvas');
      cv.setAttribute('role', 'img'); cv.setAttribute('aria-label', p.title);
      plot.append(cv); cell.append(plot); grid.append(cell);
      const full = k => { const [a, b] = spec.shared ? all(k) : span(p.groups.flatMap(g => g[k])), pad = (b - a) * .04 || .1; return [a - pad, b + pad]; };
      const fx = full('x'), fy = full('y');
      let pts = [], geo, drag = null, hot = null;
      function draw() {
        const W = plot.clientWidth; if (!W) return;
        const H = Math.min(360, Math.max(240, W * .75)), L = spec.bare ? 6 : 52, R = 8, T = 8, B = spec.bare ? 6 : 40, dpr = devicePixelRatio || 1;
        cv.width = W * dpr; cv.height = H * dpr; cv.style.width = W + 'px'; cv.style.height = H + 'px';
        const c = cv.getContext('2d'), css = getComputedStyle(cv), v = s => css.getPropertyValue(s).trim();
        c.setTransform(dpr, 0, 0, dpr, 0, 0); c.clearRect(0, 0, W, H);
        const [xa, xb] = zoom[n] ? zoom[n].x : fx, [ya, yb] = zoom[n] ? zoom[n].y : fy;
        const x = spec.reverse ? scale(xb, xa, L, W - R) : scale(xa, xb, L, W - R), y = spec.reverse ? scale(yb, ya, H - B, T) : scale(ya, yb, H - B, T);
        c.font = `12px ${css.fontFamily}`; c.strokeStyle = v('--line'); c.lineWidth = 1; c.strokeRect(L, T, W - L - R, H - T - B);
        if (!spec.bare) {
          c.fillStyle = v('--muted'); c.textAlign = 'center';
          ticks(xa, xb, W < 350 ? 3 : 5).forEach(t => c.fillText(+t.toFixed(3), x(t), H - B + 15));
          c.fillText(spec.xlabel, (L + W - R) / 2, H - 6);
          c.textAlign = 'right'; ticks(ya, yb).forEach(t => c.fillText(+t.toFixed(3), L - 5, y(t) + 4));
          c.save(); c.translate(11, (T + H - B) / 2); c.rotate(-Math.PI / 2); c.textAlign = 'center'; c.fillText(spec.ylabel, 0, 0); c.restore();
        }
        c.save(); c.beginPath(); c.rect(L, T, W - L - R, H - T - B); c.clip();
        c.setLineDash([3, 4]); c.strokeStyle = v('--muted');
        if (p.vline != null) { c.beginPath(); c.moveTo(x(p.vline), T); c.lineTo(x(p.vline), H - B); c.stroke(); }
        if (p.hline != null) { c.beginPath(); c.moveTo(L, y(p.hline)); c.lineTo(W - R, y(p.hline)); c.stroke(); }
        c.setLineDash([]);
        const size = spec.size || 2; pts = [];
        p.groups.forEach((g, i) => {
          if (off.has(i)) return;
          c.fillStyle = v(COL[i % COL.length]); c.globalAlpha = g.x.length > 500 ? .45 : .8;
          g.x.forEach((gx, k) => {
            if (gx == null || g.y[k] == null) return;
            const px = x(gx), py = y(g.y[k]);
            pts.push([px, py, i, k]);
            if (i % 2) c.fillRect(px - size, py - size, 2 * size, 2 * size); else { c.beginPath(); c.arc(px, py, size, 0, 7); c.fill(); }
          });
        });
        c.globalAlpha = 1;
        if (hot) { c.strokeStyle = v('--ink'); c.lineWidth = 2; c.beginPath(); c.arc(hot[0], hot[1], 7, 0, 7); c.stroke(); }
        if (drag && drag.to) { c.strokeStyle = v('--ink'); c.lineWidth = 1; c.strokeRect(drag.from[0], drag.from[1], drag.to[0] - drag.from[0], drag.to[1] - drag.from[1]); }
        c.restore();
        const inv = (s, a, b) => px => a + (px - s(a)) / (s(b) - s(a)) * (b - a);
        geo = { ix: inv(x, xa, xb), iy: inv(y, ya, yb) };
      }
      const at = e => { const r = cv.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
      cv.addEventListener('pointerdown', e => { if (e.pointerType === 'mouse' && e.button === 0) { drag = { from: at(e) }; cv.setPointerCapture(e.pointerId); } });
      cv.addEventListener('pointerup', () => {
        const d = drag; drag = null;
        if (d && d.to && Math.abs(d.to[0] - d.from[0]) > 8 && Math.abs(d.to[1] - d.from[1]) > 8) {
          const sort = a => a.sort((m, k) => m - k);
          zoom[n] = { x: sort([geo.ix(d.from[0]), geo.ix(d.to[0])]), y: sort([geo.iy(d.from[1]), geo.iy(d.to[1])]) };
          reset.hidden = false;
        }
        draw();
      });
      const pointer = e => {
        const [mx, my] = at(e);
        if (drag) { drag.to = [mx, my]; hide(); return draw(); }
        let best = null, d = 144;
        for (const q of pts) { const dd = (q[0] - mx) ** 2 + (q[1] - my) ** 2; if (dd < d) { d = dd; best = q; } }
        hot = best; draw();
        if (!best) return hide();
        const g = p.groups[best[2]], k = best[3];
        show(e, `<b>${esc(g.labels ? g.labels[k] : g.name)}</b>` + (g.labels ? `<span><i style="background:${col(best[2])}"></i>${esc(g.name)}</span>` : '') +
          (spec.bare ? '' : `<span>${esc(spec.xlabel)}: ${g.x[k]}</span><span>${esc(spec.ylabel)}: ${g.y[k]}</span>`));
      };
      cv.addEventListener('pointermove', pointer); cv.addEventListener('click', pointer);
      cv.addEventListener('pointerleave', () => { hot = null; hide(); draw(); });
      draws.push(draw); redraws.add(draw); watch(plot, draw);
    });
    reset.onclick = () => { zoom.length = 0; reset.hidden = true; draws.forEach(d => d()); };
  }

  function make(host, spec) {
    if (spec.type === 'multi') return spec.items.forEach(s => { const d = document.createElement('div'); d.className = 'viz'; host.append(d); make(d, s); });
    if (spec.type === 'heat') heat(host, spec);
    else if (spec.type === 'lines') lines(host, spec);
    else if (spec.type === 'scatter') scatter(host, spec);
    else rows(host, spec, spec.type);
  }
  window.BLV = root => root.querySelectorAll('[data-viz]').forEach(el => { if (!el.childElementCount) make(el, V[el.dataset.viz]); });
})();
