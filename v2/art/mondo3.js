/* Dal seme alle stelle v2 — catalogo del mondo 3: «Il villaggio di mattoni» (30/11, proposta di Claude; l'utente ha chiesto i prompt e
   scelto il minigioco «Acchiappa i mattoni»). Catena dei mattoni (B, icone già in art/mondo1/), al posto del cespuglio un muro di
   mattoni; Home = il villaggio da costruire (idee dell'utente: "posso costruire un ponte usando due muretti, oppure una casetta usando
   due portoni"). Ricette uguali al mondo 1; missioni 3 × G−2, 2 × G−1, 1 × G. Disegni dell'utente arrivati il 2/12: muro e sfondo del
   tabellone (vedi crust), mappa della Home prima/dopo con le 24 maschere (vedi scene). Mancano ancora: icona tonda, minigioco. */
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
  /* Il villaggio (1025×1535; disegni dell'utente, 2/12; originali in mondo3/griglie/villaggio_prima.png e villaggio_dopo.png). Regola
     dell'utente: prima la mappa FINALE, poi il "prima": qui è il paesaggio coi cantieri (fondamenta, paletti e corda al posto di ogni
     costruzione; la prima prova col prato vuoto non gli piaceva) e ogni missione fa comparire la sua costruzione al posto del cantiere. Maschere, posti da toccare e fumetti: tools/giardino.py 3 (POLI3: un
     poligono per ogni cosa; la casetta è divisa in pareti, tetto e portico; gli argini in due tratti). */
  const scene = { prima: q(`${BASE}villaggio/villaggio_prima.webp`), dopo: q(`${BASE}villaggio/villaggio_dopo.webp`), w: 1025, h: 1535,
    masks: [...Array(24).keys()].map(k => q(`${BASE}villaggio/m${String(k + 1).padStart(2, '0')}.png`)),
    spots: [[243,1276,213,171],[588,1379,104,68],[816,1333,123,89],[584,1113,292,39],[588,1127,340,95],[589,1179,71,43],[690,918,265,79],[170,1016,164,76],[306,931,134,82],[136,750,124,110],[152,649,138,68],[312,752,62,83],[466,613,185,43],[764,759,114,85],[835,566,172,104],[557,405,235,75],[192,389,129,89],[885,386,92,74],[462,203,402,114],[344,233,134,96],[926,197,74,113],[599,154,214,36],[601,77,241,45],[616,62,140,56]], need: [[256,1208],[555,1338],[816,1298],[393,1097],[588,1085],[589,1161],[694,866],[118,973],[306,898],[137,711],[153,622],[312,718],[337,598],[764,714],[835,524],[482,375],[193,353],[886,357],[571,224],[344,194],[927,152],[600,136],[418,67],[617,39]], boxes: [[24,1099,462,1454],[478,1305,697,1453],[687,1238,945,1429],[292,1074,876,1152],[242,1026,934,1229],[512,1136,665,1228],[421,833,962,1004],[0,934,341,1099],[166,843,446,1019],[6,634,261,866],[8,575,297,718],[247,669,380,841],[275,564,658,662],[644,668,884,851],[657,456,1013,676],[316,328,798,487],[57,299,327,484],[790,310,984,463],[54,83,865,324],[210,131,484,335],[847,78,1007,317],[385,116,819,196],[354,26,849,128],[470,0,762,124]], hits: [[[256,1277,200,172]],[[555,1357,71,46],[656,1411,37,36]],[[816,1334,123,90]],[[583,1112,85,38],[393,1113,101,39],[782,1113,94,39]],[[588,1121,340,89]],[[589,1179,71,43]],[[694,884,253,45],[691,950,266,49]],[[118,996,112,56],[206,1040,130,53]],[[306,931,134,82]],[[137,754,124,106]],[[153,650,139,69]],[[312,752,62,83]],[[596,613,56,43],[337,614,56,40],[468,616,56,40]],[[764,742,114,68]],[[835,566,172,104]],[[723,392,70,58],[482,406,160,76]],[[193,389,130,89],[304,451,30,30]],[[886,387,93,75]],[[372,113,74,30],[780,204,86,107],[169,215,109,84],[571,251,92,67]],[[344,233,134,96]],[[927,198,75,114]],[[600,149,84,31],[441,158,56,32],[758,162,57,30]],[[418,83,58,39],[800,87,43,36]],[[617,62,141,56]]] };
  root.ART[3] = Object.assign({}, W1, {
    world: 3, short: 'Villaggio', badge: null, badgeEm: '🧱', worldChain: 'B', levels,
    garden: { name: 'Il villaggio di mattoni', scene },
    crust, background: { url: q(`${BASE}sfondo_gioco.webp`) },
    minigame: { kind: 'mattoni', title: 'Acchiappa i mattoni' }
  });
})(typeof window !== 'undefined' ? window : globalThis);
