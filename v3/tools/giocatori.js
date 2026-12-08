/* Giocatori simulati «come una persona» (8/12/2026). L'utente: "il generatore che li genera, li testa e li classifica normali o
   difficili non va. quelli che son difficili per me sono facili per l'algoritmo e viceversa. inoltre uno difficile non vuol dire avere
   esattamente le mosse che servono per superarlo".
   Perché quelli di taratura.js non bastano: il «medio» vede tutto (anche i pezzi nascosti nei cespugli e tutte le fusioni a catena) e
   sbaglia a caso (4 mosse su 10 non sono la migliore, anche quando la mossa giusta è ovvia). Una persona è il contrario: la mossa
   ovvia non la sbaglia mai, ma non vede quello che è nascosto e non prevede le catene lunghe.
   Qui:
   - `visto`: quello che una persona si aspetta da una mossa. Si gioca la mossa su una copia del tabellone «come lo vede lei» (niente
     pezzi nascosti nei cespugli, pezzi al buio sconosciuti) e si conta solo quello che succede fino alla K-esima fusione.
   - «istinto»: guarda solo il pezzo in mano, fino alla prima fusione; «attento»: guarda anche il prossimo pezzo, fino alla seconda.
     Tra mosse che per loro si equivalgono scelgono a caso; quando una è chiaramente meglio la prendono sempre.
   - «esperto»: il «bravo» di taratura.js (vede tutto, due mosse avanti). Serve da metro: quante mosse bastano a chi gioca bene.
   - `par`: il minimo di mosse possibile conoscendo tutta la sequenza dei pezzi (ricerca a fascio): quante mosse «esatte» servono.
   Uso come modulo: require('./giocatori.js'). */
'use strict';
const V = require('../logica.js');
const T = require('./taratura.js');

const NB = [[1, 0], [0, -1], [0, 1], [-1, 0]];
const UNK = 90;                                                       /* gradino finto dei pezzi che la persona non riconosce */

/* copia vera di una partita, anche dei numeri a caso (clone di logica.js li lascia in comune) */
function copia(s) {
  const t = V.clone(s);
  t.rng = V.rngOf(0); t.rng.st(s.rng.st());
  t.rng2 = V.rngOf(0); t.rng2.st(s.rng2.st());
  return t;
}

/* il tabellone come lo vede una persona: i cespugli fitti sembrano vuoti, in quelli radi c'è «qualcosa», al buio i pezzi non si riconoscono */
function vista(s) {
  const t = V.clone(s);
  let k = 0;
  t.grid.forEach((x, i) => {
    if (!x) return;
    if (x.bush && !x.rovo && !x.zolla && x.hide) x.hide = x.bush >= 2 ? 0 : UNK + (k++);
    else if (x.g && t.dark && t.dark[i]) x.g = UNK + (k++);
  });
  delete t.earn;
  return t;
}

const want = (s, type) => s.goals.some(q => q.type === type && q.got < q.n);
const anyObst = s => s.grid.some(x => x && (x.bush || x.vase || x.lamp)) || (s.web && s.web.some(Boolean)) || (s.sw && s.sw.some(Boolean)) || (s.flies && s.flies.length > 0);

/* quanto «vale» per una persona lasciare il pezzo g nella colonna c. K = fusioni che riesce a prevedere. Restituisce { v, t } con t =
   il tabellone che si aspetta dopo */
function visto(s, c, g, K) {
  const t = vista(s);
  const R = t.R, C = t.C;
  const r0 = V.landRow(t, c);
  const before = t.grid.slice();
  const res = V.act(t, c, g);
  let v = 0, merges = 0, firstMerge = null, stop = false, hitRovo = false;
  for (const st of res.steps) {
    if (st.t === 'merge' || st.t === 'stars') {
      merges++;
      if (merges > K) { stop = true; }
      if (!stop) {
        if (!firstMerge) firstMerge = st;
        const mk = s.goals.filter(q => q.type === 'make' && q.got < q.n);
        /* una fusione piace sempre; di più se avvicina a un pezzo da fare */
        let w = 10 + 2 * Math.min(st.g || 0, 12);
        mk.forEach(q => { if (st.g <= q.g) w += 30 / Math.pow(2, q.g - st.g); });
        v += w;
        if (st.k >= 3) v += (anyObst(s) ? 55 : 25) * Math.min(3, st.k - 2);   /* tre insieme: arriva l'Ape */
      }
    }
    if (stop) continue;
    if (st.t === 'collect') v += 100 * (st.n || 1);
    if (st.t === 'bush') st.hits.forEach(h => {
      const type = h.zolla ? 'zolla' : h.rovo ? 'rovo' : 'bush', goal = want(s, type);
      if (h.rovo) hitRovo = true;
      v += h.hp <= 0 ? (goal ? 60 : 18) : (goal ? 26 : 8);
    });
    if (st.t === 'rovofree') { hitRovo = true; v += 20 * st.items.length; }
    if (st.t === 'vase') st.hits.forEach(h => { const goal = want(s, 'vase'); v += h.hp <= 0 ? (goal ? 60 : 18) : (goal ? 26 : 8); });
    if (st.t === 'web') v += (want(s, 'web') ? 60 : 18) * st.items.length;
    if (st.t === 'lamp') v += want(s, 'lamp') ? 60 : 18;
    if (st.t === 'swclean') v += want(s, 'palude') ? 60 : 18;
    if (st.t === 'flyfree') v += want(s, 'fly') ? 60 : 10;
    if (st.t === 'ant') v += 60;
    if (st.t === 'burn') v -= 30 * st.items.length;
  }
  /* formiche più giù. Una persona fatica a vedere come farle scendere (il pezzo sotto si toglie solo unendolo di lato: nella serie 1
     delle prove l'utente ha usato 15 mosse dove i simulati ne usavano 4): l'istinto non ci pensa, l'attento un po' */
  const antD = gr => gr.reduce((a, x, i) => a + (x && x.ant ? Math.floor(i / C) : 0), 0);
  v += (antD(t.grid) - antD(before)) * (K >= 2 ? 5 : 0);
  /* rovi: se non ne colpisci nessuno, crescono */
  if (!hitRovo && s.grid.some(x => x && x.rovo)) v -= 22;
  /* pezzo lasciato sulla palude: perderà un gradino */
  if (t.sw) t.grid.forEach((x, i) => { if (t.sw[i] && x && x.g && x.g < UNK) v -= 8; });
  /* nessuna fusione: dove l'ho messo? */
  if (!merges && r0 >= 0) {
    const below = V.at(s, r0 + 1, c);
    if (below && below.g) {
      if (below.g === g + 1) v += 7;                                   /* pila ordinata: quando arriva il gemello si uniscono a catena */
      else if (below.g < g) v -= 4 * Math.min(3, g - below.g);         /* piccolo sepolto sotto il grande */
      else v -= 1;
    } else if (!below && r0 === R - 1) v += 2;                          /* in fondo, su una colonna vuota */
    if (below && (below.bush || below.vase || below.lamp)) v -= 3;     /* sopra un ostacolo: non lo colpisce e lo copre */
    /* sopra una zolla un pezzo più grande del sepolto la chiude (unendolo cresce ancora): chi ragiona lo evita, l'istinto poco */
    if (below && below.zolla && below.hide && g > below.hide) v -= K >= 2 ? 14 : 3;
    for (const dc of [-1, 1]) {                                        /* accanto a un pezzo più grande di un gradino: a un passo dalla catena */
      const y = V.at(s, r0, c + dc); if (y && y.g === g + 1) v += 3;
    }
  }
  /* colonne alte: paura di riempire */
  for (let cc = 0; cc < C; cc++) {
    const h = R - 1 - V.landRow(t, cc);
    if (h >= R - 2) v -= (h - (R - 3)) * (h - (R - 3)) * 14;
  }
  return { v, t, merges };
}

/* la mossa di una persona. kind: 'istinto' (solo il pezzo in mano, 1 fusione) o 'attento' (anche il prossimo, 2 fusioni).
   temp = quanto tentenna fra mosse che le sembrano simili (in punti di `visto`) */
function scegli(s, kind, rnd, temp) {
  const K = kind === 'istinto' ? 1 : 2, opts = [];
  for (let c = 0; c < s.C; c++) {
    if (!V.canDrop(s, c)) continue;
    const a = visto(s, c, s.cur, K);
    let v = a.v;
    if (kind !== 'istinto') {
      /* il prossimo pezzo si vede: dove andrà? (sul tabellone che mi aspetto) */
      let b = -1e9;
      const t = a.t; t.cur = s.next;
      for (let c2 = 0; c2 < t.C; c2++) if (V.canDrop(t, c2, s.next, false)) b = Math.max(b, visto(t, c2, s.next, 1).v);
      v += b > -1e9 ? 0.7 * b : -400;
    } else {
      /* l'istinto guarda il prossimo solo per non coprirgli il compagno */
      let ok = 0;
      for (let c2 = 0; c2 < s.C && !ok; c2++) { const r = V.landRow(a.t, c2); if (r < 0) continue;
        for (const [dr, dc] of [[1, 0], [0, -1], [0, 1]]) { const x = V.at(a.t, r + dr, c2 + dc); if (x && x.g === s.next) { ok = 1; break; } } }
      v += ok * 6;
    }
    opts.push({ c, v });
  }
  if (!opts.length) return -1;
  const mx = Math.max(...opts.map(o => o.v));
  let tot = 0; opts.forEach(o => { o.p = Math.exp((o.v - mx) / temp); tot += o.p; });
  let u = rnd() * tot;
  for (const o of opts) { u -= o.p; if (u <= 0) return o.c; }
  return opts[opts.length - 1].c;
}

const TEMP = { istinto: 9, attento: 6 };
function gioca(L, seed, kind, cap) {
  const s = V.newGame(Object.assign({}, L, { moves: 999 }), L.seed !== undefined ? L.seed : seed);
  const rnd = V.rngOf(seed * 13 + 5);
  let used = 0; cap = cap || 150;
  while (!s.done && used < cap) {
    const c = kind === 'istinto' || kind === 'attento' ? scegli(s, kind, rnd, TEMP[kind]) : T.choose(s, kind, rnd);
    if (c < 0) { s.done = 'full'; break; }
    V.drop(s, c); used++;
  }
  return s.done === 'win' ? used : Infinity;
}
/* mosse servite in `games` partite, in ordine (Infinity = bloccata o mai finita) */
function servono(L, games, kind, cap) {
  const out = [];
  for (let k = 0; k < games; k++) out.push(gioca(L, 1000 + k, kind, cap));
  return out.sort((a, b) => a - b);
}
const vince = (arr, m) => arr.filter(x => x <= m).length / arr.length;
const pct = (arr, p) => arr[Math.min(arr.length - 1, Math.floor(arr.length * p))];

/* ---- par: il minimo di mosse conoscendo tutti i pezzi che arriveranno (ricerca a fascio) ---- */
function avanti(s) {                                                  /* quanto è avanti una partita: obiettivi fatti, colpi dati, pezzi grandi */
  let v = 0;
  s.goals.forEach(g => { v += Math.min(g.got, g.n) * (g.type === 'make' ? 200 : 100); });
  const mk = s.goals.filter(q => q.type === 'make' && q.got < q.n);
  s.grid.forEach(x => {
    if (!x) return;
    if (x.bush) v -= 40 * x.bush; if (x.vase) v -= 40 * x.vase;
    if (x.g) mk.forEach(q => { if (x.g < q.g) v += 200 / Math.pow(2, q.g - x.g); });
  });
  for (let c = 0; c < s.C; c++) { const h = s.R - 1 - V.landRow(s, c); if (h >= s.R - 1) v -= 60; }
  return v;
}
function par(L, width, cap) {
  width = width || 120; cap = cap || 80;
  let front = [V.newGame(Object.assign({}, L, { moves: 999 }), L.seed)];
  for (let d = 1; d <= cap; d++) {
    const next = [];
    for (const s of front) for (let c = 0; c < s.C; c++) {
      if (!V.canDrop(s, c)) continue;
      const t = copia(s);
      V.drop(t, c);
      if (t.done === 'win') return d;
      if (t.done) continue;
      t._v = avanti(t); next.push(t);
    }
    if (!next.length) return Infinity;
    next.sort((a, b) => b._v - a._v);
    /* stati doppi: stesso tabellone e stessi obiettivi */
    const seen = new Set(); front = [];
    for (const t of next) {
      const key = t.grid.map(x => !x ? '.' : x.g ? x.g + (x.fly ? 'y' : '') : x.bush ? 'b' + x.bush + (x.hide || '') : x.vase ? 'v' + x.vase : x.ant ? 'f' : x.fire ? 'x' + x.fire : x.lamp ? 'l' : 'm').join(',') + '|' + t.goals.map(g => g.got).join(',') + '|' + (t.sw ? t.sw.join('') : '') + (t.web ? t.web.join('') : '');
      if (seen.has(key)) continue; seen.add(key); front.push(t);
      if (front.length >= width) break;
    }
  }
  return Infinity;
}

module.exports = { visto, vista, scegli, gioca, servono, vince, pct, par, copia, TEMP };
