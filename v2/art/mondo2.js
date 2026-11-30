/* Dal seme alle stelle v2 — catalogo del mondo 2: «Il borgo delle fontane» (30/11, proposta di Claude confermata dall'utente: "Va tutto
   bene"). Catena dell'acqua (C, icone già in art/mondo1/), al posto del cespuglio le bolle d'acqua; Home = il borgo che torna vivo.
   Ricette dei tabelloni uguali al mondo 1 (stessi gradini, stessa durata: tools/livelli.py); missioni 3 × G−2, 2 × G−1, 1 × G.
   Disegni in arrivo dall'utente: finché mancano, bolle = cespuglio del mondo 1, Home = segnaposto con le 24 aiuole. */
(function (root) {
  'use strict';
  const W1 = root.ART[1];
  const T = (g, n, t, ok) => ({ g, n, t, ok });
  const R = W1.levels;                                                 /* cover e hidden come il mondo 1 */
  const tasks = [
    ['La porta del borgo', [['Lavare il selciato', 'Selciato pulito!'], ['Annaffiare i vasi', 'Vasi annaffiati!'], ["Riempire l'abbeveratoio", 'Abbeveratoio pieno!']]],
    ['Il lavatoio', [['Sciacquare i panni', 'Panni puliti!'], ['Riempire le vasche', 'Vasche piene!'], ["L'orto del lavatoio", 'Orto annaffiato!']]],
    ['La piazzetta', [['Pulire la piazza', 'Piazza pulita!'], ['Le aiuole della piazza', 'Aiuole fiorite!'], ['La fontanella della piazza', 'La fontanella zampilla!']]],
    ['Il cortile', [['I vasi sui balconi', 'Balconi fioriti!'], ['Fontanelle sul muretto', 'Fontanelle accese!'], ['Il laghetto del cortile', 'Laghetto pieno!']]],
    ['Il mulino', [['Il canale del mulino', "L'acqua scorre!"], ['Le vasche dei pesci', 'Vasche piene di pesci!'], ['Il pozzo del mugnaio', 'Pozzo riparato!']]],
    ['Il chiostro', [["Le aiuole d'acqua", "Aiuole d'acqua pronte!"], ['I pozzi del chiostro', 'Pozzi pieni!'], ['La vasca degli uccellini', 'Gli uccellini fanno il bagno!']]],
    ['Il belvedere', [['Le vasche del belvedere', 'Vasche piene!'], ['I pozzi del sentiero', 'Pozzi pieni!'], ['La grande fontana', 'La grande fontana zampilla!']]],
    ['La piazza delle stelle', [['Le vasche delle stelle', 'Vasche piene!'], ['Le fontane gemelle', 'Fontane gemelle accese!'], ['La Fontana delle stelle', 'La Fontana delle stelle brilla!']]]
  ];
  const levels = R.map((r, k) => ({ cover: r.cover, hidden: r.hidden, area: tasks[k][0],
    tasks: tasks[k][1].map(([t, ok], c) => T(k + 3 + c, 3 - c, t, ok)) }));
  root.ART[2] = Object.assign({}, W1, {
    world: 2, short: 'Borgo', badge: null, badgeEm: '⛲', worldChain: 'C', levels,
    garden: { name: 'Il borgo delle fontane', scene: null },
    crust: W1.crust, background: null,
    minigame: { kind: 'bolle', title: 'Scoppia le bolle' }
  });
})(typeof window !== 'undefined' ? window : globalThis);
