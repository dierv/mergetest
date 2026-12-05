/* V3, mondo 1 (Giardino) — 5/12/2026: niente più mappa, al suo posto i puzzle (l'utente: "piuttosto faccio un puzzle da costruire. ogni
   100 livelli un puzzle a tema giardino da completare"; "va bene 800 per mondo"): 8 puzzle 6×8, uno ogni 100 livelli.
   Immagini verticali 3:4 fatte dall'utente con ChatGPT (art/puzzle/). Un puzzle senza immagine non c'è ancora: nella Home si vede
   «Nuovo puzzle in arrivo!» e le stelle restano da parte. */
(function (root) {
  'use strict';
  const WORLD = {
    name: 'Il Giardino',
    puzzles: [
      { img: 'art/puzzle/giardino1.webp', name: 'Il giardino incantato' }
    ],
    count: 8                                                          /* puzzle del mondo (800 livelli) */
  };
  root.V3_WORLD = WORLD;
})(typeof window !== 'undefined' ? window : globalThis);
