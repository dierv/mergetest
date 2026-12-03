/* Dal seme alle stelle V3 — la Serra (3/12/2026): il tabellone merge della v2, ridotto a quello che serve nella struttura nuova.
   L'utente: "basterebbe 1 solo obiettivo ogni tabellone"; "i cuori devi fare minimo il doppio per fusione, farei 1,2,4,8"; via poteri e
   cestino (proposta di Claude, "l'idea comunque è PERFETTA").
   - Tabellone 5 × 6. In alto il cespuglio: le caselle che toccano una casella libera sono "rade" (si vede cosa c'è sotto), le altre fitte.
   - Il pulsante fa uscire un Seme nella prima casella libera dall'alto. Senza cariche (3/12, l'utente: "le 100 energie sono esagerate
     e non servono più"): il pulsante è gratis, quindi non dà più premi a caso (sarebbero cuori senza fine); i premi sono solo quelli
     nascosti nel cespuglio.
   - Trascini un pezzo: su una casella vuota si sposta; sopra uno uguale si uniscono (gradino dopo); sopra il cespuglio rado con sotto
     lo stesso pezzo lo libera e si uniscono. Un premio nascosto esce da solo appena il cespuglio sopra diventa rado.
   - Premi a catena: cuori 1 · 2 · 4 · 8 (vite) e monete 1 · 3 · 8 · 20; due uguali si uniscono; due tocchi = incassi.
   - Un solo obiettivo: il pezzo nuovo della sezione (Pianta fiorita, Cespuglietto fiorito…). Fatto quello, il tabellone resta aperto.
   Funziona nel browser (window.SERRA) e in node (simulatore). */
(function (root) {
  'use strict';
  const C = 5, R = 6;
  const RW = { C: [1, 2, 4, 8], M: [1, 3, 8, 20] };                    /* valore dei premi per gradino: cuori (vite) e monete */
  const PRIZE_P = 0, PRIZE_HEART = 0.6;                                /* dal pulsante niente premi (prima il 4%, con le cariche) */

  /* i tabelloni della Serra, uno per sezione: obiettivo = gradino del pezzo nuovo; cover = caselle del cespuglio (dall'alto);
     hidden = [gradino, quanti] dei pezzi nascosti; prizes = premi 1× nascosti ('C' cuore, 'M' moneta); spawn = pesi del pulsante.
     I primi tabelloni sono corti per natura (la Pianta fiorita vale 16 Semi, il Cespuglietto 32): ~10 e ~18 tocchi (simulatore). */
  const BOARDS = [
    { goal: 5, cover: 10, hidden: [[1, 5], [2, 1]], prizes: ['C', 'M', 'C'], spawn: [1] },
    { goal: 6, cover: 15, hidden: [[1, 7], [2, 2], [3, 1]], prizes: ['C', 'M', 'C'], spawn: [1] }
  ];

  function rngOf(seed) {
    let a = seed >>> 0;
    return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }

  function newBoard(k, seed) {
    const B = BOARDS[k], rng = rngOf(seed == null ? 1000 + k * 77 : seed);
    const s = { k, goal: B.goal, grid: Array(R * C).fill(null), nid: 1, done: false, taps: 0, rng: rngOf((seed || 7) * 31 + k) };
    const stuff = [];
    B.hidden.forEach(([g, n]) => { for (let i = 0; i < n; i++) stuff.push({ g }); });
    B.prizes.forEach(t => stuff.push({ rw: t, t: 1 }));
    while (stuff.length < B.cover) stuff.push({ g: 1 });               /* se le ricette sono più corte del cespuglio: Semi */
    for (let i = stuff.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [stuff[i], stuff[j]] = [stuff[j], stuff[i]]; }
    for (let i = 0; i < B.cover; i++) s.grid[i] = { id: s.nid++, bush: true, hide: stuff[i] };
    settle(s);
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

  /* il pulsante: un pezzo nella prima casella libera dall'alto. Restituisce la casella, o -1 se non c'è posto */
  function tap(s, rnd) {
    const f = freeCells(s); if (!f.length) return -1;
    const i = f[0], r = rnd || s.rng;
    if (PRIZE_P > 0 && r() < PRIZE_P) s.grid[i] = { id: s.nid++, rw: r() < PRIZE_HEART ? 'C' : 'M', t: 1 };
    else {
      const w = BOARDS[s.k].spawn; let tot = 0; w.forEach(x => tot += x); let u = r() * tot, g = 1;
      for (let k = 0; k < w.length; k++) { u -= w[k]; if (u < 0) { g = k + 1; break; } }
      s.grid[i] = { id: s.nid++, g };
    }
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
  /* esegue la mossa; restituisce { kind, i, x (il pezzo risultante), popped (premi usciti), goal (obiettivo appena fatto) } */
  function move(s, a, b) {
    const k = plan(s, a, b); if (!k) return null;
    const x = at(s, a);
    let res;
    if (k === 'move') { s.grid[b] = x; s.grid[a] = null; res = { kind: k, i: b, x }; }
    else if (x.g) { const y = { id: s.nid++, g: x.g + 1 }; s.grid[b] = y; s.grid[a] = null; res = { kind: k, i: b, x: y }; }
    else { const y = { id: s.nid++, rw: x.rw, t: x.t + 1 }; s.grid[b] = y; s.grid[a] = null; res = { kind: k, i: b, x: y }; }
    res.popped = settle(s);
    if (res.x.g === s.goal && !s.done) { s.done = true; res.goal = true; }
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
    let prizes = { C: 0, M: 0 };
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

  const api = { C, R, RW, BOARDS, PRIZE_P, newBoard, tap, plan, move, cash, settle, rado, simulate, rngOf };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.SERRA = api;
})(typeof window !== 'undefined' ? window : globalThis);
