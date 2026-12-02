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
  /* Nomi adattati alla mappa finale del Villaggio (2/12, tabella di Claude, l'utente: "ok ai nuovi nomi"): una cosa del disegno per
     missione. Nella zona 4 la casetta si costruisce a pezzi (pareti, tetto, portico): per questo le missioni di una zona si scoprono in
     ordine (regola del 2/12, doTask in index.html). */
  const tasks = [
    ['La fornace', [['La fornace', 'Fornace costruita!'], ['Il bancale dei mattoni', 'Mattoni pronti!'], ['La tettoia del deposito', 'Deposito coperto!']]],
    ["L'orto", [['I bordi delle aiuole', 'Aiuole bordate!'], ["Il recinto dell'orto", 'Recinto costruito!'], ["L'ingresso dell'orto", 'Ingresso pronto!']]],
    ['Il ruscello', [['Gli argini del ruscello', 'Argini costruiti!'], ['Gli argini della curva', 'Curva sistemata!'], ['Il ponticello', 'Ponticello costruito!']]],
    ['La casetta', [['Le pareti', 'Pareti su!'], ['Il tetto', 'Tetto finito!'], ['Il portico con le lanterne', 'Portico illuminato!']]],
    ['Il forno del pane', [['Le aiuole rotonde', 'Aiuole fiorite!'], ['Il pergolato', 'Pergolato pronto!'], ['Il forno a legna', 'Forno acceso!']]],
    ['Il mercato', [['Le botteghe', 'Botteghe aperte!'], ['I portici', 'Portici costruiti!'], ['Il portone del mercato', 'Mercato aperto!']]],
    ['Le mura', [['Le mura del villaggio', 'Mura costruite!'], ['La casa del sindaco', 'Casa del sindaco pronta!'], ['La torre', 'Torre finita!']]],
    ['La porta delle stelle', [['Le aiuole delle stelle', 'Aiuole delle stelle fiorite!'], ['Le case nuove', 'Case costruite!'], ['Il Cancello delle stelle', 'Il Cancello delle stelle brilla!']]]
  ];
  const levels = W1.levels.map((r, k) => ({ cover: r.cover, hidden: r.hidden, area: tasks[k][0],
    tasks: tasks[k][1].map(([t, ok], c) => T(k + 3 + c, 3 - c, t, ok)) }));
  /* Muro di mattoni al posto del cespuglio (disegni dell'utente, 2/12; originali in mondo3/griglie/, ritagliati con tools/muro.py).
     Seconda versione, grigio-azzurra: la prima (mattoni rossi e arancioni lucidi, griglie/*_v1.png) non piaceva all'utente: "sono del
     colore simile agli oggetti, inoltre non sembrano affatto mattoni, anche quando vengono rotti, si vede troppo «sotto»".
     - muro intero: la trama (8 file × 4 mattoni, file sfalsate) ripetuta a quadrati di 2 caselle (slabSize 200): ogni casella è larga
       2 mattoni e alta 4 file, i bordi delle caselle cadono sulla malta (in orizzontale) e sul giunto o a metà mattone (in verticale,
       come la testa di un muro vero); bordi dritti (jag 0);
     - muro crepato: un quadrato di muro con un buco al centro (crepa1–8), da cui si vede il pezzo; niente trama sotto (glassOp 0);
     - quando si rompe: nuvola di polvere (pezzi 8 e 12) e cocci che schizzano girando e ricadono (gli altri 10 pezzi). */
  const crust = {
    kind: 'bush', slab: q(`${BASE}muro/fitto.webp`), slabSize: 200, slabOff: [-.2, .1],   /* dove cade la malta nel disegno: tools/muro.py */
    crack: k => q(`${BASE}muro/crepa${k}.webp`), cracks: 8, crackInset: 0,
    frag: k => q(`${BASE}muro/pezzo${k}.webp`), frags: 12, fragUse: [1, 2, 3, 4, 5, 6, 7, 9, 10, 11], dust: [8, 12],
    drops: true, fragSpin: true, fragSize: [.2, .34], fragFx: 'coccio', landBits: false,
    glassOp: 0, rimOp: 0, glassRim: true, crackOp: 1, rim: '#2a3848', jag: 0, glassScale: .7,   /* il pezzo nella casella crepata è più piccolo, così si vede tutto dal buco (largo il 57–70% della casella) */
    words: { nel: 'nel muro', dal: 'dal muro', rado: 'nel muro crepato', fitto: 'il muro intero', nonRompe: 'non si rompe', trasp: 'quello crepato' }
  };
  root.ART[3] = Object.assign({}, W1, {
    world: 3, short: 'Villaggio', badge: null, badgeEm: '🧱', worldChain: 'B', levels,
    garden: { name: 'Il villaggio di mattoni', scene: null },
    crust, background: { url: q(`${BASE}sfondo_gioco.webp`) },
    minigame: { kind: 'mattoni', title: 'Acchiappa i mattoni' }
  });
})(typeof window !== 'undefined' ? window : globalThis);
