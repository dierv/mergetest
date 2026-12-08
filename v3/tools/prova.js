/* Prove di difficoltà (8/12). L'utente: "generiamo una decina di livelli test con varie caratteristiche, e te li metto in ordine dal più
   facile al più difficile, così ti rendi conto della mia considerazione".
   10 livelli fatti da genera.js (make) con le cose che l'utente conosce già (cespugli, vasi, zolle, massi, formiche: blocco 101–200),
   ognuno con caratteristiche diverse, e TUTTI con le mosse per cui il giocatore medio simulato vince il 45% (il bravo almeno l'80%, a caso
   al massimo il 15%): per il simulatore sono uguali, così l'ordine dell'utente dice cosa pesa per lui (e dove il simulatore sbaglia).
   Uso: node v3/tools/prova.js   → scrive v3/prova.js (i livelli, in ordine sparso) e v3/tools/prova_dati.json (caratteristiche e numeri)

   Seconda serie (8/12, dopo la prima: tutte vinte al primo tentativo tranne la 8; l'utente: "prova 7 il livello è orribile, in poche mosse
   il tabellone è già vuoto", "anche la prova 8 la terra è praticamente inutile, in una mossa viene rimossa", "di difficile forse ce n'è uno
   solo"). Regole nuove di genera.js (righe di pezzi piene, zolle coperte col pezzo sepolto più alto, niente tabelloni che si svuotano o
   ostacoli tolti nelle prime mosse: solidStart) e difficoltà diverse per il simulatore, dal 45% al 18% del medio: a fine prova l'utente
   dice se era facile, giusta o difficile. La prima serie è in prova_dati_1.json. */
'use strict';
const fs = require('fs'), path = require('path');
const G = require('./genera.js'), T = require('./taratura.js');

const SET = 2;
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
/* le caratteristiche da avere, una per prova (la prima che va bene fra i livelli generati), e quanto vince il medio */
const fig = f => f.figura, bushes = f => !f.figura && f.obst.includes('bush') && f.thick >= 2;
const WANT = [
  ['figura 45%', fig, 0.45], ['figura 30%', fig, 0.30], ['figura 18%', fig, 0.18],
  ['cespugli 45%', bushes, 0.45], ['cespugli 25%', bushes, 0.25],
  ['zolle 35%', f => f.obst.includes('zolla') && f.zolle >= 2 && !f.figura, 0.35],
  ['vasi 30%', f => f.obst.includes('vase') && !f.figura, 0.30],
  ['formiche 35%', f => f.obst.includes('ant'), 0.35],
  ['pezzi e ostacoli 20%', f => f.make >= 1 && f.obst !== 'nessuno' && !f.figura, 0.20],
  ['massi 30%', f => f.massi >= 2 && !f.figura, 0.30],
];

const ROUND1 = [120, 121, 148, 130, 127, 136, 144, 132, 129, 139];
const cands = [];
for (let n = 120; n <= 199; n++) for (let tr = 0; tr < 6; tr++) {
  if (SET > 1 && ROUND1.includes(n)) continue;                       /* niente livelli già visti nella prima serie */
  let L; try { L = G.make(n, n * 1000 + 500 + (SET - 1) * 100 + tr, {}); } catch (e) { continue; }
  L.seed = 1000 + n * 7919;
  if (G.hasPairs(L) || !G.solidStart(L)) continue;
  if (L.goals.some(g => g.zolla) && !(L.map || []).some(r => /\bz\d/.test(r))) continue;
  cands.push({ n, tr, L, f: feats(L) });
}
/* le mosse per il 45% del medio; si tengono solo livelli "giusti": il bravo vince almeno l'80%, a caso al massimo il 15% */
function measure(L0, i, TARGET) {
  const L = JSON.parse(JSON.stringify(L0)); delete L.hard; delete L.name;
  L.seed = 5000 + SET * 100000 + i * 7919;
  if (!G.solidStart(L)) return null;                                  /* coi pezzi della prova */
  const med = T.need(L, 120, 'medio');
  let m = 10, d = Infinity;
  for (let k = 10; k <= 80; k++) { const w = T.winRate(med, k), e = Math.abs(w - TARGET); if (e < d - 1e-9 || (Math.abs(e - d) < 1e-9 && w >= TARGET)) { d = e; m = k; } }
  L.moves = m;
  const bra = T.need(L, 60, 'bravo'), cas = T.need(L, 60, 'caso');
  return { L, medio: T.winRate(med, m), bravo: T.winRate(bra, m), caso: T.winRate(cas, m) };
}
const used = new Set(), out = [], meta = [];
WANT.forEach(([kind, ok, target]) => {
  const i = out.length;
  for (const c of cands) {
    if (used.has(c.n) || !ok(c.f) || c.f.makeN > 4) continue;          /* niente «una fusione dietro l'altra»: al massimo 4 pezzi da fare */
    const r = measure(c.L, i, target);
    if (!r || r.bravo < 0.8 * (target / 0.45) || r.caso > 0.15 || r.L.moves > (kind.startsWith('formiche') ? 45 : 35)) continue;   /* niente livelli lunghissimi (le formiche devono scendere) */
    used.add(c.n); out.push(r.L);
    meta.push({ kind, target: Math.round(target * 100), from: c.n, moves: r.L.moves, medio: Math.round(r.medio * 100), bravo: Math.round(r.bravo * 100), caso: Math.round(r.caso * 100), f: c.f, goals: r.L.goals, map: r.L.map });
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
  '/* Prove di difficoltà (8/12): fatte da tools/prova.js, serie ' + SET + '. 10 livelli diversi; l\'utente li gioca da ?prova e dice\n' +
  '   com\'erano. Le caratteristiche e quanto vince il giocatore medio simulato sono in tools/prova_dati.json. */\n' +
  'window.V3_PROVA_SET = ' + SET + ';\nwindow.V3_PROVA = ' + JSON.stringify(levels) + ';\n');
fs.writeFileSync(path.join(__dirname, 'prova_dati.json'), JSON.stringify(info, null, 1));
console.log('ordine:', info.map(x => x.prova + '=' + x.kind).join(', '));
