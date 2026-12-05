/* V3, mondo 1 (Giardino) — 5/12/2026: niente più mappa, al suo posto i puzzle (l'utente: "piuttosto faccio un puzzle da costruire. ogni
   100 livelli un puzzle a tema giardino da completare"; "va bene 800 per mondo"): 8 puzzle, uno ogni 100 livelli.
   Immagini verticali fatte dall'utente con ChatGPT (art/puzzle/), usate intere: il puzzle prende le loro proporzioni (1024×1536 o 1536×2048);
   dal 5/12 sera 4 × 6 = 24 pezzi. Un puzzle senza immagine non c'è ancora: nella Home si vede
   «Nuovo puzzle in arrivo!» e le stelle restano da parte. */
(function (root) {
  'use strict';
  const WORLD = {
    name: 'Il Giardino',
    puzzles: [
      { img: 'art/puzzle/giardino1.webp?v=2', name: 'Il giardino incantato' },
      { img: 'art/puzzle/giardino2.webp', name: "L'orto della nonna" },
      { img: 'art/puzzle/giardino3.webp', name: 'Il roseto' },
      { img: 'art/puzzle/giardino4.webp', name: 'Il giardino giapponese' },
      { img: 'art/puzzle/giardino5.webp', name: 'Il frutteto in autunno' },
      { img: 'art/puzzle/giardino6.webp', name: 'La serra delle farfalle' },
      { img: 'art/puzzle/giardino7.webp', name: 'Il bosco incantato' },
      { img: 'art/puzzle/giardino8.webp', name: "L'Albero delle stelle" }
    ],
    count: 8                                                          /* puzzle del mondo (800 livelli) */
  };
  root.V3_WORLD = WORLD;
})(typeof window !== 'undefined' ? window : globalThis);
