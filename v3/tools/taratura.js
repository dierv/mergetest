/* Taratura dei livelli della prova V3: giocatori simulati che giocano davvero con la logica del gioco (logica.js).
   - "bravo": sceglie sempre la colonna migliore secondo una valutazione semplice;
   - "medio": la migliore 6 volte su 10, la seconda 2,5 su 10, una qualsiasi 1,5 su 10.
   Per ogni livello cerca le mosse minime con cui il medio vince almeno il 62% delle partite (42% per i livelli "difficile"; fino al 5/12 70% e 50%).
   Uso: node v3/tools/taratura.js [partite=400] [--scrivi]   (--scrivi mette le mosse in livelli.js) */
'use strict';
const fs = require('fs'), path = require('path');
const V = require('../logica.js');
const LEVELS = require('../livelli.js');

function score(s, c) {
  const t = V.clone(s);
  const g0 = t.goals.map(g => g.got);
  const hp = g => g.reduce((a, x) => a + (x && x.bush ? x.bush : x && x.vase ? x.vase : 0), 0);   /* cespugli e vasi */
  const hp0 = hp(t.grid);
  t.rovoHit = false;
  const { steps, combo } = V.act(t, c, s.cur);   /* anche gli speciali (5/12 sera) */
  let v = 0;
  t.goals.forEach((g, k) => { v += (Math.min(g.got, g.n) - Math.min(g0[k], g.n)) * (g.type === 'make' ? 120 : 45); });
  const hp1 = hp(t.grid);
  v += (hp0 - hp1) * 15;
  steps.forEach(st => { if (st.t === 'merge') v += 6 + st.g * 2; });
  v += combo * 3;
  /* ostacoli del 6/12: formiche più giù, niente pezzi bruciati, niente pezzi sulla palude */
  const antD = g => g.reduce((a, x, i) => a + (x && x.ant ? Math.floor(i / t.C) : 0), 0);
  v += (antD(t.grid) - antD(s.grid)) * 10;
  steps.forEach(st => { if (st.t === 'burn') v -= 14 * st.items.length; if (st.t === 'ant') v += 30; });
  if (t.sw) t.grid.forEach((x, i) => { if (t.sw[i] && x && x.g) v -= 5; });
  t.grid.forEach((x, i) => {                                          /* un pezzo fermo accanto a un rovo verrà inglobato */
    if (!x || !x.g) return; const r = Math.floor(i / t.C), c = i % t.C;
    if ([[1, 0], [0, -1], [0, 1], [-1, 0]].some(([a, b]) => { const y = V.at(t, r + a, c + b); return y && y.rovo; })) v -= 6;
  });
  if (!t.rovoHit && t.grid.some(x => x && x.rovo)) v -= 25;           /* 6/12: se non colpisci un rovo, cresce */
  steps.forEach(st => { if (st.t === 'merge' && st.k >= 3 && s.sp) v += 30 * (st.k - 2); });   /* 3+ pezzi insieme danno uno speciale (6/12) */
  /* altezza: colonne alte = pericolo */
  for (let cc = 0; cc < t.C; cc++) {
    const h = t.R - 1 - V.landRow(t, cc);
    if (h >= t.R - 2) v -= (h - (t.R - 3)) ** 2 * 12;
  }
  /* pezzi piccoli sepolti sotto pezzi più grandi: difficili da unire */
  for (let r = 1; r < t.R; r++) for (let cc = 0; cc < t.C; cc++) {
    const x = V.at(t, r, cc), up = V.at(t, r - 1, cc);
    if (x && x.g && up && up.g && up.g > x.g) v -= 3 * (up.g - x.g);
  }
  /* il prossimo pezzo troverà un compagno? */
  let ok = 0;
  for (let cc = 0; cc < t.C; cc++) {
    const r = V.landRow(t, cc); if (r < 0) continue;
    for (const [dr, dc] of [[1, 0], [0, -1], [0, 1]]) { const x = V.at(t, r + dr, cc + dc); if (x && x.g === s.next) { ok = 1; break; } }
  }
  v += ok * 5;
  return v;
}

/* il bravo guarda anche il prossimo pezzo (che nel gioco si vede): somma della mossa e della migliore mossa dopo */
function score2(s, c) {
  const v1 = score(s, c), t = V.clone(s);
  V.act(t, c, s.cur);
  if (V.won(t)) return v1 + 1000;
  t.cur = s.next; t.next = 0;
  let b = -1e9;
  for (let c2 = 0; c2 < t.C; c2++) if (V.canDrop(t, c2)) b = Math.max(b, score(t, c2));
  return v1 + (b > -1e9 ? b * 0.8 : -500);
}

function choose(s, kind, rnd) {
  const opts = [];
  for (let c = 0; c < s.C; c++) if (V.canDrop(s, c)) opts.push({ c, v: (kind === 'bravo' ? score2(s, c) : kind === 'caso' ? 0 : score(s, c)) + rnd() * 0.01 });
  if (!opts.length) return -1;
  if (kind === 'caso') return opts[Math.floor(rnd() * opts.length)].c;
  opts.sort((a, b) => b.v - a.v);
  if (kind === 'bravo') return opts[0].c;
  const u = rnd();
  if (u < 0.6 || opts.length === 1) return opts[0].c;
  if (u < 0.85) return opts[1].c;
  return opts[Math.floor(rnd() * opts.length)].c;
}

function play(L, moves, seed, kind) {
  const s = V.newGame(Object.assign({}, L, { moves: 999 }), L.seed !== undefined ? L.seed : seed);   /* pezzi sempre uguali (6/12): cambia solo come gioca */
  const rnd = V.rngOf(seed * 7 + 3);
  let used = 0;
  while (!s.done && used < moves) { const c = choose(s, kind, rnd); if (c < 0) { s.done = 'full'; break; } V.drop(s, c); used++; }
  return { win: s.done === 'win', used, done: s.done || 'moves' };
}

/* per ogni partita: quante mosse sono servite (Infinity se si blocca) */
function need(L, games, kind) {
  const out = [];
  for (let k = 0; k < games; k++) { const r = play(L, 200, 1000 + k, kind); out.push(r.win ? r.used : Infinity); }
  return out.sort((a, b) => a - b);
}
const winRate = (arr, m) => arr.filter(x => x <= m).length / arr.length;

/* 5/12 sera, l'utente: "rendi tutti i livelli leggermente più difficili rispetto ad ora": il medio vince ~62% (prima 70%), ~42% i difficili (prima 50%) */
const T_NORM = 0.62, T_HARD = 0.42, T_EASY = 0.85;               /* easy: livelli che presentano una novità */
const targetOf = L => L.easy ? T_EASY : L.hard ? T_HARD : T_NORM;
module.exports = { need, winRate, play, choose, T_NORM, T_HARD, T_EASY, targetOf };
if (require.main !== module) return;
const games = +(process.argv.find(a => /^\d+$/.test(a)) || 400);
const write = process.argv.includes('--scrivi');
const range = (process.argv.find(a => /^--da=\d+-\d+$/.test(a)) || '--da=1-30').slice(5).split('-').map(Number);   /* di solito solo quelli fatti a mano */
const chosen = [];
LEVELS.forEach((L, i) => {
  if (i + 1 < range[0] || i + 1 > range[1]) { chosen.push(L.moves); return; }
  const fast = process.argv.includes('--veloce');                    /* solo il giocatore medio (serve a scegliere le mosse) */
  const med = need(L, games, 'medio'), bra = fast ? med : need(L, games, 'bravo'), cas = fast ? med : need(L, games, 'caso');
  const target = targetOf(L);
  let m = 1; while (m < 200 && winRate(med, m) < target) m++;
  m = Math.max(m, 10);                                                 /* mai meno di 10 mosse (6/12, l'utente: "almeno una decina di mosse") */
  chosen.push(m);
  const pct = a => Math.round(winRate(a, m) * 100) + '%';
  const stuck = med.filter(x => x === Infinity).length;
  console.log(`${String(i + 1).padStart(2)} ${L.name.padEnd(24)} mosse ${String(m).padStart(3)}  a caso ${pct(cas).padStart(4)}  medio ${pct(med).padStart(4)}  bravo ${pct(bra).padStart(4)}` +
    `  medio con +5: ${String(Math.round(winRate(med, m + 5) * 100)).padStart(3)}%  (mediana medio ${med[games >> 1]}, bravo ${bra[games >> 1]}; bloccate ${stuck})`);
});
if (write) {
  const f = path.join(__dirname, '..', 'livelli.js');
  let src = fs.readFileSync(f, 'utf8'), k = 0;
  src = src.replace(/moves: \d+/g, () => 'moves: ' + chosen[k++]);
  fs.writeFileSync(f, src);
  console.log('scritte in livelli.js:', chosen.join(', '));
}
