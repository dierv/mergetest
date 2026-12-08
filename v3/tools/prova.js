/* Prove di difficoltà (8/12). L'utente: "generiamo una decina di livelli test con varie caratteristiche, e te li metto in ordine dal più
   facile al più difficile, così ti rendi conto della mia considerazione".
   10 livelli fatti da genera.js (make) con le cose che l'utente conosce già (cespugli, vasi, zolle, massi, formiche: blocco 101–200),
   ognuno con caratteristiche diverse, e TUTTI con le mosse per cui il giocatore medio simulato vince il 45% (il bravo almeno l'80%, a caso
   al massimo il 15%): per il simulatore sono uguali, così l'ordine dell'utente dice cosa pesa per lui (e dove il simulatore sbaglia).
   Uso: node v3/tools/prova.js   → scrive v3/prova.js (i livelli, in ordine sparso) e v3/tools/prova_dati.json (caratteristiche e numeri) */
'use strict';
const fs = require('fs'), path = require('path');
const G = require('./genera.js'), T = require('./taratura.js');

const TARGET = 0.45;
const tokens = L => (L.map || []).join(' ').split(/\s+/);
function feats(L) {
  const t = tokens(L), g = L.goals || [];
  const make = g.filter(x => x.make), obst = g.filter(x => !x.make);
  return {
    goals: g.length, make: make.length, makeMax: Math.max(0, ...make.map(x => x.make)), makeN: make.reduce((a, x) => a + x.n, 0),
    obst: obst.map(x => Object.keys(x)[0]).join('+') || 'nessuno',
    thick: t.filter(x => /^B\d*$/.test(x)).length, thin: t.filter(x => /^b\d*$/.test(x)).length,
    vasi: t.filter(x => /^v\d*$/.test(x)).length, zolle: t.filter(x => /^z\d/.test(x)).length, massi: t.filter(x => x === 'm').length,
    formiche: t.filter(x => x === 'f').length, righe: (L.map || []).length, figura: !!L.hard,
    pezzi: t.filter(x => /^\d+$/.test(x)).length,
  };
}
/* le caratteristiche da avere, una per prova (la prima che va bene fra i livelli generati) */
const WANT = [
  ['solo pezzi', f => f.obst === 'nessuno' || (f.obst === 'bush' && f.thick === 0 && f.thin <= 4 && f.make >= 2)],
  ['pezzo grande', f => f.makeMax >= 7 || (f.makeMax >= 6 && f.makeN >= 2)],
  ['figura difficile', f => f.figura && f.obst.includes('+')],
  ['figura difficile 2', f => f.figura && f.thick >= 3],
  ['cespugli fitti', f => !f.figura && f.thick >= 4],
  ['vasi', f => f.obst.includes('vase') && f.vasi >= 3],
  ['formiche', f => f.obst.includes('ant')],
  ['zolle', f => f.obst.includes('zolla') && f.zolle >= 4],
  ['tre obiettivi', f => f.goals >= 3 && !f.figura],
  ['massi', f => f.massi >= 2],
];

const cands = [];
for (let n = 120; n <= 199; n++) for (let tr = 0; tr < 3; tr++) {
  let L; try { L = G.make(n, n * 1000 + 500 + tr, {}); } catch (e) { continue; }
  if (G.hasPairs(L)) continue;
  if (L.goals.some(g => g.zolla) && !(L.map || []).some(r => /\bz\d/.test(r))) continue;
  cands.push({ n, tr, L, f: feats(L) });
}
/* le mosse per il 45% del medio; si tengono solo livelli "giusti": il bravo vince almeno l'80%, a caso al massimo il 15% */
function measure(L0, i) {
  const L = JSON.parse(JSON.stringify(L0)); delete L.hard; delete L.name;
  L.seed = 5000 + i * 7919;
  const med = T.need(L, 120, 'medio');
  let m = 10, d = Infinity;
  for (let k = 10; k <= 80; k++) { const w = T.winRate(med, k), e = Math.abs(w - TARGET); if (e < d - 1e-9 || (Math.abs(e - d) < 1e-9 && w >= TARGET)) { d = e; m = k; } }
  L.moves = m;
  const bra = T.need(L, 60, 'bravo'), cas = T.need(L, 60, 'caso');
  return { L, medio: T.winRate(med, m), bravo: T.winRate(bra, m), caso: T.winRate(cas, m) };
}
const used = new Set(), out = [], meta = [];
WANT.forEach(([kind, ok]) => {
  const i = out.length;
  for (const c of cands) {
    if (used.has(c.n) || !ok(c.f) || (kind !== 'solo pezzi' && WANT[0][1](c.f))) continue;
    const r = measure(c.L, i);
    if (r.bravo < 0.8 || r.caso > 0.15) continue;
    used.add(c.n); out.push(r.L);
    meta.push({ kind, from: c.n, moves: r.L.moves, medio: Math.round(r.medio * 100), bravo: Math.round(r.bravo * 100), caso: Math.round(r.caso * 100), f: c.f, goals: r.L.goals, map: r.L.map });
    console.log(kind.padEnd(18), 'dal', c.n, 'mosse', r.L.moves, 'medio', meta[i].medio + '%', 'bravo', meta[i].bravo + '%', 'a caso', meta[i].caso + '%', JSON.stringify(r.L.goals), JSON.stringify(r.L.map));
    return;
  }
  console.log('nessun livello per', kind);
});

/* ordine sparso ma fisso, così «Prova 3» è sempre la stessa */
let sd = 77; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
const order = out.map((_, i) => i).sort(() => rnd() - 0.5);
const levels = order.map((i, k) => Object.assign({ name: 'Prova ' + (k + 1) }, out[i]));
const info = order.map((i, k) => Object.assign({ prova: k + 1 }, meta[i]));
fs.writeFileSync(path.join(__dirname, '..', 'prova.js'),
  '/* Prove di difficoltà (8/12): fatte da tools/prova.js. 10 livelli diversi, tutti al 45% per il giocatore medio simulato; l\'utente li\n' +
  '   gioca da ?prova e li mette in ordine dal più facile al più difficile. Le caratteristiche sono in tools/prova_dati.json. */\n' +
  'window.V3_PROVA = ' + JSON.stringify(levels) + ';\n');
fs.writeFileSync(path.join(__dirname, 'prova_dati.json'), JSON.stringify(info, null, 1));
console.log('ordine:', info.map(x => x.prova + '=' + x.kind).join(', '));
