/* Dal seme alle stelle v2 — catalogo del mondo 3: «Il villaggio di mattoni» (30/11, proposta di Claude; l'utente ha chiesto i prompt e
   scelto il minigioco «Acchiappa i mattoni»). Catena dei mattoni (B, icone già in art/mondo1/), al posto del cespuglio un muro di
   mattoni; Home = il villaggio da costruire (idee dell'utente: "posso costruire un ponte usando due muretti, oppure una casetta usando
   due portoni"). Ricette uguali al mondo 1; missioni 3 × G−2, 2 × G−1, 1 × G. Disegni dell'utente arrivati il 2/12: muro e sfondo del
   tabellone (vedi crust). Mancano ancora: Home (finché manca, segnaposto), icona tonda, minigioco. */
(function (root) {
  'use strict';
  const W1 = root.ART[1];
  const me = root.document && root.document.currentScript;
  const V = me ? (new URL(me.src).searchParams.get('v') || '') : '';
  const BASE = me ? new URL('mondo3/', me.src).href : 'art/mondo3/';
  const q = u => u + (V ? '?v=' + V : '');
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
  /* Muro di mattoni al posto del cespuglio (disegni dell'utente, 2/12; originali in mondo3/griglie/, ritagliati con tools/muro.py).
     - muro intero: la trama (4 mattoni × 8 file) ripetuta a quadrati di 2 caselle (slabSize 200): ogni casella è fatta di 8 mattoni
       interi e i bordi delle caselle cadono sulla malta, quindi togliendo una casella non resta nessun mattone tagliato (bordi dritti: jag 0);
     - muro crepato: i resti di muro negli angoli della casella (crepa1–8), col pezzo che si vede in mezzo; niente trama sotto (glassOp 0);
     - quando si rompe: nuvola di polvere (pezzi 8 e 12) e cocci che schizzano girando e ricadono (gli altri 10 pezzi).
     Il «bordo del muro» (griglie/bordo_muro.png) non è usato: i suoi mattoni sono grandi la metà di quelli del muro e, messo in cima,
     coprirebbe il pezzo della casella sopra. */
  const crust = {
    kind: 'bush', slab: q(`${BASE}muro/fitto.webp`), slabSize: 200, slabOff: [-.2, -.8],   /* la malta del disegno sta 0,2 più a destra e 0,8 più in basso dei multipli di 25 (tools/muro.py) */
    crack: k => q(`${BASE}muro/crepa${k}.webp`), cracks: 8, crackInset: 0,
    frag: k => q(`${BASE}muro/pezzo${k}.webp`), frags: 12, fragUse: [1, 2, 3, 4, 5, 6, 7, 9, 10, 11], dust: [8, 12],
    drops: true, fragSpin: true, fragSize: [.2, .34], fragFx: 'coccio', landBits: false,
    glassOp: 0, rimOp: 0, crackOp: 1, rim: '#7a2410', jag: 0,
    words: { nel: 'nel muro', dal: 'dal muro', rado: 'nel muro crepato', fitto: 'il muro intero', nonRompe: 'non si rompe', trasp: 'quello crepato' }
  };
  root.ART[3] = Object.assign({}, W1, {
    world: 3, short: 'Villaggio', badge: null, badgeEm: '🧱', worldChain: 'B', levels,
    garden: { name: 'Il villaggio di mattoni', scene: null },
    crust, background: { url: q(`${BASE}sfondo_gioco.webp`) },
    minigame: { kind: 'mattoni', title: 'Acchiappa i mattoni' }
  });
})(typeof window !== 'undefined' ? window : globalThis);
