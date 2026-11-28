/* Dal seme alle stelle v2 — catalogo del mondo 1.
   Le icone sono modelli 3D renderizzati con Blender (sorgenti in v2/art3d/) e salvati in art/mondo1/<catena><gradino>.webp.
   Uso: ART[1].url('A', 2) → indirizzo dell'immagine del Germoglio (null se non è ancora disegnata). */
(function (root) {
  'use strict';

  /* Catene approvate dall'utente il 28/11/2026. */
  const CHAINS = [
    { id: 'A', name: 'Piante', tint: '#4caf3a', items: ['Seme', 'Germoglio', 'Piantina', 'Fiore', 'Mazzolino', 'Vaso di fiori', 'Cespuglio fiorito', 'Alberello', 'Albero', 'Albero in fiore', 'Casetta sull\'albero', 'Albero delle stelle'] },
    { id: 'B', name: 'Costruzioni', tint: '#e2683a', items: ['Sassolino', 'Sasso', 'Mattone', 'Pila di mattoni', 'Muretto', 'Fioriera di mattoni', 'Gradini di pietra', 'Barbecue in muratura', 'Forno a legna', 'Ponticello di pietra', 'Arco di pietra', 'Cancello delle stelle'] },
    { id: 'C', name: 'Acqua', tint: '#2f8fe0', items: ['Goccia', 'Bicchiere d\'acqua', 'Bottiglia', 'Brocca', 'Secchio', 'Annaffiatoio', 'Pozzo', 'Fontanella', 'Vasca per uccelli', 'Fontana', 'Laghetto con ninfee', 'Fontana delle stelle'] }
  ];

  /* Icone già renderizzate. */
  const DRAWN = new Set(['A2', 'A12', 'B3', 'B9', 'C1', 'C6']);

  /* Il numero di versione nell'indirizzo evita che la cache del gioco di oggi tenga immagini vecchie. */
  const me = root.document && root.document.currentScript;
  const V = me ? (new URL(me.src).searchParams.get('v') || '') : '';
  const BASE = me ? new URL('mondo1/', me.src).href : 'art/mondo1/';

  const drawn = (chain, grade) => DRAWN.has(chain + grade);
  const url = (chain, grade) => drawn(chain, grade) ? `${BASE}${chain}${grade}.webp${V ? '?v=' + V : ''}` : null;
  const name = (chain, grade) => { const c = CHAINS.find(x => x.id === chain); return c ? c.items[grade - 1] : undefined; };

  root.ART = root.ART || {};
  root.ART[1] = { world: 1, title: 'Dal seme alle stelle', chains: CHAINS, url, drawn, name };
})(typeof window !== 'undefined' ? window : globalThis);
