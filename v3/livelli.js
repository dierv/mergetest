/* Livelli della prova V3 (Giardino). moves = mosse; le ha scelte il simulatore (tools/taratura.js) perché un giocatore medio vinca
   circa 7 volte su 10 (i livelli "difficile" circa 5 su 10). spawn = probabilità dei pezzi che escono: [Seme, Germoglio, Piantina, Fiore].
   map = le ultime righe del tabellone, scritte dall'alto in basso (vedi logica.js). hint = la scritta della prima volta. */
(function (root) {
  'use strict';
  const LEVELS = [
    { name: 'Il primo fiore', moves: 11, spawn: [3, 1], goals: [{ make: 4, n: 1 }],
      hint: 'Tocca una colonna: il pezzo cade.<br>Due uguali che si toccano diventano uno più grande.' },
    { name: 'Un mazzo di fiori', moves: 24, spawn: [3, 1], goals: [{ make: 4, n: 3 }],
      hint: 'Se il pezzo tocca <b>due</b> uguali insieme, salta di due gradini!' },
    { name: 'Il cespuglio', moves: 9, spawn: [3, 1], goals: [{ bush: true }],
      map: ['b b b b b'],
      hint: 'Il cespuglio si rompe quando fai una fusione accanto a lui.' },
    { name: 'La prima pianta', moves: 11, spawn: [6, 3, 1], goals: [{ make: 5, n: 1 }],
      map: ['. . . . .', '1 2 3 2 1'] },
    { name: 'Sorprese nel cespuglio', moves: 10, spawn: [6, 3, 1], goals: [{ bush: true }, { make: 4, n: 2 }],
      map: ['b b2 b b3 b'],
      hint: 'Sotto il cespuglio a volte c\'è un regalo.' },
    { name: 'Il cespuglio fitto', moves: 25, spawn: [6, 3, 1], goals: [{ bush: true }],
      map: ['b b b b b', 'B B B B B'],
      hint: 'Il cespuglio <b>fitto</b> va colpito due volte.' },
    { name: 'Due piante', moves: 20, spawn: [6, 3, 1], goals: [{ make: 5, n: 2 }],
      map: ['1 . . . 1', '3 2 . 2 3'] },
    { name: 'Il muretto verde', moves: 33, spawn: [6, 3, 1], goals: [{ bush: true }, { make: 5, n: 1 }],
      map: ['B . . . B', 'B b3 . b3 B', 'B B b B B'] },
    { name: 'Il cespuglietto', moves: 28, spawn: [8, 4, 2, 1], goals: [{ make: 6, n: 1 }] },
    { name: 'Le colonne', moves: 28, hard: true, spawn: [8, 4, 2, 1], goals: [{ bush: true }, { make: 5, n: 2 }],
      map: ['. B . B .', '. b4 . b4 .', '. B . B .', 'b b2 b b2 b'] },
    { name: 'Il giardino segreto', moves: 43, spawn: [8, 4, 2, 1], goals: [{ bush: true }],
      map: ['B b B b B', 'b B4 b B4 b', 'B b B b B'] },
    { name: 'Il cespuglio fiorito', moves: 39, hard: true, spawn: [8, 4, 2, 1], goals: [{ make: 7, n: 1 }],
      map: ['. . . . .', '. . . . .', '5 . . . 4'] }
  ];
  if (typeof module !== 'undefined' && module.exports) module.exports = LEVELS;
  else root.V3_LEVELS = LEVELS;
})(typeof window !== 'undefined' ? window : globalThis);
