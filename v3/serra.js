/* Dal seme alle stelle V3 — la Serra (3/12/2026): il tabellone merge della v2, ridotto a quello che serve nella struttura nuova.
   L'utente: "basterebbe 1 solo obiettivo ogni tabellone"; "i cuori devi fare minimo il doppio per fusione, farei 1,2,4,8"; via poteri e
   cestino (proposta di Claude, "l'idea comunque è PERFETTA").
   - Tabellone 5 × 6. In alto il cespuglio: le caselle che toccano una casella libera sono "rade" (si vede cosa c'è sotto), le altre fitte.
   - Il pulsante costa 1 carica (3/12, l'utente: "massimo 10 cariche"; tornano col tempo e col minigioco, vedi index.html) e fa uscire
     un oggetto nella prima casella libera dall'alto. Di sezione in sezione (3/12, l'utente: "i livelli degli oggetti che escono dagli
     spawn devono salire di livello, ma sempre casuali, comprensivi di energie, cuori e monete"; numeri di Claude, da tarare):
     · pezzi fino a 4 gradini sotto il pezzo nuovo (sezione 1 solo Semi, sezione 2 anche Germogli…), i più alti più rari (pesi che si dimezzano);
     · il 10% delle volte un premio (cariche, cuori o monete, un terzo ciascuno), gradino massimo = numero della sezione (fino al 4º).
   - Trascini un pezzo: su una casella vuota si sposta; sopra uno uguale si uniscono (gradino dopo); sopra il cespuglio rado con sotto
     lo stesso pezzo lo libera e si uniscono. Un premio nascosto esce da solo appena il cespuglio sopra diventa rado.
   - Premi a catena: cariche 1 · 2 · 5 · 12 (come la v2), cuori 1 · 2 · 4 · 8 (vite), monete 1 · 3 · 8 · 20; due uguali si uniscono;
     due tocchi = incassi.
   - Un solo obiettivo: il pezzo nuovo della sezione (Pianta fiorita, Cespuglietto fiorito…). Appena nasce diventa un premio, anche
     il primo (3/12, l'utente: "ogni obiettivo fa sempre 50% 1 cuore o 50% 1 moneta"; "il primo oggetto che creiamo della missione deve
     trasformarsi subito, non rimanere").
   Funziona nel browser (window.SERRA) e in node (simulatore). */
(function (root) {
  'use strict';
  const C = 5, R = 6;
  const RW = { E: [1, 2, 5, 12], C: [1, 2, 4, 8], M: [10, 30, 80, 200] };   /* 8/12, l'utente: "se valeva 12 lascialo 12" (nella 1647 era 10 per poco) */
    /* valore dei premi per gradino: cariche, cuori (vite), monete
     (monete ×10 il 3/12, con l'economia di Royal Match: +5 mosse = 900) */
  /* 8/12, l'utente: "nel tabellone le energie danno solo oggetti o energie, niente cuori e niente monete, quelle arrivano solo completando la
     scalata corrente", poi: "solo rifacendo l'obiettivo esce cuore o moneta. l'energia invece solo oggetti e energia". Dal pulsante: pezzi, o un
     premio di cariche con la stessa frequenza di prima (1 tocco su 30; prima il 10% era un premio, un terzo per tipo). Sotto il cespuglio:
     cariche. Cuore o moneta solo dall'obiettivo fatto o rifatto (e da regali e sfide, che arrivano da fuori). */
  const PRIZE_P = 1 / 30, PRIZE_KINDS = ['E'];
  const goalRw = s => s.rng() < 0.5 ? 'C' : 'M';                     /* l'obiettivo fatto diventa un cuore o una moneta */
  const halving = n => Array.from({ length: n }, (_, j) => 2 ** (n - 1 - j));   /* n gradini: pesi 2^(n-1) … 2, 1 */

  /* i tabelloni della Serra, uno per sezione: obiettivo = gradino del pezzo nuovo; cover = caselle del cespuglio (dall'alto);
     hidden = [gradino, quanti] dei pezzi nascosti; prizes = premi 1× nascosti (dall'8/12 solo 'E', cariche; prima 'C' cuore e 'M' moneta).
     Dal pulsante (k = sezione − 1): pezzi fino al gradino obiettivo − 4, premi fino al gradino k + 1 (massimo 4), pesi che si dimezzano.
     I primi tabelloni sono corti per natura (la Pianta fiorita vale 16 Semi, il Cespuglietto 32): ~8 e ~12 tocchi (simulatore). */
  const BOARDS = [
    { goal: 5, cover: 10, hidden: [[1, 5], [2, 1]], prizes: ['E', 'E', 'E'] },
    { goal: 6, cover: 15, hidden: [[1, 7], [2, 2], [3, 1]], prizes: ['E', 'E', 'E'] }
  ];
  /* 5/12, mondo da 800 livelli: una tavola per blocco da 100, fino all'Albero delle stelle (12º gradino). Dalla terza in poi tutto sale
     di un gradino a tavola (pezzi dal pulsante, nascosti e di riempimento), così ogni tavola chiede più o meno lo stesso lavoro della seconda. */
  for (let k = 2; k < 8; k++) BOARDS.push({ goal: 5 + k, cover: 15, hidden: [[k, 7], [k + 1, 2], [k + 2, 1]], prizes: ['E', 'E', 'E'], fill: k });
  BOARDS.forEach((B, k) => { B.spawn = k < 2 ? halving(Math.max(1, B.goal - 4)) : Array(k - 1).fill(0).concat([2, 1]); B.prizeT = halving(Math.min(4, k + 1)); });
  const pick = (w, u) => { let tot = 0; w.forEach(x => tot += x); u *= tot; for (let k = 0; k < w.length; k++) { u -= w[k]; if (u < 0) return k + 1; } return w.length; };

  function rngOf(seed) {
    let a = seed >>> 0;
    return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }

  /* 7/12, l'utente: "quando avviene il passaggio, deve portarsi dietro gli oggetti presenti nel tabellone precedente, come avevamo fatto
     con la versione vecchia del gioco". Come la v2: passano i pezzi e i premi liberi, quelli sotto il cespuglio rimasto (il cespuglio si
     toglie) e quelli ancora in coda. Restituisce [{ g } | { rw, t }]. */
  function carryOf(old) {
    const out = [];
    (old && old.grid || []).forEach(x => {
      if (!x) return;
      const p = x.bush ? x.hide : x; if (!p) return;
      if (p.g) out.push({ g: p.g }); else if (p.rw) out.push({ rw: p.rw, t: p.t || 1 });
    });
    (old && old.queue || []).forEach(p => { if (p && p.g) out.push({ g: p.g }); else if (p && p.rw) out.push({ rw: p.rw, t: p.t || 1 }); });
    return out;
  }
  /* i pezzi portati nella tavola nuova: i più alti nelle prime caselle libere dall'alto, poi i premi; quelli che non ci stanno aspettano
     in coda sul pulsante ed escono prima loro, gratis (v2: "devono essere impilati in coda sul pulsante energia"). Un pezzo grande come
     l'obiettivo o di più (solo tornando a una tavola di prima) diventa un premio da 1, come l'obiettivo rifatto. Restituisce le caselle. */
  function place(s, carry) {
    const items = (carry || []).map(p => p.g && p.g >= s.goal ? { rw: goalRw(s), t: 1 } : p);
    const objs = items.filter(p => p.g).sort((a, b) => b.g - a.g), rws = items.filter(p => p.rw).sort((a, b) => b.t - a.t);
    const all = objs.concat(rws), free = freeCells(s), cells = [];
    all.forEach((p, n) => { if (n < free.length) { s.grid[free[n]] = Object.assign({ id: s.nid++ }, p); cells.push(free[n]); } });
    s.queue = all.slice(free.length).map(p => p.g ? { g: p.g } : { rw: p.rw, t: p.t });
    return cells;
  }

  function newBoard(k, seed, carry) {
    const B = BOARDS[k], rng = rngOf(seed == null ? 1000 + k * 77 : seed);
    const s = { k, goal: B.goal, grid: Array(R * C).fill(null), nid: 1, done: false, taps: 0, queue: [], rng: rngOf((seed || 7) * 31 + k) };
    const stuff = [];
    B.hidden.forEach(([g, n]) => { for (let i = 0; i < n; i++) stuff.push({ g }); });
    B.prizes.forEach(t => stuff.push({ rw: t, t: 1 }));
    while (stuff.length < B.cover) stuff.push({ g: B.fill || 1 });    /* se le ricette sono più corte del cespuglio: i pezzi più piccoli */
    for (let i = stuff.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [stuff[i], stuff[j]] = [stuff[j], stuff[i]]; }
    for (let i = 0; i < B.cover; i++) s.grid[i] = { id: s.nid++, bush: true, hide: stuff[i] };
    settle(s);
    if (carry && carry.length) s.carried = place(s, carry);
    return s;
  }

  const at = (s, i) => s.grid[i];
  const rc = i => [Math.floor(i / C), i % C];
  const nb = i => { const [r, c] = rc(i), out = []; if (r > 0) out.push(i - C); if (r < R - 1) out.push(i + C); if (c > 0) out.push(i - 1); if (c < C - 1) out.push(i + 1); return out; };
  const isOpen = x => !x || !x.bush;
  /* rado = cespuglio che tocca una casella aperta */
  const rado = (s, i) => { const x = at(s, i); return !!(x && x.bush) && nb(i).some(j => isOpen(at(s, j))); };
  /* i premi nascosti sotto un cespuglio rado escono da soli (anche a catena) */
  function settle(s) {
    const out = [];
    for (let changed = true; changed;) {
      changed = false;
      for (let i = 0; i < s.grid.length; i++) {
        const x = at(s, i);
        if (x && x.bush && x.hide.rw && rado(s, i)) { s.grid[i] = { id: x.id, rw: x.hide.rw, t: 1 }; out.push(i); changed = true; }
      }
    }
    return out;
  }
  const freeCells = s => s.grid.map((x, i) => x ? -1 : i).filter(i => i >= 0);

  /* il pulsante: un oggetto nella prima casella libera dall'alto. Restituisce la casella, o -1 se non c'è posto */
  function tap(s, rnd) {
    const f = freeCells(s); if (!f.length) return -1;
    const i = f[0], r = rnd || s.rng, B = BOARDS[s.k];
    if (s.queue && s.queue.length) { s.grid[i] = Object.assign({ id: s.nid++ }, s.queue.shift()); return i; }   /* prima i pezzi in coda, gratis */
    if (r() < PRIZE_P) s.grid[i] = { id: s.nid++, rw: PRIZE_KINDS[Math.min(PRIZE_KINDS.length - 1, Math.floor(r() * PRIZE_KINDS.length))], t: pick(B.prizeT, r()) };
    else s.grid[i] = { id: s.nid++, g: pick(B.spawn, r()) };
    s.taps++;
    return i;
  }

  /* cosa succede trascinando da a in b: 'move', 'merge', 'free' (libera il cespuglio rado), oppure null */
  function plan(s, a, b) {
    const x = at(s, a), y = at(s, b);
    if (!x || x.bush || a === b) return null;
    if (!y) return 'move';
    if (y.bush) return (x.g && rado(s, b) && y.hide.g === x.g && x.g < 12) ? 'free' : null;
    if (x.g && y.g === x.g && x.g < 12) return 'merge';
    if (x.rw && y.rw === x.rw && y.t === x.t && x.t < 4) return 'merge';
    return null;
  }
  /* esegue la mossa; restituisce { kind, i, x (il pezzo risultante), popped (premi usciti), goal (obiettivo appena fatto),
     bonus (l'obiettivo rifatto, diventato un premio: 'C' o 'M') } */
  function move(s, a, b) {
    const k = plan(s, a, b); if (!k) return null;
    const x = at(s, a);
    let res;
    if (k === 'move') { s.grid[b] = x; s.grid[a] = null; res = { kind: k, i: b, x }; }
    else if (x.g) { const y = { id: s.nid++, g: x.g + 1 }; s.grid[b] = y; s.grid[a] = null; res = { kind: k, i: b, x: y }; }
    else { const y = { id: s.nid++, rw: x.rw, t: x.t + 1 }; s.grid[b] = y; s.grid[a] = null; res = { kind: k, i: b, x: y }; }
    res.popped = settle(s);
    /* il pezzo nuovo appena nato (unendo o liberando, non spostandolo) diventa subito un premio, anche il primo */
    if (k !== 'move' && res.x.g === s.goal) {
      if (!s.done) { s.done = true; res.goal = true; }
      const y = { id: s.nid++, rw: goalRw(s), t: 1 }; s.grid[res.i] = y; res.x = y; res.bonus = y.rw;
    }
    return res;
  }
  /* incassa un premio: restituisce { rw, val } */
  function cash(s, i) {
    const x = at(s, i); if (!x || !x.rw) return null;
    s.grid[i] = null; const out = { rw: x.rw, val: RW[x.rw][x.t - 1] };
    settle(s);
    return out;
  }

  /* ---- giocatore simulato (per tarare): unisce appena può, incassa i premi, altrimenti tocca il pulsante ---- */
  function simulate(k, seed, maxTaps) {
    const s = newBoard(k, seed); const rnd = rngOf(seed * 13 + 5);
    let prizes = { E: 0, C: 0, M: 0 };
    for (let guard = 0; guard < 5000 && !s.done; guard++) {
      /* incassa i premi da 1 (nel gioco li fondi; qui conta solo quanto vale) */
      for (let i = 0; i < s.grid.length; i++) { const x = at(s, i); if (x && x.rw) { const c = cash(s, i); prizes[c.rw] += c.val; } }
      let did = false;
      /* prima libera il cespuglio, poi le coppie (il gradino più alto prima) */
      for (let i = 0; i < s.grid.length && !did; i++) { const x = at(s, i); if (!x || !x.g) continue; for (let j = 0; j < s.grid.length; j++) if (plan(s, i, j) === 'free') { move(s, i, j); did = true; break; } }
      if (!did) {
        let best = null;
        for (let i = 0; i < s.grid.length; i++) { const x = at(s, i); if (!x || !x.g) continue; for (let j = i + 1; j < s.grid.length; j++) { const y = at(s, j); if (y && y.g === x.g && (!best || x.g > best[2])) best = [i, j, x.g]; } }
        if (best) { move(s, best[0], best[1]); did = true; }
      }
      if (!did) { if (tap(s, rnd) < 0 || s.taps > (maxTaps || 2000)) break; }
    }
    return { taps: s.taps, done: s.done, prizes, bushLeft: s.grid.filter(x => x && x.bush).length };
  }

  const api = { C, R, RW, BOARDS, PRIZE_P, newBoard, carryOf, tap, plan, move, cash, settle, rado, simulate, rngOf };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.SERRA = api;
})(typeof window !== 'undefined' ? window : globalThis);
