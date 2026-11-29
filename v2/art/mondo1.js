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

  /* Il giardino delle stelle (disegno dell'utente, 1024×1536): sfondo della stradina dei livelli. Coordinate in pixel del disegno.
     nodes = le 8 piazzole dei livelli, dal basso in alto; gate = la piazzola in cima, nello spiazzo, per il mondo 2;
     spots = dove vanno i 3 oggetti di ogni livello (catene A, B, C), quasi tutti sulle aiuole vuote. */
  const W = 1024, H = 1536, P = ([x, y]) => ({ x: x / W * 100, y: y / H * 100 });
  const garden = {
    name: 'Il giardino delle stelle', url: `${BASE}giardino.webp${V ? '?v=' + V : ''}`, ratio: W / H,
    nodes: [[540, 1262], [368, 1062], [660, 914], [368, 789], [632, 652], [390, 539], [625, 414], [385, 296]].map(P),
    gate: P([600, 194]),
    spots: [
      [[285, 1315], [775, 1255], [690, 1180]],
      [[185, 1075], [245, 995], [548, 1118]],
      [[850, 910], [770, 840], [530, 828]],
      [[175, 805], [275, 735], [112, 905]],
      [[815, 680], [765, 610], [880, 775]],
      [[205, 545], [295, 485], [128, 638]],
      [[805, 435], [740, 370], [858, 535]],
      [[245, 300], [430, 150], [790, 175]]
    ].map(l => l.map(P))
  };

  root.ART = root.ART || {};
  root.ART[1] = { world: 1, title: 'Dal seme alle stelle', chains: CHAINS, url, drawn, name, generator, tiles, garden };
})(typeof window !== 'undefined' ? window : globalThis);
