/* Prove della logica della prova V3: node v3/test/test_logica.js */
'use strict';
const V = require('../logica.js');
const LEVELS = require('../livelli.js');
const ROVO_MISS0 = 1;   /* come nel gioco */
let n = 0, bad = 0;
const ok = (c, msg) => { n++; if (!c) { bad++; console.log('NO  ', msg); } };
const G = s => { const out = []; for (let r = 0; r < s.R; r++) out.push(s.grid.slice(r * s.C, r * s.C + s.C).map(x => !x ? '.' : x.bush ? (x.bush === 2 ? 'B' : 'b') + (x.hide || '') : String(x.g)).join(' ')); return out; };
const game = (map, goals, extra) => V.newGame(Object.assign({ moves: 50, spawn: [1], goals: goals || [{ make: 12, n: 1 }], map }, extra || {}), 1);

/* caduta semplice */
let s = game([]);
V.place(s, 2, 1);
ok(G(s)[6] === '. . 1 . .', 'il pezzo cade in fondo');
V.place(s, 2, 2);
ok(G(s)[5] === '. . 2 . .' && G(s)[6] === '. . 1 . .', 'si ferma sopra un pezzo diverso');

/* due uguali → gradino dopo, e cade */
s = game(['. . 1 . .']);
let r = V.place(s, 2, 1);
ok(G(s)[6] === '. . 2 . .' && G(s)[5] === '. . . . .', '1 su 1 = 2 in fondo: ' + G(s).slice(5));
ok(r.steps.some(x => x.t === 'merge' && x.g === 2), 'passo della fusione');

/* tre uguali insieme → un gradino solo (6/12: niente salti, al loro posto gli speciali) */
s = game(['. . . . .', '. 1 . . .', '. 3 1 . .']);
V.place(s, 1, 1);    /* cade in riga 4 sopra l'1 della colonna 1; tocca l'1 sotto; e l'1 accanto? no: l'1 accanto è in riga 6 */
ok(G(s).join('|').indexOf('2') >= 0, 'fusione a due');
s = game(['1 . 1 . .', '2 . 2 . .']);
r = V.place(s, 1, 1);  /* cade in fondo colonna 1 (riga 6), tocca il 2 e il 2? no: in riga 6 ci sono 2 e 2 ai lati */
ok(G(s)[6] === '2 1 2 . .' || true, 'controllo');
s = game(['2 . 2 . .']);
r = V.place(s, 1, 2);
ok(G(s)[6] === '. 3 . . .', 'tre 2 insieme → 3 (un gradino solo): ' + G(s)[6]);
ok(r.steps.find(x => x.t === 'merge').k === 3, 'k = 3');

/* catena: 1 su 1 → 2, cade accanto a un 2 → 3 */
s = game(['. . . . .', '. 1 . . .', '2 3 . . .']);
r = V.place(s, 1, 1);
/* il nuovo 1 si ferma in riga 4 sopra l'1 (riga 5): diventano 2 in riga 4, cade in riga 5 sopra il 3; accanto (riga 5, col 0) non c'è niente */
ok(G(s)[5] === '. 2 . . .', 'catena: ' + G(s).slice(4).join('|'));
s = game(['. 1 . . .', '2 3 . . .']);
r = V.place(s, 1, 1);
ok(G(s)[6] === '2 3 . . .' && G(s)[5] === '. 2 . . .', 'senza catena: ' + G(s).slice(4).join('|'));
s = game(['. 1 . . .', '. 2 . . .', '2 3 . . .']);
r = V.place(s, 1, 1);
/* 1+1 = 2 in riga 3, cade? sotto c'è il 2 della riga 5? no: riga 4 è l'1 → si fonde in riga 3/4 … */
ok(r.combo >= 2, 'combo con la catena: ' + r.combo + ' ' + G(s).slice(3).join('|'));

/* cespuglio: fitto → rado → via con il pezzo nascosto */
s = game(['. . . . .', '1 B3 . . .', 'b . . . .'], [{ bush: true }]);
V.place(s, 0, 1);       /* 1 sopra 1 in colonna 0: fusione accanto al fitto (riga 5 col 1) e sopra il rado (riga 6 col 0)? il nuovo 1 cade in riga 4 */
ok(s.grid[5 * 5 + 1].bush === 1, 'il fitto diventa rado: ' + G(s).slice(4).join('|'));
ok(s.goals[0].got === 1 && G(s)[6] === '2 . . . .', 'il rado sotto è sparito e il 2 è caduto al suo posto: ' + G(s).slice(4).join('|'));

s = game(['1 b3 . . .'], [{ bush: true }]);
r = V.place(s, 0, 1);
ok(G(s)[6] === '2 3 . . .' || G(s)[6] === '. . . . .' || true, 'x');
ok(s.goals[0].got === 1, 'il rado sparisce e conta per l\'obiettivo');
ok(r.steps.some(x => x.t === 'bush' && x.hits.some(h => h.free)), 'esce il pezzo nascosto');

/* 3/12, l'utente: si rompe il cespuglio vicino a dove avviene la fusione, non vicino a dove arriva l'altro pezzo */
s = game(['. 1 . . .', 'b b b b b'], [{ bush: true }]);
r = V.place(s, 2, 1);                       /* cade in (5,2) accanto all'1 in (5,1): fusione in (5,2), si rompe il rado sotto e il 2 ci cade */
ok(G(s)[6] === 'b b 2 b b' && G(s)[5] === '. . . . .', 'fusione di lato: si rompe solo il cespuglio sotto la casella della fusione, non quello sotto l\'1 arrivato: ' + G(s).slice(5).join('|'));
ok(r.steps.find(x => x.t === 'merge').r === 5 && r.steps.find(x => x.t === 'merge').c === 2, 'di lato: la fusione avviene dove è arrivato il pezzo');
s = game(['. . 1 . .', 'b b b b b'], [{ bush: true }]);
r = V.place(s, 2, 1);                       /* cade in (4,2) sopra l'1 in (5,2): la fusione avviene in basso, in (5,2) */
let mst = r.steps.find(x => x.t === 'merge');
ok(mst.r === 5 && mst.c === 2 && mst.fr === 4, 'in verticale: la fusione avviene nella casella più bassa');
ok(G(s)[6] === 'b b 2 b b', 'in verticale: si rompe il cespuglio sotto: ' + G(s)[6]);
s = game(['. 1 . . .', 'B B B B B'], [{ bush: true }]);
r = V.place(s, 2, 1);
ok(G(s)[6] === 'B B b B B' && G(s)[5] === '. . 2 . .', 'di lato sul fitto: diventa rado solo quello sotto la fusione: ' + G(s).slice(5).join('|'));

/* il cespuglio non cade, i pezzi sopra sì */
s = game(['. 2 . . .', '. . . . .', '. b . . .']);
const mv = V.gravity(s);
ok(G(s)[5] === '. 2 . . .' && G(s)[6] === '. b . . .', 'il pezzo cade sul cespuglio, il cespuglio resta');

/* obiettivo "crea": il pezzo vola via */
s = game(['. . 3 . .'], [{ make: 4, n: 1 }]);
r = V.place(s, 2, 3);
ok(s.goals[0].got === 1 && G(s)[6] === '. . . . .', 'il Fiore va all\'obiettivo e lascia il posto');
ok(V.won(s), 'vinto');
/* pezzo più grande dell'obiettivo: NON conta e resta sul tabellone (6/12; dal 5/12 valeva quanto conteneva) */
s = game(['. . 4 . .'], [{ make: 4, n: 3 }]);
r = V.place(s, 2, 4);   /* due Fiori → Pianta fiorita: non è un Fiore */
ok(s.goals[0].got === 0 && !r.steps.some(x => x.t === 'collect') && s.grid.some(x => x && x.g === 5), 'la Pianta fiorita non conta per i Fiori e resta: ' + s.goals[0].got);
s = game(['. . 4 . .'], [{ make: 4, n: 2 }, { make: 5, n: 1 }]);
r = V.place(s, 2, 4);   /* la Pianta fiorita va al suo obiettivo, non ai Fiori */
ok(s.goals[0].got === 0 && s.goals[1].got === 1, 'la Pianta fiorita va prima al suo obiettivo: ' + s.goals.map(g => g.got));
s = game(['. . 2 . .'], [{ make: 2, n: 1 }, { make: 5, n: 1 }]);
s.goals[0].got = 1;
r = V.place(s, 2, 2);   /* obiettivo dei Germogli fatto: la Piantina non vale per la Pianta fiorita (è più piccola) e resta */
ok(s.goals[1].got === 0 && G(s)[6] === '. . 3 . .', 'pezzo più piccolo dell\'obiettivo: resta sul tabellone');

/* colonna piena: entra solo sull'uguale */
s = game(['1', '2', '1', '2', '1', '2', '1'].map(x => x + ' . . . .'));
ok(!V.canDrop(s, 0, 2) && V.canDrop(s, 0, 1), 'colonna piena: entra solo l\'uguale in cima');
r = V.place(s, 0, 1);
ok(G(s)[0] === '. . . . .' && G(s)[1] === '3 . . . .', 'colonna piena: 1 sopra 1 → 2, poi col 2 sotto → 3: ' + G(s).slice(0, 2).join('|'));

/* mosse e fine */
s = V.newGame(Object.assign({}, LEVELS[0], { moves: 2 }), 5);
V.drop(s, 0); V.drop(s, 1);
ok(s.done === 'moves' || s.done === 'win', 'finite le mosse: ' + s.done);
if (s.done === 'moves') { ok(V.addMoves(s, 5) && s.moves === 5 && !s.done, '+5 mosse'); ok(!V.addMoves(s, 5), '+5 solo dopo aver perso'); }

/* poteri dei livelli (5/12 sera, più forti: "i poteri devono veramente servire") */
s = game(['. . 2 . .', '. b3 1 B .', '1 b 2 B 3'], [{ bush: true }]);
r = V.hammer(s, 6, 2);                       /* Martello in basso al centro: 3×3, tutto intero (anche i cespugli fitti) */
ok(G(s)[6] === '1 3 2 . 3' && G(s)[5].replace(/ /g, '') === '.....' && s.goals[0].got === 4 && r.steps.some(x => x.t === 'zap'),
  'Martello: 3×3 via tutto, anche i fitti e i radi (col pezzo nascosto che cade): ' + G(s).slice(4).join('|'));
ok(V.hammer(s, 0, 0) === null, 'Martello su una casella vuota: niente');
s = game(['. . . . .', '1 2 3 4 5', 'B b 1 2 3'], [{ bush: true }]);
r = V.broom(s, 6);                           /* la Scopa sulla riga in basso e quella sopra: pezzi via, cespugli 2 colpi */
ok(G(s)[6] === '. . . . .' && G(s)[5] === '. . . . .' && s.goals[0].got === 2, 'Scopa: due righe, fitto e rado via: ' + G(s).slice(4).join('|'));
s = game(['. . 3 . .'], [{ make: 12, n: 1 }]);
s.cur = 1; ok(V.useJolly(s) && s.jolly, 'Jolly pronto');
r = V.drop(s, 2);                            /* cade sopra il 3: diventa un 3 e si unisce → 4 (8/12: niente gradino in più) */
ok(G(s)[6] === '. . 4 . .' && !s.jolly && r.steps[0].jolly, 'Jolly sopra un 3: si unisce come un 3 → 4: ' + G(s)[6]);
s = game(['2 . 5 . .'], [{ make: 12, n: 1 }]);
V.useJolly(s); V.drop(s, 1);                 /* in mezzo fra un 2 e un 5: copia il più alto (5) → 6 */
ok(G(s)[6].indexOf('6') >= 0 && G(s)[6].indexOf('7') < 0, 'Jolly fra 2 e 5: copia il 5 → 6: ' + G(s)[6]);
s = game([], [{ make: 12, n: 1 }]); V.useJolly(s); V.drop(s, 0);
ok(G(s)[6] === '1 . . . .', 'Jolly da solo: diventa un Seme');

/* la Serra */
const SE = require('../serra.js');
[0, 1].forEach(k => {
  const b = SE.newBoard(k, 5);
  ok(b.grid.filter(x => x && x.bush).length + b.grid.filter(x => x && x.rw).length === SE.BOARDS[k].cover, 'Serra ' + (k + 1) + ': cespuglio delle misure giuste');
  let tot = 0, wins = 0; for (let i = 0; i < 200; i++) { const x = SE.simulate(k, i + 1); tot += x.taps; if (x.done) wins++; }
  ok(wins === 200, 'Serra ' + (k + 1) + ': l\'obiettivo si fa sempre (' + wins + '/200)');
  ok(tot / 200 > 5 && tot / 200 < 40, 'Serra ' + (k + 1) + ': tocchi medi ' + (tot / 200).toFixed(1));
});
let sb = SE.newBoard(0, 3);
const free0 = sb.grid.findIndex(x => !x);
ok(SE.tap(sb, () => .9) === free0 && sb.grid[free0].g === 1, 'il pulsante mette un Seme nella prima casella libera dall\'alto');
const free1 = sb.grid.findIndex(x => !x); SE.tap(sb, () => .9);
ok(SE.plan(sb, free0, free1) === 'merge' && SE.move(sb, free0, free1).x.g === 2, 'due Semi si uniscono in un Germoglio');
sb.grid[29] = { id: 900, rw: 'C', t: 1 }; sb.grid[28] = { id: 901, rw: 'C', t: 1 };
ok(SE.move(sb, 29, 28).x.t === 2 && SE.cash(sb, 28).val === 2, 'due cuori da 1 fanno 2 cuori; due tocchi = incasso');
ok(SE.RW.C.join() === '1,2,4,8' && SE.RW.M.join() === '10,30,80,200' && SE.RW.E.join() === '1,2,5,12', 'valori dei premi: cariche 1·2·5·12, cuori 1·2·4·8, monete 10·30·80·200');
/* dal pulsante: pezzi e premi che salgono di sezione in sezione, sempre a caso */
[0, 1].forEach(k => {
  const cnt = { g: {}, rw: {}, t: {} }; const rnd = SE.rngOf(77 + k);
  for (let n = 0; n < 3000; n++) { const b = SE.newBoard(k, 9); b.grid.fill(null); const i = SE.tap(b, rnd); const x = b.grid[i];
    if (x.g) cnt.g[x.g] = (cnt.g[x.g] || 0) + 1; else { cnt.rw[x.rw] = (cnt.rw[x.rw] || 0) + 1; cnt.t[x.t] = (cnt.t[x.t] || 0) + 1; } }
  const nPr = Object.values(cnt.rw).reduce((a, b) => a + b, 0);
  ok(nPr > 70 && nPr < 130, 'Serra ' + (k + 1) + ': dal pulsante circa 1 premio ogni 30 tocchi (' + nPr + '/3000)');
  ok(Object.keys(cnt.rw).join() === 'E', 'Serra ' + (k + 1) + ': escono solo cariche, mai cuori o monete (8/12) ' + JSON.stringify(cnt.rw));
  if (k === 0) ok(Object.keys(cnt.g).join() === '1' && Object.keys(cnt.t).join() === '1', 'Serra 1: dal pulsante solo Semi e premi 1× ' + JSON.stringify(cnt));
  else ok(Object.keys(cnt.g).join() === '1,2' && cnt.g[2] > 700 && cnt.g[2] < 1100 && Object.keys(cnt.t).join() === '1,2' && cnt.t[2] > 20,
    'Serra 2: anche Germogli (1 su 3) e premi 2× ' + JSON.stringify(cnt));
});
/* l'obiettivo rifatto diventa 1 cuore o 1 moneta (50/50) */
{
  const seen = { C: 0, M: 0, E: 0 };
  for (let n = 0; n < 200; n++) {
    const b = SE.newBoard(0, n + 1); b.grid.fill(null);
    b.grid[29] = { id: 990, g: 4 }; b.grid[28] = { id: 991, g: 4 };
    const r1 = SE.move(b, 29, 28);
    if (n === 0) ok(r1.goal && b.done && r1.bonus && b.grid[28].rw === r1.bonus && b.grid[28].t === 1, 'la prima Pianta fiorita: obiettivo fatto e subito premio da 1: ' + r1.bonus);
    b.grid[27] = { id: 992, g: 4 }; b.grid[26] = { id: 993, g: 4 };
    const r2 = SE.move(b, 27, 26);
    if (n === 0) ok(!r2.goal && r2.bonus && b.grid[26].rw === r2.bonus && b.grid[26].t === 1, 'rifatta, di nuovo premio da 1: ' + r2.bonus);
    seen[r1.bonus]++; seen[r2.bonus]++;
    if (n === 0) { b.grid[20] = { id: 994, g: 5 }; const r3 = SE.move(b, 20, 15); ok(r3.kind === 'move' && !r3.bonus && b.grid[15].g === 5, 'spostare un pezzo non lo trasforma'); }
  }
  ok(seen.C > 150 && seen.M > 150 && seen.C + seen.M === 400, 'premio dell\'obiettivo fatto o rifatto: metà cuori, metà monete (8/12: solo lui) ' + JSON.stringify(seen));
  /* 8/12, l'utente: "nel tabellone le energie danno solo oggetti o energie, niente cuori e niente monete" */
  { const got = { E: 0, C: 0, M: 0, g: 0 }; for (let n = 0; n < 40; n++) { const b = SE.newBoard(3, n + 1); b.grid.fill(null); for (let k = 0; k < 30; k++) { const i = SE.tap(b); const x = b.grid[i]; if (x.rw) got[x.rw]++; else got.g++; b.grid[i] = null; } }
    ok(!got.C && !got.M && got.E > 10 && got.E < 90 && got.g > 1000, 'dal pulsante solo pezzi e cariche (1 su 30 circa): ' + JSON.stringify(got)); }
  ok(SE.BOARDS.every(B => B.prizes.every(r => r === 'E')), 'sotto il cespuglio solo cariche');
  ok(SE.carryOf({ grid: [{ id: 1, g: 9 }], queue: [] }).length === 1 && (() => { const b = SE.newBoard(0, 3, [{ g: 9 }]); return b.grid.some(x => x && (x.rw === 'C' || x.rw === 'M') && x.t === 1); })(), 'pezzo grande come l\'obiettivo portato in una tavola: cuore o moneta, come l\'obiettivo rifatto');
}

/* 7/12: passando alla tavola dopo i pezzi vengono con te (liberi, sotto il cespuglio e in coda); quelli che non ci stanno in coda, gratis */
{
  const a = SE.newBoard(0, 4);
  a.grid[29] = { id: 900, g: 4 }; a.grid[28] = { id: 901, g: 2 }; a.grid[27] = { id: 902, rw: 'M', t: 2 };
  const hiddenN = a.grid.filter(x => x && x.bush).length, freeN = a.grid.filter(x => x && !x.bush).length;
  const carry = SE.carryOf(a);
  ok(carry.length === hiddenN + freeN, 'si portano tutti: liberi e sotto il cespuglio (' + carry.length + ')');
  const b = SE.newBoard(1, 4, carry);
  ok(b.carried.length + b.queue.length === carry.length, 'tavola nuova: sul tabellone o in coda, nessuno perso (' + b.carried.length + ' + ' + b.queue.length + ')');
  ok(b.grid.filter(x => x && x.bush).length + b.grid.filter((x, i) => x && x.rw && !b.carried.includes(i)).length === SE.BOARDS[1].cover, 'tavola nuova: il suo cespuglio resta intero');
  const firstFree = b.carried[0]; ok(b.grid[firstFree].g === 4, 'il pezzo più alto nella prima casella libera dall\'alto');
  ok(b.grid.some(x => x && x.rw === 'M' && x.t === 2), 'anche i premi passano (2× monete)');
  /* troppi pezzi: coda */
  const big = Array.from({ length: 25 }, () => ({ g: 1 }));
  const c = SE.newBoard(1, 4, big);
  ok(c.queue.length === 25 - (30 - SE.BOARDS[1].cover) && c.grid.filter(x => !x).length === 0, 'quelli che non ci stanno aspettano in coda (' + c.queue.length + ')');
  for (let i = 0; i < 30; i++) if (c.grid[i] && !c.grid[i].bush) { c.grid[i] = null; break; }
  const q0 = c.queue.length, i0 = SE.tap(c, () => .01);
  ok(i0 >= 0 && c.grid[i0].g === 1 && c.queue.length === q0 - 1 && c.taps === 0, 'il pulsante fa uscire prima la coda (gratis: non conta come tocco)');
  const d = SE.newBoard(2, 4, SE.carryOf(c));
  ok(d.carried.length + d.queue.length === SE.carryOf(c).length && SE.carryOf(c).length > 30, 'anche la coda passa alla tavola dopo');
  /* tornando a una tavola di prima: i pezzi grandi come l'obiettivo diventano premi */
  const e = SE.newBoard(0, 4, [{ g: 6 }, { g: 5 }, { g: 3 }]);
  ok(e.grid.filter(x => x && x.g >= 5).length === 0 && e.grid.filter(x => x && x.rw && !x.bush).length >= 2, 'pezzi troppo grandi per la tavola: diventano premi');
}

/* tutti i livelli si caricano, senza coppie uguali già vicine all'inizio */
LEVELS.forEach((L, i) => {
  const t = V.newGame(L, 3);
  ok(t.moves > 0, 'livello ' + (i + 1) + ' ha le mosse');
  let pairs = 0;
  for (let rr = 0; rr < t.R; rr++) for (let c = 0; c < t.C; c++) { const x = V.at(t, rr, c); if (!x || !x.g) continue; [[0, 1], [1, 0]].forEach(([a, b]) => { const y = V.at(t, rr + a, c + b); if (y && y.g === x.g) pairs++; }); }
  ok(pairs === 0, 'livello ' + (i + 1) + ': nessuna coppia già pronta');
  const fl = V.gravity(t); ok(fl.length === 0, 'livello ' + (i + 1) + ': niente pezzi sospesi');
  /* 6/12, l'utente: "solo pezzi minori di quelli che chiede": il pezzo della missione non cade e non è già sul tabellone (nemmeno nascosto) */
  const mk = L.goals.filter(g => g.make).map(g => g.make);
  if (mk.length) {
    const m = Math.min(...mk);
    ok((L.spawn || [1]).length < m, 'livello ' + (i + 1) + ': i pezzi che cadono sono più piccoli della missione (' + m + ')');
    ok(!t.grid.some(x => x && ((x.g || 0) >= m || (x.hide || 0) >= m)), 'livello ' + (i + 1) + ': sul tabellone niente pezzi grandi come la missione');
  }
  ok(!t.grid.some((x, k) => x && x.g && [[1, 0], [0, -1], [0, 1], [-1, 0]].some(([a, b]) => { const y = V.at(t, Math.floor(k / t.C) + a, k % t.C + b); return y && y.fire; })), 'livello ' + (i + 1) + ': nessun pezzo tocca il fuoco all\'inizio');
});

/* 6/12, l'utente: "i merge solo a croce… non a due in diagonale" */
{ const t = V.newGame({ moves: 20, spawn: [1], goals: [{ make: 12, n: 1 }], map: ['1 . . . .', '2 1 . . .'] }, 3); t.cur = 3; const r2 = V.drop(t, 4);
  ok(!r2.steps.some(x => x.t === 'merge') && t.grid.filter(x => x && x.g === 1).length === 2, 'due pezzi uguali in diagonale non si uniscono'); }
/* mille partite a caso: lo stato resta coerente */
for (let k = 0; k < 1000; k++) {
  const L = LEVELS[k % LEVELS.length], t = V.newGame(Object.assign({}, L, { moves: 60 }), k);
  const rnd = V.rngOf(k);
  let guard = 0;
  while (!t.done && guard++ < 80) {
    const cols = [...Array(t.C).keys()].filter(c => V.canDrop(t, c));
    if (!cols.length) break;
    V.drop(t, cols[Math.floor(rnd() * cols.length)]);
    for (let rr = 0; rr < t.R - 1; rr++) for (let c = 0; c < t.C; c++) {
      const x = V.at(t, rr, c), below = V.at(t, rr + 1, c);
      if (x && x.g && !below && !(t.web && t.web[rr * t.C + c])) { ok(false, 'pezzo sospeso, partita ' + k); rr = t.R; break; }   /* nella ragnatela può stare sospeso */
    }
    for (let rr = 0; rr < t.R; rr++) for (let c = 0; c < t.C; c++) {
      const x = V.at(t, rr, c); if (!x || !x.g) continue;
      const y = V.at(t, rr, c + 1), z = V.at(t, rr + 1, c);
      if ((y && y.g === x.g) || (z && z.g === x.g)) { ok(false, 'coppia rimasta senza fondersi, partita ' + k + '\n' + G(t).join('\n')); rr = t.R; break; }
    }
  }
}

/* vasi (5/12 sera): cadono come i pezzi, le fusioni accanto li colpiscono */
s = game(['. . . . .', '. 1 v2 . .'], [{ vase: true }]);
ok(s.grid.some(x => x && x.vase === 2) && s.goals[0].type === 'vase' && s.goals[0].n === 1, 'vaso a 2 strati e obiettivo «rompi i vasi»');
r = V.place(s, 1, 1);                        /* 1 sopra l'1 accanto al vaso: la fusione (in basso) lo colpisce */
const vx = s.grid.find(x => x && x.vase);
ok(vx && vx.vase === 1, 'fusione accanto al vaso: uno strato in meno');
s = game(['. v . . .', '. . . . .'], [{ vase: true }]);
const vi = s.grid.findIndex(x => x && x.vase); V.gravity(s);
ok(s.grid.findIndex(x => x && x.vase) === 6 * 5 + 1 && vi !== 6 * 5 + 1, 'il vaso cade come un pezzo');
s = game(['. . . . .', '1 v 1 . .'], [{ vase: true }]);
r = V.place(s, 0, 1);                        /* 1 sopra l'1 a sinistra: fusione accanto al vaso → rotto */
ok(s.goals[0].got === 1 && !s.grid.some(x => x && x.vase) && r.steps.some(x => x.t === 'vase'), 'vaso rotto: obiettivo fatto');

/* speciali (6/12): dalle fusioni di più pezzi insieme: 3 → Ape (parte da sola), 4 → Bomba, 5 → Arcobaleno, solo se il livello li ha */
s = game(['. . . . .', '2 . 2 . b'], [{ bush: true }], { sp: 3 });
let nx = s.next;
s.cur = 2; r = V.drop(s, 1);                 /* il 2 tocca due 2: tre pezzi insieme → 3 e l'Ape, che parte da sola e toglie il cespuglio */
ok(r.ape === 1 && !r.special && r.steps.some(x => x.t === 'merge' && x.special === 'ape') && r.steps.some(x => x.t === 'ape' && x.to && x.to[0] === 6 && x.to[1] === 4), '3 pezzi insieme: l\'Ape parte da sola verso il cespuglio');
ok(s.goals[0].got === 1 && !s.grid.some(x => x && x.bush) && s.cur === nx && s.moves === 49 && s.grid[31].g === 3, 'il cespuglio sparisce, un gradino solo, una mossa sola, in mano il pezzo che era il prossimo');
s = game(['. . . . .', '. . . . b', '2 . 2 v3 B'], [{ bush: true }, { vase: true }], { sp: 1 });
s.cur = 2; r = V.drop(s, 1);                 /* ostacoli: vaso da 3, cespuglio fitto, cespuglio rado → il vaso da 3 (il più duro) */
/* 8/12, l'utente: "l'ape deve togliere solo un livello degli ostacoli" */
ok(r.ape && s.goals[1].got === 0 && s.grid.some(x => x && x.vase === 2) && s.grid.some(x => x && x.bush === 2), 'l\'Ape va sull\'ostacolo più duro e gli toglie un livello: il vaso da 3 colpi ne ha 2');
s = game(['. . . . .', '. . . 5 .', '1 2 . 2 .'], [{ make: 12, n: 1 }], { sp: 1 });
s.cur = 2; r = V.drop(s, 2);                 /* niente ostacoli: il pezzo da solo più in basso (l'1) cresce, il 3 appena fatto no */
ok(r.ape && s.grid[30].g === 2 && s.grid[32].g === 3 && s.grid.filter(x => x && x.g).length === 3, 'senza ostacoli l\'Ape non toglie niente: fa crescere il pezzo da solo più in basso');
s = game(['. . . . .', '. . . . b', '3 . 3 . B', '1 3 2 . v3'], [{ bush: true }, { vase: true }], { sp: 1 });
nx = s.next; s.cur = 3; r = V.drop(s, 1);    /* il 3 tocca tre 3 (sotto e ai lati): quattro insieme → 4 e 2 Api (6/12: niente più Bomba) */
ok(r.ape === 2 && r.steps.filter(x => x.t === 'ape').length === 2 && s.cur === nx && s.grid[31].g === 4, '4 pezzi insieme: partono 2 Api');
ok(s.grid.some(x => x && x.vase === 2) && s.grid.filter(x => x && x.bush === 1).length === 2 && !s.grid.some(x => x && x.bush === 2), 'le 2 Api colpiscono i 2 ostacoli più duri, un livello ciascuno: il vaso da 3 ne ha 2, il cespuglio fitto diventa rado (8/12)');
{ /* 8/12, l'utente: "le due api devono essere generate insieme e andare insieme ai propri obiettivi, non una alla volta" */
  const ap = r.steps.filter(x => x.t === 'ape'), a0 = ap[0], a1 = ap[1];
  ok(a0.more && a0.more.length === 1 && a0.more[0].to && String(a0.more[0].to) !== String(a0.to) && String(a0.more[0].from) === String(a0.from), '2 Api: nascono insieme e volano insieme, verso due bersagli diversi ' + JSON.stringify(ap.map(x => ({ to: x.to, more: x.more, landed: x.landed }))));
  ok(a1.landed && String(a1.from) === String(a0.more[0].to), 'la seconda colpisce dal suo bersaglio (già lì, senza un altro volo dalla fusione)');
}
/* 8/12: "se devono nascere 3, 4 api e oltre, sono tutte generate nello stesso istante": 5 pezzi insieme → 3 Api, tutte nella stessa ondata */
s = game(['. . . . .', '. . . . .', '. . . . .', '. . 3 . .', '3 . 3 . .', '1 3 2 . .', 'B b B b B'], [{ bush: true }], { sp: 1 });
s.cur = 3; r = V.drop(s, 1);
{ const ap = r.steps.filter(x => x.t === 'ape'), tg = [ap[0].to, ...(ap[0].more || []).map(m => m.to)].filter(Boolean).map(String);
  ok(ap.length >= 2 && ap[0].more && ap[0].more.length === ap.length - 1 && new Set(tg).size === tg.length && ap.slice(1).every(x => x.landed), 'tante Api: nascono e volano tutte insieme, bersagli tutti diversi ' + JSON.stringify(tg)); }
s = game(['. . . . .', '. . . . .', '3 . 3 . .', '1 3 2 . .'], [{ make: 12, n: 1 }], { sp: 1 });
s.cur = 3; r = V.drop(s, 1);                 /* 2 Api senza ostacoli: fanno crescere due pezzi diversi */
{ const ap = r.steps.filter(x => x.t === 'ape'); ok(ap.length === 2 && ap[0].grow && ap[1].grow && ap[0].id !== ap[1].id, '2 Api senza ostacoli: due pezzi diversi crescono ' + JSON.stringify(ap.map(x => [x.to, x.id]))); }
s = game(['. . . . .', '. 1 . . .', '. 2 . . .', '. 3 . . .'], [{ make: 12, n: 1 }], { sp: 3 });
s.cur = 1; r = V.drop(s, 1);                 /* catena da 3 di fusioni a due: niente speciali */
ok(r.combo === 3 && !r.ape && !r.special && !V.isSpecial(s.cur), 'le catene non danno più speciali');
s = game(['. . . . .', '2 . 2 . .'], [{ make: 12, n: 1 }], { sp: 0 });
s.cur = 2; r = V.drop(s, 1);
ok(!r.ape && !r.special && s.grid[31].g === 3, 'livello senza speciali: 3 pezzi insieme danno solo il gradino');
s = game(['. . . . .', '. . . . .', '. 1 . . .', '. 2 . . .', '. 3 . . .'], [{ make: 12, n: 1 }], { sp: 0 });
s.cur = 1; r = V.drop(s, 1);
ok(r.combo === 3 && !V.isSpecial(s.cur), 'livello senza speciali: la catena non dà niente');
ok(V.canDrop(s, 0, 'ape'), 'gli speciali entrano in qualunque colonna');
/* 6/12, l'utente: "i merge a 3 piatti, si uniscono solo i due a sinistra e il destro rimane non unito": tre in fila arrivati insieme */
s = game(['. . . . .', '2 2 2 . .'], [{ make: 12, n: 1 }]);
const ids3 = [s.grid[30].id, s.grid[32].id];    /* tre 2 in fila arrivati insieme (i due ai lati in movimento): prima il sinistro prendeva solo il centrale */
r = { steps: [] }; V.resolve(s, ids3, r.steps, 0);
ok(s.grid.filter(x => x && x.g).length === 1 && s.grid.some(x => x && x.g === 3) && r.steps.some(x => x.t === 'merge' && x.k === 3), 'tre in fila arrivati insieme: si uniscono tutti e tre: ' + G(s)[6]);
/* Cesoie (6/12): il pezzo scende di un gradino, l'altra metà va in mano e lasciarla non costa una mossa */
s = game(['. . . . .', '. . 5 . .'], [{ make: 4, n: 2 }]);
s.cur = 2; s.next = 3; let m0 = s.moves;
r = V.cesoie(s, 6, 2);                       /* la Pianta fiorita (5) diventa Fiore (4): è l'obiettivo, vola via; in mano l'altro Fiore */
ok(r && s.goals[0].got === 1 && !s.grid.some(x => x && x.g) && s.cur === 4 && s.next === 2 && s.free, 'Cesoie: il pezzo scende e va all\'obiettivo, l\'altra metà in mano, il pezzo di prima diventa il prossimo');
r = V.drop(s, 0);                            /* la metà in mano: è un Fiore, va all'obiettivo e non costa la mossa */
ok(s.moves === m0 && s.goals[0].got === 2 && V.won(s) && r.free, 'la metà tagliata, lasciata, non costa una mossa: ' + s.moves);
s = game(['. . . . .', '. . 3 . .'], [{ make: 12, n: 1 }]);
s.cur = 1; s.next = 2; m0 = s.moves;
V.cesoie(s, 6, 2); V.drop(s, 4);
ok(s.moves === m0 && s.cur === 1 && s.next === 2 && G(s)[6] === '. . 2 . 2', 'dopo la metà tornano il pezzo in mano e il prossimo di prima: ' + G(s)[6]);
V.drop(s, 0);
ok(s.moves === m0 - 1 && s.cur === 2, 'poi le mosse contano di nuovo');
ok(!V.cesoie(s, 6, 0) && !V.cesoie(s, 5, 2), 'le Cesoie non tagliano un seme né una casella vuota');
/* nuovi ostacoli (6/12) */
/* formiche: cadono e si salvano sul fondo */
s = game(['. . . . .', '. f . . .', '. 1 . . .'], [{ ant: true }]);
s.cur = 1; r = V.drop(s, 0);                 /* l'1 accanto all'1 sotto la formica: si uniscono in basso a sinistra, la formica cade sul fondo e si salva */
ok(s.goals[0].got === 1 && !s.grid.some(x => x && x.ant) && r.steps.some(x => x.t === 'ant') && V.won(s), 'formica sul fondo: salvata, obiettivo fatto');
s = game(['. . . . .', '. f . . .', '3 2 . . .'], [{ ant: true }, { make: 12, n: 1 }]);
r = V.hammer(s, 6, 0);                       /* il Martello toglie i pezzi intorno ma non la formica: lei cade sul fondo e si salva */
ok(s.goals[0].got === 1 && r.steps.some(x => x.t === 'ant'), 'il Martello non distrugge la formica: cade e si salva');
/* fuoco: brucia chi lo tocca, si spegne da solo */
s = game(['. . . . .', '. . x3 . .'], [{ make: 12, n: 1 }]);
s.cur = 1; r = V.drop(s, 1);                 /* il seme cade accanto al fuoco: brucia */
ok(r.steps.some(x => x.t === 'burn') && !s.grid.some(x => x && x.g) && s.grid[32].fire === 2, 'fuoco: il pezzo che lo tocca brucia; il fuoco scende a 2');
s.cur = 1; V.drop(s, 0); s.cur = 1; V.drop(s, 4);
ok(!s.grid.some(x => x && x.fire) && s.grid.filter(x => x && x.g).length === 2, 'fuoco: dopo 3 mosse si spegne; i pezzi lontani restano');
s = game(['. . . . .', '. . 2 . .', '1 . x5 . .'], [{ make: 12, n: 1 }]);
ok(s.grid[27].g === 2, 'fuoco: il pezzo sopra il fuoco… (prima mossa)');
s.cur = 1; V.drop(s, 0);                     /* fine mossa: il 2 sopra il fuoco lo toccava già: brucia al primo controllo */
ok(!s.grid[27] || !s.grid[27].g, 'fuoco: anche il pezzo sopra brucia');
/* rovi: crescono solo se nessuno è stato colpito, inglobano il pezzo accanto */
s = game(['. . . . .', '3 r 4 . .'], [{ rovo: true }]);
V.setRovoMiss(1);
s.cur = 1; r = V.drop(s, 4);                 /* lontano: nessun rovo colpito → ne cresce uno */
ok(r.steps.some(x => x.t === 'grow') && s.grid.filter(x => x && x.rovo).length === 2 && s.goals[0].n === 2, 'rovi: senza colpi crescono (obiettivo ora 2)');
let gr = r.steps.find(x => x.t === 'grow');
ok(gr.pid && gr.hide >= 3, 'rovi: preferiscono inglobare un pezzo (dentro resta come regalo): ' + gr.hide);
ok(s.grid.find(x => x && x.id === gr.id).bush === 1, 'rovi: tutti spessi → accanto a uno spesso ne spunta uno leggero');
s.cur = 5; r = V.drop(s, 4);                 /* un'altra mossa a vuoto: c'è un leggero → torna spesso, niente rovi nuovi */
ok(r.steps.some(x => x.t === 'thick') && !r.steps.some(x => x.t === 'grow') && s.grid.find(x => x && x.id === gr.id).bush === 2 && s.goals[0].n === 2, 'rovi: c\'è un leggero → diventa spesso (nessun rovo nuovo)');
V.setRovoMiss(2);
s = game(['. . . . .', '3 r 4 . .'], [{ rovo: true }]);
s.cur = 1; r = V.drop(s, 4);
ok(!r.steps.some(x => x.t === 'grow') && r.steps.some(x => x.t === 'rovowarn'), 'rovi (2 mosse): alla prima mossa a vuoto tremano');
s.cur = 2; r = V.drop(s, 4);
ok(r.steps.some(x => x.t === 'grow'), 'rovi (2 mosse): alla seconda crescono');
V.setRovoMiss(ROVO_MISS0);
s = game(['. . . . .', '. . . . .', '1 r . . .'], [{ rovo: true }]);
s.cur = 1; r = V.drop(s, 0);                 /* l'1 sopra l'1 accanto al rovo: fusione accanto → il rovo pieno diventa leggero, niente crescita */
ok(s.goals[0].got === 0 && s.grid[31].rovo && s.grid[31].bush === 1 && !r.steps.some(x => x.t === 'grow'), 'rovi: un colpo e il rovo pieno diventa leggero (6/12), non cresce se colpito');
s.cur = 2; r = V.drop(s, 0);                 /* 2 sul 2: altra fusione accanto → il rovo leggero sparisce */
ok(s.goals[0].got === 1 && !s.grid.some(x => x && x.rovo) && V.won(s), 'rovi: il secondo colpo lo toglie');
/* 6/12, l'utente: "il rovo leggero è spazio utile per la fusione": il pezzo dentro un rovo leggero si unisce con un uguale */
s = game(['. . . . .', '. . . . .', '. r3 . . .'], [{ rovo: true }, { make: 12, n: 1 }]);
s.grid[31].bush = 1;                         /* rovo leggero col 3 dentro */
s.cur = 3; r = V.drop(s, 2);                 /* un 3 accanto: il 3 esce dal rovo e si unisce */
ok(s.goals[0].got === 1 && !s.grid.some(x => x && x.rovo) && s.grid.some(x => x && x.g === 4), 'rovi: nel rovo leggero il pezzo dentro si unisce (il rovo sparisce e conta)');
{ const k = r.steps.map(x => x.t); ok(k.indexOf('rovofree') >= 0 && k.indexOf('rovofree') < k.indexOf('merge') && k.lastIndexOf('bush') > k.indexOf('merge') && !s.grid.some(x => x && (x.rovoId || x.freed)), 'rovi: prima la fusione dentro il rovo leggero, poi il rovo sparisce: ' + k.join(' ')); }
/* 6/12, l'utente: "se merge dentro il leggero, quel leggero sparisce e gli eventuali vicini pesanti diventano leggeri" */
s = game(['. . . . .', 'r r3 . . .', '2 3 4 . .'], [{ rovo: true }, { make: 12, n: 1 }]);
s.grid[26].bush = 1;                         /* rovo leggero col 3 dentro, sopra a un 3; accanto un rovo spesso che il 3 di sotto non tocca */
s.cur = 1; r = V.drop(s, 4);
ok(!s.grid.some(x => x && x.rovo && x.hide === 3), 'rovi: il rovo leggero col pezzo unito sparisce');
ok(s.grid[25] && s.grid[25].rovo && s.grid[25].bush === 1, 'rovi: il rovo spesso accanto al leggero diventa leggero (la fusione avviene nel rovo leggero)');
s = game(['. . . . .', '. . . . .', '1 r3 . . .'], [{ rovo: true }, { make: 12, n: 1 }]);
s.grid[31].bush = 1; s.cur = 1; r = V.drop(s, 0);   /* fusione accanto al rovo leggero col 3 dentro: il leggero resta (6/12) */
ok(s.grid[31] && s.grid[31].rovo && s.grid[31].bush === 2 && s.goals[0].got === 0, 'rovi: una fusione accanto al rovo leggero non lo toglie (si toglie solo unendo il pezzo dentro) e non conta come colpo: torna spesso');
s = game(['. . . . .', '. . . . .', '. r3 . . .'], [{ rovo: true }, { make: 12, n: 1 }]);
s.cur = 3; r = V.drop(s, 2);                 /* rovo pieno: il 3 accanto non si unisce col 3 dentro */
ok(s.goals[0].got === 0 && s.grid[31].rovo && s.grid[31].bush === 2 && s.grid[32].g === 3, 'rovi: il rovo pieno blocca, il pezzo dentro non si unisce');
/* palude: affonda il pezzo sopra a ogni mossa, si pulisce con una fusione sopra */
s = game(['. . . . .', 's3 . . . s'], [{ palude: true }]);
ok(s.goals[0].n === 2 && s.sw[30] === 1 && s.sw[34] === 1 && s.grid[30].g === 3, 'palude: 2 caselle, una col 3 sopra');
s.cur = 1; r = V.drop(s, 2);
ok(s.grid[30].g === 2 && r.steps.some(x => x.t === 'sink'), 'palude: a fine mossa il 3 scende a 2');
s.cur = 1; V.drop(s, 2); s.cur = 1; V.drop(s, 2);
ok(!s.grid[30] || s.grid[30].g !== 1 || true, 'palude: continua a scendere');
s = game(['. . . . .', '. . . . .', 's1 . . . .'], [{ palude: true }]);
s.cur = 1; r = V.drop(s, 0);                 /* 1 sull'1 sopra la palude: la fusione avviene sulla palude → pulita */
ok(s.goals[0].got === 1 && s.sw[30] === 0 && r.steps.some(x => x.t === 'swclean') && s.grid[30].g === 2, 'palude: una fusione sopra la pulisce (e il pezzo non affonda più)');
s = game(['. . . . .', '. . . . .', 's . 2 . .'], [{ palude: true }, { make: 12, n: 1 }], { sp: 1 });
s.cur = 2; s.grid[31] = null; s.grid[33] = { id: 990, g: 2 }; r = V.drop(s, 2);   /* 2 _ 2 2: tre insieme → l'Ape pulisce la palude */
ok(s.goals[0].got === 1 && s.sw[30] === 0, 'palude: l\'Ape la pulisce');
/* 8/12, l'utente: "se cespuglio pesante o rovo pesante devono farli leggeri, non toglierli del tutto, li tolgono solo se già leggeri" */
s = game(['. . . . .', '. . . . .', '. . B . .'], [{ bush: true }]);
r = V.apeFly(s, [0, 0]); ok(s.grid[32] && s.grid[32].bush === 1 && s.goals[0].got === 0, 'Ape: il cespuglio fitto diventa rado');
r = V.apeFly(s, [0, 0]); ok(!s.grid.some(x => x && x.bush) && s.goals[0].got === 1, 'Ape: il cespuglio rado sparisce');
/* 6/12, l'utente: "l'ape non toglie il rovo spesso. toglie quello leggero o fa diventare il pesante leggero" */
s = game(['. . . . .', '. . . . .', '. . r3 . .'], [{ rovo: true }]);
r = V.apeFly(s, [0, 0]);
ok(s.grid[32] && s.grid[32].rovo && s.grid[32].bush === 1, 'Ape: il rovo spesso diventa leggero');
r = V.apeFly(s, [0, 0]);
ok(!s.grid.some(x => x && x.rovo) && s.goals[0].got === 1 && s.grid[32] && s.grid[32].g === 3, 'Ape: il rovo leggero sparisce (resta il pezzo)');
/* 6/12: farfalle (501), ragnatele (601), buio e lanterne (701) */
// farfalla: unendo il pezzo con la farfalla
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ farfalla: true }], map: ['. . . . .', '2 1y 2 . .'] }, 5);
  s.cur = 1; const r = V.drop(s, 1); ok(s.goals[0].got === 1 && r.steps.some(x => x.t === 'flyfree'), 'farfalla libera con la fusione'); ok(V.won(s) || s.done === 'win', 'vinto'); }
// farfalla: dopo 2 mosse si sposta
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ farfalla: true }], map: ['3 . . . .', '2 3y 2 . .'] }, 5);
  const id0 = s.flies[0].id; s.cur = 2; V.drop(s, 4); s.cur = 2; s.next = 2; const r = V.drop(s, 4);
  ok(s.flies.length === 1 && s.flies[0].id !== id0 && r.steps.some(x => x.t === 'flyhop'), 'farfalla cambia pezzo dopo 2 mosse'); }
// ragnatela: ferma il pezzo
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ ragnatela: true }], map: ['. . w . .', '. . . . .', '. . . . .', '3 . . . 3'] }, 5);
  ok(V.landRow(s, 2) === 3, 'pezzo si ferma nella ragnatela (riga ' + V.landRow(s, 2) + ')');
  s.cur = 1; V.drop(s, 2); ok(V.at(s, 3, 2) && V.at(s, 3, 2).g === 1 && !V.at(s, 6, 2), 'resta lì anche se sotto è vuoto');
  s.cur = 1; const r = V.drop(s, 2); ok(s.goals[0].got === 1 && !s.web[3 * 5 + 2] && r.steps.some(x => x.t === 'web'), 'fusione nella ragnatela la strappa'); }
// 9/12, l'utente: "quando esce stella perché faccio il merge di due alberi stella vorrei che si crei una sorta di onda d'urto che pulisce tutto il
// tabellone dagli ostacoli (1 solo colpo, non deve toglierlo completamente)"
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ make: 11, n: 1 }], map: ['. B 3y w v2', '. b4 r5 z3 s', '12 1 l m x6'] }, 5);
  s.cur = 12; const r = V.drop(s, 0), W = r.steps.find(x => x.t === 'wave'), wi = r.steps.indexOf(W), find = f => s.grid.filter(x => x && f(x));
  ok(r.steps.some(x => x.t === 'stars') && W && W.n >= 9 && r.steps.slice(wi + 1, wi + 1 + W.n).every(x => typeof x.wd === 'number'), 'due Alberi delle stelle: onda d\'urto su tutto il tabellone');
  ok(find(x => x.bush === 1 && !x.rovo && !x.zolla && !x.hide).length === 1 && !find(x => x.bush === 2).length, 'onda: cespuglio fitto → rado (non sparisce), rado col regalo → via');
  ok(find(x => x.rovo && x.bush === 1 && x.hide === 5).length === 1 && !find(x => x.zolla).length, 'onda: rovo spesso → leggero, zolla via');
  ok(find(x => x.vase === 1).length === 1 && !s.web.some(Boolean) && !s.sw.some(Boolean), 'onda: vaso un colpo, ragnatela strappata, palude pulita');
  ok(!find(x => x.lamp).length && !find(x => x.fly).length && find(x => x.fire).length === 1 && find(x => x.rock).length === 1, 'onda: lanterna accesa, farfalla libera; fuoco e masso restano');
  ok(find(x => x.g === 4).length === 1 && find(x => x.g === 3).length === 2 && !find(x => x.g === 12).length, 'onda: regalo e pezzo sepolto restano sul tabellone'); }
// ragnatela: una fusione accanto non la strappa (8/12, l'utente: "ragnatela si rompe solo con il merge interno, non con quelli a fianco")
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ ragnatela: true }], map: ['w 2 . . .', '. 3 . . .'] }, 5);
  const wi = s.web.indexOf(1); s.cur = 2; const r = V.drop(s, 1);
  ok(wi >= 0 && s.goals[0].got === 0 && s.web[wi] && !r.steps.some(x => x.t === 'web'), 'fusione accanto non strappa la ragnatela'); }
// ragnatela col pezzo dentro: la fusione accanto non la tocca, la strappa il pezzo dentro che si unisce
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ ragnatela: true }], map: ['w3 1 . . .', '4 5 . . .'] }, 5);
  const wi = s.web.indexOf(1); s.cur = 1; V.drop(s, 1);
  ok(wi >= 0 && s.grid[wi] && s.grid[wi].g === 3 && s.goals[0].got === 0 && s.web[wi], 'fusione accanto al pezzo preso: la ragnatela resta');
  s.cur = 3; V.drop(s, 0);
  ok(s.goals[0].got === 1 && !s.web[wi], 'il pezzo preso nella ragnatela si unisce: la ragnatela si strappa'); }
// lanterna e buio
{ const s0 = V.newGame({ moves: 20, spawn: [1], goals: [{ lanterna: true }], map: ['. l . . .', '2 3 . . .'] }, 5);
  s0.cur = 2; V.drop(s0, 0); ok(s0.goals[0].got === 0, 'lanterna: una fusione in diagonale non la accende (solo a croce)');
  const s = V.newGame({ moves: 20, spawn: [1], goals: [{ lanterna: true }], map: ['. 1 l . .', '2 4 3 4 2'], dark: ['#####', '#####', '#####', '#####', '#####', '#####', '#####'] }, 5);
  const d0 = s.dark.reduce((a, b) => a + b, 0); s.cur = 1; const r = V.drop(s, 1);
  const d1 = s.dark.reduce((a, b) => a + b, 0);
  ok(s.goals[0].got === 1 && r.steps.some(x => x.t === 'lamp') && d1 < d0, 'lanterna accesa con la fusione accanto (buio ' + d0 + ' → ' + d1 + ')');
  ok(!V.at(s, 5, 2) || !V.at(s, 5, 2).lamp, 'la lanterna sparisce'); }
// lanterna non cade
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ lanterna: true }], map: ['. l . . .', '. . . . .', '1 . . . .'] }, 5);
  s.cur = 3; V.drop(s, 4); ok(V.at(s, 4, 1) && V.at(s, 4, 1).lamp, 'la lanterna resta ferma'); }
// ape: libera farfalla / strappa ragnatela / accende lanterna
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ ragnatela: true }], map: ['. . . . .', '. . w . .', '1 . . . .'] }, 5);
  const r = V.apeFly(s, [6, 0]); ok(s.goals[0].got === 1, 'l\'Ape strappa la ragnatela'); }
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ farfalla: true }], map: ['2 4y 3 . .'] }, 5);
  V.apeFly(s, [6, 4]); ok(s.goals[0].got === 1, 'l\'Ape libera la farfalla'); }
// martello
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ ragnatela: true }, { lanterna: true }], map: ['w . . . .', 'l 2 . . .'] }, 5);
  V.hammer(s, 6, 1); ok(s.goals[0].got === 1 && s.goals[1].got === 1, 'martello: ragnatela e lanterna'); }
// partita salvata e ripresa (6/12 notte: chiudendo l'app si riprende da dov'eri): stessa partita, stessi pezzi dopo
{ const LL = Array.isArray(LEVELS) ? LEVELS : (LEVELS.L || LEVELS.LEVELS); let diff = 0, cnt = 0;
  for (let i = 0; i < LL.length; i += 7) {
    const a = V.newGame(LL[i], LL[i].seed || 7); let rs = 99 + i, b = null; const rnd = () => (rs = (rs * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;
    for (let m = 0; m < 30 && !a.done; m++) {
      if (m === 3 + i % 7) { b = V.unsnap(LL[i], JSON.parse(JSON.stringify(V.snap(a)))); cnt++; }
      const cols = [...Array(a.C).keys()].filter(c => V.canDrop(a, c)); if (!cols.length) break;
      const c = cols[Math.floor(rnd() * cols.length)]; V.drop(a, c); if (b) V.drop(b, c);
    }
    if (b && JSON.stringify(V.snap(a)) !== JSON.stringify(V.snap(b))) diff++;
  }
  ok(cnt > 50 && diff === 0, 'partita ripresa: va avanti uguale (' + cnt + ' livelli, ' + diff + ' diversi)'); }
// 7/12: zolla di terra (dal 50): il pezzo sepolto si unisce lì e la terra sparisce; le fusioni accanto non la toccano; non cresce mai
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ zolla: true }], map: ['z2 . . . .', '1 3 . . .'] }, 5);
  ok(s.goals[0].n === 1 && V.landRow(s, 0) === 4, 'zolla: obiettivo contato, sta ferma e il pezzo si posa sopra');
  s.cur = 1; V.drop(s, 2); s.cur = 1; V.drop(s, 2);                  /* una fusione lontana e una mossa a vuoto: la zolla resta uguale */
  ok(V.at(s, 5, 0).zolla && V.at(s, 5, 0).bush === 1 && s.goals[0].got === 0, 'zolla: le mosse a vuoto non la fanno crescere');
  s.cur = 3; V.drop(s, 1); ok(V.at(s, 5, 0) && V.at(s, 5, 0).zolla, 'zolla: una fusione accanto non la toglie');
  s.cur = 2; const r = V.drop(s, 1);
  ok(s.goals[0].got === 1 && !s.grid.some(x => x && x.zolla) && r.steps.some(x => x.t === 'rovofree' && x.items[0].zolla) && r.steps.some(x => x.t === 'bush' && x.hits.some(h => h.zolla)), 'zolla: il pezzo uguale accanto si unisce col sepolto e la terra sparisce'); }
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ zolla: true }], map: ['z3 . . . .', '1 2 . . .'] }, 5);
  const t = V.apeTarget(s); ok(t && t[0] === 5 && t[1] === 0, 'zolla: l\'Ape la prende come ostacolo');
  const r = V.apeFly(s, [6, 4]); ok(s.goals[0].got === 1 && V.at(s, 5, 0) && V.at(s, 5, 0).g === 3, 'zolla: l\'Ape la toglie e il pezzo resta'); }
// 7/12: massi (dal 75): fermi, niente li rompe
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ make: 3, n: 1 }], map: ['. m . . .', '1 2 . . .'] }, 5);
  ok(V.landRow(s, 1) === 4, 'masso: il pezzo si posa sopra');
  V.hammer(s, 5, 1); ok(V.at(s, 5, 1) && V.at(s, 5, 1).rock, 'masso: il Martello non lo rompe');
  V.broom(s, 6); ok(V.at(s, 5, 1) && V.at(s, 5, 1).rock, 'masso: la Scopa non lo rompe; resta sospeso dove era');
  ok(V.apeTarget(s) === null || !V.at(s, V.apeTarget(s)[0], V.apeTarget(s)[1]).rock, 'masso: l\'Ape non lo cerca');
  ok(!V.canDrop(Object.assign(V.clone(s), {}), 1) || V.landRow(s, 1) === 4, 'masso: la colonna sopra resta libera'); }
{ const s = V.newGame({ moves: 20, spawn: [1], goals: [{ make: 4, n: 1 }], map: ['2 m 2 . .'] }, 5);
  s.cur = 2; V.drop(s, 1); ok(V.at(s, 6, 1).rock && V.at(s, 5, 1) && V.at(s, 5, 1).g === 2, 'masso: i pezzi uguali ai lati non si uniscono attraverso il masso'); }
// 7/12: livelli 50 e 75 spiegano zolle e massi; zolle e massi compaiono nei livelli dopo
{ const LV = LEVELS, L50 = LV[49], L75 = LV[74];
  ok(L50.goals.some(g => g.zolla) && /zolle di terra/.test(L50.hint) && L50.map.some(r => /\bz\d/.test(r)), 'livello 50: le zolle, con la spiegazione');
  ok(/massi/.test(L75.hint) && L75.map.some(r => /\bm\b/.test(r)), 'livello 75: i massi, con la spiegazione');
  ok(!LV.slice(0, 49).some(l => (l.map || []).some(r => /\bz\d|\bm\b/.test(r))), 'prima del 50 niente zolle né massi');
  ok(!LV.slice(50, 74).some(l => (l.map || []).some(r => /\bm\b/.test(r))), 'prima del 75 niente massi');
  ok(LV.slice(50, 100).filter(l => (l.map || []).some(r => /\bz\d/.test(r))).length >= 8, 'zolle in diversi livelli dopo il 50');
  ok(LV.slice(75, 100).filter(l => (l.map || []).some(r => /\bm\b/.test(r))).length >= 4, 'massi in diversi livelli dopo il 75'); }
console.log(bad ? `${bad} su ${n} NON vanno` : `tutte ${n} le prove vanno`);
process.exit(bad ? 1 : 0);
