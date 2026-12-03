/* Dal seme alle stelle v2 — catalogo del mondo 4: «Il porto di legno» (3/12; tema, catena e missioni proposti da Claude, l'utente:
   "io farei tutti e 3. A mondo 4, B mondo 5, C mondo 6"). Catena del legno (D, icone in art/mondo1/), al posto del cespuglio le reti da
   pesca (come le bolle del Borgo: solo disegni interi), minigioco «Pesca i pesci» (si toccano i pesci che saltano). Tutti i disegni sono
   dell'utente, arrivati il 3/12: icone, mappa finale e «prima», reti, sfondo del tabellone, minigioco, icona tonda. Ricette uguali al
   mondo 1; missioni 3 × G−2, 2 × G−1, 1 × G. */
(function (root) {
  'use strict';
  const W1 = root.ART[1];
  const me = root.document && root.document.currentScript;
  const V = me ? (new URL(me.src).searchParams.get('v') || '') : '';
  const BASE = me ? new URL('mondo4/', me.src).href : 'art/mondo4/';
  const q = u => u + (V ? '?v=' + V : '');
  const MGD = `${BASE}minigioco/`;
  const T = (g, n, t, ok) => ({ g, n, t, ok });
  /* Missioni (tabella di Claude, l'utente: "A mondo 4"; tutte costruzioni di legno). Due cambi rispetto alla tabella proposta: nella
     prima sezione «La passerella» è diventata «La piattaforma di assi» (per non confonderla con la passerella a zig-zag della mappa) e nei
     pescatori la barchetta viene prima dello stendino (la sua prua copre un palo dello stendino: prima quella davanti, come nel Villaggio). */
  const tasks = [
    ['Il pontile', [['Le cassette del pesce', 'Cassette pronte!'], ['La piattaforma di assi', 'Piattaforma pronta!'], ['Il pontile', 'Pontile costruito!']]],
    ['Il cantiere', [['La catasta di assi', 'Assi pronte!'], ['Il banco del falegname', 'Banco pronto!'], ['Il cantiere delle barche', 'Cantiere aperto!']]],
    ['I pescatori', [['La barchetta a riva', 'Barchetta a riva!'], ['Lo stendino delle reti', 'Reti stese!'], ['La casetta dei pescatori', 'Casetta costruita!']]],
    ['Il mercato del pesce', [['Le botti', 'Botti pronte!'], ['I banchi del pesce', 'Banchi pronti!'], ['La tettoia del mercato', 'Mercato aperto!']]],
    ['La spiaggia', [['Le cabine', 'Cabine pronte!'], ['Il chiosco dei gelati', 'Gelati per tutti!'], ['La palafitta', 'Palafitta costruita!']]],
    ['La locanda', [['Le panche', 'Panche pronte!'], ['Il pergolato', 'Pergolato fiorito!'], ['La locanda del porto', 'Locanda aperta!']]],
    ['Il faro', [['La scaletta', 'Scaletta pronta!'], ['La torretta di guardia', 'Torretta pronta!'], ['Il faro di legno', 'Il faro è acceso!']]],
    ['Il porto delle stelle', [['La campana del molo', 'La campana suona!'], ['La casa del capitano', 'Casa del capitano pronta!'], ['Il Veliero delle stelle', 'Il Veliero delle stelle salpa!']]]
  ];
  const levels = W1.levels.map((r, k) => ({ cover: r.cover, hidden: r.hidden, area: tasks[k][0],
    tasks: tasks[k][1].map(([t, ok], c) => T(k + 3 + c, 3 - c, t, ok)) }));
  /* Reti da pesca al posto del cespuglio (disegni dell'utente, 3/12; originali in mondo4/griglie/reti_*.png, ritagliati con tools/reti.py).
     Come le bolle del Borgo, solo disegni interi: casella fitta = un mucchio di rete aggrovigliata (8 disegni, un po' più grande della
     casella, si accavalla ai vicini; sotto non si vede); casella rada = una rete leggera stesa sopra il pezzo (4 disegni, fra le maglie si
     vede); quando si rompe la rete leggera si strappa (il suo disegno dello strappo), il mucchio si gonfia e svanisce, e volano corde,
     nodi, galleggianti e sughero che girano e ricadono. Corda blu-verde scuro: non si confonde col legno degli oggetti. */
  const crust = {
    kind: 'bush', piles: 8, pile: k => q(`${BASE}reti/mucchio${k}.webp`), pileSize: 116, fillSize: 52, pileShade: 'rgba(0,30,40,.28)',
    bubbles: 4, bubble: k => q(`${BASE}reti/rete${k}.webp`), pop: k => q(`${BASE}reti/strappo${k}.webp`),
    bubbleOp: .55,                                                     /* la rete leggera un po' trasparente (3/12, l'utente: "è comunque troppo coprente, si vede male l'oggetto sotto") */
    frag: k => q(`${BASE}reti/pezzo${k}.webp`), frags: 12, drops: true, fragSpin: true, fragSize: [.18, .3], fragFx: 'corda', landBits: false,
    words: { nel: 'nella rete', dal: 'dalle reti', rado: 'nella rete leggera', fitto: 'i mucchi di rete', nonRompe: 'non si rompono', trasp: 'quella leggera' }
  };
  /* Il porto (1024×1536; disegni dell'utente, 3/12; originali in mondo4/griglie/porto_dopo.png e porto_prima.png). Metodo del Giardino:
     prima la mappa FINALE con le 24 costruzioni di legno staccate, poi il "prima" fatto TOGLIENDOLE con lo strumento di modifica.
     Maschere a sagoma, posti da toccare e fumetti: tools/giardino.py 4 (POLI4, FORZA4; pontile, palafitta e veliero si portano dietro gli
     anelli d'onda). Missione fatta: il nuvolone come negli altri mondi. */
  const scene = { prima: q(`${BASE}porto/porto_prima.webp`), dopo: q(`${BASE}porto/porto_dopo.webp`), w: 1024, h: 1536,
    masks: [...Array(24).keys()].map(k => q(`${BASE}porto/m${String(k + 1).padStart(2, '0')}.png`)),
    spots: [[142,1332,113,74],[303,1384,109,62],[613,1401,195,116],[486,1178,83,51],[659,1155,91,74],[876,1112,141,113],[233,1051,70,58],[120,1005,87,79],[392,1004,103,107],[535,879,63,54],[694,898,104,53],[895,891,108,79],[406,715,120,69],[603,696,78,76],[125,713,104,91],[540,550,61,57],[677,525,100,74],[871,487,135,132],[189,416,75,88],[327,399,56,98],[457,367,65,129],[566,171,71,91],[811,150,187,135],[206,133,182,126]],
    need: [[143,1302],[303,1359],[613,1355],[486,1158],[660,1125],[876,1067],[234,1028],[120,973],[392,961],[535,857],[694,876],[896,860],[407,688],[604,665],[125,677],[541,527],[677,495],[871,434],[190,380],[328,360],[457,315],[567,134],[811,96],[207,83]],
    boxes: [[29,1258,256,1406],[194,1322,412,1446],[418,1285,808,1518],[403,1127,569,1230],[568,1081,751,1229],[735,999,1017,1226],[163,993,304,1110],[33,926,207,1084],[289,897,495,1112],[472,825,598,933],[590,845,798,951],[787,812,1004,971],[286,646,527,785],[525,620,682,772],[21,622,229,805],[479,493,602,607],[577,451,777,599],[736,355,1006,619],[114,328,265,504],[271,301,384,498],[392,238,522,496],[495,80,638,262],[624,15,998,286],[24,7,389,260]],
    hits: [[[143,1332,114,74]],[[303,1384,109,62]],[[613,1402,195,117]],[[486,1179,83,52]],[[660,1155,92,74]],[[876,1113,141,114]],[[234,1052,71,59]],[[120,1005,87,79]],[[392,1005,103,108]],[[535,879,63,54]],[[694,898,104,53]],[[896,892,109,80]],[[407,716,121,70]],[[604,696,79,76]],[[125,714,104,92]],[[541,550,62,57]],[[677,525,100,74]],[[871,487,135,132]],[[190,416,76,88]],[[328,400,57,99]],[[457,367,65,129]],[[567,171,72,91]],[[811,151,187,136]],[[207,134,183,127]]] };
  root.ART[4] = Object.assign({}, W1, {
    world: 4, short: 'Porto', badge: 'mondo4', badgeEm: '⛵', worldChain: 'D', levels,
    garden: { name: 'Il porto di legno', scene },
    crust, background: { url: q(`${BASE}sfondo_gioco.webp`) },
    /* minigioco «Pesca i pesci» (3/12, l'utente: "ok, con il tocco si prendono"; disegni dell'utente ritagliati con tools/minigioco.py 4):
       6 pesci (rivolti a destra) che saltano fuori dall'acqua, il granchio (−5) e lo scarpone (−2) che saltano come loro, il secchio pieno
       (premio), lo schizzo di goccioline quando prendi un pesce o tocchi granchio e scarpone (lo spruzzo a corona non si usa: l'utente,
       3/12, "fai l'animazione delle goccioline, non della caduta in acqua"), il cerchio d'onda dove saltano e rientrano */
    minigame: { kind: 'pesci', title: 'Pesca i pesci', items: [...Array(6).keys()].map(k => ({ whole: q(`${MGD}pesce${k + 1}.webp`) })),
      bad1: q(`${MGD}granchio.webp`), bad2: q(`${MGD}scarpone.webp`), prize: q(`${MGD}secchio.webp`),
      dust: q(`${MGD}spruzzo.webp`), shards: q(`${MGD}schizzo.webp`), ring: q(`${MGD}onda.webp`), bg: q(`${MGD}sfondo.webp`) },
    /* suoni del Porto al posto di quelli del Giardino (3/12, l'utente: "si prepara i suoni"; in suoni.js, 3 versioni da scegliere in suoni.html) */
    sounds: { cespuglio: 'rete', taglio: 'pesce', vespa: 'granchio', cesoie: 'scarpone' }
  });
})(typeof window !== 'undefined' ? window : globalThis);
