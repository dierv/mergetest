/* V3, mondo 1 (Giardino): le sezioni della mappa usate dalla prova (le prime 2 delle 8). Nomi delle missioni, posti sulla mappa e
   disegni sono quelli del gioco v2 (v2/art/mondo1.js, mappa «prima/dopo» e maschere m01–m24 dell'utente), copiati qui così la V3 non
   dipende dal codice della v2. Struttura (3/12): missioni 1 e 2 si pagano con le stelle dei livelli, la missione 3 con il pezzo nuovo
   creato nella Serra della sezione. */
(function (root) {
  'use strict';
  const MAP = '../v2/art/mondo1/giardino/';
  const WORLD = {
    name: 'Il giardino delle stelle',
    map: { prima: MAP + 'stelle_prima.webp', dopo: MAP + 'stelle_dopo.webp', w: 1024, h: 1536,
      mask: k => MAP + 'm' + String(k + 1).padStart(2, '0') + '.png' },
    sections: [
      { area: "L'ingresso", levels: [0, 11], serra: 0, piece: 5,
        missions: [
          { k: 0, name: 'Le piantine nelle cassette', ok: 'Piantine piantate!', cost: 5, need: [477, 1122], box: [445, 1106, 839, 1212] },
          { k: 1, name: 'Fiori al cancelletto', ok: 'Cancelletto fiorito!', cost: 7, need: [193, 1419], box: [0, 1329, 889, 1497] },
          { k: 2, name: "L'aiuola dell'ingresso", ok: 'Aiuola fiorita!', serra: true, need: [170, 1254], box: [76, 1212, 263, 1346] }] },
      { area: 'Il vialetto', levels: [12, 23], serra: 1, piece: 6,
        missions: [
          { k: 3, name: 'Vasi lungo il vialetto', ok: 'Vasi fioriti!', cost: 5, need: [409, 963], box: [336, 910, 550, 1019] },
          { k: 4, name: 'Piante alla panchina', ok: 'Panchina fiorita!', cost: 7, need: [743, 925], box: [678, 879, 1023, 1056] },
          { k: 5, name: 'La siepe bassa', ok: 'Siepe piantata!', serra: true, need: [184, 1048], box: [25, 994, 343, 1165] }] }
    ]
  };
  root.V3_WORLD = WORLD;
})(typeof window !== 'undefined' ? window : globalThis);
