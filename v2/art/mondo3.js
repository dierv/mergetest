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
     missione. Regola dell'utente (2/12, viste le prove con la casetta costruita a pezzi: pareti, tetto, portico): "non puoi dividermi
     le case, ogni costruzione deve essere fine a se stessa". Quindi la casetta è una missione sola (l'ultima della sua zona) e le 3
     aiuole rotonde, che stanno fra la casetta e il forno, vanno una per missione: la lavanda con la casetta, le altre due col forno. */
  const tasks = [
    ['La fornace', [['La fornace', 'Fornace costruita!'], ['Il bancale dei mattoni', 'Mattoni pronti!'], ['La tettoia del deposito', 'Deposito coperto!']]],
    ["L'orto", [['I bordi delle aiuole', 'Aiuole bordate!'], ["Il recinto dell'orto", 'Recinto costruito!'], ["L'ingresso dell'orto", 'Ingresso pronto!']]],
    ['Il ruscello', [['Gli argini del ruscello', 'Argini costruiti!'], ['Gli argini della curva', 'Curva sistemata!'], ['Il ponticello', 'Ponticello costruito!']]],
    ['La casetta', [["L'aiuola di lavanda", 'Lavanda in fiore!'], ['Il pergolato', 'Pergolato pronto!'], ['La casetta', 'Casetta costruita!']]],
    ['Il forno del pane', [["L'aiuola delle ortensie", 'Ortensie in fiore!'], ["L'aiuola dei girasoli", 'Girasoli in fiore!'], ['Il forno a legna', 'Forno acceso!']]],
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
     dell'utente: prima la mappa FINALE, poi il "prima" fatto TOGLIENDO: qui è il paesaggio vuoto (sentieri, ruscello, alberi, rocce;
     scelta finale dell'utente dopo la prova coi cantieri: "parti dalla mappa vuota, senza fondamenta") e ogni missione fa comparire la
     sua costruzione, sempre tutta intera. Maschere, posti da toccare e fumetti: tools/giardino.py 3 (POLI3: un
     poligono per ogni cosa; nessuna costruzione è divisa; gli argini sono due tratti di muretto). */
  const scene = { prima: q(`${BASE}villaggio/villaggio_prima.webp`), dopo: q(`${BASE}villaggio/villaggio_dopo.webp`), w: 1025, h: 1535,
    masks: [...Array(24).keys()].map(k => q(`${BASE}villaggio/m${String(k + 1).padStart(2, '0')}.png`)),
    spots: [[244,1274,210,172],[584,1379,101,68],[817,1334,121,90],[584,1113,292,39],[588,1129,340,97],[589,1179,71,43],[721,918,296,74],[170,1013,164,73],[306,931,134,82],[335,611,57,37],[764,740,113,70],[189,730,183,139],[467,613,62,41],[600,609,60,38],[835,565,174,103],[557,406,235,76],[192,389,129,89],[885,386,92,74],[462,203,402,114],[344,233,134,96],[924,197,72,113],[599,154,214,36],[601,77,241,45],[616,62,140,56]], need: [[244,1205],[554,1338],[818,1298],[393,1097],[588,1085],[589,1161],[695,865],[118,974],[306,898],[335,596],[764,714],[189,672],[468,596],[600,594],[835,524],[482,375],[193,353],[886,357],[569,224],[344,194],[925,152],[601,141],[418,67],[617,39]], boxes: [[28,1096,460,1453],[477,1305,691,1453],[690,1238,945,1430],[292,1074,876,1152],[242,1026,934,1232],[512,1136,666,1228],[420,838,1024,998],[0,934,340,1092],[166,843,446,1019],[272,568,398,655],[645,668,883,816],[0,585,378,875],[399,566,536,660],[534,565,666,654],[655,457,1016,675],[316,328,798,488],[57,298,327,484],[789,310,984,463],[54,83,865,323],[210,131,484,335],[848,78,1003,317],[385,116,820,196],[354,26,849,128],[470,0,762,124]], hits: [[[244,1275,210,173]],[[554,1357,71,46],[652,1416,33,32]],[[818,1334,122,90]],[[583,1112,85,38],[393,1113,101,39],[782,1113,94,39]],[[588,1121,340,89]],[[589,1179,71,43]],[[695,880,254,36],[690,947,265,45]],[[118,998,112,58],[211,1037,124,50]],[[306,931,134,82]],[[335,612,57,38]],[[764,742,113,68]],[[189,727,183,136]],[[468,613,63,41]],[[600,610,60,39]],[[835,566,172,104]],[[725,392,67,58],[482,406,160,76]],[[193,389,130,89],[305,452,30,30]],[[886,387,93,75]],[[405,113,106,30],[780,204,86,107],[169,216,109,83],[569,251,90,66]],[[344,233,134,96]],[[925,198,73,114]],[[601,153,84,30],[442,158,57,32],[757,163,57,30]],[[418,83,58,39],[800,87,43,36]],[[617,62,141,56]]] };
  root.ART[3] = Object.assign({}, W1, {
    world: 3, short: 'Villaggio', badge: null, badgeEm: '🧱', worldChain: 'B', levels,
    garden: { name: 'Il villaggio di mattoni', scene },
    crust, background: { url: q(`${BASE}sfondo_gioco.webp`) },
    minigame: { kind: 'mattoni', title: 'Acchiappa i mattoni' }
  });
})(typeof window !== 'undefined' ? window : globalThis);
