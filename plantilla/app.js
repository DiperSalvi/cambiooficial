{
const TC = Object.assign({}, window.TC); let KEYS = [], LAST = '';
const MES = ['enero','febrero','marzo','abril','mayo','junio','julio','agosto','septiembre','octubre','noviembre','diciembre'];
const DIA = ['domingo','lunes','martes','miércoles','jueves','viernes','sábado'];
const $ = id => document.getElementById(id);
const P = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const K = d => d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
const F = s => { const d = P(s); return `${DIA[d.getDay()]} ${d.getDate()} de ${MES[d.getMonth()]} de ${d.getFullYear()}`; };
const FS = s => { const d = P(s); return `${d.getDate()} ${MES[d.getMonth()].slice(0, 3)}`; };
const r3 = v => v.toFixed(3);
const money = (v, c) => (c === 'USD' ? 'US$ ' : 'S/ ') + v.toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const el = (t, c, x) => { const e = document.createElement(t); if (c) e.className = c; if (x != null) e.textContent = x; return e; };
const prevKey = k => { const d = P(k); d.setDate(d.getDate() - 1); return K(d); };
const reindex = () => { KEYS = Object.keys(TC).sort(); LAST = KEYS[KEYS.length - 1]; };
// Regla SUNAT: sin publicación ese día, vale el del día inmediato anterior.
const rateFor = s => { if (!s) s = LAST; if (s > LAST) return { err: 'SUNAT aún no publica esa fecha. El último es del ' + F(LAST) + '.' };
  if (s < KEYS[0]) return { err: 'Hay datos desde el ' + F(KEYS[0]) + '.' };
  let k = s; const d = P(s); for (let i = 0; i < 10 && !TC[k]; i++) { d.setDate(d.getDate() - 1); k = K(d); }
  return TC[k] ? { k, c: TC[k][0], v: TC[k][1], prev: k !== s } : { err: 'Sin dato para esa fecha.' }; };
const chg = (a, b) => { const x = +(a - b).toFixed(3); return x > 0 ? ['u', '▲ ' + r3(x)] : x < 0 ? ['d', '▼ ' + r3(-x)] : ['e', 'igual que ayer']; };

const charts = [];
const chart = (svg, keysFn, opt = {}) => {
  const draw = () => {
    const keys = keysFn(); if (!keys.length) return;
    const W = svg.clientWidth || 600, H = svg.clientHeight || 200, pad = { l: opt.small ? 4 : 46, r: opt.small ? 6 : 14, t: 16, b: opt.small ? 4 : 26 };
    const vals = keys.flatMap(k => TC[k]); let mn = Math.min(...vals), mx = Math.max(...vals); const sp = (mx - mn) || .01; mn -= sp * .1; mx += sp * .1;
    const X = i => pad.l + (W - pad.l - pad.r) * (keys.length < 2 ? .5 : i / (keys.length - 1)), Y = v => pad.t + (H - pad.t - pad.b) * (1 - (v - mn) / (mx - mn));
    const line = j => keys.map((k, i) => (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(TC[k][j]).toFixed(1)).join('');
    const cs = getComputedStyle(svg), acc = cs.getPropertyValue('--acc').trim(), dusk = cs.getPropertyValue('--dusk').trim(), mut = cs.getPropertyValue('--mut').trim();
    let g = '';
    if (!opt.small) {
      for (let i = 0; i <= 4; i++) { const v = mn + (mx - mn) * i / 4, y = Y(v); g += `<line x1="${pad.l}" x2="${W - pad.r}" y1="${y}" y2="${y}" stroke="${mut}" stroke-opacity=".2"/><text x="${pad.l - 8}" y="${y + 4}" font-size="11" fill="${mut}" text-anchor="end">${v.toFixed(3)}</text>`; }
      const step = Math.max(1, Math.ceil(keys.length / (W < 520 ? 4 : 7)));
      keys.forEach((k, i) => { if (i % step === 0) g += `<text x="${X(i)}" y="${H - 6}" font-size="11" fill="${mut}" text-anchor="${i === 0 ? 'start' : X(i) > W - 40 ? 'end' : 'middle'}">${FS(k)}</text>`; });
    }
    g += `<path d="${line(1)}L${X(keys.length - 1)} ${H - pad.b}L${X(0)} ${H - pad.b}Z" fill="${acc}" fill-opacity=".12"/>`;
    if (!opt.small) g += `<path d="${line(0)}" fill="none" stroke="${dusk}" stroke-width="1.8"/>`;
    g += `<path d="${line(1)}" fill="none" stroke="${acc}" stroke-width="2.4"/><circle cx="${X(keys.length - 1)}" cy="${Y(TC[keys[keys.length - 1]][1])}" r="4.5" fill="${acc}"/>`;
    if (!opt.small) {
      const iMx = keys.reduce((b, k, i) => TC[k][1] > TC[keys[b]][1] ? i : b, 0), iMn = keys.reduce((b, k, i) => TC[k][0] < TC[keys[b]][0] ? i : b, 0);
      const lx = x => Math.min(W - 64, Math.max(pad.l + 44, x));
      g += `<text x="${lx(X(iMx))}" y="${Y(TC[keys[iMx]][1]) - 9}" font-size="12" font-weight="700" fill="${acc}" text-anchor="middle">máx ${r3(TC[keys[iMx]][1])}</text><text x="${lx(X(iMn))}" y="${Y(TC[keys[iMn]][0]) + 19}" font-size="12" font-weight="700" fill="${dusk}" text-anchor="middle">mín ${r3(TC[keys[iMn]][0])}</text>`;
    }
    svg.setAttribute('viewBox', `0 0 ${W} ${H}`); svg.innerHTML = g;
  };
  const ro = new ResizeObserver(draw); ro.observe(svg); charts.push(draw); draw();
};

const render = () => {
  reindex();
  if ($('h-c')) {
    const t = TC[LAST], y = TC[prevKey(LAST)] || t;
    $('h-date').textContent = F(LAST);
    $('h-c').textContent = r3(t[0]); $('h-v').textContent = r3(t[1]);
    [['h-cc', 0], ['h-vc', 1]].forEach(([id, i]) => { const [c, x] = chg(t[i], y[i]); $(id).className = c; $(id).textContent = x; });
    if ($('q-m')) fillMonths();
  }
  if ($('cv-d')) { $('cv-d').max = LAST; $('cv-d').min = KEYS[0]; if (!$('cv-d').value || $('cv-d').dataset.auto) { $('cv-d').value = document.body.dataset.fecha || LAST; if (!document.body.dataset.fecha) $('cv-d').dataset.auto = 1; } }
  charts.forEach(d => d()); conv && conv(); facts && facts(); table && table();
};

// Conversor
let conv = null;
if ($('cv-a')) {
  let dir = 'USD';
  conv = () => {
    const a = parseFloat(String($('cv-a').value).replace(/,/g, '')) || 0, R = rateFor($('cv-d').value), t = $('cv-t').dataset.v;
    $('cv-u').textContent = dir === 'USD' ? 'US$' : 'S/'; $('cv-u2').textContent = dir === 'USD' ? 'S/' : 'US$';
    if (R.err) { $('cv-o').textContent = '—'; $('cv-s').textContent = R.err; return; }
    const rate = t === 'v' ? R.v : R.c, res = dir === 'USD' ? a * rate : a / rate;
    $('cv-o').textContent = res.toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    $('cv-s').textContent = `${t === 'v' ? 'Venta' : 'Compra'} ${r3(rate)} · ${F(R.k)}` + (R.prev ? ' (día sin publicación: vale el anterior)' : '');
  };
  $('cv-sw').onclick = () => { dir = dir === 'USD' ? 'PEN' : 'USD'; conv(); };
  $('cv-t').querySelectorAll('button').forEach(b => b.onclick = () => { $('cv-t').dataset.v = b.dataset.v; $('cv-t').querySelectorAll('button').forEach(x => x.classList.toggle('on', x === b)); conv(); });
  $('cv-a').addEventListener('input', conv); $('cv-d').addEventListener('input', () => { delete $('cv-d').dataset.auto; conv(); });
}

// Facturas en lote
let facts = null;
if ($('fx-in')) {
  let rows = [];
  const parseLine = l => {
    const m = l.trim().match(/^(\d{1,2})[\/\-.](\d{1,2})[\/\-.](\d{4})[\s;,\t]+(.+)$/) || l.trim().match(/^(\d{4})-(\d{1,2})-(\d{1,2})[\s;,\t]+(.+)$/);
    if (!m) return null; let d, mo, y; if (m[1].length === 4) [y, mo, d] = [m[1], m[2], m[3]]; else [d, mo, y] = [m[1], m[2], m[3]];
    const amt = parseFloat(m[4].replace(/[^\d.,-]/g, '').replace(/,(?=\d{3}(\D|$))/g, '').replace(',', '.'));
    return isFinite(amt) ? { k: `${y}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`, a: amt } : null;
  };
  facts = () => {
    rows = []; let tot = 0, bad = 0; $('fx-b').innerHTML = '';
    $('fx-in').value.split('\n').filter(l => l.trim()).forEach(l => { const p = parseLine(l), tr = el('tr');
      if (!p) { bad++; const td = el('td', 'err', 'No entendí: ' + l.slice(0, 30)); td.colSpan = 4; tr.append(td); $('fx-b').append(tr); return; }
      const R = rateFor(p.k); if (R.err) { bad++; tr.append(el('td', '', p.k.split('-').reverse().join('/'))); const td = el('td', 'err', R.err); td.colSpan = 3; tr.append(td); $('fx-b').append(tr); return; }
      const s = p.a * R.v; tot += s; rows.push([p.k, p.a, R.v, s]);
      tr.append(el('td', '', p.k.split('-').reverse().join('/')), el('td', 'n', p.a.toLocaleString('es-PE', { minimumFractionDigits: 2 })), el('td', 'n', r3(R.v)), el('td', 'n', s.toLocaleString('es-PE', { minimumFractionDigits: 2, maximumFractionDigits: 2 }))); $('fx-b').append(tr); });
    $('fx-tot').textContent = money(tot, 'PEN'); $('fx-n').textContent = rows.length + ' facturas' + (bad ? ` · ${bad} con error` : '');
  };
  $('fx-in').addEventListener('input', facts);
  $('fx-copy').onclick = e => { const csv = 'fecha\tdolares\ttipo_cambio_venta\tsoles\n' + rows.map(r => [r[0].split('-').reverse().join('/'), r[1].toFixed(2), r3(r[2]), r[3].toFixed(2)].join('\t')).join('\n');
    navigator.clipboard?.writeText(csv).then(() => { e.target.textContent = '¡Copiado! Pégalo en Excel'; setTimeout(() => e.target.textContent = 'Copiar a Excel', 1600); }).catch(() => {}); };
}

// Tabla por mes
let table = null;
const fillMonths = () => { const s = $('q-m'), cur = s.value; const ms = [...new Set(KEYS.map(k => k.slice(0, 7)))].reverse();
  if (s.options.length !== ms.length) { s.innerHTML = ''; ms.forEach(m => { const o = el('option', '', MES[+m.slice(5) - 1] + ' ' + m.slice(0, 4)); o.value = m; s.append(o); }); s.value = cur && ms.includes(cur) ? cur : ms[0]; } };
if ($('q-m')) {
  table = () => { const m = $('q-m').value || LAST.slice(0, 7), ks = KEYS.filter(k => k.startsWith(m)); $('q-b').innerHTML = '';
    ks.slice().reverse().forEach(k => { const tr = el('tr'), pv = TC[prevKey(k)]; tr.append(el('td', '', F(k)), el('td', 'n', r3(TC[k][0])), el('td', 'n', r3(TC[k][1])));
      const td = el('td', 'n chg'); if (pv) { const [c, x] = chg(TC[k][1], pv[1]); td.classList.add(c); td.textContent = c === 'e' ? '=' : x; } tr.append(td); $('q-b').append(tr); });
    const v = ks.map(k => TC[k][1]), c = ks.map(k => TC[k][0]);
    $('q-s').textContent = ks.length ? `Promedio venta ${r3(v.reduce((a, b) => a + b) / v.length)} · compra ${r3(c.reduce((a, b) => a + b) / c.length)} · máx ${r3(Math.max(...v))} · mín ${r3(Math.min(...c))}` : ''; };
  $('q-m').addEventListener('input', table);
}

// Gráficos
let range = 30;
document.querySelectorAll('svg[data-chart]').forEach(svg => {
  const p = svg.dataset.chart;
  chart(svg, () => p === 'range' ? KEYS.slice(-range) : p.startsWith('last') ? KEYS.slice(-+p.slice(4)) : KEYS.filter(k => k.startsWith(p)), { small: 'small' in svg.dataset });
});
document.querySelectorAll('[data-range]').forEach(b => b.onclick = () => { range = +b.dataset.range; document.querySelectorAll('[data-range]').forEach(x => x.classList.toggle('on', x === b)); charts.forEach(d => d()); });

render();

// En vivo: cada 10 minutos la página revisa si la fábrica publicó un dato nuevo y se actualiza sola.
(() => {
  const live = $('live'); const set = (cls, txt) => { if (live) { live.className = 'live ' + cls; live.lastChild.textContent = txt; } };
  const meta = () => window.TC_META ? 'En vivo · actualizado ' + new Date(window.TC_META.actualizado).toLocaleString('es-PE', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }) : '';
  set('on', meta());
  const poll = async () => { try { const r = await fetch((window.TC_BASE || '') + 'datos.json?t=' + Date.now(), { cache: 'no-store' }); if (!r.ok) return; const j = await r.json();
    Object.entries(j.tc).forEach(([k, v]) => TC[k] = v); window.TC_META = { actualizado: j.actualizado }; render(); set('on', meta()); } catch (e) {} };
  setInterval(poll, 10 * 60 * 1000);
})();
}
