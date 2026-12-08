/* Taratura dei livelli della prova V3: giocatori simulati che giocano davvero con la logica del gioco (logica.js).
   - "bravo": sceglie sempre la colonna migliore secondo una valutazione semplice;
   - "medio": la migliore 6 volte su 10, la seconda 2,5 su 10, una qualsiasi 1,5 su 10.
   Per ogni livello cerca le mosse con cui il medio vince più vicino al 45% delle partite (28% per i livelli "difficile", 60% subito dopo;
   fino al 5/12 70% e 50%, fino all'8/12 62% e 42%). Per i livelli già fatti c'è tools/ritara.js (mosse e posto di «Difficile»).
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

/* 5/12 sera, l'utente: "rendi tutti i livelli leggermente più difficili rispetto ad ora": il medio vince ~62% (prima 70%), ~42% i difficili (prima 50%).
   8/12, l'utente: "son tarate male le difficoltà. é molto difficile il livello 159 mentre é facilissimo il 160, rivedi la designazione
   facile/difficile con i livelli attuali". Rimisurati: il limite sul giocatore a caso toglieva mosse senza freno, e col medio i normali
   andavano dal 10% al 69% di vittorie, i difficili dal 16% al 46%. Ora obiettivi uguali per tutti, quelli di tools/ritara.js: normali 45%,
   difficili 28%, quello subito dopo un difficile 60% (respiro), novità 80%. */
const T_NORM = 0.45, T_HARD = 0.28, T_AFTER = 0.60, T_EASY = 0.80;   /* easy: livelli che presentano una novità */
const targetOf = (L, prev) => L.easy ? T_EASY : L.hard ? T_HARD : prev && prev.hard ? T_AFTER : T_NORM;
/* le mosse con cui il medio vince più vicino all'obiettivo (a pari distanza, quelle in più: una mossa può valere anche 30 punti).
   Giocando a caso si deve vincere di rado (6%, 3% nei difficili, 12% nei facili e dopo un difficile): per questo si tolgono mosse, ma
   dall'8/12 solo finché il medio resta entro 5 punti dall'obiettivo. Restituisce le mosse per il simulatore (al buio chi chiama aggiunge
   il 15%). */
const casoMax = (L, prev) => L.hard ? 0.03 : L.easy || (prev && prev.hard) ? 0.12 : 0.06;
function movesFor(L, prev, med, cas) {
  const target = Math.min(targetOf(L, prev), winRate(med, 200) - 0.02);   /* se il medio non ci arriva: quasi tutte le sue vittorie */
  let m = 10, d = Infinity;
  for (let k = 10; k <= 120; k++) { const e = Math.abs(winRate(med, k) - target); if (e < d - 1e-9) { d = e; m = k; } if (winRate(med, k) >= target) { const e2 = Math.abs(winRate(med, k) - target); if (e2 <= d + 1e-9) m = k; break; } }
  if (cas) while (m > 10 && winRate(cas, m) > casoMax(L, prev) && winRate(med, m - 1) >= target - 0.05) m--;
  return m;                                                            /* mai meno di 10 mosse (6/12, l'utente: "almeno una decina di mosse") */
}
module.exports = { need, winRate, play, choose, T_NORM, T_HARD, T_AFTER, T_EASY, targetOf, casoMax, movesFor };
if (require.main !== module) return;
const games = +(process.argv.find(a => /^\d+$/.test(a)) || 400);
const write = process.argv.includes('--scrivi');
const range = (process.argv.find(a => /^--da=\d+-\d+$/.test(a)) || '--da=1-30').slice(5).split('-').map(Number);   /* di solito solo quelli fatti a mano */
const chosen = [];
LEVELS.forEach((L, i) => {
  if (i + 1 < range[0] || i + 1 > range[1]) { chosen.push(L.moves); return; }
  const fast = process.argv.includes('--veloce');                    /* solo il giocatore medio (serve a scegliere le mosse) */
  const med = need(L, games, 'medio'), bra = fast ? med : need(L, games, 'bravo'), cas = fast ? med : need(L, games, 'caso');
  const target = targetOf(L, LEVELS[i - 1]);
  const m = movesFor(L, LEVELS[i - 1], med, fast ? null : cas);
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
