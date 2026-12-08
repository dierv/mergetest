/* Prove, versione 5 (8/12/2026 notte). L'utente, dopo aver giocato e votato le 80 prove della versione 4: "inoltre mischia di piu gli
   ostacoli! non solo uno a livello, sarebbe forte anche avere 3 4 5 ostacoli diversi per livello" e "dopo aver elaborato i risultati,
   proponimene solo altri 10 misti di test, indicami quali sarebbero facili, normali e difficili cosi vediamo se finalmente siamo
   allineati".

   COSA DICONO LE 80 PROVE (150 livelli giocati in tutto, 240 partite; i conti sono in claude/regole-livelli.md, §11):
   - i suoi voti seguono l'esito della partita: vinta al primo colpo con almeno il 15% delle mosse avanzate = «facile» (33 su 45);
     vinta al primo colpo con 0–1 mosse avanzate, o al secondo tentativo = «giusta» (28 su 37); tre o più tentativi = «difficile»
     (15 su 18). I livelli da tre o più tentativi gli sono piaciuti tutti (15 pollici su, nessuno giù);
   - l'esito lo decide il rapporto fra le mosse date e le mosse che gli servono secondo la stima (regole.js: attento e medio insieme);
     la stima è giusta in media per ogni ostacolo e per ogni ricetta (scarto entro ±5%), con σ 0,24 da una partita all'altra;
   - la «densità» della versione 4 (lavoro / mosse che servono) NON sposta le mosse che gli servono: i «difficili» densi sono
     riusciti più difficili dei normali soprattutto perché avevano meno mosse (stima × 1,00 contro × 1,05);
   - due eccezioni: con le LANTERNE gli servono un quarto di mosse in meno della stima (3 prove su 3, anche coi giocatori simulati
     che vedono i pezzi al buio: il buio ora è un velo al 60%); i livelli cortissimi (stima sotto 11) gliene chiedono di più.

   QUINDI QUI LA CLASSE LA DANNO LE MOSSE, sulla stima:
     facile    = stima × 1,50   (la vince al primo colpo 19 volte su 20, con qualche mossa d'avanzo)
     normale   = stima × 1,08   (al primo colpo 6 volte su 10, di solito di misura)
     difficile = stima × 0,85   (al primo colpo 1 volta su 4: servono due, tre tentativi)
   e mai «mosse esatte»: sopra il minimo possibile (par) restano sempre il 22%, 30% e 40% delle mosse (almeno 4, 5, 6).
   I facili sono corti (stima 11,5–15,5), i difficili lunghi (18–27): a pari esito un livello lungo gli sembra più impegnativo.
   La stima: giocatori che vedono al buio; × 0,85 se fra gli obiettivi ci sono le lanterne (solo in una prova facile); niente tabelloni
   con stima sotto 11,5, né «a fortuna» (minimo possibile sotto 7 mosse o sotto il 35% della stima), né con poco da togliere.

   I TABELLONI: ricetta `misto5` di ricette.js, da 3 a 5 ostacoli diversi ciascuno (almeno uno di quelli arrivati dopo il blocco 1),
   coi pezzi dei blocchi 4–8: 2 prove per blocco, di due classi diverse. In tutto 3 facili, 4 normali, 3 difficili; nelle 10 prove
   ci sono tutti gli 11 ostacoli del gioco. Scartati i tabelloni «o la va o la spacca» (a chi gioca attento una volta su dieci
   servono più di 1,7 volte le mosse del solito: quasi tutti quelli coi rovi che ricrescono e con più formiche), perché lì la stima
   vale poco. La classe deve reggere anche coi giocatori simulati, senza contare le correzioni: nei difficili l'attento vince al
   massimo 2 volte su 3 e chi gioca d'istinto meno di una su due; nei normali chi gioca d'istinto non più di 7 su 10.
   Due prove dello stesso blocco (si giocano una dopo l'altra) non si devono somigliare.

   Uso: node v3/tools/prova5.js cerca <blocco 3–7> <out.json> [quanti=36]   (prova e misura i tabelloni misti di un blocco)
        node v3/tools/prova5.js scegli b3.json … b7.json                     (sceglie le 10, scrive v3/prova_v5.js e tools/prova5_dati.json) */
'use strict';
const fs = require('fs'), path = require('path');
const GEN = require('./genera.js'), R = require('./regole.js'), RIC = require('./ricette.js'), GIO = require('./giocatori.js'), P3 = require('./prova3.js'), P4 = require('./prova4.js');

const K5 = { F: 1.50, N: 1.08, D: 0.85 }, NOME = { F: 'facile', N: 'normale', D: 'difficile' };
const LUNGA = { F: [11.5, 15.5], N: [14, 21], D: [18, 27] };          /* la stima, per classe */
const LAVORO = { F: 9, N: 11, D: 12 };
const SPARSA = 1.7, quant = (a, p) => a[Math.min(a.length - 1, Math.floor(p * a.length))], sparsa = x => quant(x.att, 0.9) / quant(x.att, 0.5);   /* attento: 9° decile / mediana */                                 /* quanto c'è almeno da togliere (lavoro di prova4.js) */
/* con le lanterne fra gli obiettivi gli servono meno mosse della stima: 0,76 nelle 3 prove della versione 4. Qui 0,85, per prudenza: le
   lanterne stanno solo in una prova facile, che resta facile sia se la correzione vera è 0,76 sia se non ce n'è bisogno */
const LANT = 0.85;
const CASO = { F: 0.50, N: 0.15, D: 0.06 };                            /* chi gioca a caso: quante volte al massimo può vincere */
const margine = (cl, m) => Math.ceil(Math.max({ F: 6, N: 5, D: 4 }[cl], { F: 0.40, N: 0.30, D: 0.22 }[cl] * m));
const med = a => a[a.length >> 1], J = a => a.map(v => v === Infinity ? null : v), INF = a => a.map(v => v === null ? Infinity : v);
const senzaBuio = L => { const o = Object.assign({}, L); delete o.dark; return o; };   /* il buio è un velo: i pezzi sotto si vedono */
const haLant = L => (L.goals || []).some(g => g.lanterna);
const stima5 = (L, att, medio, formiche) => P4.stima4(att, medio, formiche) * (haLant(L) ? LANT : 1);
const tipi = fam => fam.replace('D', '').length;
const cosa = t => t === '.' ? '.' : /^\d+$/.test(t) ? 'p' : /^\d+y$/.test(t) ? 'y' : t[0].toLowerCase();
const specchio = L => { let tot = 0, ok = 0; L.map.forEach(r => { const c = r.split(' '); for (let i = 0; i < 2; i++) { tot++; if (cosa(c[i]) === cosa(c[4 - i])) ok++; } }); return ok / tot; };

function misura5(L, idx, b) {
  L.seed = 5000000 + b * 100000 + idx * 7919;
  if (GEN.hasPairs(L) || !GEN.solidStart(L)) return null;
  const c = P4.controlli4(L, b); if (c.no.length) return null;
  const fam = P4.famiglie(L), ants = fam.includes('f'), Lv = senzaBuio(L);
  if (tipi(fam) < 3) return null;
  const q = { att: GIO.servono(Lv, 20, 'attento', 80), medio: GIO.servono(Lv, 20, 'medio', 70) };
  const Nq = stima5(L, med(q.att), med(q.medio), ants);
  if (!isFinite(Nq) || Nq < 10.5 || Nq > 29) return null;
  const mis = { att: GIO.servono(Lv, 130, 'attento', 100), medio: GIO.servono(Lv, 70, 'medio', 70), ist: GIO.servono(Lv, 70, 'istinto', 100), cas: GIO.servono(Lv, 60, 'caso', 110), par: GIO.par(Lv, 90) };
  const N = stima5(L, med(mis.att), med(mis.medio), ants);
  if (!isFinite(N) || !isFinite(mis.par)) return null;
  const x = { idx, b, L, fam, tipo: P3.tipo(L), N, W: P4.lavoro(L), par: mis.par, coda: P3.coda(Lv, 10), celle: c.celle, sp: specchio(L),
    mai: mis.ist.filter(v => v === Infinity).length / mis.ist.length, att: J(mis.att), ist: J(mis.ist), cas: J(mis.cas), medio: med(mis.medio) === Infinity ? null : med(mis.medio) };
  console.log(String(idx).padStart(5), fam.padEnd(7), x.tipo.padEnd(26).slice(0, 26), 'stima', N.toFixed(1).padStart(5), 'par', String(x.par).padStart(2), '|', L.map.join(' / '), L.dark ? '| buio' : '');
  return x;
}

/* i tabelloni misti di un blocco: a turno con 3, 4, 5 ostacoli, le tre forme, da leggeri a carichi; al massimo 3 con gli stessi ostacoli */
function cerca(b, out, quanti) {
  quanti = quanti || 36;
  const res = [], per = {}, perN = {};
  const [resto, passo] = (process.env.PROVA5_PARTE || '0/1').split('/').map(Number);   /* PROVA5_PARTE=1/2: solo i semi dispari (per fare un blocco in due) */
  const da = +(process.env.PROVA5_DA || 0);                            /* PROVA5_DA=300: altri semi, per aggiungere tabelloni a un blocco */
  const liste = process.env.PROVA5_TIPI ? process.env.PROVA5_TIPI.split(',') : null;   /* PROVA5_TIPI=bsz,bfzv: gli ostacoli voluti, a turno */
  for (let j = da; j < da + 900 && res.length < quanti; j++) {
    if (j % passo !== resto) continue;
    const n = [3, 4, 5, 4, 5, 3][j % 6]; if (!liste && (perN[n] || 0) >= Math.ceil(quanti * 0.4)) continue;
    const opt = { blocco: b, quanti: n, forma: [0, 1, 2, 1][j % 4], duro: ((j * 7) % 10) / 9 }; if (liste) opt.tipi = liste[j % liste.length].split('');
    let L; try { L = RIC.crea('misto5', 9500 + b * 1000 + j, opt); } catch (e) { continue; }
    if (!L) continue;
    const f = P4.famiglie(L); if ((per[f] || 0) >= 3) continue;
    const x = misura5(L, j + 1, b); if (!x) continue;
    per[f] = (per[f] || 0) + 1; perN[tipi(x.fam)] = (perN[tipi(x.fam)] || 0) + 1; res.push(x); fs.writeFileSync(out, JSON.stringify(res));
  }
  fs.writeFileSync(out, JSON.stringify(res));
  console.log('fatto blocco', b + 1, ':', res.length, 'tabelloni; per numero di ostacoli', JSON.stringify(perN));
}

/* ------------------------------------------------------------------------------------------------------------------------------- */
const mosseDi = (x, cl) => Math.round(K5[cl] * x.N);
const fresche = (L, n, kind, cap) => { const a = []; for (let k = 0; k < n; k++) a.push(GIO.gioca(L, 5000 + k, kind, cap)); return a; };
let CACHE = null;
function partite(x, cl) {                                             /* controprova con partite nuove, alle mosse della classe */
  const m = mosseDi(x, cl), k = x.b + ':' + x.idx + ':' + cl + ':' + m;
  if (CACHE && CACHE[k]) return CACHE[k];
  const Lv = senzaBuio(x.L), att = fresche(Lv, 150, 'attento', 100), ist = fresche(Lv, 100, 'istinto', 100), cas = fresche(Lv, 100, 'caso', 110), mai = a => a.filter(v => v === Infinity).length / a.length;
  const r = { m, utente: R.pVince(m, x.N), att: GIO.vince(att, m), ist: GIO.vince(ist, m), cas: GIO.vince(cas, m), maiIst: mai(ist), maiAtt: mai(att) };
  if (CACHE) { CACHE[k] = r; fs.writeFileSync(process.env.PROVA5_CACHE, JSON.stringify(CACHE)); }
  return r;
}
function adatto(x, cl) {                                              /* può stare in questa classe? (senza partite nuove) */
  const m = mosseDi(x, cl);
  /* niente tabelloni «a fortuna» (che si possono finire in pochissime mosse: par sotto 7, o sotto il 35% della stima), né leggeri (poco
     da togliere), né «o la va o la spacca»: se a chi gioca attento una volta su dieci servono quasi il doppio delle mosse del solito
     (succede coi rovi che ricrescono e con le formiche), la stima vale poco e l'esito è un terno al lotto */
  return x.N >= LUNGA[cl][0] && x.N <= LUNGA[cl][1] && x.par + margine(cl, m) <= m && x.coda <= 0.6 && x.par >= 7 && x.par >= 0.35 * x.N && (x.W >= LAVORO[cl] || (cl !== 'D' && x.W >= 9 && x.celle >= 16)) && sparsa(x) <= SPARSA;
}
function rifinisci(x, cl) {
  if (!adatto(x, cl)) return null;
  const r = partite(x, cl);
  if (r.maiAtt > 0.05 || r.maiIst > (x.fam.includes('r') ? 0.35 : x.fam.includes('f') ? 0.1 : 0.03)) return null;   /* niente valanghe */
  if (r.cas > CASO[cl]) return null;
  /* con le lanterne i giocatori simulati sono più lenti di lui (è il motivo della correzione): per loro basta 0,7 */
  if (cl === 'F' && (r.att < (haLant(x.L) ? 0.7 : 0.92) || r.ist < (haLant(x.L) ? 0.45 : 0.6))) return null;
  if (cl === 'N' && (r.att < 0.5 || r.ist > 0.7)) return null;        /* normale: chi gioca attento vince almeno una volta su due, chi gioca d'istinto non più di 7 su 10 */
  /* difficile sì, ma chi gioca attento ce la fa; e difficile anche per i giocatori simulati (non solo per via delle correzioni della
     stima, come quella delle formiche): l'attento non vince più di 2 volte su 3, chi gioca d'istinto meno di una su due */
  if (cl === 'D' && (r.att < 0.2 || r.att > 0.65 || r.ist > 0.45)) return null;
  return r;
}

/* il piano: 2 prove per blocco (4–8), di due classi diverse; in tutto 3 facili, 4 normali, 3 difficili */
const PIANO = [{ b: 3, cl: 'N' }, { b: 3, cl: 'D' }, { b: 4, cl: 'F' }, { b: 4, cl: 'D' }, { b: 5, cl: 'F' }, { b: 5, cl: 'N' }, { b: 6, cl: 'D' }, { b: 6, cl: 'N' }, { b: 7, cl: 'F' }, { b: 7, cl: 'N' }];
const SPECIALI = 'frsxywl';
function scegli(files) {
  if (process.env.PROVA5_CACHE) { try { CACHE = JSON.parse(fs.readFileSync(process.env.PROVA5_CACHE, 'utf8')); } catch (e) { CACHE = {}; } }
  const all = [].concat(...files.map(f => JSON.parse(fs.readFileSync(f, 'utf8')))).map(x => Object.assign(x, { att: INF(x.att), ist: INF(x.ist), cas: INF(x.cas) }));
  all.forEach(x => { x.N = stima5(x.L, med(x.att), x.medio === null ? Infinity : x.medio, x.fam.includes('f')); });   /* la stima, con la correzione di adesso */
  const vietate = new Set();                                          /* i tabelloni già giocati nelle versioni 3 e 4 */
  for (const [f, k] of [['prova_v3.js', 'V3_PROVA_V3'], ['prova_v4.js', 'V3_PROVA_V4']]) { try { const w = {}; new Function('window', fs.readFileSync(path.join(__dirname, '..', f), 'utf8'))(w); [].concat(...w[k]).forEach(L => vietate.add(L.map.join('/'))); } catch (e) { /* niente */ } }
  const presi = [], usati = new Set(), provati = new Set(), perFam = {}, perTipo = {}, perForma = {}, coperti = {}, perN = {};
  const nT = x => tipi(x.fam), lant = () => presi.filter(p => p.x.fam.includes('l')).length, nSpec = x => [...x.fam].filter(k => SPECIALI.includes(k)).length;
  /* quanti ostacoli vorrei in ogni classe: i facili 3–4, i difficili 4–5; in tutto almeno tre prove da 4 e due da 5 */
  /* quanto due tabelloni si somigliano: le righe con gli stessi ostacoli negli stessi posti (dal basso), senza contare le righe di soli pezzi */
  const righe = L => L.map.slice().reverse().map(r => r.split(' ').map(cosa).join('')), simile = (a, b2) => { const ra = righe(a), rb = righe(b2); let n = 0; ra.forEach((r, i) => { if (r !== 'ppppp' && r === rb[i]) n++; }); return n; };
  const giaVisto = x => presi.reduce((t, p) => t + simile(x.L, p.x.L) * (p.b === x.b ? 1.6 : 0.7), 0);
  const voto = (x, cl) => x.sp + Math.min(22, x.celle) / 44 - 0.3 * x.coda - 0.9 * giaVisto(x)
    + (cl === 'N' ? 1.6 : 0.6) * [...x.fam].filter(k => 'vzm'.concat(SPECIALI).includes(k) && !coperti[k]).length - 0.35 * [...x.fam].filter(k => SPECIALI.includes(k)).reduce((t, k) => t + Math.max(0, (coperti[k] || 0) - 1), 0)   /* i normali si scelgono per ultimi: portano gli ostacoli che ancora mancano */
    - 0.5 * presi.filter(p => p.b === x.b).reduce((t, p) => t + [...x.fam].filter(k => SPECIALI.includes(k) && p.x.fam.includes(k)).length, 0)   /* le due prove di un blocco, una dopo l'altra: ostacoli diversi */
    + (x.fam.includes('l') ? 1.5 : 0)                                 /* le lanterne (la novità dell'ultimo blocco) ci devono essere: nel facile del blocco 8 */
    - 0.7 * (perFam[x.fam] || 0) - 0.5 * (perTipo[x.tipo] || 0) - 0.15 * (perForma[x.L.map.length + ':' + x.L.map[0]] || 0)
    + (cl === 'F' ? (nT(x) <= 4 ? 0.3 : -0.6) : (cl === 'D' ? 0.35 : 0.6) * (nT(x) - 3)) - 0.35 * (perN[nT(x)] || 0)
    + (nSpec(x) === 0 ? -1.5 : nSpec(x) === 1 ? -0.3 : 0)             /* misti davvero: almeno uno, meglio due, degli ostacoli arrivati dopo il blocco 1 */
    - (cl === 'D' ? Math.abs(x.N - 21) / 20 : 0);
  const prendi = (s) => {
    let coda2 = all.filter(x => x.b === s.b && !usati.has(x.b + ':' + x.idx) && !provati.has(x.b + ':' + x.idx + s.cl) && !vietate.has(x.L.map.join('/')) && adatto(x, s.cl) && !(x.fam.includes('l') && lant() >= 2)
      && !(x.fam.includes('l') && (s.cl !== 'F' || x.fam.includes('f'))))   /* le lanterne solo fra i facili (se la correzione fosse sbagliata resterebbe un normale) e senza formiche (due correzioni insieme) */
      .map(x => ({ x, v: voto(x, s.cl) })).sort((p, q) => q.v - p.v);
    coda2 = coda2.filter(c => nSpec(c.x) > 0).concat(coda2.filter(c => nSpec(c.x) === 0));   /* prima quelli con almeno un ostacolo arrivato dopo il blocco 1: misti davvero */
    for (const c of coda2) { const r = rifinisci(c.x, s.cl); if (!r) { provati.add(c.x.b + ':' + c.x.idx + s.cl); continue; }
      const x = c.x; usati.add(x.b + ':' + x.idx); perFam[x.fam] = (perFam[x.fam] || 0) + 1; perTipo[x.tipo] = (perTipo[x.tipo] || 0) + 1; perN[nT(x)] = (perN[nT(x)] || 0) + 1;
      const fo = x.L.map.length + ':' + x.L.map[0]; perForma[fo] = (perForma[fo] || 0) + 1; [...x.fam].forEach(k => { coperti[k] = (coperti[k] || 0) + 1; });
      presi.push({ cl: s.cl, b: s.b, x, r }); return true; }
    console.log('  manca un tabellone', s.cl, 'per il blocco', s.b + 1); return false;
  };
  /* prima i posti più stretti: i difficili, poi i facili, poi i normali; dentro ogni classe prima i blocchi alti (più ostacoli nuovi) */
  for (const cl of ['D', 'F', 'N']) PIANO.filter(s => s.cl === cl).sort((p, q) => q.b - p.b).forEach(prendi);
  /* l'ordine: per blocco, come nel gioco; dentro il blocco a caso; si comincia da un facile o un normale, mai due difficili di fila */
  let ordine = presi.slice().sort((p, q) => p.b - q.b);
  for (let seme = 5100; seme < 5600; seme++) { let sd = seme; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
    const o = presi.map(p => [p.b + rnd() * 0.9, p]).sort((p, q) => p[0] - q[0]).map(v => v[1]), c = o.map(p => p.cl);
    if (c[0] !== 'D' && c.every((v, k) => !k || v !== c[k - 1])) { ordine = o; break; } }
  if (ordine[0].cl === 'D' || ordine.some((p, k) => k && p.cl === ordine[k - 1].cl)) console.log('  ATTENZIONE: ordine non riuscito');
  const lista = [], info = [];
  ordine.forEach((p, i) => { const x = p.x, L = x.L, o = { name: 'Prova ' + (i + 1), sec: L.sec || p.b + 2, moves: p.r.m, sp: 1, spawn: L.spawn, goals: L.goals, map: L.map, seed: L.seed };
    if (L.dark) o.dark = L.dark;
    lista.push(o);
    const q = { prova: i + 1, classe: NOME[p.cl], blocco: p.b + 1, ricetta: L.ricetta, ostacoli: x.fam, tipi: nT(x), mosse: p.r.m, stima: Math.round(x.N * 10) / 10, rapporto: Math.round(p.r.m / x.N * 100) / 100,
      vinceUtente: Math.round(p.r.utente * 100), attento: Math.round(p.r.att * 100), istinto: Math.round(p.r.ist * 100), caso: Math.round(p.r.cas * 100), par: x.par, lavoro: x.W, lanterne: haLant(L), obiettivi: L.goals, mappa: L.map, spawn: L.spawn };
    if (L.dark) q.buio = L.dark;
    info.push(q);
    console.log(String(i + 1).padStart(3), q.classe.padEnd(9), 'blocco', p.b + 1, x.fam.padEnd(7), 'tipi', q.tipi, 'mosse', String(q.mosse).padStart(2), 'stima', q.stima.toFixed(1).padStart(5), 'lui', String(q.vinceUtente).padStart(2) + '%', 'att', String(q.attento).padStart(3) + '%', 'ist', String(q.istinto).padStart(3) + '%', 'caso', String(q.caso).padStart(2) + '%', 'par', String(x.par).padStart(2), x.tipo.padEnd(24), '|', L.map.join(' / ')); });
  if (lista.length !== 10) { console.log('SOLO', lista.length, 'prove: non scrivo niente'); process.exitCode = 1; return; }
  fs.writeFileSync(path.join(__dirname, '..', 'prova_v5.js'),
    '/* Prove, versione 5 (8/12 notte): 10 prove miste, da 3 a 5 ostacoli diversi per tabellone, fatte da tools/prova5.js (l\'utente: "mischia\n' +
    '   di piu gli ostacoli! … sarebbe forte anche avere 3 4 5 ostacoli diversi per livello", "proponimene solo altri 10 misti di test,\n' +
    '   indicami quali sarebbero facili, normali e difficili"). Si giocano da ?prova=5. Classi e numeri: tools/prova5_dati.json. */\n' +
    'window.V3_PROVA_V5 = ' + JSON.stringify(lista) + ';\n');
  fs.writeFileSync(path.join(__dirname, 'prova5_dati.json'), JSON.stringify(info, null, 1));
  console.log('scritte', info.length, 'prove; ostacoli:', JSON.stringify(coperti), 'per numero', JSON.stringify(perN));
}

module.exports = { cerca, scegli, misura5, stima5, K5, LUNGA, LANT, margine, PIANO };
if (require.main !== module) return;
if (process.argv[2] === 'cerca') cerca(+process.argv[3], process.argv[4], +(process.argv[5] || 0));
else if (process.argv[2] === 'scegli') scegli(process.argv.slice(3));
