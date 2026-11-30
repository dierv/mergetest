/* Dal seme alle stelle v2 — catalogo del mondo 1.
   Icone generate con ChatGPT (griglie originali in art/mondo1/griglie/), ritagliate con v2/tools/taglia_griglia.py
   e salvate in art/mondo1/<catena><gradino>.webp (512×512, sfondo trasparente).
   Uso: ART[1].url('A', 2) → indirizzo dell'immagine del Germoglio. */
(function (root) {
  'use strict';

  /* Catene del mondo 1 (28/11/2026): A e B nella versione "continua", C nella prima versione, nell'ordine della griglia. */
  const CHAINS = [
    { id: 'A', name: 'Piante', tint: '#4caf3a', items: ['Seme', 'Germoglio', 'Piantina', 'Fiore', 'Pianta fiorita', 'Cespuglietto fiorito', 'Cespuglio fiorito', 'Alberello in fiore', 'Albero in fiore', 'Grande albero in fiore', 'Casetta sull\'albero', 'Albero delle stelle'] },
    { id: 'B', name: 'Mattoni', tint: '#e2683a', items: ['Argilla', 'Mattone', 'Due mattoni', 'Pila di mattoni', 'Muretto', 'Muretto con pilastri', 'Arco di mattoni', 'Arco con lanterne', 'Arco con cancelletto di legno', 'Portale con tettoia di tegole', 'Portale con cancello di ferro', 'Cancello delle stelle'] },
    { id: 'C', name: 'Acqua', tint: '#2f8fe0', items: ['Goccia', 'Bicchiere d\'acqua', 'Bottiglia', 'Brocca', 'Secchio', 'Annaffiatoio', 'Fontanella', 'Laghetto con ninfee', 'Pozzo', 'Vasca per uccelli', 'Fontana', 'Fontana delle stelle'] }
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
     dal 3º tabellone, da G − 6 a G − 3 senza semi, perché il cespuglio "si apra più piano" (tabelloni 1 e 2: semi e germogli).
     area e tasks = la zona del giardino con lo stesso numero e le sue 3 missioni (scelte 1.b e 3.a; proposta di Claude: 3 pezzi del
     gradino G−2, 2 del G−1, 1 del G; g = gradino, n = quanti, t = nome, ok = scritta), fatte quando il giocatore vuole, zona dopo zona.
     Tarati con il simulatore (v2/tools/livelli.py), con gli oggetti a caso dalla cesta (Seme più spesso): circa 5, 33, 41, 93, 133, 295,
     293, 659 tocchi sulla cesta per i tabelloni e ~1.000 per finire il giardino dopo l'ultimo, ~2.550 in tutto (a fine tabellone il
     cespuglio rimasto si toglie e i suoi pezzi passano al tabellone dopo). Nel cespuglio 2 forzieri (tabelloni 1-4) o 3 (5-8) al posto
     di un pezzo: premio 15 + 10 × tabellone monete e 3 + 2 × tabellone cariche, ~256 cariche in tutto il mondo. */
  const worldChain = 'A';
  const T = (g, n, t, ok) => ({ g, n, t, ok });
  const levels = [
    { cover: 15, hidden: [[1, 7], [2, 7], [4, 1]], area: "L'ingresso",
      tasks: [T(3, 3, 'Pulire il vialetto', 'Vialetto pulito!'), T(4, 2, 'Fiori al cancelletto', 'Cancelletto fiorito!'), T(5, 1, "L'aiuola dell'ingresso", 'Aiuola fiorita!')] },
    { cover: 16, hidden: [[1, 8], [2, 7], [5, 1]], area: 'Il vialetto',
      tasks: [T(4, 3, 'Vasi lungo il vialetto', 'Vasi fioriti!'), T(5, 2, 'Piante alla panchina', 'Panchina fiorita!'), T(6, 1, 'La siepe bassa', 'Siepe piantata!')] },
    { cover: 17, hidden: [[2, 6], [3, 5], [4, 5], [6, 1]], area: 'Le aiuole',
      tasks: [T(5, 3, 'Le aiuole piccole', 'Aiuole piene!'), T(6, 2, 'Il bordo delle aiuole', 'Bordo fiorito!'), T(7, 1, "L'aiuola grande", 'Aiuola grande fiorita!')] },
    { cover: 18, hidden: [[2, 5], [3, 4], [4, 4], [5, 4], [7, 1]], area: 'Il prato',
      tasks: [T(6, 3, 'Intorno al prato', 'Prato fiorito!'), T(7, 2, 'Cespugli al dondolo', 'Dondolo fiorito!'), T(8, 1, "L'alberello del prato", 'Alberello piantato!')] },
    { cover: 19, hidden: [[3, 5], [4, 5], [5, 4], [6, 4], [8, 1]], area: 'Il frutteto',
      tasks: [T(7, 3, 'La siepe del frutteto', 'Siepe piantata!'), T(8, 2, 'Il filare di alberelli', 'Filare piantato!'), T(9, 1, "L'albero in fiore", 'Albero piantato!')] },
    { cover: 20, hidden: [[4, 5], [5, 5], [6, 5], [7, 4], [9, 1]], area: 'Lo stagno',
      tasks: [T(8, 3, 'Alberelli sulla riva', 'Riva fiorita!'), T(9, 2, 'Alberi al ponticello', 'Ponticello in fiore!'), T(10, 1, 'Il grande albero dello stagno', 'Il grande albero è cresciuto!')] },
    { cover: 21, hidden: [[5, 5], [6, 5], [7, 5], [8, 5], [10, 1]], area: 'La casetta',
      tasks: [T(9, 3, 'Il viale in fiore', 'Viale fiorito!'), T(10, 2, "Grandi alberi per l'ombra", 'Che bella ombra!'), T(11, 1, "La casetta sull'albero", 'Casetta costruita!')] },
    { cover: 22, hidden: [[6, 6], [7, 5], [8, 5], [9, 5], [11, 1]], area: 'La radura delle stelle',
      tasks: [T(10, 3, 'I grandi alberi della radura', 'Radura piena di alberi!'), T(11, 2, 'Casette per gli amici del bosco', 'Casette costruite!'), T(12, 1, "L'albero delle stelle", "L'albero delle stelle brilla!")] }
  ];
  /* Il giardino delle stelle (29/11 sera: "un solo giardino… tutte in unica immagine"): 8 zone, una per livello, ognuna con le sue
     3 missioni. scene = il disegno unico dell'utente (ChatGPT, 1024×1536; originali griglie/stelle_prima.png e stelle_dopo.png, il "dopo"
     fatto modificando il "prima"): missione c del livello L = posto k = (L − 1) × 3 + c. masks = la parte del "dopo" che ogni missione
     scopre, boxes = il suo riquadro (per la nuvoletta), spots = [x, y, rx, ry] dei suoi oggetti insieme (dove va lo sguardo),
     hits = un [x, y, rx, ry] per oggetto (dove si tocca), need = dove sta il fumetto. Tutto fatto con v2/tools/giardino.py.
     Le scene dell'ingresso fatte prima (zone/) non si usano più. */
  const vq = u => u + (V ? '?v=' + V : '');
  const garden = {
    name: 'Il giardino delle stelle',
    scene: { prima: vq(`${BASE}giardino/stelle_prima.webp`), dopo: vq(`${BASE}giardino/stelle_dopo.webp`), w: 1024, h: 1536,
      masks: [...Array(24).keys()].map(k => vq(`${BASE}giardino/m${String(k + 1).padStart(2, '0')}.png`)),
      spots: [[420,1261,413,153],[507,1442,396,54],[181,1279,96,62],[503,1000,133,54],[799,1058,119,55],[173,1080,160,80],[297,852,207,121],[62,860,44,68],[315,882,90,49],[675,597,294,126],[842,747,82,41],[635,678,92,88],[314,542,130,47],[306,461,84,37],[134,502,79,69],[509,407,62,47],[711,349,141,78],[907,288,85,80],[441,249,158,74],[112,303,79,110],[420,258,61,85],[570,65,154,59],[571,117,254,77],[581,93,80,87]],
      need: [[473,1127],[194,1421],[181,1254],[407,1008],[736,1027],[173,1048],[197,754],[63,833],[315,862],[723,499],[803,725],[636,643],[277,523],[260,446],[135,475],[509,388],[613,355],[907,256],[331,239],[113,259],[420,225],[475,34],[397,89],[581,58]],
      boxes: [[1,1102,840,1421],[105,1382,910,1502],[79,1211,283,1348],[364,940,643,1060],[674,997,924,1119],[7,994,339,1166],[84,725,511,980],[12,786,113,935],[219,827,411,937],[375,465,975,729],[754,700,931,795],[537,584,734,773],[178,489,451,595],[216,418,397,504],[49,427,220,578],[441,354,577,460],[564,265,859,434],[816,202,998,375],[277,169,606,330],[27,187,198,419],[353,167,487,349],[410,0,731,131],[311,34,831,201],[495,0,667,187]],
      hits: [[[473,1140,49,32],[628,1165,41,30],[790,1184,44,32],[421,1279,210,105],[86,1390,31,26]],[[821,1442,84,54],[194,1443,83,54]],[[181,1280,96,63]],[[605,979,32,33],[509,988,35,37],[407,1022,37,33]],[[736,1044,56,41],[863,1071,56,43]],[[173,1080,160,80]],[[197,770,50,39],[453,804,52,34],[137,942,47,33]],[[63,861,45,69]],[[315,882,90,49]],[[933,511,36,36],[723,512,39,31],[817,513,36,42],[417,690,36,34]],[[803,738,43,32],[888,756,38,34]],[[636,679,93,89]],[[277,542,86,47],[407,556,38,32]],[[260,461,38,37],[355,462,36,37]],[[135,503,80,70]],[[509,407,62,47]],[[807,334,46,63],[613,376,43,52]],[[907,289,85,81]],[[527,248,73,50],[331,261,48,54]],[[113,303,80,110]],[[420,259,61,85]],[[475,54,59,48],[658,66,68,60]],[[741,109,85,69],[397,119,80,75]],[[581,94,80,88]]] }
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
