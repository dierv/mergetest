/* Regole dei livelli (8/12/2026). L'utente: "dobbiamo dettare delle regole (usando anche i vari impedimenti) per generare livelli fatti
   bene, calibrati e mai noiosi"; poi, sulle 7 regole proposte: "no, dammene 10 di prova".
   Qui le regole diventano controlli:
   - `controlli(L, classe)`: come è fatto il tabellone (tetti degli ostacoli, niente catene regalate, niente pezzi morti, pezzi da fare pochi);
   - `misura(L)`: quante mosse servono ai giocatori di giocatori.js (istinto, attento, esperto, a caso);
   - `mosse(mis, classe)`: le mosse della classe (mai «esatte») e se il tabellone può essere di quella classe.
   Le classi: F facile, N normale, D difficile (vedi claude/regole-livelli.md nel progetto).
   Uso come modulo. */
'use strict';
const V = require('../logica.js');
const G = require('./giocatori.js');

const NB = [[1, 0], [0, -1], [0, 1], [-1, 0]];
const TETTI = {                                                       /* per livello */
  colpi: { F: 10, N: 14, D: 18 },                                     /* muri: colpi totali di cespugli e vasi */
  zolle: 5, formiche: 3, massi: 4, regali: 3, rovi: { F: 0, N: 2, D: 3 }, palude: { F: 0, N: 3, D: 4 }, fuoco: 2, farfalle: 3, ragnatele: 4, lanterne: 3,
  piene: { F: 8, N: 12, D: 12 },                                      /* caselle piene all'inizio (su 35), almeno */
};

/* cosa c'è sul tabellone */
function ingredienti(L) {
  const s = V.newGame(Object.assign({}, L, { moves: 99 }), L.seed !== undefined ? L.seed : 7), C = s.C, R = s.R;
  const f = { rado: 0, fitto: 0, regali: 0, vasi: 0, colpi: 0, zolle: 0, rovi: 0, formiche: 0, massi: 0, fuoco: 0, lanterne: 0, farfalle: 0, pezzi: 0 };
  s.grid.forEach(x => {
    if (!x) return;
    if (x.rock) f.massi++; else if (x.zolla) f.zolle++; else if (x.rovo) f.rovi++;
    else if (x.bush) { if (x.bush >= 2) f.fitto++; else f.rado++; f.colpi += x.bush; if (x.hide) f.regali++; }
    else if (x.vase) { f.vasi++; f.colpi += x.vase; }
    else if (x.ant) f.formiche++; else if (x.fire) f.fuoco++; else if (x.lamp) f.lanterne++;
    else if (x.g) { f.pezzi++; if (x.fly) f.farfalle++; }
  });
  f.palude = s.sw.reduce((a, b) => a + b, 0); f.ragnatele = s.web.reduce((a, b) => a + b, 0);
  f.piene = s.grid.filter(Boolean).length;
  const sp = L.spawn || [1], tot = sp.reduce((a, b) => a + b, 0);
  f.maxSpawn = sp.length; f.prob = g => (sp[g - 1] || 0) / tot;
  const semi = sp.reduce((a, w, k) => a + (w / tot) * Math.pow(2, k), 0);
  f.fare = (L.goals || []).reduce((a, g) => a + (g.make ? (g.n || 1) * Math.pow(2, g.make - 1) : 0), 0) / semi;   /* mosse di soli pezzi da fare */
  f.nFare = (L.goals || []).filter(g => g.make).length; f.nObj = (L.goals || []).length;
  f.famiglie = ['rado|fitto', 'vasi', 'zolle', 'rovi', 'palude', 'fuoco', 'farfalle', 'ragnatele', 'lanterne', 'formiche', 'massi'].filter(k => k.split('|').some(q => f[q] > 0));
  return { f, s };
}

/* la prima mossa (e le prime due) non devono regalare un obiettivo: quanto di un obiettivo di ostacoli si fa al massimo */
function regalo(L) {
  let uno = 0, due = 0;
  const frac = s => Math.max(0, ...s.goals.filter(g => g.type !== 'make' && g.n >= 2).map(g => g.got / g.n));
  for (let c = 0; c < 5; c++) {
    const s = V.newGame(Object.assign({}, L, { moves: 99 }), L.seed !== undefined ? L.seed : 7);
    if (!V.canDrop(s, c)) continue; V.drop(s, c); uno = Math.max(uno, frac(s));
    for (let c2 = 0; c2 < 5; c2++) { const t = G.copia(s); if (t.done || !V.canDrop(t, c2)) continue; V.drop(t, c2); due = Math.max(due, frac(t)); }
  }
  return { uno, due };
}

/* controlli su come è fatto il tabellone. Restituisce l'elenco di quello che non va (vuoto = va bene) */
function controlli(L, cl) {
  const { f, s } = ingredienti(L), no = [], C = s.C;
  if (f.piene < TETTI.piene[cl]) no.push('tabellone troppo vuoto (' + f.piene + ')');
  if (f.colpi > TETTI.colpi[cl]) no.push('troppi colpi (' + f.colpi + ')');
  for (const k of ['zolle', 'formiche', 'massi', 'regali', 'fuoco', 'farfalle', 'ragnatele', 'lanterne']) if (f[k] > TETTI[k]) no.push('troppi: ' + k + ' (' + f[k] + ')');
  for (const k of ['rovi', 'palude']) if (f[k] > TETTI[k][cl]) no.push('troppi: ' + k + ' (' + f[k] + ')');
  if (f.famiglie.length > (cl === 'F' ? 1 : cl === 'N' ? 2 : 3)) no.push('troppe famiglie (' + f.famiglie.join(', ') + ')');
  /* obiettivi */
  if (f.nObj > 3) no.push('troppi obiettivi');
  if (cl === 'D' && f.nFare > 1) no.push('due obiettivi di pezzi in un difficile');
  if (cl === 'D' && f.nObj < 2) no.push('un difficile vuole 2–3 obiettivi');
  if (f.nFare === f.nObj && cl !== 'F') no.push('solo pezzi da fare');
  const top = Math.max(0, ...(L.goals || []).map(g => g.make || 0));
  (L.goals || []).forEach(g => { if (g.make && g.n > (g.make >= top ? 3 : g.make === top - 1 ? 4 : 6)) no.push('troppi pezzi da fare (' + g.n + '×' + g.make + ')'); });
  /* zolle e rovi: niente vicini con lo stesso pezzo (si libererebbero a catena), pezzi dentro che escono davvero */
  let rari = 0;
  s.grid.forEach((x, i) => {
    if (!x || !(x.zolla || x.rovo)) return;
    const r = Math.floor(i / C), c = i % C;
    NB.forEach(([dr, dc]) => { const y = V.at(s, r + dr, c + dc); if (y && (y.zolla || y.rovo) && y.hide === x.hide && (dr > 0 || dc > 0)) no.push('zolle vicine con lo stesso pezzo'); });
    const up = V.at(s, r - 1, c);                                       /* un pezzo più piccolo sopra la zolla si fa crescere fino al sepolto: non serve che esca */
    if (f.prob(x.hide) < 0.15 && !(up && up.g && up.g < x.hide)) rari++;
  });
  if (rari > (cl === 'D' ? 2 : 0)) no.push('pezzi sepolti rari (' + rari + ')');
  /* pezzi morti: più grandi di tutti quelli che cadono e inutili */
  const need = Math.max(0, ...(L.goals || []).map(g => g.make || 0));
  s.grid.forEach(x => { const g = x && (x.g || ((x.bush || x.rovo) && x.hide)); if (g && g > f.maxSpawn && g >= need) no.push('pezzo morto (' + g + ')'); });
  /* niente regali alla prima mossa */
  const rg = regalo(L);
  if (rg.uno > 0.34) no.push('la prima mossa fa ' + Math.round(rg.uno * 100) + '% di un obiettivo');
  if (rg.due > 0.5) no.push('due mosse fanno ' + Math.round(rg.due * 100) + '% di un obiettivo');
  return { no, f, regalo: rg };
}

/* quante mosse servono (liste ordinate); n = partite */
function misura(L, n) {
  n = n || { ist: 120, att: 100, esp: 40, cas: 80 };
  return { ist: G.servono(L, n.ist, 'istinto'), att: G.servono(L, n.att, 'attento'), esp: G.servono(L, n.esp, 'bravo'), cas: G.servono(L, n.cas, 'caso') };
}
const vince = G.vince;
const minM = (arr, p) => { for (let m = 1; m <= 150; m++) if (vince(arr, m) >= p) return m; return Infinity; };
const mediana = a => a[a.length >> 1];
/* le soglie delle classi (prima versione: da ritarare con le partite vere) */
const CLASSI = {
  F: { chi: 'ist', vince: 0.90, min: 10, max: 28, cas: 0.25 },
  N: { chi: 'ist', vince: 0.66, min: 12, max: 34, cas: 0.12, attMin: 0.85, istMax: 0.82 },
  D: { chi: 'att', vince: 0.70, min: 14, max: 36, cas: 0.06, istMax: 0.38 },
};
/* le mosse per la classe e perché no. Mai «esatte»: almeno 2 più della mediana dell'esperto */
function mosse(mis, cl, f) {
  const K = CLASSI[cl], no = [];
  const bravo = Math.min(mediana(mis.esp), mediana(mis.att));         /* chi gioca bene: il migliore fra esperto e attento (l'esperto di taratura.js a volte fa peggio) */
  const m = Math.max(minM(mis[K.chi], K.vince), bravo + 2);
  const mai = mis.ist.filter(x => x === Infinity).length / mis.ist.length;
  if (!(m >= K.min)) no.push('troppo corto (' + m + ')'); if (!(m <= K.max)) no.push('troppo lungo (' + m + ')');
  if (vince(mis.cas, m) > K.cas) no.push('si vince a caso (' + Math.round(vince(mis.cas, m) * 100) + '%)');
  /* niente fortuna: chi gioca bene vince 9 su 10; nei difficili (dove l'attento vince 7 su 10 per scelta) basta che esista una strada
     con 2 mosse di scorta (par, se chi chiama l'ha calcolato) */
  const best = Math.max(vince(mis.esp, m), vince(mis.att, m));
  if (cl !== 'D' && best < 0.9) no.push('fortuna: chi gioca bene vince ' + Math.round(best * 100) + '%');
  if (cl === 'D' && mis.par !== undefined && !(mis.par + 2 <= m)) no.push('fortuna: servono almeno ' + mis.par + ' mosse su ' + m);
  if (mai > 0.03) no.push('valanga: ' + Math.round(mai * 100) + '% di partite mai finite');
  if (K.attMin && vince(mis.att, m) < K.attMin) no.push('chi ragiona vince solo ' + Math.round(vince(mis.att, m) * 100) + '%');
  if (K.istMax && vince(mis.ist, m) > K.istMax) no.push(cl === 'D' ? 'pensare non serve: l\'istinto vince ' + Math.round(vince(mis.ist, m) * 100) + '%' : 'troppo facile per l\'istinto');
  if (f && cl !== 'F' && f.fare > 0.5 * m) no.push('i pezzi da fare valgono più di metà livello (' + f.fare.toFixed(0) + ' mosse su ' + m + ')');
  return { m, no, ist: vince(mis.ist, m), att: vince(mis.att, m), esp: vince(mis.esp, m), cas: vince(mis.cas, m), par: mis.par };
}

/* chi perde, perde per poco? quota media degli obiettivi fatti dall'istinto quando finisce le mosse */
function perPoco(L, m, games) {
  let tot = 0, n = 0;
  for (let k = 0; k < (games || 40); k++) {
    const s = V.newGame(Object.assign({}, L, { moves: m }), L.seed), rnd = V.rngOf((2000 + k) * 13 + 5);
    while (!s.done) { const c = G.scegli(s, 'istinto', rnd, G.TEMP.istinto); if (c < 0) break; V.drop(s, c); }
    if (s.done === 'win') continue;
    const a = s.goals.reduce((x, g) => x + Math.min(g.got, g.n), 0), b = s.goals.reduce((x, g) => x + g.n, 0);
    tot += a / b; n++;
  }
  return n ? tot / n : 1;
}

module.exports = { TETTI, CLASSI, ingredienti, regalo, controlli, misura, mosse, minM, mediana, perPoco, vince };
