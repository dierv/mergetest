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

  /* Il giardino delle stelle: dal 29/11 sera è fatto delle scene delle zone (scenes, più sotto); la vecchia mappa a tappe giardino.webp non si usa più. */
  const garden = { name: 'Il giardino delle stelle' };
  /* Compiti del giardino (29/11 sera, idea dell'utente: "come Gardenscapes, ma invece delle stelle usare gli oggetti"): 8 zone,
     una dopo l'altra, ognuna con 3 compiti (piante, mattoni, acqua) che consumano l'oggetto del gradino 4 + zona (zona 1 → 5º … zona 8 → 12º).
     Le prime due zone sono dell'utente, le altre proposte di Claude. t = cosa fare, ok = scritta quando è fatto.
     I disegni "prima" e "dopo" di ogni compito (in arrivo) vanno in compiti/prima_Z_C.webp e compiti/dopo_Z_C.webp (Z = 1–8, C = 1–3):
     finché non ci sono si usa l'icona dell'oggetto. */
  const zones = [
    { name: "L'ingresso", tasks: [{ t: 'mettere una pianta fiorita', ok: 'Pianta fiorita messa!' }, { t: 'ricostruire il muretto', ok: 'Muretto ricostruito!' }, { t: "pulire il vialetto con il secchio d'acqua", ok: 'Vialetto pulito!' }] },
    { name: 'Il vialetto', tasks: [{ t: 'piantare il cespuglio', ok: 'Cespuglio piantato!' }, { t: 'fare i pilastri a lato del vialetto', ok: 'Pilastri fatti!' }, { t: "annaffiare l'erba secca", ok: 'Erba annaffiata!' }] },
    { name: 'Le aiuole', tasks: [{ t: "riempire l'aiuola grande con il cespuglio fiorito", ok: 'Aiuola fiorita!' }, { t: "costruire l'arco sopra il passaggio", ok: 'Arco costruito!' }, { t: 'rimettere in funzione la fontanella', ok: 'La fontanella zampilla!' }] },
    { name: 'Il prato', tasks: [{ t: "piantare l'alberello in mezzo al prato", ok: 'Alberello piantato!' }, { t: 'illuminare il sentiero con le lanterne', ok: 'Sentiero illuminato!' }, { t: 'riempire il laghetto e far crescere le ninfee', ok: 'Laghetto pieno di ninfee!' }] },
    { name: 'Il frutteto', tasks: [{ t: "piantare l'albero in fiore", ok: 'Albero piantato!' }, { t: 'chiudere il frutteto con il cancelletto', ok: 'Cancelletto montato!' }, { t: 'riparare il vecchio pozzo', ok: 'Pozzo riparato!' }] },
    { name: 'Lo stagno', tasks: [{ t: 'far crescere il grande albero vicino allo stagno', ok: 'Il grande albero è cresciuto!' }, { t: 'costruire il portale con la tettoia', ok: 'Portale costruito!' }, { t: 'mettere la vasca per gli uccellini', ok: 'Arrivano gli uccellini!' }] },
    { name: 'La casetta', tasks: [{ t: "costruire la casetta sull'albero", ok: 'Casetta costruita!' }, { t: 'montare il cancello di ferro', ok: 'Cancello montato!' }, { t: 'far zampillare di nuovo la fontana', ok: 'La fontana zampilla!' }] },
    { name: 'La radura delle stelle', tasks: [{ t: "piantare l'albero delle stelle", ok: "L'albero delle stelle brilla!" }, { t: 'aprire il cancello delle stelle', ok: 'Il cancello delle stelle è aperto!' }, { t: 'accendere la fontana delle stelle', ok: 'La fontana delle stelle è accesa!' }] }
  ];
  /* (I disegni "a basi tonde" in compiti/ del 29/11 non si usano più: il giardino è fatto di scene, vedi scenes più sotto.) */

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

  /* Scene delle zone (29/11 sera, "un giardino omogeneo come Gardenscapes, con gli oggetti e le zone nel disegno stesso"):
     una per zona, "prima" (trascurata) e "dopo" (sistemata), 1024×1536, disegni dell'utente (originali griglie/zonaN_prima.png e zonaN_dopo.png; il "dopo" va fatto modificando il "prima" con ChatGPT,
     così combaciano: per la zona 1 è la seconda versione, la prima ridisegnata da capo è griglie/zona1_dopo_v1.png).
     spots = per catena (piante, mattoni, acqua) [x, y, rx, ry] in pixel: dove si tocca e dove va lo sguardo; need = dove sta il fumetto
     con l'oggetto che serve; masks = la parte del "dopo" che ogni compito scopre, con la forma vera dell'oggetto (fatte con
     v2/tools/maschere.py dalle differenze tra prima e dopo: muretto rotto e mattoni a terra spariscono tutti, la stradina si pulisce
     tutta); boxes = il riquadro di ogni maschera (per la nuvoletta). Senza masks si usa l'ellisse di spots. */
  const scenes = {
    1: { prima: q(`${BASE}zone/zona1_prima.webp`), dopo: q(`${BASE}zone/zona1_dopo.webp`), w: 1024, h: 1536,
         spots: [[190, 645, 250, 215], [830, 625, 270, 225], [510, 520, 215, 560]], need: [[190, 475], [830, 425], [505, 640]],
         masks: [1, 2, 3].map(k => q(`${BASE}zone/zona1_m${k}.png`)), boxes: [[0, 480, 394, 778], [606, 350, 1016, 872], [314, 0, 686, 1536]] }
  };

  root.ART = root.ART || {};
  root.ART[1] = { world: 1, title: 'Dal seme alle stelle', chains: CHAINS, url, drawn, name, generator, tiles, crust, rock, garden, zones, scenes, background };
})(typeof window !== 'undefined' ? window : globalThis);
