/* Dal seme alle stelle v2 — catalogo del mondo 3: «Il villaggio di mattoni» (30/11, proposta di Claude; l'utente ha chiesto i prompt e
   scelto il minigioco «Acchiappa i mattoni»). Catena dei mattoni (B, icone già in art/mondo1/), al posto del cespuglio un muro di
   mattoni; Home = il villaggio da costruire (idee dell'utente: "posso costruire un ponte usando due muretti, oppure una casetta usando
   due portoni"). Ricette uguali al mondo 1; missioni 3 × G−2, 2 × G−1, 1 × G. Disegni in arrivo: finché mancano, muro = roccia del
   mondo 1, Home = segnaposto. */
(function (root) {
  'use strict';
  const W1 = root.ART[1];
  const T = (g, n, t, ok) => ({ g, n, t, ok });
  const tasks = [
    ['La fornace', [['Riparare la fornace', 'Fornace riparata!'], ['Il deposito dei mattoni', 'Deposito pronto!'], ['Il muretto del cortile', 'Muretto costruito!']]],
    ["L'orto", [['I bordi delle aiuole', 'Aiuole bordate!'], ["Il recinto dell'orto", 'Recinto costruito!'], ["L'ingresso dell'orto", 'Ingresso pronto!']]],
    ['Il ruscello', [['Gli argini', 'Argini costruiti!'], ['Il ponticello', 'Ponticello costruito!'], ["L'arco sul ruscello", 'Arco costruito!']]],
    ['La casetta', [['Le pareti', 'Pareti su!'], ['Le finestre ad arco', 'Finestre pronte!'], ['Il portico con le lanterne', 'Portico illuminato!']]],
    ['Il forno del pane', [['Il forno a legna', 'Forno acceso!'], ['La loggia', 'Loggia costruita!'], ["L'ingresso del forno", 'Ingresso pronto!']]],
    ['Il mercato', [['I portici', 'Portici costruiti!'], ['Le botteghe', 'Botteghe aperte!'], ['Il portone del mercato', 'Mercato aperto!']]],
    ['Le mura', [['Le mura del villaggio', 'Mura costruite!'], ['La casa del sindaco', 'Casa del sindaco pronta!'], ['Il portone della torre', 'Torre finita!']]],
    ['La porta delle stelle', [['Le case nuove', 'Case costruite!'], ['Le mura delle stelle', 'Mura delle stelle pronte!'], ['Il Cancello delle stelle', 'Il Cancello delle stelle brilla!']]]
  ];
  const levels = W1.levels.map((r, k) => ({ cover: r.cover, hidden: r.hidden, area: tasks[k][0],
    tasks: tasks[k][1].map(([t, ok], c) => T(k + 3 + c, 3 - c, t, ok)) }));
  root.ART[3] = Object.assign({}, W1, {
    world: 3, short: 'Villaggio', badge: null, badgeEm: '🧱', worldChain: 'B', levels,
    garden: { name: 'Il villaggio di mattoni', scene: null },
    crust: Object.assign({}, W1.rock, { words: { nel: 'nel muro', dal: 'dal muro', rado: 'nel muro crepato', fitto: 'il muro intero', nonRompe: 'non si rompe', trasp: 'quello crepato' } }), background: null,
    minigame: { kind: 'mattoni', title: 'Acchiappa i mattoni' }
  });
})(typeof window !== 'undefined' ? window : globalThis);
