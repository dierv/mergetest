/* Dal seme alle stelle v2 — catalogo del mondo 2: «Il borgo delle fontane» (30/11, proposta di Claude confermata dall'utente: "Va tutto
   bene"). Catena dell'acqua (C, icone già in art/mondo1/), al posto del cespuglio le bolle d'acqua; Home = il borgo che torna vivo.
   Ricette dei tabelloni uguali al mondo 1 (stessi gradini, stessa durata: tools/livelli.py); missioni 3 × G−2, 2 × G−1, 1 × G.
   Disegni dell'utente arrivati il 30/11 sera (originali in mondo2/griglie/): bolle (mondo2/bolle/: dall'1/12 mucchi interi e bolla grande, vedi crust), borgo prima/dopo con le 24 maschere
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
  /* Bolle d'acqua al posto del cespuglio, solo disegni INTERI (1/12: le bolle fitte del 30/11 erano una trama ritagliata casella per
     casella e lasciavano "mezze bolle"; l'utente: "non hanno senso fisicamente"). Disegni nuovi dell'utente, ritagliati con
     tools/bolle.py: casella fitta = un mucchio di bolle intero (mucchio1–8), un po' più grande della casella così si accavalla ai
     vicini; casella rada = l'oggetto dentro una bolla grande intera e trasparente (bolla1–4), che scoppia col suo disegno (scoppio1–4);
     volano solo goccioline (goccia 1 e 8). Tutto in index.html: renderPiles e bushBreak. Le bolle fitte, rade e il bordo di schiuma
     del 30/11 restano solo negli originali (griglie/bolle_fitte.png, bolle_rade.png, bordo_schiuma.png). */
  const crust = {
    kind: 'bush', piles: 8, pile: k => q(`${BASE}bolle/mucchio${k}.webp`), pileSize: 116, fillSize: 52, pileShade: 'rgba(0,40,90,.24)',
    bubbles: 4, bubble: k => q(`${BASE}bolle/bolla${k}.webp`), pop: k => q(`${BASE}bolle/scoppio${k}.webp`),
    frag: k => q(`${BASE}bolle/goccia${k}.webp`), frags: 12, fragUse: [1, 8], drops: true,   /* solo le gocce (la 1 e la 8), che cadono dritte */
    words: { nel: 'nella bolla', dal: 'dalle bolle', rado: 'in una bolla', fitto: 'i mucchi di bolle', nonRompe: 'non si rompono', trasp: 'quella trasparente' }
  };
  /* Il borgo (1024×1536). Mappa nuova dell'1/12 (regola dell'utente: prima la mappa FINALE, poi il "prima" fatto TOGLIENDO acqua,
     fiori, panni, secchi; fra i 4 "prima" mandati si usa l'unico con tutte le fontane asciutte; le mappe del 30/11 sono in
     griglie/borgo_prima_v2.png, borgo_dopo_v2.png e borgo_dopo_v1.png). Cambiano solo gli oggetti delle missioni: ogni missione
     scopre il suo (tools/giardino.py 2, metodo "confronto": SEMI2, AREE2 per le foglie, TOCCHI2 per i pozzi); hits = dove si tocca. */
  const scene = { prima: q(`${BASE}borgo/borgo_prima.webp`), dopo: q(`${BASE}borgo/borgo_dopo.webp`), w: 1024, h: 1536,
    masks: [...Array(24).keys()].map(k => q(`${BASE}borgo/m${String(k + 1).padStart(2, '0')}.png`)),
    spots: [[484,1411,254,78],[162,1293,88,47],[832,1313,102,36],[687,962,103,33],[695,991,87,17],[916,1019,80,69],[289,958,161,70],[250,989,157,93],[265,927,74,56],[802,622,137,18],[791,738,160,26],[782,794,91,36],[220,667,214,192],[287,700,109,46],[124,747,27,27],[790,440,122,54],[798,458,197,27],[787,390,35,14],[99,302,71,32],[415,304,58,42],[226,285,63,47],[640,188,173,40],[643,80,187,20],[639,69,65,63]], need: [[512,1346],[117,1265],[832,1298],[687,948],[651,977],[917,992],[293,989],[366,907],[265,904],[699,610],[655,721],[782,780],[387,512],[225,663],[125,735],[703,390],[631,446],[788,379],[52,312],[377,312],[227,266],[509,156],[481,67],[639,43]], boxes: [[124,1327,980,1532],[68,1240,257,1346],[724,1271,940,1355],[578,923,796,1001],[603,974,788,1015],[830,944,1003,1095],[22,882,456,1100],[87,890,414,1089],[185,865,345,989],[659,598,946,646],[625,706,958,771],[685,752,879,837],[0,469,440,866],[172,648,397,753],[91,714,158,780],[662,380,918,501],[595,425,1002,491],[746,370,829,411],[22,264,176,341],[351,256,480,352],[157,232,296,339],[461,142,820,234],[450,54,836,107],[568,0,710,138]], hits: [[[512,1358,58,30],[677,1412,63,30],[310,1435,80,54]],[[117,1278,43,32],[213,1312,39,30]],[[832,1313,102,36]],[[687,962,103,33]],[[651,989,35,30],[749,992,34,30]],[[917,1020,81,70]],[[168,933,38,30],[414,969,37,30],[146,975,30,30],[377,987,30,30],[293,1001,51,30],[180,1004,30,30],[250,1045,150,42]],[[366,919,42,30],[144,1042,51,42]],[[265,927,74,56]],[[699,622,34,30],[804,622,35,30],[907,622,33,30]],[[655,733,30,30],[925,741,30,30]],[[782,795,91,37]],[[387,537,46,62],[343,663,91,88],[34,829,30,30],[252,832,75,30]],[[225,675,47,30],[334,694,62,30]],[[75,690,48,62],[125,747,30,30]],[[703,402,35,30],[874,404,39,30],[795,477,51,30]],[[615,410,36,50],[960,415,36,50],[631,458,30,30],[967,458,30,30]],[[788,391,36,30]],[[124,290,46,30],[52,324,30,30]],[[435,235,36,50],[345,275,36,50],[456,284,30,30],[377,324,30,30]],[[202,261,30,30],[227,286,64,48]],[[509,168,42,30],[769,172,45,30],[646,204,44,30]],[[481,79,30,30],[805,84,30,30]],[[639,69,65,63]]] };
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
