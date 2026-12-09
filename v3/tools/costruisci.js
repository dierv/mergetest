/* Costruisce i livelli veri dal 31 all'800 (9/12/2026). L'utente, dopo le 10 prove miste: "io direi che ora possiamo costruitre e fare
   tutti i livello". All'inizio: "dobbiamo dettare delle regole (usando anche i vari impedimenti) per generare livelli fatti bene,
   calibrati e mai noiosi"; dopo le 80 prove: "mischia di piu gli ostacoli! non solo uno a livello, sarebbe forte anche avere 3 4 5
   ostacoli diversi per livello". Le regole vengono dai 160 livelli che ha giocato (doc del progetto claude/regole-livelli.md, §11–§12).

   CLASSE, dalla posizione nel blocco di 100 (come prima): il primo livello presenta la novità (facile, con la sua spiegazione; anche
   il 50 per le zolle e il 75 per i massi); un difficile ogni 6 e il 100°; subito dopo un difficile un facile di respiro; gli altri normali.

   MOSSE, dalla stima delle mosse che gli servono (giocatori simulati «attento» e «medio», regole.js), corretta per ostacolo con le sue
   partite: farfalle +17%, fuoco +13%, ragnatele +12%, palude −12%, lanterne −9%, formiche −4%, livelli cortissimi +17%.
     facile (e novità) = stima × 1,50   → al primo colpo quasi sempre, con mosse d'avanzo
     normale           = stima × 1,10 nel primo terzo del blocco, × 1,08 a metà, × 1,06 nell'ultimo terzo
     difficile         = stima × 0,88 → 0,86 → 0,84; il 100° × 0,82   → di solito due, tre tentativi
     nel primo blocco (31–100) +0,03.
   Mai «esatte»: sopra il minimo possibile (par) restano sempre il 40%, 30%, 22% delle mosse (almeno 6, 5, 4).

   TABELLONI: soprattutto misti (ricetta misto5 di ricette.js: da 2 a 5 ostacoli diversi, ognuno al suo piano), poi le figure di
   genera.js e le ricette fatte per un ostacolo. La novità del blocco spesso, di più all'inizio del blocco; gli ostacoli meno usati
   tornano più spesso; mai tre livelli di fila con gli stessi obiettivi; di solito ostacolo principale diverso dal livello prima.

   SCARTATI: coppie già pronte, tabellone che si svuota, scorciatoie (controlli3/4 di regole.js e prova4.js); fortuna (minimo
   possibile sotto 6 mosse o sotto il 35% della stima); poco da togliere; «o la va o la spacca» (all'attento una volta su dieci servono
   più di 1,7 volte le mosse del solito); valanghe (partite che non finiscono); chi gioca a caso vince troppo; classe che non regge coi
   giocatori simulati (facile: l'attento vince almeno 9 volte su 10; normale: almeno una su due, e chi gioca d'istinto non più di 8 su
   10; difficile: l'attento fra 15 e 75 su 100, l'istinto non più di 55); coda di soli pezzi da fare oltre il 60% della partita.

   Uso: node v3/tools/costruisci.js parte <da> <a> <out.json>      i livelli da..a, in ordine (si salva a ogni livello)
        node v3/tools/costruisci.js unisci p1.json p2.json …        scrive livelli.js (31–800) e tools/costruisci_dati.json */
'use strict';
const fs = require('fs'), path = require('path');
const GEN = require('./genera.js'), RIC = require('./ricette.js'), GIO = require('./giocatori.js'), R = require('./regole.js'), P3 = require('./prova3.js'), P4 = require('./prova4.js');
const VECCHI = require('../livelli.js');

/* ---- la classe ---- */
const kOf = n => (n - 1) % 100 + 1, blocco = n => Math.floor((n - 1) / 100);
const intro = n => n === 50 || n === 75 || (n > 100 && kOf(n) === 1);
const classe = n => intro(n) ? 'I' : kOf(n) % 6 === 0 || kOf(n) === 100 ? 'D' : kOf(n) > 1 && (kOf(n) - 1) % 6 === 0 ? 'F' : 'N';
const NOME = { I: 'novità', F: 'facile', N: 'normale', D: 'difficile' };

/* ---- gli ostacoli: quali ci sono a quel livello, e la novità ---- */
const SPEC = ['f', 'r', 's', 'x', 'y', 'w', 'l'];                     /* formiche 101, rovi 201, palude 301, fuoco 401, farfalle 501, ragnatele 601, lanterne 701 */
const dispo = n => ['b', 'v'].concat(n >= 50 ? ['z'] : [], n >= 75 ? ['m'] : [], SPEC.filter((k, i) => blocco(n) >= i + 1));
const novita = n => blocco(n) >= 1 ? SPEC[blocco(n) - 1] : n >= 75 ? 'm' : n >= 50 ? 'z' : null;
const OBIETTIVO = { f: 'ant', r: 'rovo', s: 'palude', y: 'farfalla', w: 'ragnatela', l: 'lanterna', z: 'zolla', v: 'vase', b: 'bush' };
const LETTERA = { ant: 'f', rovo: 'r', palude: 's', farfalla: 'y', ragnatela: 'w', lanterna: 'l', zolla: 'z', vase: 'v', bush: 'b' };
const gk = g => g.make ? 'p' : LETTERA[Object.keys(g)[0]] || '?';
const sameKind = (a, b) => a.goals.map(gk).join('') === b.goals.map(gk).join('');
const tipi = fam => fam.replace('D', '').length;

/* ---- la stima delle mosse che gli servono, con le correzioni per ostacolo (fit6.js, 160 livelli, 280 partite) ---- */
const CORR = { f: -0.04, r: 0.01, s: -0.12, x: 0.13, y: 0.17, w: 0.12, l: -0.09 }, CORTO = 0.17, BASE = 0.01;
function stima(fam, att, medio) {
  const N0 = P4.stima4(att, medio, fam.includes('f'));
  let e = BASE + (N0 < 11.5 ? CORTO : 0);
  for (const k in CORR) if (fam.includes(k)) e += CORR[k];
  return { N0, N: N0 * Math.exp(e) };
}
function fattore(n, cl) {
  const k = kOf(n), piu = blocco(n) === 0 ? 0.03 : 0;
  if (cl === 'I' || cl === 'F') return 1.5;
  if (cl === 'N') return (k <= 33 ? 1.10 : k <= 66 ? 1.08 : 1.06) + piu;
  return (k === 100 ? 0.82 : k <= 33 ? 0.88 : k <= 66 ? 0.86 : 0.84) + piu;
}
const BANDA = { I: [9, 17], F: [9.5, 17], N: [11, 24], D: [14, 28] };   /* la stima (corretta), per classe */
const margine = (cl, m) => Math.ceil(Math.max({ I: 6, F: 6, N: 5, D: 4 }[cl], { I: 0.40, F: 0.40, N: 0.30, D: 0.22 }[cl] * m));
const CASO = { I: 0.5, F: 0.5, N: 0.15, D: 0.06 }, LAVORO = { I: 5, F: 7, N: 9, D: 11 };

/* ---- strumenti ---- */
const ord = a => a.slice().sort((x, y) => x - y), med = a => a[a.length >> 1], quant = (a, p) => a[Math.min(a.length - 1, Math.floor(p * a.length))];
function partite(L, da, quante, kind, cap) { const o = []; for (let k = 0; k < quante; k++) o.push(GIO.gioca(L, 1000 + da + k, kind, cap)); return o; }
const senzaBuio = L => { const o = Object.assign({}, L); delete o.dark; return o; };   /* il buio è un velo: i pezzi sotto si vedono */
const cosa = t => t === '.' ? '.' : /^\d+$/.test(t) ? 'p' : /^\d+y$/.test(t) ? 'y' : t[0].toLowerCase();
const specchio = L => { let tot = 0, ok = 0; (L.map || []).forEach(r => { const c = r.split(' '); for (let i = 0; i < 2; i++) { tot++; if (cosa(c[i]) === cosa(c[4 - i])) ok++; } }); return tot ? ok / tot : 0; };

/* la novità del blocco (formiche, rovi, palude…): in quali livelli deve esserci per forza. Nel primo terzo del blocco 7 volte su 10,
   poi 45 su 100 (nella prima costruzione, senza obbligo, le formiche erano solo in 9 livelli su 100) */
const vuoleNovita = n => blocco(n) >= 1 && kOf(n) > 1 && RIC.rngOf(n * 31 + 7)() < (kOf(n) <= 33 ? 0.7 : 0.45);
/* ---- un tabellone candidato per il livello n (j = quale tentativo) ---- */
function scegliTipi(n, cl, rnd, uso, vuole) {
  const disp = dispo(n), nov = novita(n), k = kOf(n);
  if (cl === 'I') return ['b', nov].concat(n === 75 ? ['v'] : []);
  const q = Math.min(disp.length, (cl === 'F' ? [2, 3, 3, 3, 4] : cl === 'N' ? [3, 3, 4, 4, 5] : [3, 4, 4, 5, 5])[Math.floor(rnd() * 5)]);
  const out = ['b'];
  if (nov && (vuole || rnd() < (k <= 20 ? 0.8 : k <= 50 ? 0.6 : 0.45))) out.push(nov);
  const resto = disp.filter(x => !out.includes(x));
  while (out.length < q && resto.length) {                            /* gli ostacoli usati meno finora tornano più spesso */
    const w = resto.map(x => (SPEC.includes(x) ? 1.3 : 1) / (1 + 4 * (uso[x] || 0)));
    let u = rnd() * w.reduce((a, b) => a + b, 0), i = 0;
    for (; i < w.length - 1; i++) { u -= w[i]; if (u <= 0) break; }
    out.push(resto.splice(i, 1)[0]);
  }
  return out;
}
function candidato(n, j, uso, vuole) {
  const b = blocco(n), cl = classe(n), rnd = RIC.rngOf(n * 7919 + j * 104729 + 17), pick = a => a[Math.floor(rnd() * a.length)];
  const u = rnd(), w = cl === 'I' ? [1, 0] : [0.60, 0.25];
  let fonte = u < w[0] ? 'misto' : u < w[0] + w[1] ? 'figura' : 'ricetta', L = null;
  if (vuole && b === 2 && fonte === 'ricetta') fonte = 'misto';         /* i rovi non hanno una ricetta loro: li fanno i tabelloni misti */
  try {
    if (fonte === 'misto') {
      const tp = scegliTipi(n, cl, rnd, uso, vuole);
      const forma = cl === 'I' || cl === 'F' ? pick([0, 0, 1]) : cl === 'N' ? pick([0, 1, 1, 2]) : pick([0, 1, 2, 2]);
      const duro = cl === 'I' ? 0.1 * rnd() : cl === 'F' ? 0.1 + 0.3 * rnd() : cl === 'N' ? 0.3 + 0.5 * rnd() : 0.6 + 0.4 * rnd();
      const sagoma = cl === 'I' ? pick([0, 0, 2, 3]) : cl === 'D' ? pick([0, 0, 0, 1, 2, 3, 4]) : pick([0, 0, 1, 2, 3, 4]);   /* tabelloni non sempre rettangolari */
      if (tp.includes('f')) {                                          /* con le formiche: la loro ricetta (in fondo ai tabelloni misti non scendono) */
        L = RIC.crea('formiche5', n * 1000 + j, { blocco: b, tipi: tp.filter(x => 'bfvzm'.includes(x)), duro }); fonte = 'formiche5';
      } else L = RIC.crea('misto5', n * 1000 + j, { blocco: b, tipi: tp, forma, duro, sagoma });
    } else if (fonte === 'figura') {
      L = GEN.make(n, 700000 + n * 100 + j);
      if (L && L.comp) fonte = 'figura ' + L.comp; else fonte = 'genera';
    } else {
      const nomi = ['siepe3', 'sepolto', 'giardino'].concat(n >= 50 ? ['zolle'] : [], n >= 50 ? ['serra3', 'chiave3'] : [], n >= 75 ? ['massi3'] : [], b >= 1 ? ['formiche5'] : [], b >= 3 ? ['palude4'] : [],
        b >= 4 ? ['fuoco4'] : [], b >= 5 ? ['farfalle4'] : [], b >= 6 ? ['ragnatele4'] : [], b >= 7 ? ['lanterne4'] : []);
      const nv = b === 1 ? 'formiche5' : RIC.NOVITA4[b], nome = nv && (vuole || rnd() < 0.5) ? nv : pick(nomi);
      L = RIC.crea(nome, n * 1000 + 500 + j, { blocco: b, duro: cl === 'D' ? 0.6 + 0.4 * rnd() : cl === 'F' ? 0.3 * rnd() : 0.3 + 0.5 * rnd(), tipi: nome === 'formiche5' ? ['b', 'f'].concat(dispo(n).filter(x => 'vzm'.includes(x) && rnd() < 0.5)) : undefined });
      fonte = nome;
    }
  } catch (e) { return null; }
  if (!L || !L.map || !L.goals || !L.goals.length) return null;
  const fam = P4.famiglie(L), disp = dispo(n);
  if ([...fam.replace('D', '')].some(x => !disp.includes(x))) return null;   /* ostacoli che a quel livello non sono ancora arrivati */
  if (fam.includes('D') !== fam.includes('l')) return null;
  if (cl === 'I') {                                                   /* la novità: c'è, ed è il primo obiettivo; e il pezzo nuovo da fare */
    const nov = novita(n), gn = nov === 'm' || nov === 'x' ? null : OBIETTIVO[nov];
    if (!fam.includes(nov)) return null;
    let goals = L.goals.filter(g => !g.make).sort((a, c) => (gn && c[gn] ? 1 : 0) - (gn && a[gn] ? 1 : 0)).slice(0, 2);
    if (gn && !goals.some(g => g[gn])) return null;
    if (b >= 1) goals.push({ make: 5 + b, n: 1 });
    L.goals = goals;
    const mk = goals.filter(g => g.make).map(g => g.make);
    if (mk.length) { const sp = L.spawn.slice(0, Math.min(...mk) - 1); if (sp.some(x => x > 0)) L.spawn = sp; }
  }
  L.seed = 1000 + n * 7919;                                           /* la stessa sequenza di pezzi del gioco (livelli.js) */
  return { L, fonte, fam, comp: L.comp || null };
}

/* quanti ostacoli diversi almeno (l'utente: "sarebbe forte anche avere 3 4 5 ostacoli diversi per livello"): nei normali e nei difficili
   almeno 3 quando ci sono; ogni tanto (non più di uno ogni quattro) un normale con 2, per respirare; nei facili almeno 2 */
function minTipi(n, cl, fatti) {
  const d = dispo(n).length;
  if (cl === 'I') return 1;
  if (cl === 'F') return Math.min(2, d);
  if (cl === 'N' && fatti.slice(-3).every(f => f.info.tipi >= 3)) return Math.min(2, d);
  return Math.min(3, d);
}
/* ---- i controlli che non costano niente ---- */
function strutturale(L, n, cl) {
  if (GEN.hasPairs(L) || !GEN.solidStart(L)) return 'coppie pronte o si svuota';
  if (L.goals.some(g => g.zolla) && !L.map.some(r => /\bz\d/.test(r))) return 'obiettivo senza zolle';
  const c = P4.controlli4(L, blocco(n), cl === 'I');
  if (c.no.length) return c.no[0];
  return { celle: c.celle };
}

/* ---- la misura (giocatori simulati), le mosse e i controlli che costano ---- */
function misura(L, n, cl, ril) {
  const fam = P4.famiglie(L), Lv = senzaBuio(L), [lo, hi] = BANDA[cl];
  const qa = partite(Lv, 0, 12, 'attento', 100), qm = partite(Lv, 0, 12, 'medio', 70);
  const q = stima(fam, med(ord(qa)), med(ord(qm)));
  if (!isFinite(q.N) || q.N < lo * (ril ? 0.75 : 0.9) || q.N > hi * (ril ? 1.25 : 1.1)) return { no: 'lunghezza' };
  const att = ord(qa.concat(partite(Lv, 12, 88, 'attento', 100))), medio = ord(qm.concat(partite(Lv, 12, 48, 'medio', 70)));
  const s = stima(fam, med(att), med(medio));
  if (!isFinite(s.N) || s.N < lo * (ril ? 0.8 : 1) || s.N > hi * (ril ? 1.2 : 1)) return { no: 'lunghezza' };
  const m = Math.round(fattore(n, cl) * s.N);
  if (m < 10 || m > 32) return { no: 'mosse' };
  const p = GIO.par(Lv, 80);
  if (!isFinite(p)) return { no: 'par' };
  if (p + margine(cl, m) > m) return { no: 'mosse esatte' };
  if (p < (cl === 'I' ? 5 : 6) || p < 0.35 * s.N0) return { no: 'fortuna' };
  const W = P4.lavoro(L);
  if (W < LAVORO[cl] * (ril ? 0.7 : 1)) return { no: 'leggero' };
  if (quant(att, 0.9) / med(att) > (ril ? 2 : 1.7)) return { no: 'o la va o la spacca' };
  if (att.filter(v => v === Infinity).length / att.length > 0.05) return { no: 'valanga' };
  const ist = ord(partite(Lv, 0, 60, 'istinto', 100)), maiIst = ist.filter(v => v === Infinity).length / ist.length;
  if (maiIst > (fam.includes('r') ? 0.35 : fam.includes('f') ? 0.12 : 0.04)) return { no: 'valanga istinto' };
  const cas = ord(partite(Lv, 0, 60, 'caso', 110));
  const vA = GIO.vince(att, m), vI = GIO.vince(ist, m), vC = GIO.vince(cas, m), r = ril ? 0.1 : 0, lant = fam.includes('l');
  if (vC > CASO[cl] + r / 2) return { no: 'a caso' };
  if (cl === 'I' || cl === 'F') { if (vA < (lant ? 0.7 : 0.9) - r || vI < (lant ? 0.4 : 0.55) - r) return { no: 'classe' }; }
  else if (cl === 'N') { if (vA < 0.5 - r || vI > 0.8 + r) return { no: 'classe' }; }
  else if (vA < 0.15 || vA > 0.75 + r || vI > 0.55 + r) return { no: 'classe' };
  const cd = P3.coda(Lv, 10);
  if (cd > 0.6) return { no: 'coda' };
  return { m, N: s.N, N0: s.N0, par: p, W, att: vA, ist: vI, caso: vC, coda: cd, utente: R.pVince(m, s.N) };
}

/* quanto due tabelloni si somigliano: righe con gli stessi ostacoli negli stessi posti (dal basso, senza le righe di soli pezzi) e
   la stessa sagoma (altezza delle colonne) */
const righe = L => L.map.slice().reverse().map(r => r.split(' ').map(cosa).join(''));
const altezze = L => { const rr = righe(L); return [0, 1, 2, 3, 4].map(c => { let h = 0; rr.forEach((r, i) => { if (r[c] !== '.') h = i + 1; }); return h; }).join(''); };
function simile(a, b) { const ra = righe(a), rb = righe(b); let n = 0; ra.forEach((r, i) => { if (r !== 'ppppp' && r === rb[i]) n++; }); return n + (altezze(a) === altezze(b) ? 1 : 0); }
/* ---- quale tenere fra i buoni ---- */
function voto(c, r, st, fatti, n, cl) {
  const L = c.L, fam = c.fam, prev = fatti[fatti.length - 1], k = kOf(n), nov = novita(n);
  let v = specchio(L) + Math.min(22, st.celle) / 44 - 0.3 * r.coda + 0.25 * Math.min(5, tipi(fam));   /* l'utente: più ostacoli diversi */
  if (cl === 'F' && tipi(fam) > 3) v -= 0.4;
  if (nov && fam.includes(nov)) v += k <= 20 ? 0.8 : 0.35;
  if (prev) {
    if (gk(L.goals[0]) === gk(prev.L.goals[0])) v -= 0.6;
    if (sameKind(L, prev.L)) v -= 0.5;
    if (prev.info.ostacoli === fam) v -= 0.6;
    if (prev.info.fonte === c.fonte && c.fonte !== 'misto') v -= 0.4;
  }
  if (c.comp && fatti.slice(-10).some(f => f.info.figura === c.comp)) v -= 0.8;
  [0.5, 0.3, 0.15].forEach((p, i) => { const f = fatti[fatti.length - 1 - i]; if (f && f.L.map) v -= p * simile(L, f.L); });   /* mai noiosi: diverso dai livelli appena prima */
  return v;
}

/* ---- un livello ---- */
function livello(n, fatti) {
  const cl = classe(n), prev = fatti[fatti.length - 1], prev2 = fatti[fatti.length - 2];
  const uso = {}; fatti.forEach(f => [...new Set(f.info.ostacoli)].forEach(x => { uso[x] = (uso[x] || 0) + 1 / fatti.length; }));
  const buoni = [], scarti = {}, vuole = vuoleNovita(n), nov = novita(n);
  let provati = 0;
  for (const ril of [0, 1]) {
    for (let j = ril * 1000; j < ril * 1000 + 260 && buoni.length < 3; j++) {
      if (buoni.length && j - ril * 1000 >= 80) break;
      const c = candidato(n, j, uso, vuole && j - ril * 1000 < 200); if (!c) continue;
      if (vuole && !ril && j < 200 && !c.fam.includes(nov)) continue;   /* qui ci vuole la novità del blocco */
      if (tipi(c.fam) < minTipi(n, cl, fatti) - ril) continue;
      const st = strutturale(c.L, n, cl); if (typeof st === 'string') { scarti[st] = (scarti[st] || 0) + 1; continue; }
      if (prev && prev2 && sameKind(c.L, prev.L) && sameKind(c.L, prev2.L)) continue;   /* mai tre di fila con gli stessi obiettivi */
      provati++;
      const r = misura(c.L, n, cl, ril);
      if (r.no) { scarti[r.no] = (scarti[r.no] || 0) + 1; continue; }
      buoni.push({ c, r, st, v: voto(c, r, st, fatti, n, cl), ril });
    }
    if (buoni.length) break;
  }
  const V0 = VECCHI[n - 1];
  if (!buoni.length) {                                                /* niente: resta il livello di prima (non dovrebbe succedere) */
    console.log(String(n).padStart(3), 'NESSUN TABELLONE: resta quello di prima', JSON.stringify(scarti));
    return { n, L: V0, info: { n, classe: NOME[cl], vecchio: true, ostacoli: P4.famiglie(V0) }, scarti };
  }
  const best = buoni.sort((a, b) => b.v - a.v)[0], L = best.c.L, r = best.r;
  const out = { sec: V0.sec, name: V0.name, moves: r.m };
  if (cl === 'D') out.hard = true;
  if (cl === 'I') out.easy = true;
  out.spawn = L.spawn;
  if (cl === 'I' && V0.hint) out.hint = V0.hint;
  out.goals = L.goals; out.map = L.map;
  if (L.dark) out.dark = L.dark;
  const r2 = x => Math.round(x * 100) / 100;
  const info = { n, classe: NOME[cl], fonte: best.c.fonte, figura: best.c.comp, ostacoli: best.c.fam, tipi: tipi(best.c.fam), mosse: r.m, stima: r2(r.N), stima0: r2(r.N0),
    fattore: fattore(n, cl), par: r.par, lavoro: r2(r.W), utente: r2(r.utente), attento: r2(r.att), istinto: r2(r.ist), caso: r2(r.caso), coda: r2(r.coda), rilassato: best.ril, provati };
  const ob = L.goals.map(g => g.make ? g.n + '×' + g.make : gk(g)).join(' ');
  console.log(String(n).padStart(3), NOME[cl].padEnd(9), info.ostacoli.padEnd(7), 'mosse', String(r.m).padStart(2), 'stima', r.N.toFixed(1).padStart(5), 'par', String(r.par).padStart(2),
    'lui', String(Math.round(100 * r.utente)).padStart(3) + '%', 'att', String(Math.round(100 * r.att)).padStart(3) + '%', 'ist', String(Math.round(100 * r.ist)).padStart(3) + '%',
    (best.c.fonte || '').padEnd(16).slice(0, 16), ob.padEnd(12), '|', L.map.join(' / '), best.ril ? '(rilassato)' : '', 'provati', provati, provati > 12 ? JSON.stringify(scarti) : '');
  return { n, L: out, info };
}

function parte(da, a, file) {
  let fatti = [];
  try { fatti = JSON.parse(fs.readFileSync(file, 'utf8')).filter(f => f.n >= da && f.n <= a); } catch (e) { fatti = []; }   /* riparte da dov'era */
  const t0 = Date.now();
  for (let n = da; n <= a; n++) {
    if (fatti.some(f => f.n === n)) continue;
    fatti.push(livello(n, fatti.filter(f => f.n < n)));
    fatti.sort((x, y) => x.n - y.n);
    fs.writeFileSync(file, JSON.stringify(fatti));
  }
  console.log('fatto', da + '–' + a, 'in', Math.round((Date.now() - t0) / 1000), 's');
}

/* ---- tutti insieme: livelli.js ---- */
function unisci(files) {
  const tutti = [].concat(...files.map(f => JSON.parse(fs.readFileSync(f, 'utf8')))).sort((x, y) => x.n - y.n);
  const per = new Map(tutti.map(f => [f.n, f]));
  for (let n = 31; n <= 800; n++) if (!per.has(n)) throw new Error('manca il livello ' + n);
  const lista = []; for (let n = 31; n <= 800; n++) lista.push(per.get(n));
  const f = path.join(__dirname, '..', 'livelli.js');
  let src = fs.readFileSync(f, 'utf8');
  const MARK0 = src.match(/    \/\* ---- generati da tools\/[a-z]+\.js[^\n]*\*\/\n/);
  if (!MARK0) throw new Error('segno dei livelli generati non trovato');
  const MARK = '    /* ---- generati da tools/costruisci.js (dal 31 all\'800, 9/12/2026: regole tarate sulle partite dell\'utente) ---- */\n';
  const q = t => t.includes("'") ? JSON.stringify(t) : `'${t}'`;
  const show = L => {
    const parts = [`sec: ${L.sec}`, `name: ${q(L.name)}`, `moves: ${L.moves}`];
    if (L.hard) parts.push('hard: true');
    if (L.easy) parts.push('easy: true');
    parts.push(`spawn: [${L.spawn.join(', ')}]`);
    if (L.hint) parts.push(`hint: '${L.hint.replace(/'/g, "\\'")}'`);
    parts.push('goals: [' + L.goals.map(g => g.make ? `{ make: ${g.make}, n: ${g.n} }` : `{ ${Object.keys(g)[0]}: true }`).join(', ') + ']');
    if (L.map) parts.push('map: [' + L.map.map(r => `'${r}'`).join(', ') + ']');
    if (L.dark) parts.push('dark: [' + L.dark.map(r => `'${r}'`).join(', ') + ']');
    return '    { ' + parts.join(', ') + ' }';
  };
  const a = src.indexOf(MARK0[0]), b = src.indexOf('  ];', a);
  src = src.slice(0, a) + MARK + lista.map(x => show(x.L)).join(',\n') + '\n' + src.slice(b);
  fs.writeFileSync(f, src);
  delete require.cache[require.resolve(f)];
  const nuovi = require(f);
  console.log('scritti in livelli.js:', nuovi.length, 'livelli');
  fs.writeFileSync(path.join(__dirname, 'costruisci_dati.json'), '[\n' + lista.map(x => JSON.stringify(x.info)).join(',\n') + '\n]\n');
  /* riassunto */
  const cl = {}, tp = {}, vec = lista.filter(x => x.info.vecchio).length, ril = lista.filter(x => x.info.rilassato).length;
  lista.forEach(x => { cl[x.info.classe] = (cl[x.info.classe] || 0) + 1; tp[x.info.tipi] = (tp[x.info.tipi] || 0) + 1; });
  console.log('classi', JSON.stringify(cl), '| ostacoli diversi per livello', JSON.stringify(tp), '| rimasti come prima', vec, '| con i controlli allargati', ril);
}

module.exports = { classe, dispo, novita, stima, fattore, margine, candidato, strutturale, misura, livello, CORR };
if (require.main !== module) return;
if (process.argv[2] === 'parte') parte(+process.argv[3], +process.argv[4], process.argv[5]);
else if (process.argv[2] === 'unisci') unisci(process.argv.slice(3));
