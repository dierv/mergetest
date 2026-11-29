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

  /* Il giardino delle stelle (disegno dell'utente, 1024×1536, seconda versione 29/11): mappa dei livelli a pagina intera.
     Coordinate in pixel del disegno. nodes = le 8 piazzole dei livelli, dal basso in alto; gate = la piazzola grande in cima (mondo 2);
     spots = le 3 aiuole di ogni livello (catene A, B, C); safe = la parte che deve restare sempre visibile (in frazioni del disegno). */
  const W = 1024, H = 1536, P = ([x, y]) => ({ x: x / W * 100, y: y / H * 100 });
  const garden = {
    name: 'Il giardino delle stelle', url: `${BASE}giardino.webp${V ? '?v=' + V : ''}`, ratio: W / H,
    safe: { x0: .09, x1: .91, y0: .05, y1: .90 },
    nodes: [[398, 1262], [605, 1077], [373, 935], [625, 805], [368, 674], [623, 549], [371, 430], [607, 314]].map(P),
    gate: P([563, 145]),
    spots: [
      [[215, 1212], [157, 1280], [273, 1300]],
      [[760, 1020], [730, 1104], [838, 1076]],
      [[215, 882], [153, 938], [257, 964]],
      [[780, 752], [747, 830], [855, 806]],
      [[215, 628], [153, 678], [250, 706]],
      [[775, 502], [740, 570], [840, 552]],
      [[225, 388], [165, 437], [260, 457]],
      [[763, 276], [723, 328], [828, 318]]
    ].map(l => l.map(P))
  };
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
  root.ART[1] = { world: 1, title: 'Dal seme alle stelle', chains: CHAINS, url, drawn, name, generator, tiles, crust, rock, garden, background };
})(typeof window !== 'undefined' ? window : globalThis);
