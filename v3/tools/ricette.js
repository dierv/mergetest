/* Ricette dei tabelloni per le regole nuove (8/12/2026; vedi regole.js e claude/regole-livelli.md).
   I tabelloni di genera.js passano di rado i controlli nuovi (7 su 560): qui si costruiscono apposta, già dentro le regole:
   - righe di pezzi piene, mai due uguali vicini (nemmeno col pezzo sepolto in una zolla o regalato in un cespuglio);
   - solo pezzi che cadono davvero (i tre gradini più bassi del blocco), niente pezzi morti;
   - ostacoli sotto i tetti; zolle vicine mai con lo stesso pezzo; nelle zolle pezzi che escono spesso (uno raro solo se `raro`);
   - pezzi da fare: al massimo uno, piccolo.
   Ogni ricetta è una famiglia di tabelloni; la classe (facile, normale, difficile) la dà poi la misura.
   Uso: crea(nome, seme, { blocco: 1 }) → livello senza mosse, oppure null. NOMI = le ricette. */
'use strict';

function rngOf(seed) {
  let a = seed >>> 0;
  return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const C = 5;
const val = t => { const m = /^(?:[zrbBsw])?(\d+)y?$/.exec(t || ''); return m ? +m[1] : 0; };   /* il pezzo che c'è o che uscirà da lì */
const isPc = t => /^\d+$/.test(t || '');

function crea(nome, seed, opt) {
  opt = opt || {};
  const rnd = rngOf(seed), b = opt.blocco === undefined ? 1 : opt.blocco, lo = 1 + b, top = 5 + b;
  const pick = a => a[Math.floor(rnd() * a.length)], chance = p => rnd() < p;
  const g = [];                                                       /* g[r][c], r = 0 in fondo */
  const at = (r, c) => (g[r] && c >= 0 && c < C ? g[r][c] : undefined) || '.';
  const row = r => { while (g.length <= r) g.push(['.', '.', '.', '.', '.']); return g[r]; };
  const near = (r, c) => [at(r - 1, c), at(r + 1, c), at(r, c - 1), at(r, c + 1)].map(val).filter(Boolean);
  /* un pezzo diverso da tutti i vicini (anche da quelli sepolti o regalati) */
  const pezzo = (r, c, tiers) => { const o = (tiers || [lo, lo + 1, lo + 2]).filter(v => !near(r, c).includes(v)); if (!o.length) return false; row(r)[c] = String(pick(o)); return true; };
  const pezzi = (r, cols) => (cols || [0, 1, 2, 3, 4]).every(c => pezzo(r, c));
  const cols = n => [0, 1, 2, 3, 4].sort(() => rnd() - 0.5).slice(0, n).sort();
  const simm = pick([[0, 4], [1, 3], [0, 2, 4], [1, 2, 3], [0, 1, 3, 4], [2]]);   /* colonne a specchio: il tabellone è più bello */
  let regali = 0;
  const cesp = (r, c, pFitto) => { let t = chance(pFitto) ? 'B' : 'b'; if (regali < 2 && chance(0.12)) { const o = [lo, lo + 1, lo + 2].filter(v => !near(r, c).includes(v)); if (o.length) { t += pick(o); regali++; } } row(r)[c] = t; };
  const goals = [];
  const fare = p => { if (chance(p)) goals.push(chance(0.5) ? { make: top, n: 1 } : { make: top - 1, n: 2 }); };
  const duro = opt.duro === undefined ? rnd() : opt.duro;              /* 0…1: quanto è carico */

  if (nome === 'siepe') {                    /* muri a strati: pezzi sotto, una fila di cespugli, sopra vasi o altri cespugli */
    if (!pezzi(0)) return null;
    if (duro > 0.6 && !pezzi(1)) return null;
    const r = g.length;
    for (let c = 0; c < C; c++) cesp(r, c, 0.25 + 0.5 * duro);
    const sopra = pick(['vasi', 'radi', 'niente']);
    if (sopra === 'vasi') { simm.forEach(c => { row(r + 1)[c] = 'v' + (chance(0.3 + 0.4 * duro) ? '2' : ''); }); goals.push({ vase: true }); }
    if (sopra === 'radi') simm.forEach(c => cesp(r + 1, c, 0));
    goals.unshift({ bush: true }); fare(0.5);
  } else if (nome === 'sepolto') {           /* cespugli in fondo, sotto i pezzi: si colpiscono unendo il pezzo che ci sta sopra */
    for (let c = 0; c < C; c++) cesp(0, c, 0.3 + 0.5 * duro);
    if (!pezzi(1)) return null;
    if (duro > 0.5) { if (!pezzi(2, simm)) return null; }
    goals.push({ bush: true }); fare(0.6);
  } else if (nome === 'zolle') {             /* serrature: zolle fra i pezzi, coperte; per aprirle serve il pezzo giusto accanto */
    if (!pezzi(0)) return null;
    const zc = pick([[0, 4], [1, 3], [0, 2, 4], [1, 2, 3].filter(c => c !== 2), [0, 2], [2, 4]]);
    let rari = 0;
    for (const c of zc) {
      const o = [lo + 1, lo + 2].filter(v => !near(1, c).includes(v));
      if (!o.length) return null; const h = pick(o); if (h === lo + 2) rari++;
      row(1)[c] = 'z' + h;
    }
    for (let c = 0; c < C; c++) if (!zc.includes(c) && !pezzo(1, c)) return null;
    /* coperchi (8/12, l'utente sulle zolle scoperte: "la terra è praticamente inutile, in una mossa viene rimossa"): sopra ogni zolla un
       pezzo più piccolo di due gradini (va fatto crescere due volte: allora è uguale al sepolto e la zolla si apre) o un cespuglio */
    for (const c of zc) {
      const h = val(row(1)[c]);
      if (h - 2 >= lo && !near(2, c).includes(h - 2) && chance(0.6)) row(2)[c] = String(h - 2);
      else cesp(2, c, 0.3 + 0.4 * duro);
    }
    goals.push({ zolla: true }); if (g.some(r => r.some(t => /^[bB]/.test(t)))) goals.push({ bush: true });
    fare(goals.length < 2 ? 0.9 : 0.4);
  } else if (nome === 'formiche') {          /* serrature: le formiche scendono solo togliendo quello che hanno sotto */
    if (!pezzi(0)) return null;
    const alte = duro > 0.5;
    if (alte) { for (let c = 0; c < C; c++) cesp(1, c, 0.2); }
    const fc = pick([[0, 4], [1, 3], [2], [0, 2, 4]].filter(a => a.length <= (alte ? 2 : 3)));
    fc.forEach(c => { row(alte ? 2 : 1)[c] = 'f'; });
    if (!alte) { for (let c = 0; c < C; c++) if (!fc.includes(c)) cesp(1, c, 0.4); }
    goals.push({ ant: true }); goals.push({ bush: true }); fare(0.3);
  } else if (nome === 'massi') {             /* poco spazio: massi in mezzo, cespugli sopra e intorno */
    if (!pezzi(0)) return null;
    const mc = pick([[0, 4], [1, 3], [2], [0, 2, 4]]);
    mc.forEach(c => { row(1)[c] = 'm'; });
    for (let c = 0; c < C; c++) if (!mc.includes(c)) { if (chance(0.5)) cesp(1, c, 0.5 * duro); else if (!pezzo(1, c)) return null; }
    mc.forEach(c => { if (chance(0.7)) cesp(2, c, 0.3 + 0.4 * duro); });
    if (!g.some(r => r.some(t => /^[bB]/.test(t)))) cesp(2, mc[0], 0.5);
    goals.push({ bush: true }); fare(0.8);
  } else if (nome === 'vasi') {              /* vasi sopra i pezzi e fra i cespugli */
    if (!pezzi(0)) return null;
    const bc = pick([[0, 4], [1, 3], [0, 2, 4], []]);
    for (let c = 0; c < C; c++) { if (bc.includes(c)) cesp(1, c, 0.3 + 0.5 * duro); else if (!pezzo(1, c)) return null; }
    const vc = [0, 1, 2, 3, 4].filter(c => !bc.includes(c)); const pat = pick([[0, 4], [1, 3], [0, 2, 4], [1, 2, 3], [2]]).filter(c => vc.includes(c));
    if (!pat.length) return null;
    pat.forEach(c => { row(2)[c] = 'v' + (chance(0.2 + 0.5 * duro) ? (chance(0.3) ? '3' : '2') : ''); });
    goals.push({ vase: true }); if (bc.length) goals.push({ bush: true }); fare(goals.length < 2 ? 0.9 : 0.4);
  } else if (nome === 'chiave') {            /* difficile: zolle in fondo sotto una fila di cespugli, sopra vasi: prima il muro, poi la serratura */
    const zc = pick([[0, 4], [1, 3], [0, 2, 4]]);
    let rari = 0;
    for (let c = 0; c < C; c++) {
      if (zc.includes(c)) { const o = [lo, lo + 1].concat(opt.raro && !rari ? [lo + 2] : []).filter(v => !near(0, c).includes(v)); if (!o.length) return null; const h = pick(o); if (h === lo + 2) rari++; row(0)[c] = 'z' + h; }
      else if (!pezzo(0, c)) return null;
    }
    for (let c = 0; c < C; c++) cesp(1, c, 0.3 + 0.5 * duro);
    if (chance(0.6)) { simm.forEach(c => { row(2)[c] = 'v' + (chance(0.4) ? '2' : ''); }); goals.push({ vase: true }); }
    goals.unshift({ bush: true }); goals.unshift({ zolla: true });
  } else if (nome === 'giardino') {          /* tabellone pieno: pezzi, cespugli a scacchi e zolle, tre file */
    for (let r = 0; r < 3; r++) for (let c = 0; c < C; c++) {
      const scacco = (r + c) % 2 === 1;
      if (scacco && r > 0) cesp(r, c, 0.2 + 0.5 * duro); else if (!pezzo(r, c)) return null;
    }
    if (chance(0.5)) { const c = pick([0, 2, 4]); const o = [lo, lo + 1].filter(v => !near(0, c).includes(v)); if (o.length) { row(0)[c] = 'z' + pick(o); goals.push({ zolla: true }); } }
    goals.unshift({ bush: true }); fare(0.6);
  } else return null;

  /* niente caselle sospese: pezzi, vasi e formiche cadono, devono poggiare su qualcosa */
  for (let r = 1; r < g.length; r++) for (let c = 0; c < C; c++) if (/^(\d|v|f)/.test(g[r][c]) && g[r - 1][c] === '.') return null;
  /* nessun pezzo uguale a un vicino (anche sepolto o regalato): niente coppie già pronte */
  for (let r = 0; r < g.length; r++) for (let c = 0; c < C; c++) { const v = val(g[r][c]); if (v && (v === val(at(r + 1, c)) || v === val(at(r, c + 1)))) return null; }
  const L = { sec: b + 2, sp: 1, spawn: Array(b).fill(0).concat(chance(0.4) ? [6, 3, 1] : [8, 4, 2, 1]), goals, map: g.slice().reverse().map(r => r.join(' ')), ricetta: nome };
  /* il pezzo da fare non cade mai e non sta sul tabellone */
  const mk = goals.filter(q => q.make).map(q => q.make);
  if (mk.length) { const m = Math.min(...mk), sp = L.spawn.slice(0, m - 1); if (sp.some(x => x > 0)) L.spawn = sp; }
  return L;
}
const NOMI = ['siepe', 'sepolto', 'zolle', 'formiche', 'massi', 'vasi', 'chiave', 'giardino'];
module.exports = { crea, NOMI, rngOf };
