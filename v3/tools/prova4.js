/* Prove, versione 4 (8/12/2026 notte). L'utente, dopo la versione 3 (piaciuta «uguale» alla serie 2; 7 vinte al primo colpo su 10, ma le
   mie classi coincidevano coi suoi voti una volta su 10), ha scelto «Altre 10 prove, con le classi decise da quanto c'è da fare per
   mossa» e poi: "preparamene 80. riassumendone 10 per ogni 100 livelli, cosi proviamo ogni ostacolo".
   Quindi 8 elenchi da 10 prove, uno per blocco (1–100 … 701–800), ognuno coi pezzi e gli ostacoli del suo blocco:
   - la prima prova di ogni blocco presenta la novità da sola, con la spiegazione del gioco (blocco 1: le zolle; i massi la prima volta
     che compaiono); poi 1 facile, 5 normali, 3 difficili in ordine sparso; la novità del blocco c'è in almeno 4 prove su 10;
   - i tabelloni vengono da genera.js (figure e ostacoli di ogni blocco) e dalle ricette di ricette.js (ostacoli di base), con i
     controlli della versione 3 (regole.js) più due per i rovi;
   - LA CLASSE LA DÀ LA DENSITÀ: lavoro del tabellone / mosse che servono secondo la stima. Il lavoro conta solo gli ostacoli chiesti
     dagli obiettivi: uno per colpo a cespugli e vasi, 2 per zolla, 3 per rovo, 2 per casella di palude, 3 per formica, 2 per farfalla,
     1 per ragnatela e per lanterna, più metà delle mosse dei pezzi da fare. Per gli ostacoli dal blocco 3 in su i pesi sono una prima
     ipotesi: nessuno li ha ancora giocati.
     Facile: densità fino a 0,78, mosse = stima × 1,30. Normale: 0,84–0,97, × 1,05. Difficile: 1,03–1,12, × 1,00: le mosse dei
     difficili NON sono tagliate (lui: "uno difficile non vuol dire avere esattamente le mosse che servono per superarlo"), è il
     tabellone che chiede di più a ogni mossa. Nella versione 3 le due prove così (1 e 6) sono le due che ha votato «difficile»; sugli
     altri 57 livelli giocati però la densità non spiega quasi niente: queste 80 prove servono a capirlo;
   - le mosse: `stima` di regole.js (attento e medio insieme); quando il «medio» non finisce (coi rovi) al suo posto 1,3 × l'attento.
   Uso: node v3/tools/prova4.js cerca <blocco 0–7> <out.json> [quanti=44]     (prova e misura i tabelloni di un blocco)
        node v3/tools/prova4.js ricette <blocco 0–7> <out.json> [quanti=16]   (aggiunge allo stesso file tabelloni con la novità, dalle ricette)
        node v3/tools/prova4.js scegli b0.json … b7.json                       (sceglie le 80, scrive v3/prova_v4.js e tools/prova4_dati.json) */
'use strict';
const fs = require('fs'), path = require('path');
const GEN = require('./genera.js'), R = require('./regole.js'), RIC = require('./ricette.js'), GIO = require('./giocatori.js'), V = require('../logica.js'), P3 = require('./prova3.js');

const NOVITA = [['z', 'm'], ['f'], ['r'], ['s'], ['x'], ['y'], ['w'], ['l']];   /* blocco 1 zolle e massi, 2 formiche, 3 rovi, 4 palude, 5 fuoco, 6 farfalle, 7 ragnatele, 8 lanterne (col buio) */
const SPECIALI = 'frsxywl';
const K4 = { F: 1.30, N: 1.05, D: 1.00 };
/* difficile fino a 1,12 (1,16 se non c'è altro): se la densità contasse quanto nella versione 3, oltre sarebbero livelli da dieci tentativi */
const DENS = { F: [0, 0.78], N: [0.84, 0.97], D: [1.03, 1.12] }, LARGA = { F: [0, 0.84], N: [0.8, 1.02], D: [0.99, 1.16] };
const CASO = { F: 0.30, N: 0.12, D: 0.08 }, LUNGO = { F: [9, 22], N: [12, 30], D: [13, 32] };
/* mosse mai «esatte»: quante in più del minimo possibile (par). Nella versione 3 erano 5, 7 e 9 con livelli da 20 mosse; qui i livelli
   vanno da 12 a 30 mosse, quindi in proporzione: 22%, 30% e 40% delle mosse, e mai meno di 4, 5 e 6 */
const margine = (cl, m) => Math.ceil(Math.max({ F: 6, N: 5, D: 4 }[cl], { F: 0.40, N: 0.30, D: 0.22 }[cl] * m));
const med = a => a[a.length >> 1], J = a => a.map(v => v === Infinity ? null : v), INF = a => a.map(v => v === null ? Infinity : v);

function stato(L) { return V.newGame(Object.assign({}, L, { moves: 99 }), L.seed !== undefined ? L.seed : 7); }
/* gli ostacoli del tabellone, una lettera per famiglia (b cespugli, v vasi, z zolle, m massi, f formiche, r rovi, s palude, x fuoco,
   y farfalle, w ragnatele, l lanterne, D buio) */
function famiglie(L) {
  const s = stato(L), t = new Set();
  s.grid.forEach(x => { if (!x) return; if (x.rock) t.add('m'); else if (x.zolla) t.add('z'); else if (x.rovo) t.add('r'); else if (x.bush) t.add('b'); else if (x.vase) t.add('v'); else if (x.ant) t.add('f'); else if (x.fire) t.add('x'); else if (x.lamp) t.add('l'); });
  if (s.sw.some(Boolean)) t.add('s'); if (s.web.some(Boolean)) t.add('w'); if (s.flies.length) t.add('y'); if (s.dark.some(Boolean)) t.add('D');
  return [...t].sort().join('');
}
/* lavoro: quante «azioni» chiedono gli obiettivi */
function lavoro(L) {
  const s = stato(L), ha = t => (L.goals || []).some(g => g[t]);
  let cesp = 0, vasi = 0, zolle = 0, rovi = 0, form = 0, lant = 0;
  s.grid.forEach(x => { if (!x) return; if (x.rock) return; if (x.zolla) zolle++; else if (x.rovo) rovi++; else if (x.bush) cesp += x.bush; else if (x.vase) vasi += x.vase; else if (x.ant) form++; else if (x.lamp) lant++; });
  const pal = s.sw.filter(Boolean).length, rag = s.web.filter(Boolean).length, far = s.flies.length, fare = R.ingredienti(L).f.fare;
  return (ha('bush') ? cesp : 0) + (ha('vase') ? vasi : 0) + (ha('zolla') ? 2 * zolle : 0) + (ha('rovo') ? 3 * rovi : 0) + (ha('ant') ? 3 * form : 0)
    + (ha('palude') ? 2 * pal : 0) + (ha('farfalla') ? 2 * far : 0) + (ha('ragnatela') ? rag : 0) + (ha('lanterna') ? lant : 0) + 0.5 * fare;
}
/* i controlli della versione 3 più: rovi vicini con lo stesso pezzo (si liberano uno con l'altro, come le zolle), al massimo 6 rovi,
   almeno 9 caselle con qualcosa (contano anche palude e ragnatele) */
function controlli4(L, b, intro) {
  const c = R.controlli3(L, 5 + b), f = c.st.f, s = stato(L);
  let no = c.no.slice(), vicini = 0;
  s.grid.forEach((x, i) => { if (!x || !x.rovo) return; const r = Math.floor(i / s.C), cc = i % s.C; [[1, 0], [0, 1]].forEach(([dr, dc]) => { const y = V.at(s, r + dr, cc + dc); if (y && y.rovo && y.hide === x.hide) vicini++; }); });
  if (vicini) no.push('rovi vicini con lo stesso pezzo');
  if (f.rovi > 6) no.push('troppi rovi');
  const celle = f.piene + s.sw.filter(Boolean).length + s.web.filter(Boolean).length;
  if (celle < (intro ? 6 : 9)) no.push('tabellone vuoto');
  if (intro) no = no.filter(m => !/^la prima mossa|^due mosse/.test(m));   /* la prova che presenta la novità è facile apposta */
  return { no, st: c.st, celle };
}
/* la stima delle mosse che gli servono; se il «medio» non finisce o esagera (coi rovi) vale 1,3 volte l'attento, com'è di solito */
function stima4(att, medio, formiche) { return R.stima(att, isFinite(medio) && medio <= 1.6 * att ? medio : 1.3 * att, formiche); }
const cosa = t => t === '.' ? '.' : /^\d+$/.test(t) ? 'p' : /^\d+y$/.test(t) ? 'y' : t[0].toLowerCase();
const specchio = L => { let tot = 0, ok = 0; L.map.forEach(r => { const c = r.split(' '); for (let i = 0; i < 2; i++) { tot++; if (cosa(c[i]) === cosa(c[4 - i])) ok++; } }); return ok / tot; };

function misura(L, idx, b, intro) {
  const hint = L.hint || null;
  delete L.hard; delete L.name; delete L.easy; delete L.moves; delete L.comp; delete L.hint;
  L.seed = 4000000 + b * 100000 + idx * 7919;
  if (GEN.hasPairs(L) || (!intro && !GEN.solidStart(L))) return null;
  const c = controlli4(L, b, intro); if (c.no.length) return null;
  const fam = famiglie(L), ants = fam.includes('f');
  const q = { att: GIO.servono(L, 20, 'attento', 80), medio: GIO.servono(L, 20, 'medio', 70) };
  const Nq = stima4(med(q.att), med(q.medio), ants);
  if (!isFinite(Nq) || Nq < 7 || Nq > 31) return null;
  const mis = { att: GIO.servono(L, 110, 'attento', 100), medio: GIO.servono(L, 70, 'medio', 70), ist: GIO.servono(L, 70, 'istinto', 100), cas: GIO.servono(L, 60, 'caso', 110), par: GIO.par(L, 90) };
  const N = stima4(med(mis.att), med(mis.medio), ants);
  if (!isFinite(N) || !isFinite(mis.par)) return null;
  const x = { idx, b, L, hint, intro: !!intro, fam, tipo: P3.tipo(L), N, W: lavoro(L), par: mis.par, coda: P3.coda(L, 10), celle: c.celle, sepolti: c.st.sepolti, sp: specchio(L),
    mai: mis.ist.filter(v => v === Infinity).length / mis.ist.length, att: J(mis.att), ist: J(mis.ist), cas: J(mis.cas), medio: med(mis.medio) === Infinity ? null : med(mis.medio) };
  console.log(String(idx).padStart(5), (L.ricetta || '').padEnd(16), fam.padEnd(6), x.tipo.padEnd(22), 'stima', N.toFixed(1).padStart(5), 'densità', (x.W / N).toFixed(2), 'par', String(x.par).padStart(2), intro ? 'NOVITÀ' : '      ', '|', L.map.join(' / '), L.dark ? '| buio' : '');
  return x;
}

/* i tabelloni di un blocco: prima quelli con la novità del blocco (tanti semi: escono di rado), poi gli altri. La prova che presenta la
   novità non si cerca: è il livello vero che la presenta nel gioco (50, 101, 201 … 701), con la sua spiegazione (vedi `scegli`) */
function cerca(b, out, quanti) {
  quanti = quanti || 44;
  const res = [], nov = NOVITA[b], haNov = L => { const f = famiglie(L); return nov.some(k => f.includes(k)); };
  const salva = x => { if (x) { res.push(x); fs.writeFileSync(out, JSON.stringify(res)); } };
  let idx = 0;
  const genera = (k, tr) => { const n = b * 100 + k; let L; try { L = GEN.make(n, n * 1000 + 900 + tr, {}); } catch (e) { return null; } if (!L || L.easy || L.hint) return null; L.ricetta = L.comp ? 'figura ' + L.comp : 'genera'; return L; };
  const k0 = b === 0 ? 31 : 2, conNov = () => res.filter(x => !x.intro && nov.some(k => x.fam.includes(k))).length;
  idx = 1000;
  for (let tr = 0; tr < 16 && conNov() < 16; tr++) for (let k = k0; k <= 100 && conNov() < 16; k++) { idx++; const L = genera(k, tr); if (!L || !haNov(L)) continue; salva(misura(L, idx, b)); }
  idx = 20000;
  const ric = ['serra3', 'chiave3', 'siepe3', 'massi3'], per = {};
  for (let giro = 0; giro < 4 && res.length < quanti; giro++) {
    for (let k = k0; k <= 100 && res.length < quanti; k += 1) { idx++; const L = genera(k, 20 + giro); if (!L || haNov(L)) continue; const f = famiglie(L) + '|' + L.ricetta; if ((per[f] || 0) >= 3) continue; const x = misura(L, idx, b); if (x) { per[f] = (per[f] || 0) + 1; salva(x); } }
    for (const nome of ric) for (let j = 0; j < 4 && res.length < quanti; j++) { idx++; if ((per[nome] || 0) >= 4) continue; let L; try { L = RIC.crea(nome, 7000 + b * 500 + ric.indexOf(nome) * 50 + giro * 4 + j, { blocco: b }); } catch (e) { continue; } if (!L) continue; const x = misura(L, idx, b); if (x) { per[nome] = (per[nome] || 0) + 1; salva(x); } }
  }
  fs.writeFileSync(out, JSON.stringify(res));
  console.log('fatto blocco', b + 1, ':', res.length, 'tabelloni,', conNov(), 'con la novità');
}

/* altri tabelloni con la novità del blocco, dalle ricette di ricette.js (quelli di genera.js con palude, fuoco, farfalle, ragnatele e
   lanterne quasi mai passano i controlli: pochi pezzi, tanti pezzi bassi da fare), da leggeri a carichi; più qualcuno con gli ostacoli
   dei blocchi prima. Si aggiungono al file del blocco. */
function ricette(b, out, quanti) {
  quanti = quanti || 16;
  const res = fs.existsSync(out) ? JSON.parse(fs.readFileSync(out, 'utf8')) : [], salva = x => { if (x) { res.push(x); fs.writeFileSync(out, JSON.stringify(res)); } };
  let idx = 40000, fatti = 0;
  const nome = RIC.NOVITA4[b];
  if (nome) for (let j = 0; j < 420 && fatti < quanti; j++) { idx++; let L; try { L = RIC.crea(nome, 8100 + b * 100 + j, { blocco: b, duro: (j % 6) / 5 }); } catch (e) { continue; } if (!L) continue; const x = misura(L, idx, b); if (x) { fatti++; salva(x); } }
  idx = 50000;
  for (let q = 1; q < b; q++) { const altra = RIC.NOVITA4[q]; if (!altra) continue; let n = 0;   /* gli ostacoli dei blocchi prima, coi pezzi di questo */
    for (let j = 0; j < 30 && n < 3; j++) { idx++; let L; try { L = RIC.crea(altra, 8600 + b * 100 + q * 10 + j, { blocco: b, duro: (j % 4) / 3 }); } catch (e) { continue; } if (!L) continue; const x = misura(L, idx, b); if (x) { n++; salva(x); } } }
  console.log('fatto blocco', b + 1, ': aggiunti', fatti, 'con la ricetta', nome || '-', '; in tutto', res.length);
}

/* ------------------------------------------------------------------------------------------------------------------------------- */
const dens = x => x.W / x.N, mosseDi = (x, cl) => Math.round(K4[cl] * x.N), figura = x => x.L.ricetta.startsWith('figura');
const inFascia = (x, cl, F) => dens(x) >= F[cl][0] && dens(x) <= F[cl][1];
const fresche = (L, n, kind, cap) => { const a = []; for (let k = 0; k < n; k++) a.push(GIO.gioca(L, 5000 + k, kind, cap)); return a; };
/* controprova con partite nuove alle mosse della classe; i risultati si tengono da parte (PROVA4_CACHE=file) per non rifarli a ogni giro */
let CACHE = null;
function partite(x, cl) {                                           /* le partite nuove, senza giudizio (si tengono da parte) */
  const k = x.b + ':' + x.idx + ':' + cl;
  if (CACHE && CACHE[k]) return CACHE[k];
  const m = mosseDi(x, cl), att = fresche(x.L, 150, 'attento', 100), ist = fresche(x.L, 100, 'istinto', 100), cas = fresche(x.L, 100, 'caso', 110), mai = a => a.filter(v => v === Infinity).length / a.length;
  const r = { m, utente: R.pVince(m, x.N), att: GIO.vince(att, m), ist: GIO.vince(ist, m), cas: GIO.vince(cas, m), maiIst: mai(ist), maiAtt: mai(att) };
  if (CACHE) { CACHE[k] = r; fs.writeFileSync(process.env.PROVA4_CACHE, JSON.stringify(CACHE)); }
  return r;
}
function rifinisci(x, cl) {
  const m = mosseDi(x, cl);
  if (m < LUNGO[cl][0] || m > LUNGO[cl][1] || !(x.par + margine(cl, m) <= m) || x.coda > 0.6) return null;
  const r = partite(x, cl);
  /* niente valanghe: chi gioca attento deve finire (quasi) sempre; chi gioca d'istinto pure, tranne coi rovi (non sa che ricrescono se
     non ne colpisce uno a ogni mossa: chi ha letto la spiegazione sì) e, un po', con le formiche */
  if (r.maiAtt > 0.05 || r.maiIst > (x.fam.includes('r') ? 0.35 : x.fam.includes('f') ? 0.1 : 0.03)) return null;
  if (r.cas > CASO[cl]) return null;
  if (cl === 'F' && (r.att < 0.9 || r.ist < 0.55)) return null;
  if (cl !== 'F' && r.att < 0.45) return null;                      /* chi gioca attento deve vincere almeno una volta su due circa */
  return r;
}

function scegliBlocco(b, cand, vietate) {
  const nov = NOVITA[b], haNov = x => nov.some(k => x.fam.includes(k)), ricNov = RIC.NOVITA4[b];
  const presi = [], usati = new Set(), provati = new Set(), perFam = {}, perTipo = {}, perRic = {}, coperti = new Set();
  const conNov = () => presi.filter(p => haNov(p.x)).length;
  const voto = (x, cl) => x.sp + (figura(x) ? 0.3 : 0) + Math.min(22, x.celle) / 44 - 0.3 * x.coda
    - 0.5 * (perFam[x.fam] || 0) - 0.6 * (perTipo[x.tipo] || 0) - (figura(x) ? 0.12 * (perRic.figura || 0) : 0.4 * (perRic[x.L.ricetta] || 0))
    + ([...x.fam].some(k => SPECIALI.includes(k) && !nov.includes(k) && !coperti.has(k)) ? 0.4 : 0) + (haNov(x) && conNov() < 3 ? 0.6 : 0) - (cl === 'D' ? 0.5 * Math.abs(dens(x) - 1.08) : 0);
  /* varietà: ogni figura una volta sola, una ricetta al massimo due volte (tre quella della novità), gli stessi obiettivi al massimo due volte */
  const vario = (x, largo) => !(figura(x) && perRic[x.L.ricetta]) && (figura(x) || (perRic[x.L.ricetta] || 0) < (x.L.ricetta === ricNov ? 3 : 2)) && (perTipo[x.tipo] || 0) < (largo ? 3 : 2);
  /* Con certi ostacoli (formiche, fuoco, lanterne) la densità esce sempre bassa: il fuoco non è lavoro ma fa servire più mosse, le
     formiche hanno la stima gonfiata. Per i posti «con la novità», se nelle fasce non c'è niente, la classe si dà in confronto agli
     altri tabelloni con la stessa novità: difficile il quarto più denso, normale quelli di mezzo (REL). */
  const dn = cand.filter(haNov).map(dens).sort((p, q) => p - q), qn = p => dn.length ? dn[Math.min(dn.length - 1, Math.floor(p * dn.length))] : 0;
  const REL = { F: [0, qn(0.35)], N: [qn(0.3), qn(0.8)], D: [qn(0.7), 9] };
  const prendi = (cl, filtro, cosa, relativa) => {
    const giri = [[DENS, filtro, false], [LARGA, filtro, false]].concat(relativa ? [[REL, filtro, false]] : [], [[DENS, filtro, true], [LARGA, filtro, true]], relativa ? [[REL, filtro, true]] : [], [[DENS, null, false], [LARGA, null, false], [LARGA, null, true]]);
    for (const [F, flt, largo] of giri) {
      const coda2 = cand.filter(x => !usati.has(x.idx) && !provati.has(x.idx + cl) && !vietate.has(x.L.map.join('/')) && inFascia(x, cl, F) && (!flt || flt(x)) && vario(x, largo) && (cl !== 'F' || !x.L.goals.some(g => g.make))
        && !(cl === 'D' && x.fam.includes('f') && !nov.includes('f')))   /* le formiche fra i difficili solo nel loro blocco: i giocatori simulati le giudicano male */
        .map(x => ({ x, v: voto(x, cl) + (F === REL && cl === 'D' ? 3 * dens(x) : 0) })).sort((p, q) => q.v - p.v);
      for (const c of coda2) { const r = rifinisci(c.x, cl); if (!r) { provati.add(c.x.idx + cl); continue; }
        const x = c.x; usati.add(x.idx); perFam[x.fam] = (perFam[x.fam] || 0) + 1; perTipo[x.tipo] = (perTipo[x.tipo] || 0) + 1; perRic[x.L.ricetta] = (perRic[x.L.ricetta] || 0) + 1; if (figura(x)) perRic.figura = (perRic.figura || 0) + 1;
        [...x.fam].forEach(k => coperti.add(k)); presi.push({ cl, x, r, larga: F === LARGA, relativa: F === REL }); return true; }
    }
    console.log('  blocco', b + 1, ': manca un tabellone', cl, cosa || ''); return false;
  };
  /* prima i posti più rari: quelli con la novità del blocco; poi le figure */
  prendi('D', haNov, 'con la novità', true); prendi('N', haNov, 'con la novità', true); prendi('N', haNov, 'con la novità', true);
  prendi('F', x => figura(x), 'figura'); prendi('D', x => figura(x), 'figura'); prendi('N', x => figura(x), 'figura'); prendi('N', x => figura(x), 'figura');
  prendi('D', null); prendi('N', null);
  /* ordine sparso; si comincia da un normale (prima c'è la prova che presenta la novità), mai due difficili di fila */
  const resto = presi; let ordine = resto.map((_, i) => i);
  for (let seme = 4100 + b; seme < 4700; seme++) { let sd = seme; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
    const o = resto.map((_, i) => [rnd(), i]).sort((p, q) => p[0] - q[0]).map(v => v[1]), c = o.map(i => resto[i].cl);
    if (c[0] === 'N' && c.every((v, k) => !k || v === 'N' || v !== c[k - 1])) { ordine = o; break; } }
  return ordine.map(i => resto[i]);
}
/* la prima prova di ogni blocco: il livello vero che nel gioco presenta la novità (50 le zolle; 101, 201 … 701), con la sua spiegazione,
   le sue mosse e la sua sequenza di pezzi */
function novita(b) {
  const n = b === 0 ? 50 : b * 100 + 1, I = require('../livelli.js')[n - 1];
  const L = { sec: I.sec, moves: I.moves, sp: I.sp || 1, spawn: I.spawn, goals: I.goals, map: I.map, seed: I.seed !== undefined ? I.seed : 1000 + n * 7919 };
  if (I.dark) L.dark = I.dark; if (I.hint) L.hint = I.hint;
  const att = fresche(L, 100, 'attento', 100), ist = fresche(L, 100, 'istinto', 100), cas = fresche(L, 100, 'caso', 110);
  return { n, L, att: GIO.vince(att, L.moves), ist: GIO.vince(ist, L.moves), cas: GIO.vince(cas, L.moves), fam: famiglie(L) };
}

/* come andrebbe se la densità contasse quanto nella versione 3 (stima × densità^1,375, σ 0,157): serve dopo, per vedere quale previsione ci prende */
const pDens = (m, x) => { const z = (Math.log(m + 0.5) - (Math.log(x.N) + 0.034 + 1.375 * Math.log(Math.max(0.5, Math.min(1.2, dens(x)))))) / 0.157; return 0.5 * (1 + Math.sign(z) * Math.sqrt(1 - Math.exp(-2 * z * z / Math.PI))); };
function scegli(files) {
  if (process.env.PROVA4_CACHE) { try { CACHE = JSON.parse(fs.readFileSync(process.env.PROVA4_CACHE, 'utf8')); } catch (e) { CACHE = {}; } }
  const all = [].concat(...files.map(f => JSON.parse(fs.readFileSync(f, 'utf8')))).map(x => Object.assign(x, { att: INF(x.att), ist: INF(x.ist), cas: INF(x.cas) }));
  const vietate = new Set();                                          /* i tabelloni già giocati nella versione 3 */
  try { const w = {}; new Function('window', fs.readFileSync(path.join(__dirname, '..', 'prova_v3.js'), 'utf8'))(w); w.V3_PROVA_V3.forEach(L => vietate.add(L.map.join('/'))); } catch (e) { /* niente */ }
  const HM = (() => { try { return GEN.make(75, 75300, {}).hint || null; } catch (e) { return null; } })();   /* la spiegazione dei massi (blocco 1) */
  const blocchi = [], info = [];
  for (let b = 0; b < 8; b++) {
    const cand = all.filter(x => x.b === b).filter(x => !controlli4(x.L, b, x.intro).no.length);
    const presi = scegliBlocco(b, cand, vietate), nv = novita(b); let massi = false;
    console.log('== blocco', b + 1, '(livelli ' + (b * 100 + 1) + '–' + (b * 100 + 100) + '):', presi.length + 1, 'prove su', cand.length, 'tabelloni; con la novità:', 1 + presi.filter(p => NOVITA[b].some(k => p.x.fam.includes(k))).length);
    const lista = [Object.assign({ name: 'Prova 1' }, nv.L)];
    info.push({ blocco: b + 1, prova: 1, classe: 'novità', livelloVero: nv.n, ostacoli: nv.fam, mosse: nv.L.moves, attento: Math.round(nv.att * 100), istinto: Math.round(nv.ist * 100), caso: Math.round(nv.cas * 100), obiettivi: nv.L.goals, mappa: nv.L.map, spawn: nv.L.spawn });
    console.log('  1 novità    livello vero', String(nv.n).padEnd(6), nv.fam.padEnd(6), 'mosse', String(nv.L.moves).padStart(2), '                att', String(info[info.length - 1].attento).padStart(3) + '%', 'ist', String(info[info.length - 1].istinto).padStart(3) + '%', 'caso', String(info[info.length - 1].caso).padStart(2) + '%', '|', nv.L.map.join(' / '));
    presi.forEach((p, i) => { const k = i + 1, x = p.x, cl = p.cl, L = x.L, o = { name: 'Prova ' + (k + 1), sec: L.sec || b + 2, moves: p.r.m, sp: 1, spawn: L.spawn, goals: L.goals, map: L.map, seed: L.seed };
      if (L.dark) o.dark = L.dark;
      if (b === 0 && !massi && x.fam.includes('m') && HM) { o.hint = HM; massi = true; }
      lista.push(o);
      info.push({ blocco: b + 1, prova: k + 1, classe: { F: 'facile', N: 'normale', D: 'difficile' }[cl], ricetta: L.ricetta, ostacoli: x.fam, mosse: p.r.m, stima: Math.round(x.N * 10) / 10, densita: Math.round(dens(x) * 100) / 100, carico: Math.round(x.W / p.r.m * 100) / 100,
        vinceUtente: Math.round(p.r.utente * 100), vinceUtenteDensita: Math.round(pDens(p.r.m, x) * 100), attento: Math.round(p.r.att * 100), istinto: Math.round(p.r.ist * 100), caso: Math.round(p.r.cas * 100), par: x.par, fasciaLarga: !!p.larga, fasciaRelativa: !!p.relativa, obiettivi: L.goals, mappa: L.map, spawn: L.spawn });
      const q = info[info.length - 1];
      console.log(String(k + 1).padStart(3), q.classe.padEnd(9), (L.ricetta || '').padEnd(16), x.fam.padEnd(6), 'mosse', String(p.r.m).padStart(2), 'dens', dens(x).toFixed(2), p.relativa ? 'r' : p.larga ? '*' : ' ', 'lui', String(q.vinceUtente).padStart(2) + '%', 'att', String(q.attento).padStart(3) + '%', 'ist', String(q.istinto).padStart(3) + '%', 'caso', String(q.caso).padStart(2) + '%', 'par', String(x.par).padStart(2), x.tipo.padEnd(20), '|', L.map.join(' / ')); });
    blocchi.push(lista);
  }
  fs.writeFileSync(path.join(__dirname, '..', 'prova_v4.js'),
    '/* Prove, versione 4 (8/12 notte): 80 prove, 10 per ogni blocco di 100 livelli, fatte da tools/prova4.js (l\'utente: "preparamene 80.\n' +
    '   riassumendone 10 per ogni 100 livelli, cosi proviamo ogni ostacolo"). Si giocano da ?prova=4. Classi e numeri: tools/prova4_dati.json. */\n' +
    'window.V3_PROVA_V4 = ' + JSON.stringify(blocchi) + ';\n');
  fs.writeFileSync(path.join(__dirname, 'prova4_dati.json'), JSON.stringify(info, null, 1));
  console.log('scritte', info.length, 'prove');
}

module.exports = { cerca, scegli, misura, controlli4, lavoro, famiglie, stima4, NOVITA, K4, DENS };
if (require.main !== module) return;
if (process.argv[2] === 'cerca') cerca(+process.argv[3], process.argv[4], +(process.argv[5] || 0));
else if (process.argv[2] === 'ricette') ricette(+process.argv[3], process.argv[4], +(process.argv[5] || 0));
else if (process.argv[2] === 'scegli') scegli(process.argv.slice(3));
