/* Dal seme alle stelle v2 — catalogo del mondo 2: «Il borgo delle fontane» (30/11, proposta di Claude confermata dall'utente: "Va tutto
   bene"). Catena dell'acqua (C, icone già in art/mondo1/), al posto del cespuglio le bolle d'acqua; Home = il borgo che torna vivo.
   Ricette dei tabelloni uguali al mondo 1 (stessi gradini, stessa durata: tools/livelli.py); missioni 3 × G−2, 2 × G−1, 1 × G.
   Disegni dell'utente arrivati il 30/11 sera (originali in mondo2/griglie/): bolle (mondo2/bolle/), borgo prima/dopo con le 24 maschere
   (mondo2/borgo/, tools/giardino.py 2), sfondo del tabellone, minigioco (mondo2/minigioco/, tools/minigioco.py 2). Icona tonda (medaglione con la fontana) arrivata l'1/12: griglie/mondo2.png → art/ui/mondo2.webp. */
(function (root) {
  'use strict';
  const W1 = root.ART[1];
  const me = root.document && root.document.currentScript;
  const V = me ? (new URL(me.src).searchParams.get('v') || '') : '';
  const BASE = me ? new URL('mondo2/', me.src).href : 'art/mondo2/';
  const q = u => u + (V ? '?v=' + V : '');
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
  /* Bolle d'acqua al posto del cespuglio: bolle fitte (lastra), bolle rade dai bordi (caselle trasparenti), gocce che volano,
     schiuma lungo il bordo delle fitte. Quando si rompono: solo goccioline ("come se siano piume" no, 30/11). */
  const crust = {
    kind: 'bush', slab: q(`${BASE}bolle/fitto.webp`),
    crack: k => q(`${BASE}bolle/rade${k}.webp`), cracks: 8, crackInset: 0,
    frag: k => q(`${BASE}bolle/goccia${k}.webp`), frags: 12, fragUse: [1, 8], drops: true,   /* solo le gocce (la 1 e la 8), che cadono dritte */
    clump: k => q(`${BASE}bolle/schiuma${k}.webp`), clumps: 8, clumpShade: 'rgba(0,40,90,.3)',
    glassOp: .16, rimOp: .05, crackOp: 1, rim: '#0b4f8a', jag: 6,
    words: { nel: 'nelle bolle', dal: 'dalle bolle', rado: 'nelle bolle rade', fitto: 'le bolle fitte', nonRompe: 'non si rompono', trasp: 'quelle trasparenti' }
  };
  /* Il borgo (1024×1536): "prima" secco, "dopo" con l'acqua (V2 dell'utente, 30/11 sera: meno fiori, fatto modificando il prima; la V1
     è in griglie/borgo_dopo_v1.png). Ogni missione scopre i suoi oggetti e il pezzo di borgo più vicino (tools/giardino.py 2, OGGETTI2);
     hits = gli oggetti da toccare. */
  const scene = { prima: q(`${BASE}borgo/borgo_prima.webp`), dopo: q(`${BASE}borgo/borgo_dopo.webp`), w: 1024, h: 1536,
    masks: [...Array(24).keys()].map(k => q(`${BASE}borgo/m${String(k + 1).padStart(2, '0')}.png`)),
    spots: [[442,1252,338,112],[825,1260,62,70],[548,1255,115,48],[758,1003,75,32],[640,1086,220,86],[378,1055,95,45],[340,884,190,99],[550,868,47,43],[402,875,82,48],[722,671,232,43],[720,765,147,51],[700,708,42,45],[147,676,97,78],[502,560,113,42],[285,535,75,62],[691,362,251,62],[700,398,172,43],[700,410,90,42],[338,252,82,32],[465,235,33,35],[172,200,48,60],[775,211,120,33],[649,122,215,35],[635,85,80,75]], need: [[212,1197],[825,1232],[548,1235],[758,990],[742,1044],[378,1037],[215,830],[550,850],[402,855],[540,684],[605,736],[700,690],[190,617],[451,560],[285,510],[470,336],[560,380],[700,393],[338,239],[465,221],[172,176],[715,217],[472,108],[635,55]], boxes: [[0,1000,866,1534],[692,1104,1022,1534],[352,1166,734,1534],[600,844,1022,1058],[344,922,1022,1242],[164,938,490,1178],[0,692,600,1058],[464,752,724,984],[276,686,516,986],[358,502,1022,830],[502,666,1022,948],[602,562,800,882],[0,418,356,894],[336,452,730,728],[0,350,434,730],[326,202,1022,550],[480,252,922,562],[578,282,822,570],[192,86,452,404],[384,154,600,310],[0,0,334,450],[556,82,1022,330],[274,0,1022,206],[472,0,804,246]], hits: [[[212,1235,108,95],[725,1328,55,24],[255,1345,55,20]],[[825,1260,62,70]],[[548,1255,115,48]],[[758,1003,75,32]],[[512,1040,73,40],[742,1060,118,40],[610,1137,190,36]],[[378,1055,95,45]],[[215,860,65,75],[470,960,60,24]],[[550,868,47,43]],[[402,875,82,48]],[[902,658,52,30],[785,660,45,25],[540,693,50,22]],[[605,752,32,38],[835,782,32,35]],[[700,708,42,45]],[[190,630,55,32],[110,700,60,55]],[[562,548,53,30],[451,572,62,30]],[[285,535,75,62]],[[470,360,30,60],[915,365,28,60]],[[560,397,32,42],[840,398,32,43]],[[700,410,90,42]],[[338,252,82,32]],[[465,235,33,35]],[[172,200,48,60]],[[850,200,45,22],[715,225,60,20]],[[472,122,38,35],[827,122,38,35]],[[635,85,80,75]]] };
  /* "Scoppia le bolle": 6 bolle (azzurra, verde acqua, rosa, gialla, viola, arancione) e i loro scoppi, la medusa (guarda a destra),
     il riccio, il secchio del premio. */
  const MGD = `${BASE}minigioco/`;
  const minigame = { kind: 'bolle', title: 'Scoppia le bolle', items: [...Array(6).keys()].map(k => ({ whole: q(`${MGD}bolla${k + 1}.webp`), pop: q(`${MGD}scoppio${k + 1}.webp`) })),
    bad1: q(`${MGD}medusa.webp`), bad1Dir: 1, bad2: q(`${MGD}riccio.webp`), prize: q(`${MGD}secchio.webp`), bg: q(`${MGD}sfondo.webp`) };
  root.ART[2] = Object.assign({}, W1, {
    world: 2, short: 'Borgo', badge: 'mondo2', badgeEm: '⛲', worldChain: 'C', levels,
    garden: { name: 'Il borgo delle fontane', scene },
    crust, background: { url: q(`${BASE}sfondo_gioco.webp`) },
    minigame
  });
})(typeof window !== 'undefined' ? window : globalThis);
