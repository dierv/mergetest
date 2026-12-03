/* Livelli della V3 (Giardino, sezioni 1 e 2: 24 livelli). moves = mosse; le sceglie il simulatore (tools/taratura.js) perché un giocatore
   medio vinca circa 7 volte su 10 (i livelli "difficile" circa 5 su 10). spawn = probabilità dei pezzi che escono: [Seme, Germoglio,
   Piantina, Fiore]. map = le ultime righe del tabellone, scritte dall'alto in basso (vedi logica.js). hint = la scritta della prima volta.
   sec = sezione della mappa. Nella sezione 1 i pezzi arrivano fino al Fiore; nella 2 fino alla Pianta fiorita, che si scopre nella Serra
   della sezione 1 (3/12, struttura approvata dall'utente: "l'idea comunque è PERFETTA"). */
(function (root) {
  'use strict';
  const LEVELS = [
    /* ---- sezione 1: L'ingresso (fino al Fiore) ---- */
    { sec: 1, name: 'Il primo fiore', moves: 11, spawn: [3, 1], goals: [{ make: 4, n: 1 }],
      hint: 'Tocca una colonna: il pezzo cade.<br>Due uguali che si toccano diventano uno più grande.' },
    { sec: 1, name: 'Un mazzo di fiori', moves: 17, spawn: [3, 1], goals: [{ make: 4, n: 2 }],
      hint: 'Se il pezzo tocca <b>due</b> uguali insieme, salta di due gradini!' },
    { sec: 1, name: 'Il cespuglio', moves: 12, spawn: [3, 1], goals: [{ bush: true }],
      map: ['b b b b b'],
      hint: 'Il cespuglio si rompe quando fai una fusione accanto a lui.' },
    { sec: 1, name: 'Fiori e foglie', moves: 13, spawn: [3, 1], goals: [{ bush: true }, { make: 4, n: 1 }],
      map: ['. b . b .', 'b . b . b'] },
    { sec: 1, name: 'Sorprese nel cespuglio', moves: 12, spawn: [6, 3, 1], goals: [{ bush: true }, { make: 4, n: 2 }],
      map: ['b b2 b b3 b'],
      hint: 'Sotto il cespuglio a volte c\'è un regalo.' },
    { sec: 1, name: 'Tre fiori', moves: 10, hard: true, spawn: [6, 3, 1], goals: [{ make: 4, n: 3 }],
      map: ['. . . . .', '3 1 2 1 3'] },
    { sec: 1, name: 'Il cespuglio fitto', moves: 35, spawn: [6, 3, 1], goals: [{ bush: true }],
      map: ['b b b b b', 'B B B B B'],
      hint: 'Il cespuglio <b>fitto</b> va colpito due volte.' },
    { sec: 1, name: 'Fiori nel fitto', moves: 18, spawn: [6, 3, 1], goals: [{ bush: true }, { make: 4, n: 2 }],
      map: ['B b3 B b3 B'] },
    { sec: 1, name: 'La siepe', moves: 24, spawn: [6, 3, 1], goals: [{ bush: true }],
      map: ['. B . B .', 'B b B b B'] },
    { sec: 1, name: 'Quattro fiori', moves: 24, spawn: [6, 3, 1], goals: [{ make: 4, n: 4 }] },
    { sec: 1, name: 'Il muretto verde', moves: 30, spawn: [6, 3, 1], goals: [{ bush: true }, { make: 4, n: 1 }],
      map: ['b . . . b', 'b b3 . b3 b', 'B b b b B'] },
    { sec: 1, name: 'Il giardino segreto', moves: 24, hard: true, spawn: [6, 3, 1], goals: [{ bush: true }, { make: 4, n: 2 }],
      map: ['B b B b B', 'b B3 b B3 b'] },
    /* ---- sezione 2: Il vialetto (fino alla Pianta fiorita) ---- */
    { sec: 2, name: 'La prima pianta', moves: 11, spawn: [6, 3, 1], goals: [{ make: 5, n: 1 }],
      map: ['1 2 3 2 1'],
      hint: 'Nuovo pezzo: la <b>Pianta fiorita</b>!<br>Due Fiori che si toccano la fanno nascere.' },
    { sec: 2, name: 'Piante e foglie', moves: 19, spawn: [6, 3, 1], goals: [{ bush: true }, { make: 5, n: 1 }],
      map: ['b b b b b'] },
    { sec: 2, name: 'Due piante', moves: 20, spawn: [6, 3, 1], goals: [{ make: 5, n: 2 }],
      map: ['1 . . . 1', '3 2 . 2 3'] },
    { sec: 2, name: 'Il regalo nel cespuglio', moves: 15, spawn: [6, 3, 1], goals: [{ bush: true }, { make: 5, n: 1 }],
      map: ['b b4 b b4 b'] },
    { sec: 2, name: 'Le colonne', moves: 30, spawn: [8, 4, 2, 1], goals: [{ bush: true }, { make: 5, n: 1 }],
      map: ['. B . B .', '. b4 . b4 .', 'b b2 b b2 b'] },
    { sec: 2, name: 'Tre piante', moves: 27, hard: true, spawn: [8, 4, 2, 1], goals: [{ make: 5, n: 3 }] },
    { sec: 2, name: 'Il fitto grande', moves: 31, spawn: [8, 4, 2, 1], goals: [{ bush: true }],
      map: ['B b B b B', 'b b b b b'] },
    { sec: 2, name: 'Fiori e piante', moves: 19, spawn: [8, 4, 2, 1], goals: [{ bush: true }, { make: 5, n: 2 }],
      map: ['b3 b b b b3'] },
    { sec: 2, name: 'Il muretto', moves: 41, spawn: [8, 4, 2, 1], goals: [{ bush: true }, { make: 5, n: 1 }],
      map: ['b . . . b', 'B b3 . b3 B', 'B b b b B'] },
    { sec: 2, name: 'La radura', moves: 37, spawn: [8, 4, 2, 1], goals: [{ bush: true }],
      map: ['b B b B b', 'B b4 B b4 B'] },
    { sec: 2, name: 'Quattro piante', moves: 38, spawn: [8, 4, 2, 1], goals: [{ make: 5, n: 4 }] },
    { sec: 2, name: 'Il vialetto segreto', moves: 42, hard: true, spawn: [8, 4, 2, 1], goals: [{ bush: true }, { make: 5, n: 2 }],
      map: ['B b B b B', 'b B4 b B4 b', 'B b B b B'] }
  ];
  if (typeof module !== 'undefined' && module.exports) module.exports = LEVELS;
  else root.V3_LEVELS = LEVELS;
})(typeof window !== 'undefined' ? window : globalThis);
