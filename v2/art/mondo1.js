/* Dal seme alle stelle v2 — catalogo del mondo 1.
   Icone generate con ChatGPT (griglie originali in art/mondo1/griglie/), ritagliate con v2/tools/taglia_griglia.py
   e salvate in art/mondo1/<catena><gradino>.webp (512×512, sfondo trasparente).
   Uso: ART[1].url('A', 2) → indirizzo dell'immagine del Germoglio. */
(function (root) {
  'use strict';

  /* Catene (28/11/2026): A e B nella versione "continua", C nella prima versione, nell'ordine della griglia; D dal 3/12. */
  const CHAINS = [
    { id: 'A', name: 'Piante', tint: '#4caf3a', items: ['Seme', 'Germoglio', 'Piantina', 'Fiore', 'Pianta fiorita', 'Cespuglietto fiorito', 'Cespuglio fiorito', 'Alberello in fiore', 'Albero in fiore', 'Grande albero in fiore', 'Casetta sull\'albero', 'Albero delle stelle'] },
    { id: 'B', name: 'Mattoni', tint: '#e2683a', items: ['Argilla', 'Mattone', 'Due mattoni', 'Pila di mattoni', 'Muretto', 'Muretto con pilastri', 'Arco di mattoni', 'Arco con lanterne', 'Arco con cancelletto di legno', 'Portale con tettoia di tegole', 'Portale con cancello di ferro', 'Cancello delle stelle'] },
    { id: 'C', name: 'Acqua', tint: '#2f8fe0', items: ['Goccia', 'Bicchiere d\'acqua', 'Bottiglia', 'Brocca', 'Secchio', 'Annaffiatoio', 'Fontanella', 'Laghetto con ninfee', 'Pozzo', 'Vasca per uccelli', 'Fontana', 'Fontana delle stelle'] },
    /* catena del legno, mondo 4 (3/12: tema e oggetti proposti da Claude, l'utente: "A mondo 4"; icone dell'utente, griglie/D.png) */
    { id: 'D', name: 'Legno', tint: '#c98a3c', items: ['Rametto', 'Asse', 'Due assi', 'Pila di assi', 'Cassetta', 'Barile', 'Barchetta', 'Barca a remi', 'Barca a vela', 'Peschereccio', 'Veliero', 'Veliero delle stelle'] }
  ];

  /* Il numero di versione nell'indirizzo evita che la cache del gioco di oggi tenga immagini vecchie. */
  const me = root.document && root.document.currentScript;
  const V = me ? (new URL(me.src).searchParams.get('v') || '') : '';
  const BASE = me ? new URL('mondo1/', me.src).href : 'art/mondo1/';

  const chain = id => CHAINS.find(c => c.id === id);
  const drawn = (id, grade) => !!chain(id) && grade >= 1 && grade <= 12;
  const url = (id, grade) => drawn(id, grade) ? `${BASE}${id}${grade}.webp${V ? '?v=' + V : ''}` : null;
  const name = (id, grade) => { const c = chain(id); return c ? c.items[grade - 1] : undefined; };

  /* Generatore del mondo 1: la Cesta del giardiniere (scelta dall'utente tra carriola, casetta e cesta). */
  const generator = { name: 'Cesta del giardiniere', url: `${BASE}generatore.webp${V ? '?v=' + V : ''}` };

  /* Tessere-ostacolo del mondo 1 (verde con stella e germoglio): coprente e trasparente ("vetro", il pezzo sotto si vede). */
  const tiles = { piena: `${BASE}tessera.webp${V ? '?v=' + V : ''}`, vetro: `${BASE}tessera_vetro.webp${V ? '?v=' + V : ''}` };

  /* Mondo 1 (29/11 sera, decisioni dell'utente: "come Merge Smith", una catena sola, "primo mondo piante, partendo dal seme";
     tabellone 5×6). levels = i tabelloni (nel gioco non si dice più "livello"): tabellone N, obiettivo il gradino G = 4 + N (Pianta
     fiorita … Albero delle stelle). Creato l'obiettivo si passa da soli al tabellone dopo con tutti i pezzi liberi ("i tabelloni e gli
     oggetti vanno avanti in autonomia, sarà il giocatore a decidere quando completare il giardino").
     cover = caselle del cespuglio (dal 50% al 75% del tabellone: "deve essere coperta almeno al 50/75%"), le più lontane dalla cesta;
     hidden = [gradino, quanti]. In fondo 1 solo pezzo del gradino G − 1, così l'obiettivo si fa con l'ultimo oggetto nascosto; gli altri
     mescolati a caso col seme del tabellone (29/11 notte, l'utente: "è fatto a step uniformi invece che avere sotto oggetti casuali") e,
     fino al 30/11, dal 3º tabellone da G − 6 a G − 3 senza semi, perché il cespuglio "si apra più piano" (tabelloni 1 e 2: semi e
     germogli); dall'1/12 più bassi, vedi sotto.
     area e tasks = la zona del giardino con lo stesso numero e le sue 3 missioni (scelte 1.b e 3.a; proposta di Claude: 3 pezzi del
     gradino G−2, 2 del G−1, 1 del G; g = gradino, n = quanti, t = nome, ok = scritta), fatte quando il giocatore vuole, zona dopo zona.
     Dall'1/12 sera vale la regola dell'utente: "(tutto quello coperto dal tabellone) × 2 = penultimo oggetto (circa)" ("il tabellone
     deve aiutarti ma non togliere l'uso delle energie"): tutto il cespuglio di un tabellone, tolti i pezzi dove ci sono i forzieri, vale
     circa metà del pezzo G − 1, cioè 2^(G−3) semi (4, 8, 16, 32, 64, 128, 256, 512; nei tabelloni 1 e 2 di più, perché il cespuglio copre
     almeno metà tabellone anche con soli semi). Non c'è più il pezzo G − 1 in fondo: l'altro G − 1 arriva dal tabellone prima, e così chi
     giocava solo i tabelloni li passava senza cariche. Pezzi sempre mescolati, su 2–4 gradini che salgono coi tabelloni (il più alto:
     2, 1, 2, 3, 4, 5, 6, 7); dal pulsante 8:4:2:1.
     Dall'1/12 sera (2) le missioni si chiudono da sole (consegna automatica: i pezzi che servono alla zona volano nella missione
     appena creati, e l'obiettivo del tabellone è l'ultima missione della zona): giardino e tabelloni vanno insieme.
     Tarati con il simulatore (v2/tools/livelli.py): 28, 74, 121, 237, 378, 748, 1.201, 2.352 tocchi per tabellone, ~5.140 a mondo; in
     giorni (tools/durata.py) 15 con una visita al giorno, 9 con due, 6 giocando spesso (a fine tabellone il cespuglio rimasto si toglie e i suoi pezzi passano al tabellone dopo). Nel cespuglio 2 forzieri (tabelloni 1-4) o 3 (5-8) al posto
     di un pezzo: premio 15 + 10 × tabellone monete e 3 + 2 × tabellone cariche, ~256 cariche in tutto il mondo. */
  const worldChain = 'A';
  const T = (g, n, t, ok) => ({ g, n, t, ok });
  const levels = [
    { cover: 15, hidden: [[1, 12], [2, 3]], area: "L'ingresso",
      tasks: [T(3, 3, 'Le piantine nelle cassette', 'Piantine piantate!'), T(4, 2, 'Fiori al cancelletto', 'Cancelletto fiorito!'), T(5, 1, "L'aiuola dell'ingresso", 'Aiuola fiorita!')] },
    { cover: 16, hidden: [[1, 16]], area: 'Il vialetto',
      tasks: [T(4, 3, 'Vasi lungo il vialetto', 'Vasi fioriti!'), T(5, 2, 'Piante alla panchina', 'Panchina fiorita!'), T(6, 1, 'La siepe bassa', 'Siepe piantata!')] },
    { cover: 17, hidden: [[1, 15], [2, 2]], area: 'Le aiuole',
      tasks: [T(5, 3, 'Le aiuole piccole', 'Aiuole piene!'), T(6, 2, 'Il bordo delle aiuole', 'Bordo fiorito!'), T(7, 1, "L'aiuola grande", 'Aiuola grande fiorita!')] },
    { cover: 18, hidden: [[1, 6], [2, 8], [3, 4]], area: 'Il prato',
      tasks: [T(6, 3, 'Intorno al prato', 'Prato fiorito!'), T(7, 2, 'Cespugli al dondolo', 'Dondolo fiorito!'), T(8, 1, "L'alberello del prato", 'Alberello piantato!')] },
    { cover: 19, hidden: [[1, 3], [2, 6], [3, 6], [4, 4]], area: 'Il frutteto',
      tasks: [T(7, 3, 'La siepe del frutteto', 'Siepe piantata!'), T(8, 2, 'Il filare di alberelli', 'Filare piantato!'), T(9, 1, "L'albero in fiore", 'Albero piantato!')] },
    { cover: 20, hidden: [[2, 4], [3, 6], [4, 6], [5, 4]], area: 'Lo stagno',
      tasks: [T(8, 3, 'Alberelli sulla riva', 'Riva fiorita!'), T(9, 2, 'Alberi al ponticello', 'Ponticello in fiore!'), T(10, 1, 'Il grande albero dello stagno', 'Il grande albero è cresciuto!')] },
    { cover: 21, hidden: [[3, 5], [4, 6], [5, 6], [6, 4]], area: 'La casetta',
      tasks: [T(9, 3, 'Il viale in fiore', 'Viale fiorito!'), T(10, 2, "Grandi alberi per l'ombra", 'Che bella ombra!'), T(11, 1, "La casetta sull'albero", 'Casetta costruita!')] },
    { cover: 22, hidden: [[4, 6], [5, 6], [6, 6], [7, 4]], area: 'La radura delle stelle',
      tasks: [T(10, 3, 'I grandi alberi della radura', 'Radura piena di alberi!'), T(11, 2, 'Casette per gli amici del bosco', 'Casette costruite!'), T(12, 1, "L'albero delle stelle", "L'albero delle stelle brilla!")] }
  ];
  /* Il giardino delle stelle (29/11 sera: "un solo giardino… tutte in unica immagine"): 8 zone, una per livello, ognuna con le sue
     3 missioni. scene = il disegno unico dell'utente (ChatGPT, 1024×1536; originali griglie/stelle_prima.png e stelle_dopo.png).
     Mappa nuova dell'1/12 ("c'erano errori grossolani"; regola dell'utente: prima la mappa FINALE, poi il "prima" fatto TOGLIENDO
     fiori e alberi; la mappa del 29/11 è in griglie/stelle_prima_v1.png e stelle_dopo_v1.png): missione c del livello L = posto
     k = (L − 1) × 3 + c. masks = la parte del "dopo" che ogni missione
     scopre, boxes = il suo riquadro (per la nuvoletta), spots = [x, y, rx, ry] dei suoi oggetti insieme (dove va lo sguardo),
     hits = un [x, y, rx, ry] per oggetto (dove si tocca), need = dove sta il fumetto. Tutto fatto con v2/tools/giardino.py.
     Le scene dell'ingresso fatte prima (zone/) non si usano più. */
  const vq = u => u + (V ? '?v=' + V : '');
  const garden = {
    name: 'Il giardino delle stelle',
    scene: { prima: vq(`${BASE}giardino/stelle_prima.webp`), dopo: vq(`${BASE}giardino/stelle_dopo.webp`), w: 1024, h: 1536,
      masks: [...Array(24).keys()].map(k => vq(`${BASE}giardino/m${String(k + 1).padStart(2, '0')}.png`)),
      spots: [[642,1159,191,47],[444,1413,438,78],[169,1279,87,61],[443,964,101,48],[850,967,166,82],[184,1079,153,79],[303,852,201,121],[65,859,38,69],[317,880,87,47],[660,600,296,130],[871,710,146,72],[634,669,73,81],[315,555,132,34],[308,457,79,34],[137,500,80,69],[478,382,28,29],[681,333,148,93],[894,286,98,80],[405,222,123,76],[117,325,75,64],[392,123,69,80],[566,50,150,44],[750,110,82,68],[566,93,78,87]],
      need: [[477,1122],[193,1419],[170,1254],[409,963],[743,925],[184,1048],[200,754],[66,832],[317,861],[722,495],[759,656],[635,637],[226,548],[263,444],[138,472],[479,370],[583,346],[895,254],[405,192],[118,300],[393,85],[466,32],[750,83],[567,54]],
      boxes: [[445,1106,839,1212],[0,1329,889,1497],[76,1212,263,1346],[336,910,550,1019],[678,879,1023,1056],[25,994,343,1165],[96,725,511,979],[21,784,110,935],[224,827,410,934],[358,464,962,736],[719,632,1023,789],[555,582,714,757],[180,515,454,596],[223,417,393,497],[51,425,224,575],[444,347,513,417],[527,234,832,432],[790,200,999,372],[276,140,534,305],[36,255,199,396],[317,37,468,205],[410,0,723,99],[662,36,838,185],[482,0,650,183]],
      hits: [[[477,1134,30,30],[632,1158,30,30],[804,1180,30,30]],[[44,1389,38,54],[814,1438,70,53],[193,1439,63,49]],[[170,1279,88,61]],[[518,942,30,30],[409,978,67,36]],[[743,953,59,68],[980,1012,37,39]],[[184,1080,153,80]],[[200,770,53,39],[456,803,49,32],[143,940,41,33]],[[66,860,39,70]],[[317,881,87,48]],[[821,505,30,35],[722,507,30,30],[930,507,30,31],[414,693,50,37]],[[759,669,34,31],[982,752,35,31]],[[635,670,74,82]],[[411,553,38,32],[320,557,38,34],[226,560,42,30]],[[354,454,33,31],[263,458,34,34]],[[138,500,81,69]],[[479,382,30,30]],[[783,306,48,46],[583,369,50,57]],[[895,286,99,80]],[[405,223,123,77]],[[118,326,76,65]],[[393,113,70,70]],[[466,50,50,44],[661,50,56,44]],[[750,111,82,69]],[[567,86,79,80]]] }
  };

  /* Minigioco "Taglia la frutta" (disegni dell'utente con ChatGPT, 29/11 notte; originali griglie/minigioco_*.png, ritagliati con
     v2/tools/minigioco.py): frutti nell'ordine pesca, mela, pera, arancia, limone, ciliegie, kiwi, fragola; whole = intero, half = metà. */
  const MGD = `${BASE}minigioco/`;
  const minigame = { kind: 'frutta', title: 'Taglia la frutta', fruits: [...Array(8).keys()].map(k => ({ whole: vq(`${MGD}frutto${k + 1}.webp`), half: vq(`${MGD}meta${k + 1}.webp`) })),
    wasp: vq(`${MGD}vespa.webp`), basket: vq(`${MGD}cesto.webp`), bg: vq(`${MGD}sfondo.webp`) };
  /* Sfondo della schermata di gioco (disegno dell'utente, 1024×1536): prato calmo al centro, decorazioni ai bordi. */
  const background = { url: `${BASE}sfondo_gioco.webp${V ? '?v=' + V : ''}` };

  /* Crosta di roccia (disegni dell'utente, 29/11) al posto delle tessere: una lastra unica, 8 crepe per le caselle trasparenti, 12 frammenti per quando si rompe. */
  /* Ostacolo sopra le caselle: nel mondo 1 un cespuglio gigante (29/11, idea dell'utente; disegni in cespuglio/, originali
     griglie/cespuglio_*.png). La roccia (roccia/) resta pronta per un altro mondo. */
  const q = u => u + (V ? '?v=' + V : '');
  const rock = {
    kind: 'rock', slab: q(`${BASE}roccia/lastra.webp`),
    crack: k => q(`${BASE}roccia/crepa${k}.webp`), cracks: 8, crackInset: 6,
    frag: k => q(`${BASE}roccia/frammento${k}.webp`), frags: 12,
    glassOp: .2, rimOp: .06, crackOp: .45, rim: '#174f25', jag: 10
  };
  const crust = {
    kind: 'bush', slab: q(`${BASE}cespuglio/fitto.webp`),
    crack: k => q(`${BASE}cespuglio/rametti${k}.webp`), cracks: 8, crackInset: 0,     /* cespuglio diradato: rametti dai bordi, centro libero */
    frag: k => q(`${BASE}cespuglio/foglia${k}.webp`), frags: 12,                       /* foglie che volano e quelle che restano sul pezzo */
    clump: k => q(`${BASE}cespuglio/ciuffo${k}.webp`), clumps: 8,                      /* ciuffi lungo il bordo del cespuglio fitto */
    glassOp: .16, rimOp: .05, crackOp: 1, rim: '#0d4a0c', jag: 6
  };

  root.ART = root.ART || {};
  root.ART[1] = { world: 1, short: 'Giardino', badge: 'mondo1', badgeEm: '🌷', title: 'Dal seme alle stelle', chains: CHAINS, url, drawn, name, generator, tiles, crust, rock, garden, levels, worldChain, background, minigame };
})(typeof window !== 'undefined' ? window : globalThis);
