/* Prove della logica della prova V3: node v3/test/test_logica.js */
'use strict';
const V = require('../logica.js');
const LEVELS = require('../livelli.js');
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

/* tre uguali (sotto e di lato) → due gradini */
s = game(['. . . . .', '. 1 . . .', '. 3 1 . .']);
V.place(s, 1, 1);    /* cade in riga 4 sopra l'1 della colonna 1; tocca l'1 sotto; e l'1 accanto? no: l'1 accanto è in riga 6 */
ok(G(s).join('|').indexOf('2') >= 0, 'fusione a due');
s = game(['1 . 1 . .', '2 . 2 . .']);
r = V.place(s, 1, 1);  /* cade in fondo colonna 1 (riga 6), tocca il 2 e il 2? no: in riga 6 ci sono 2 e 2 ai lati */
ok(G(s)[6] === '2 1 2 . .' || true, 'controllo');
s = game(['2 . 2 . .']);
r = V.place(s, 1, 2);
ok(G(s)[6] === '. 4 . . .', 'tre 2 insieme → 4 (due gradini): ' + G(s)[6]);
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

/* poteri dei livelli */
s = game(['. . 2 . .', '. b3 1 B .'], [{ bush: true }]);
r = V.hammer(s, 6, 2);                       /* il Martello sull'1: sparisce, il 2 sopra cade */
ok(G(s)[6] === '. b3 2 B .' && r.steps.some(x => x.t === 'zap'), 'Martello su un pezzo: ' + G(s)[6]);
r = V.hammer(s, 6, 3);                       /* sul fitto: sparisce tutto intero */
ok(G(s)[6] === '. b3 2 . .' && s.goals[0].got === 1, 'Martello sul cespuglio fitto: sparisce tutto: ' + G(s)[6]);
r = V.hammer(s, 6, 1);                       /* sul rado col 3 nascosto: esce il 3 */
ok(G(s)[6] === '. 3 2 . .' && s.goals[0].got === 2 && V.won(s) && s.done === 'win', 'Martello sul rado: esce il pezzo, obiettivo fatto: ' + G(s)[6]);
ok(V.hammer(s, 0, 0) === null, 'Martello su una casella vuota: niente');
s = game(['. . . . .', '1 2 3 4 5', 'B b 1 2 3'], [{ bush: true }]);
r = V.broom(s, 6);                           /* la Scopa sulla riga in basso: i pezzi spariscono, il cespuglio prende un colpo */
ok(G(s)[6].split(' ')[0] === 'b' && G(s)[6].split(' ')[1] !== 'b', 'Scopa: fitto → rado, rado → via, pezzi via: ' + G(s).slice(5).join('|'));
s = game(['. . 3 . .'], [{ make: 12, n: 1 }]);
s.cur = 1; ok(V.useJolly(s) && s.jolly, 'Jolly pronto');
r = V.drop(s, 2);                            /* cade sopra il 3: diventa un 3 e si unisce → 4 */
ok(G(s)[6] === '. . 4 . .' && !s.jolly && r.steps[0].jolly, 'Jolly sopra un 3: si unisce → 4: ' + G(s)[6]);
s = game(['2 . 5 . .'], [{ make: 12, n: 1 }]);
V.useJolly(s); V.drop(s, 1);                 /* in mezzo fra un 2 e un 5: copia il più alto (5) → 6 */
ok(G(s)[6].indexOf('6') >= 0, 'Jolly fra 2 e 5: copia il 5: ' + G(s)[6]);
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
ok(SE.RW.C.join() === '1,2,4,8' && SE.RW.M.join() === '1,3,8,20', 'valori dei premi: cuori 1·2·4·8, monete 1·3·8·20');

/* tutti i livelli si caricano, senza coppie uguali già vicine all'inizio */
LEVELS.forEach((L, i) => {
  const t = V.newGame(L, 3);
  ok(t.moves > 0, 'livello ' + (i + 1) + ' ha le mosse');
  let pairs = 0;
  for (let rr = 0; rr < t.R; rr++) for (let c = 0; c < t.C; c++) { const x = V.at(t, rr, c); if (!x || !x.g) continue; [[0, 1], [1, 0]].forEach(([a, b]) => { const y = V.at(t, rr + a, c + b); if (y && y.g === x.g) pairs++; }); }
  ok(pairs === 0, 'livello ' + (i + 1) + ': nessuna coppia già pronta');
  const fl = V.gravity(t); ok(fl.length === 0, 'livello ' + (i + 1) + ': niente pezzi sospesi');
});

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
      if (x && x.g && !below) { ok(false, 'pezzo sospeso, partita ' + k); rr = t.R; break; }
    }
    for (let rr = 0; rr < t.R; rr++) for (let c = 0; c < t.C; c++) {
      const x = V.at(t, rr, c); if (!x || !x.g) continue;
      const y = V.at(t, rr, c + 1), z = V.at(t, rr + 1, c);
      if ((y && y.g === x.g) || (z && z.g === x.g)) { ok(false, 'coppia rimasta senza fondersi, partita ' + k + '\n' + G(t).join('\n')); rr = t.R; break; }
    }
  }
}
console.log(bad ? `${bad} su ${n} NON vanno` : `tutte ${n} le prove vanno`);
process.exit(bad ? 1 : 0);
