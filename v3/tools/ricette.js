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
  } else if (nome === 'serra3') {            /* v3: zolle chiuse sotto i cespugli, sopra una o due file piene di pezzi (la 7 delle «regole nuove», votata «giusta») */
    if (!pezzi(0)) return null;
    if (duro > 0.35 && !pezzi(1)) return null;
    const r = g.length, zc = pick([[0, 4], [1, 3], [0, 2, 4], [0, 2, 4]]);
    for (const c of zc) { const o = [lo + 1, lo + 2].filter(v => !near(r, c).includes(v)); if (!o.length) return null; row(r)[c] = 'z' + pick(o); }
    for (let c = 0; c < C; c++) if (!zc.includes(c) && !pezzo(r, c)) return null;
    for (const c of zc) cesp(r + 1, c, 0.4 + 0.4 * duro);
    if (chance(0.5)) { const altre = [0, 1, 2, 3, 4].filter(c => !zc.includes(c)); altre.forEach(c => { if (chance(0.6)) cesp(r + 1, c, 0.2); }); }
    if (duro > 0.6) zc.forEach(c => { if (chance(0.6)) row(r + 2)[c] = 'v' + (chance(0.4) ? '2' : ''); });
    goals.push({ zolla: true }); goals.push({ bush: true });
    if (g.some(rw => rw.some(t => /^v/.test(t)))) goals.push({ vase: true }); else if (chance(0.7)) goals.push({ make: top, n: 1 });
  } else if (nome === 'chiave3') {           /* v3: zolle sotto una fila intera di cespugli con i vasi sopra, su una fila piena di pezzi (la 3 delle «regole nuove», «giusta») */
    if (!pezzi(0)) return null;
    const zc = pick([[0, 4], [1, 3], [0, 2, 4]]);
    for (const c of zc) { const o = [lo + 1, lo + 2].filter(v => !near(1, c).includes(v)); if (!o.length) return null; row(1)[c] = 'z' + pick(o); }
    for (let c = 0; c < C; c++) if (!zc.includes(c) && !pezzo(1, c)) return null;
    for (let c = 0; c < C; c++) cesp(2, c, 0.3 + 0.5 * duro);
    const conVasi = chance(0.6);
    if (conVasi) simm.forEach(c => { row(3)[c] = 'v' + (chance(0.4) ? '2' : ''); });
    goals.push({ zolla: true }); goals.push({ bush: true }); goals.push(conVasi ? { vase: true } : { make: top, n: 1 });
  } else if (nome === 'siepe3') {            /* v3: due file di cespugli una sull'altra (come il 159 e la 3 della serie 2), su una fila piena di pezzi */
    if (!pezzi(0)) return null;
    for (let c = 0; c < C; c++) cesp(1, c, 0.35 + 0.4 * duro);
    const sopra = pick([[0, 2, 4], [1, 3], [0, 1, 3, 4], [1, 2, 3], [0, 1, 2, 3, 4]]);
    sopra.forEach(c => cesp(2, c, 0.15 + 0.3 * duro));
    const conVasi = chance(0.45);
    if (conVasi) sopra.filter((_, i) => i % 2 === 0).forEach(c => { row(3)[c] = 'v' + (chance(0.4) ? '2' : ''); });
    goals.push({ bush: true }); if (conVasi) goals.push({ vase: true });
    if (chance(conVasi ? 0.6 : 0.9)) goals.push({ make: top, n: 1 });
  } else if (nome === 'massi3') {            /* v3: massi fra i cespugli fitti, altri cespugli sopra, due file piene di pezzi sotto */
    if (!pezzi(0)) return null;
    if (duro > 0.4 && !pezzi(1)) return null;
    const r = g.length, mc = pick([[1, 3], [0, 4], [2]]);
    for (let c = 0; c < C; c++) { if (mc.includes(c)) row(r)[c] = 'm'; else cesp(r, c, 0.4 + 0.4 * duro); }
    [0, 1, 2, 3, 4].filter(c => !mc.includes(c)).forEach(c => { if (chance(0.55)) cesp(r + 1, c, 0.2); });
    mc.forEach(c => { if (chance(0.5)) cesp(r + 1, c, 0.3); });
    goals.push({ bush: true }); goals.push({ make: top, n: chance(0.35) ? 2 : 1 });
  } else if (nome === 'formiche3') {         /* v3, di prova: formiche sopra una fila di cespugli (i giocatori simulati non le sanno giudicare bene) */
    if (!pezzi(0)) return null;
    for (let c = 0; c < C; c++) cesp(1, c, 0.3 + 0.3 * duro);
    const fc3 = pick([[1, 3], [0, 4], [2], [0, 2, 4]]);
    if (opt.duro !== undefined && duro > 0.65) [0, 1, 2, 3, 4].filter(c => !fc3.includes(c)).forEach(c => cesp(2, c, 0.4));   /* v4, più carico: cespugli anche fra le formiche */
    fc3.forEach(c => { row(2)[c] = 'f'; });
    goals.push({ ant: true }); goals.push({ bush: true }); if (chance(0.5)) goals.push({ make: top, n: 1 });
  } else if (nome === 'formiche5') {         /* 9/12 (livelli veri): formiche sopra una siepe bassa con un varco, su una sola fila di pezzi
                                                (zolle fra i pezzi, massi in fondo al varco, vasi accanto alle formiche). Più in fondo i
                                                giocatori simulati ci mettevano 40–140 mosse a farle scendere. Mai formiche sopra un masso
                                                (non scendono più) o sopra una zolla */
    const K = opt.tipi || ['b', 'f'], ha = k => K.includes(k), A = [0, 4], B = [1, 3], Cn = [2], gruppi = [A, B, Cn];
    const varco = pick(gruppi), mc = ha('m') ? varco : [];
    const zc = ha('z') ? pick(gruppi.filter(x => x !== varco)) : [];
    const fOpz = gruppi.filter(x => x !== varco && x !== zc); if (!fOpz.length) return null;
    const fc = pick(fOpz);
    for (const c of mc) row(0)[c] = 'm';
    for (const c of zc) { const o = [lo + 1, lo + 2].filter(v => !near(0, c).includes(v)); if (!o.length) return null; row(0)[c] = 'z' + pick(o); }
    for (let c = 0; c < C; c++) if (!zc.includes(c) && !mc.includes(c) && !pezzo(0, c)) return null;
    for (let c = 0; c < C; c++) if (!varco.includes(c)) { if (fc.includes(c)) row(1)[c] = 'b'; else cesp(1, c, 0.3 + 0.5 * duro); }   /* sotto le formiche un cespuglio rado, senza regali */
    fc.forEach(c => { row(2)[c] = 'f'; });
    /* sotto ogni formica, in fondo, un pezzo con accanto almeno un altro pezzo (non masso né zolla): se no non si toglie e la formica resta lì */
    if (fc.some(c => ![c - 1, c + 1].some(d => d >= 0 && d < C && /^\d+$/.test(row(0)[d])))) return null;
    if (ha('v')) { const vc = gruppi.filter(x => x !== varco && x !== fc); if (vc.length) pick(vc).forEach(c => { row(2)[c] = 'v' + (chance(0.3 + 0.4 * duro) ? '2' : ''); }); }
    goals.push({ ant: true });
    ['z', 'v', 'b'].filter(k => ha(k) && (k !== 'v' || g.some(rw => rw.some(t => /^v/.test(t))))).sort(() => rnd() - 0.5).slice(0, 2).forEach(k => goals.push({ [{ z: 'zolla', v: 'vase', b: 'bush' }[k]]: true }));
    if (goals.length < 3 && chance(0.4)) goals.push({ make: top, n: 1 });
  } else if (nome === 'palude4') {           /* v4 (8/12 notte, «proviamo ogni ostacolo»): palude in fondo, sotto una fila piena di pezzi; sopra, cespugli */
    /* almeno 3 caselle di palude, con sopra pezzi non piccoli: i più bassi spariscono in poche mosse e il tabellone si svuota */
    const sc = pick([[0, 2, 4], [1, 2, 3], [0, 1, 3, 4], [0, 2, 4]]);
    for (let c = 0; c < C; c++) { if (!pezzo(0, c, sc.includes(c) ? [lo + 1, lo + 2] : null)) return null; if (sc.includes(c)) row(0)[c] = 's' + row(0)[c]; }
    if (!pezzi(1)) return null;
    if (duro > 0.25) simm.forEach(c => cesp(2, c, 0.3 + 0.5 * duro));
    if (duro > 0.7 && g.length > 2) simm.filter((_, i) => i % 2 === 0).forEach(c => { row(3)[c] = 'v' + (chance(0.5) ? '2' : ''); });
    goals.push({ palude: true }); if (g.length > 2) goals.push({ bush: true }); if (g.length > 3) goals.push({ vase: true }); else if (chance(g.length > 2 ? 0.5 : 0.9)) goals.push({ make: top, n: 1 });
  } else if (nome === 'fuoco4') {            /* v4: cespugli su una fila di pezzi, col fuoco in cima: finché brucia, lì accanto i pezzi spariscono */
    if (!pezzi(0)) return null;
    for (let c = 0; c < C; c++) cesp(1, c, 0.3 + 0.4 * duro);
    const fc = pick([[2], [2], [0, 4], [1, 3]]);
    [0, 1, 2, 3, 4].filter(c => !fc.includes(c)).forEach(c => { if (chance(0.55)) cesp(2, c, 0.2); });
    fc.forEach(c => { row(2)[c] = 'x' + pick([5, 6, 7]); });
    goals.push({ bush: true }); if (chance(0.3)) { [0, 1, 2, 3, 4].filter(c => at(2, c) !== '.' && !fc.includes(c)).filter((_, i) => i % 2 === 0).forEach(c => { row(3)[c] = 'v'; }); if (g.some(rw => rw.includes('v'))) goals.push({ vase: true }); }
    if (goals.length < 2 || chance(0.4)) goals.push({ make: top, n: 1 });
  } else if (nome === 'farfalle4') {         /* v4: farfalle sui pezzi della seconda fila, coi cespugli sopra */
    if (!pezzi(0) || !pezzi(1)) return null;
    const fc = pick([[0, 4], [1, 3], [0, 2, 4], [2]]);
    fc.forEach(c => { row(1)[c] += 'y'; });
    [0, 1, 2, 3, 4].filter(c => !fc.includes(c)).forEach(c => cesp(2, c, 0.3 + 0.4 * duro));
    if (duro > 0.6) fc.forEach(c => { if (chance(0.5)) cesp(2, c, 0.2); });
    goals.push({ farfalla: true }); goals.push({ bush: true }); if (chance(0.5)) goals.push({ make: top, n: 1 });
  } else if (nome === 'ragnatele4') {        /* v4: ragnatele sospese sopra i cespugli: quello che cade lì si ferma */
    if (!pezzi(0)) return null;
    for (let c = 0; c < C; c++) cesp(1, c, 0.3 + 0.4 * duro);
    const wc = pick([[0, 4], [1, 3], [0, 2, 4], [2], [1, 2, 3]]), alto = chance(0.5) ? 3 : 2;   /* con una casella vuota sotto, oppure appoggiate ai cespugli */
    wc.forEach(c => { row(alto)[c] = 'w' + (chance(0.4) ? pick([lo, lo + 1, lo + 2]) : ''); });
    if (duro > 0.6 && alto === 3) [0, 1, 2, 3, 4].filter(c => !wc.includes(c)).forEach(c => cesp(2, c, 0.5));   /* più carico: altri cespugli fra le ragnatele */
    goals.push({ ragnatela: true }); goals.push({ bush: true }); if (chance(0.5)) goals.push({ make: top, n: 1 });
  } else if (nome === 'lanterne4') {         /* v4: lanterne fra i cespugli, col buio intorno (come lo mette genera.js: fino a 2 passi da ogni lanterna) */
    if (!pezzi(0)) return null;
    if (duro > 0.5 && !pezzi(1)) return null;
    const r = g.length, lc = pick([[1, 3], [2], [0, 4], [0, 2, 4]]);
    for (let c = 0; c < C; c++) { if (lc.includes(c)) row(r)[c] = 'l'; else cesp(r, c, 0.3 + 0.4 * duro); }
    if (duro > 0.65) { for (let c = 0; c < C; c++) cesp(r + 1, c, 0.5); }                                  /* più carico: un'altra fila di cespugli sopra */
    else if (chance(0.5)) [0, 1, 2, 3, 4].filter(c => !lc.includes(c)).forEach(c => { if (chance(0.5)) cesp(r + 1, c, 0.2); });
    goals.push({ lanterna: true }); goals.push({ bush: true }); if (chance(0.5)) goals.push({ make: top, n: 1 });
  } else if (nome === 'misto5') {
    /* v5 (8/12 notte, l'utente: "mischia di più gli ostacoli! non solo uno a livello, sarebbe forte anche avere 3 4 5 ostacoli diversi
       per livello"): da 3 a 5 ostacoli diversi, ognuno al suo piano. In fondo i pezzi (con la palude sotto); sopra, pezzi con zolle,
       massi e farfalle; poi i cespugli, coi rovi e la lanterna al posto di qualcuno; in cima vasi, formiche, fuoco e ragnatele.
       opt.tipi = gli ostacoli voluti (lettere: b v z m f r s x y w l), altrimenti a caso fra quelli del blocco; opt.quanti = quanti.
       opt.forma: 0 = siepe piena; 1 = siepe con un varco (al centro, o ai lati, o fra centro e lati: lì sotto niente zolle, che
       resterebbero scoperte, e sopra niente che cade); 2 = siepe piena e altri cespugli in cima, dove non c'è altro. */
    const disp = ['v', 'z', 'm'].concat(b >= 1 ? ['f'] : [], b >= 2 ? ['r'] : [], b >= 3 ? ['s'] : [], b >= 4 ? ['x'] : [], b >= 5 ? ['y'] : [], b >= 6 ? ['w'] : [], b >= 7 ? ['l'] : []);
    let K = opt.tipi ? opt.tipi.slice() : null;
    if (!K) { const n = opt.quanti || pick([3, 4, 4, 5]); K = ['b'].concat(disp.map(k => [rnd() * ('frsxywl'.includes(k) ? 0.6 : 1), k]).sort((p, q) => p[0] - q[0]).map(v => v[1]).slice(0, n - 1)); }
    const ha = k => K.includes(k), A = [0, 4], B = [1, 3], Cn = [2];
    const forma = opt.forma === undefined ? pick([0, 0, 1, 1, 2]) : opt.forma;
    /* il varco nella siepe: mai dove serve la lanterna (centro) */
    const varco = forma === 1 ? pick(ha('l') ? [A, B] : [A, B, Cn]) : [];
    /* piano 0: pezzi, e la palude sotto tre di loro (pezzi non piccoli, se no spariscono subito) */
    const sc = ha('s') ? pick([[0, 2, 4], [1, 2, 3]]) : [];
    for (let c = 0; c < C; c++) { if (!pezzo(0, c, sc.includes(c) ? [lo + 1, lo + 2] : null)) return null; if (sc.includes(c)) row(0)[c] = 's' + row(0)[c]; }
    /* piano 1: zolle, massi e pezzi; le farfalle sui pezzi. Le zolle mai sotto il varco */
    const liberi1 = [A, B, Cn], prendi1 = (no) => { const q = liberi1.filter(g => !no || g !== no); if (!q.length) return null; const g = q[Math.floor(rnd() * q.length)]; liberi1.splice(liberi1.indexOf(g), 1); return g; };
    const zc = ha('z') ? prendi1(varco.length ? varco : null) : [], mc = ha('m') ? prendi1() : [];
    if (!zc || !mc) return null;
    for (const c of mc) row(1)[c] = 'm';
    for (const c of zc) { const o = [lo + 1, lo + 2].filter(v => !near(1, c).includes(v)); if (!o.length) return null; row(1)[c] = 'z' + pick(o); }
    for (let c = 0; c < C; c++) if (!zc.includes(c) && !mc.includes(c) && !pezzo(1, c)) return null;
    if (ha('y')) { const yc = prendi1(); if (!yc) return null; yc.forEach(c => { row(1)[c] += 'y'; }); }
    /* piano 2: cespugli; la lanterna al centro, i rovi a coppia (non nel varco) */
    const rOpz = [A, B].filter(g => g !== varco), rc = ha('r') ? pick(rOpz) : [], lc = ha('l') ? Cn : [];
    for (let c = 0; c < C; c++) {
      if (varco.includes(c)) continue;
      if (lc.includes(c)) row(2)[c] = 'l';
      else if (rc.includes(c)) { const o = [lo, lo + 1, lo + 2].filter(v => !near(2, c).includes(v)); if (!o.length) return null; row(2)[c] = 'r' + pick(o); }
      else cesp(2, c, 0.3 + 0.5 * duro);
    }
    /* piano 3: in cima vasi, formiche, fuoco e ragnatele. Il fuoco non deve avere niente accanto; sul varco solo ragnatele (sospese) */
    const cima = ['v', 'f', 'x', 'w'].filter(ha), posti = [];
    if (ha('x')) { const fx = pick([Cn, A].filter(g => g !== varco)); fx.forEach(c => { row(3)[c] = 'x' + pick([5, 6, 7]); }); posti.push(fx === Cn ? A : Cn); }
    else posti.push(...[A, B, Cn].sort(() => rnd() - 0.5));
    for (const k of cima.filter(q => q !== 'x')) {
      const i = posti.findIndex(g => k === 'w' || g !== varco); if (i < 0) return null;
      const q = posti.splice(i, 1)[0], alto = k === 'w' && (q === varco ? true : chance(0.5));   /* la ragnatela: tutta sospesa o tutta appoggiata */
      q.forEach(c => { if (k === 'v') row(3)[c] = 'v' + (chance(0.3 + 0.4 * duro) ? '2' : ''); else if (k === 'f') row(3)[c] = 'f'; else if (alto) row(q === varco ? 3 : 4)[c] = 'w'; else row(3)[c] = 'w'; }); }
    if (forma === 2) posti.filter(g => g !== varco && (!ha('x') || g === B ? !ha('x') : false)).slice(0, 1).forEach(g => g.forEach(c => { if (at(3, c) === '.' && at(4, c) === '.') cesp(3, c, 0.2); }));   /* più carico: altri cespugli in cima (mai accanto al fuoco) */
    /* sagoma (9/12, l'utente: "livelli fatti bene, calibrati e mai noiosi"): si taglia la cima di qualche colonna, così il tabellone
       non è sempre un rettangolo. opt.sagoma: 1 = scala, 2 = coppa (bordi alti), 3 = monte (centro alto), 4 = denti. Le zolle restano
       coperte e la lanterna al suo posto; gli obiettivi contano solo gli ostacoli rimasti. */
    const sag = opt.sagoma || 0;
    if (sag) {
      const T = { 1: [5, 4, 3, 3, 2], 2: [5, 3, 2, 3, 5], 3: [2, 3, 5, 3, 2], 4: [5, 2, 5, 2, 5] }[sag].slice();
      if (sag === 1 && chance(0.5)) T.reverse();
      for (let c = 0; c < C; c++) { const k = /^z/.test(at(1, c)) || at(2, c) === 'l' ? Math.max(3, T[c]) : T[c]; for (let r = k; r < g.length; r++) g[r][c] = '.'; }
      while (g.length && g[g.length - 1].every(t => t === '.')) g.pop();
    }
    const resta = k => g.some(rw => rw.some(t => t !== '.' && (k === 'y' ? /y$/.test(t) : t[0].toLowerCase() === k)));
    /* obiettivi: al massimo 3, prima gli ostacoli speciali */
    const OB = { s: 'palude', r: 'rovo', y: 'farfalla', w: 'ragnatela', l: 'lanterna', f: 'ant', z: 'zolla', v: 'vase', b: 'bush' };
    const spec = ['s', 'r', 'y', 'w', 'l', 'f'].filter(k => ha(k) && resta(k)).map(k => [k === 'l' ? -1 : rnd(), k]).sort((p, q) => p[0] - q[0]).map(v => v[1]).slice(0, 2), base = ['z', 'v', 'b'].filter(k => ha(k) && resta(k)).sort(() => rnd() - 0.5);   /* la lanterna, se c'è, è sempre un obiettivo */
    spec.concat(base).slice(0, 3).forEach(k => goals.push({ [OB[k]]: true }));
    if (goals.length < 3 && chance(0.45)) goals.push({ make: top, n: 1 });
  } else return null;

  /* niente caselle sospese: pezzi, vasi e formiche cadono, devono poggiare su qualcosa */
  for (let r = 1; r < g.length; r++) for (let c = 0; c < C; c++) if (/^(\d|v|f)/.test(g[r][c]) && g[r - 1][c] === '.') return null;
  /* nessun pezzo uguale a un vicino (anche sepolto o regalato): niente coppie già pronte */
  for (let r = 0; r < g.length; r++) for (let c = 0; c < C; c++) { const v = val(g[r][c]); if (v && (v === val(at(r + 1, c)) || v === val(at(r, c + 1)))) return null; }
  const L = { sec: b + 2, sp: 1, spawn: Array(b).fill(0).concat(chance(0.4) ? [6, 3, 1] : [8, 4, 2, 1]), goals, map: g.slice().reverse().map(r => r.join(' ')), ricetta: nome };
  if (L.map.some(r => /\bl\b/.test(r))) {                              /* il buio intorno alle lanterne */
    const R7 = 7, off = R7 - L.map.length, lamps = [];
    L.map.forEach((rw, k) => rw.split(' ').forEach((t, c) => { if (t === 'l') lamps.push([off + k, c]); }));
    L.dark = []; for (let r = 0; r < R7; r++) { let q = ''; for (let c = 0; c < C; c++) q += lamps.some(([a2, b2]) => Math.abs(a2 - r) + Math.abs(b2 - c) <= 2) ? '#' : '.'; L.dark.push(q); }
  }
  /* il pezzo da fare non cade mai e non sta sul tabellone */
  const mk = goals.filter(q => q.make).map(q => q.make);
  if (mk.length) { const m = Math.min(...mk), sp = L.spawn.slice(0, m - 1); if (sp.some(x => x > 0)) L.spawn = sp; }
  return L;
}
const NOMI = ['siepe', 'sepolto', 'zolle', 'formiche', 'massi', 'vasi', 'chiave', 'giardino'];
const NOMI3 = ['serra3', 'chiave3', 'siepe3', 'massi3', 'formiche3'];   /* versione 3 (8/12 sera): più pieni, con le dipendenze e un pezzo alto da fare */
/* versione 4 (8/12 notte): una ricetta per ogni ostacolo che arriva dal blocco 4 in su (i rovi li fa già bene genera.js); NOVITA4[blocco] = la ricetta della novità */
const NOMI4 = ['palude4', 'fuoco4', 'farfalle4', 'ragnatele4', 'lanterne4'];
const NOVITA4 = [null, 'formiche3', null, 'palude4', 'fuoco4', 'farfalle4', 'ragnatele4', 'lanterne4'];
module.exports = { crea, NOMI, NOMI3, NOMI4, NOVITA4, rngOf };
