/* Ritaratura dei livelli già fatti (8/12). L'utente: "son tarate male le difficoltà. é molto difficile il livello 159 mentre é
   facilissimo il 160, rivedi la designazione facile/difficile con i livelli attuali".
   Tiene tabelloni, obiettivi e pezzi di adesso; rifà le mosse e sposta «Difficile» dove serve (regole sotto, a «Scelta»). Al buio +15%,
   come in genera.js (il simulatore vede tutto, il giocatore no).
   Uso: node v3/tools/ritara.js 25-800 [--partite=100] [--pari | --dispari] --out=/tmp/r1.json    misura (lento: ~1 s a livello)
        node v3/tools/ritara.js --scegli /tmp/r1.json /tmp/r2.json [--mostra=150-170] [--scrivi]   sceglie (e scrive in livelli.js)
   --scrivi una volta sola dopo la misura: rifatto, sposterebbe di nuovo «Difficile» partendo dai posti nuovi. */
'use strict';
const fs = require('fs'), path = require('path');
const T = require('./taratura.js');
const LEVELS = require('../livelli.js');
const FILE = path.join(__dirname, '..', 'livelli.js');
const arg = k => { const a = process.argv.find(x => x.startsWith('--' + k + '=')); return a ? a.slice(k.length + 3) : null; };
const inf = a => a.map(x => x === null ? Infinity : x);                 /* nel JSON Infinity diventa null */

/* Scelta (8/12). Nessun livello normale diventa più difficile: si aggiungono mosse solo dove il medio vince meno del 35% (fino a
   circa il 45%, finché a caso si vince al massimo il 10%: l'utente il 7/12 non voleva livelli che si vincono giocando a caso).
   I difficili stanno fra il 20% e il 36% (fuori: verso il 28%); quello dopo un difficile almeno il 50% (verso il 60%); le novità
   almeno il 65%. «Difficile» si sposta al livello più duro fra i due prima e i due dopo (giocato da normale: almeno 5 punti sotto),
   tranne l'ultimo del blocco; il 159 lo dice l'utente. */
const BAND = { normale: [0.35, 9, 0.45, 0.10], difficile: [0.20, 0.36, 0.28, 0.05], dopo: [0.50, 9, 0.60, 0.12], 'novità': [0.65, 9, 0.80, 0.15] };
const FIXED = new Set([159]);                                          /* spostato a mano dal 160: 5 tentativi contro 1 (statistiche dell'8/12) */
const kOf = n => (n - 1) % 100 + 1;
function closest(med, tgt, a, b) {
  let best = a, d = Infinity;
  for (let k = a; k <= b; k++) { const w = T.winRate(med, k), e = Math.abs(w - tgt); if (e < d - 1e-9 || (Math.abs(e - d) < 1e-9 && w >= tgt)) { best = k; d = e; } }
  return best;
}
function tuneOne(kind, cur, med, cas) {
  const [lo, hi, tgt, cap] = BAND[kind], w = T.winRate(med, cur);
  if (w < lo) { let top = cur; while (top < 120 && T.winRate(cas, top + 1) <= cap) top++; return Math.max(cur, closest(med, tgt, cur, top)); }
  if (w > hi) return Math.max(10, closest(med, tgt, 10, cur));
  return cur;
}
if (process.argv.includes('--scegli')) {
  const meas = {};
  process.argv.filter(f => f.endsWith('.json')).forEach(f => JSON.parse(fs.readFileSync(f, 'utf8')).forEach(r => { meas[r.n] = { med: inf(r.med), cas: inf(r.cas) }; }));
  const cur = n => LEVELS[n - 1].dark ? Math.round(LEVELS[n - 1].moves / 1.15) : LEVELS[n - 1].moves;   /* al buio il simulatore gioca con meno mosse */
  const hard = LEVELS.map(L => !!L.hard), moved = [];
  /* 1. dove sta «Difficile» */
  LEVELS.forEach((L, i) => {
    const n = i + 1; if (!L.hard || kOf(n) === 100 || !meas[n]) return;
    const asNormal = c => { const m = meas[c]; return T.winRate(m.med, tuneOne('normale', cur(c), m.med, m.cas)); };
    let best = n;
    if (!FIXED.has(n)) {
      let wb = asNormal(n) - 0.05;
      for (let c = n - 2; c <= n + 2; c++) {
        if (c === n || !meas[c] || LEVELS[c - 1].easy || kOf(c) < 2 || kOf(c) > 98 || hard[c - 2] && c - 1 !== n || hard[c] && c + 1 !== n) continue;
        const w = asNormal(c); if (w < wb) { wb = w; best = c; }
      }
    }
    if (best !== n) { hard[n - 1] = false; hard[best - 1] = true; moved.push(n + '→' + best); }
  });
  /* 2. le mosse */
  const moves = LEVELS.map(L => L.moves), rows = [];
  Object.keys(meas).map(Number).sort((a, b) => a - b).forEach(n => {
    const L = LEVELS[n - 1], m = meas[n];
    const kind = L.easy ? 'novità' : hard[n - 1] ? 'difficile' : hard[n - 2] ? 'dopo' : 'normale';
    const k = tuneOne(kind, cur(n), m.med, m.cas), mv = L.dark ? Math.round(k * 1.15) : k;
    moves[n - 1] = mv;
    rows.push({ n, kind, old: L.moves, mv, wOld: T.winRate(m.med, cur(n)), wNew: T.winRate(m.med, k), cOld: T.winRate(m.cas, cur(n)), cNew: T.winRate(m.cas, k) });
  });
  const pc = x => Math.round(x * 100);
  console.log('«Difficile» spostato in', moved.length, 'blocchi di 6:', moved.join(' '));
  ['normale', 'difficile', 'dopo', 'novità'].forEach(k => {
    const r = rows.filter(x => x.kind === k); if (!r.length) return;
    const q = (a, p) => { const s = a.slice().sort((x, y) => x - y); return pc(s[Math.min(s.length - 1, Math.floor(s.length * p))]); };
    const o = r.map(x => x.wOld), w = r.map(x => x.wNew);
    console.log(`${k.padEnd(9)} ${String(r.length).padStart(3)}  medio prima ${q(o, .1)}–${q(o, .5)}–${q(o, .9)}%  ora ${q(w, .1)}–${q(w, .5)}–${q(w, .9)}%` +
      `  a caso ora ${q(r.map(x => x.cNew), .5)}–${q(r.map(x => x.cNew), .9)}%  mosse in più ${r.filter(x => x.mv > x.old).length}, in meno ${r.filter(x => x.mv < x.old).length}`);
  });
  const show = arg('mostra'); if (show) { const [a, b] = show.split('-').map(Number); rows.filter(x => x.n >= a && x.n <= b).forEach(x => console.log(String(x.n).padStart(3), x.kind.padEnd(9), x.old, '→', x.mv, ` medio ${pc(x.wOld)}% → ${pc(x.wNew)}%  a caso ${pc(x.cOld)}% → ${pc(x.cNew)}%`)); }
  if (process.argv.includes('--scrivi')) {
    let src = fs.readFileSync(FILE, 'utf8'), k = 0;
    src = src.replace(/moves: \d+(, hard: true)?/g, () => { const s = 'moves: ' + moves[k] + (hard[k] ? ', hard: true' : ''); k++; return s; });
    if (k !== LEVELS.length) throw new Error('mosse trovate ' + k + ' invece di ' + LEVELS.length);
    fs.writeFileSync(FILE, src);
    console.log('scritte in livelli.js: mosse cambiate in', rows.filter(x => x.mv !== x.old).length, 'livelli,', moved.length, '«Difficile» spostati');
  }
  return;
}

const [a, b] = (process.argv.find(x => /^\d+-\d+$/.test(x)) || '25-800').split('-').map(Number);
const games = +(arg('partite') || 100), out = arg('out') || '/tmp/ritara.json';
const only = process.argv.includes('--pari') ? 0 : process.argv.includes('--dispari') ? 1 : -1;
const res = [];
for (let n = a; n <= b; n++) {
  if (only >= 0 && n % 2 !== only) continue;
  const L = LEVELS[n - 1];
  res.push({ n, med: T.need(L, games, 'medio'), cas: T.need(L, 60, 'caso') });
  if (res.length % 10 === 0) fs.writeFileSync(out, JSON.stringify(res));
}
fs.writeFileSync(out, JSON.stringify(res));
console.log('fatto', res.length);
