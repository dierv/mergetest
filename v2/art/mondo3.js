/* Dal seme alle stelle v2 — catalogo del mondo 3: «Il villaggio di mattoni» (30/11, proposta di Claude; l'utente ha chiesto i prompt e
   scelto il minigioco «Acchiappa i mattoni»). Catena dei mattoni (B, icone già in art/mondo1/), al posto del cespuglio un muro di
   mattoni; Home = il villaggio da costruire (idee dell'utente: "posso costruire un ponte usando due muretti, oppure una casetta usando
   due portoni"). Ricette uguali al mondo 1; missioni 3 × G−2, 2 × G−1, 1 × G. Disegni dell'utente arrivati il 2/12: muro e sfondo del
   tabellone (vedi crust), mappa della Home prima/dopo con le 24 maschere (vedi scene; rifatta il 2/12 sera). Mancano ancora: icona tonda, minigioco. */
(function (root) {
  'use strict';
  const W1 = root.ART[1];
  const me = root.document && root.document.currentScript;
  const V = me ? (new URL(me.src).searchParams.get('v') || '') : '';
  const BASE = me ? new URL('mondo3/', me.src).href : 'art/mondo3/';
  const q = u => u + (V ? '?v=' + V : '');
  const MGD = `${BASE}minigioco/`;
  const T = (g, n, t, ok) => ({ g, n, t, ok });
  /* Missioni della mappa nuova (2/12 sera; tabella di Claude, l'utente: "VA BENE"): una costruzione di mattoni per missione, sempre
     intera ("ogni costruzione deve essere fine a se stessa"); in ogni sezione la terza è la principale e la più grande. Niente orto,
     steccati o cose non di mattoni ("non fai il campo o lo steccato di legno con i mattoni!"); niente pozzi né fontane (mondo dell'acqua). */
  const tasks = [
    ['La fornace', [['Il bancale dei mattoni', 'Mattoni pronti!'], ['Il deposito', 'Deposito coperto!'], ['La fornace', 'Fornace accesa!']]],
    ['La fattoria', [['Il pollaio', 'Pollaio pronto!'], ['La colombaia', 'Colombaia costruita!'], ['Il fienile', 'Fienile costruito!']]],
    ['Il ruscello', [['La panchina', 'Panchina pronta!'], ['Il ponticello', 'Ponticello costruito!'], ['Il mulino ad acqua', 'Il mulino gira!']]],
    ['La casetta', [['Il barbecue', 'Barbecue acceso!'], ['Il capanno degli attrezzi', 'Capanno pronto!'], ['La casetta', 'Casetta costruita!']]],
    ['Il forno del pane', [['Il banco del pane', 'Banco pronto!'], ['Il granaio', 'Granaio pieno!'], ['Il forno a legna', 'Forno acceso!']]],
    ['Il mercato', [['La bottega', 'Bottega aperta!'], ['I portici', 'Portici costruiti!'], ['La loggia del mercato', 'Mercato aperto!']]],
    ['Le mura', [['La garitta', 'Garitta pronta!'], ['La casa del sindaco', 'Casa del sindaco pronta!'], ['La torre', 'Torre finita!']]],
    ['La porta delle stelle', [['La lanterna delle stelle', 'Lanterna accesa!'], ["L'osservatorio", 'Osservatorio pronto!'], ['Il Cancello delle stelle', 'Il Cancello delle stelle brilla!']]]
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
  /* Il villaggio (1024×1536; disegni dell'utente, 2/12 sera; originali in mondo3/griglie/villaggio_prima.png e villaggio_dopo.png).
     Rifatto da capo col metodo del Giardino (regola dell'utente: prima la mappa FINALE, poi il "prima" fatto TOGLIENDO): la mappa
     finale ha le 24 costruzioni staccate, il "prima" è lo stesso disegno col prato al loro posto (niente fondamenta). Maschere, posti
     da toccare e fumetti: tools/giardino.py 3 (POLI3: un poligono per costruzione). La mappa di prima (orto, mura, case divise) è in
     griglie/villaggio_*_v2.png. */
  /* missione fatta: il nuvolone come negli altri mondi (3/12, l'utente: "non mi piace la caduta dall'alto degli edifici… torna alla stessa
     animazione degli altri mondi con il nuvolone che copre l'immagine, così è tutto uguale e i microdifetti dei ritagli vengono nascosti") */
  const scene = { prima: q(`${BASE}villaggio/villaggio_prima.webp`), dopo: q(`${BASE}villaggio/villaggio_dopo.webp`), w: 1024, h: 1536,
    masks: [...Array(24).keys()].map(k => q(`${BASE}villaggio/m${String(k + 1).padStart(2, '0')}.png`)),
    spots: [[161,1421,82,49],[397,1382,168,100],[751,1365,153,138],[236,1176,84,68],[427,1145,54,101],[679,1177,175,88],[151,1014,79,50],[422,989,140,87],[797,1011,115,84],[191,829,67,79],[424,835,118,69],[771,825,157,106],[232,659,90,70],[455,653,100,84],[749,637,169,85],[195,495,118,69],[449,491,160,63],[782,476,158,110],[240,329,47,68],[424,307,130,90],[674,324,66,87],[211,148,42,75],[364,130,88,88],[686,105,181,105]], need: [[161,1401],[397,1342],[752,1309],[236,1149],[427,1105],[680,1142],[152,994],[422,954],[797,969],[192,797],[425,807],[771,782],[232,631],[456,618],[750,603],[191,468],[449,466],[782,432],[241,302],[425,271],[675,289],[211,118],[365,95],[686,63]], boxes: [[79,1372,243,1470],[229,1282,565,1482],[598,1227,905,1503],[152,1108,320,1245],[373,1044,481,1247],[504,1089,855,1266],[72,964,231,1064],[282,902,562,1076],[682,927,912,1095],[124,750,259,908],[306,766,543,904],[614,719,928,931],[142,589,322,730],[355,569,556,738],[580,552,919,722],[77,426,314,565],[289,428,609,555],[624,366,940,586],[193,261,288,398],[294,217,555,398],[608,237,741,411],[169,73,253,224],[276,42,453,219],[505,0,867,210]], hits: [[[161,1421,82,49]],[[397,1382,168,100]],[[752,1365,154,138]],[[236,1177,84,69]],[[427,1146,54,102]],[[680,1178,176,89]],[[152,1014,80,50]],[[422,989,140,87]],[[797,997,115,70]],[[192,829,68,79]],[[425,835,119,69]],[[771,825,157,106]],[[232,660,90,71]],[[456,651,101,82]],[[750,637,170,85]],[[191,496,114,70]],[[449,492,160,64]],[[782,476,158,110]],[[241,330,48,69]],[[425,308,131,91]],[[675,324,67,87]],[[211,149,42,76]],[[365,131,89,89]],[[686,105,181,105]]] };
  root.ART[3] = Object.assign({}, W1, {
    world: 3, short: 'Villaggio', badge: 'mondo3', badgeEm: '🧱', worldChain: 'B', levels,
    garden: { name: 'Il villaggio di mattoni', scene },
    crust, background: { url: q(`${BASE}sfondo_gioco.webp`) },
    /* minigioco (3/12, disegni dell'utente ritagliati con tools/minigioco.py 3): 6 mattoni, il mattone rovente (senza fiamme: le anima il
       gioco, fire; l'utente: "il fuoco fermo fa schifo"), il vaso, la carriola vuota (si muove) e piena (premio), la polvere quando un
       mattone cade nella carriola, i cocci quando ci cade il vaso */
    minigame: { kind: 'mattoni', title: 'Acchiappa i mattoni', items: [...Array(6).keys()].map(k => ({ whole: q(`${MGD}mattone${k + 1}.webp`) })),
      bad1: q(`${MGD}rovente.webp`), bad2: q(`${MGD}vaso.webp`), cart: q(`${MGD}carriola.webp`), prize: q(`${MGD}carriola_piena.webp`),
      dust: q(`${MGD}polvere.webp`), shards: q(`${MGD}cocci.webp`), bg: q(`${MGD}sfondo.webp`), fire: true },
    /* suoni del Villaggio al posto di quelli del Giardino (3/12, l'utente: "il suono del muro che si rompe… anche i suoni del minigioco
       (mattone che cade, vaso che si rompe, mattone infuocato)"; in suoni.js, 3 versioni da scegliere in suoni.html) */
    sounds: { cespuglio: 'muro', taglio: 'mattone', cesoie: 'vaso', vespa: 'rovente' }
  });
})(typeof window !== 'undefined' ? window : globalThis);
