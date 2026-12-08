/* Prove, versione 3 (8/12/2026 sera). L'utente, dopo aver giocato la serie 2 ("tutte decisamente molto meglio dei vecchi livelli") e le
   «regole nuove» ("non mi piacciono ancora, preferisco i 10 livelli delle prove difficoltà 2"; 8 «facili» su 10): "elabora queste
   risposte/statistiche, poi riproponimi la rielaborata versione 3 dei 10 livelli di test".
   Cosa cambia (regole.js, «Versione 3»; claude/regole-livelli.md §8):
   - i tabelloni sono quelli che gli piacciono: sei figure di genera.js (le composizioni della serie 2) più quattro ricette nuove di
     ricette.js (zolle chiuse sotto i cespugli, due file di cespugli coi vasi sopra, massi), quasi sempre con uno o due pezzi alti da fare;
   - niente scorciatoie (regali o zolle che fanno da soli il pezzo dell'obiettivo, zolle scoperte, tanti pezzi bassi da fare, obiettivi
     senza niente da togliere);
   - la classe la dà quanto c'è da fare e quanto è intricato (controlli3 e, in `scegli`, `adatto` col lavoro per mossa), non il
     giocatore d'istinto: dei 4 «difficili» delle regole nuove lui ne aveva votati 3 «facile»;
   - le mosse sono tarate su di lui: `stima` (attento e medio insieme) per MOSSE3 → vince al primo colpo circa 88% (facile), 58% (normale),
     37% (difficile). Errore della stima: circa il 25% delle mosse, quindi il singolo livello può uscire più facile o più duro;
   - mai mosse esatte: almeno 5 più del minimo possibile nei difficili, 7 nei normali, 9 nei facili (MARGINE).
   Uso: node v3/tools/prova3.js cerca <resto> <moduli> <out.json> [da] [a] [trMax]   (prova i tabelloni; si può dividere in più processi)
        node v3/tools/prova3.js figure <resto> <moduli> <out.json> <trDa> <trA>           (solo le figure di genera.js, con altri semi)
        node v3/tools/prova3.js scegli a.json b.json …                   (sceglie i 10, scrive v3/prova_v3.js e tools/prova3_dati.json) */
'use strict';
const fs = require('fs'), path = require('path');
const GEN = require('./genera.js'), R = require('./regole.js'), RIC = require('./ricette.js'), GIO = require('./giocatori.js'), V = require('../logica.js');

const TOP = 6;                                                        /* blocco 101–200: il pezzo nuovo è il Cespuglietto fiorito */
const PER = { serra3: 90, chiave3: 90, siepe3: 90, massi3: 70, formiche3: 50 };
const LUNGO = { F: [11, 20], N: [14, 26], D: [15, 28] }, CASO = { F: 0.30, N: 0.12, D: 0.06 };
/* mosse mai «esatte» (lui: "uno difficile non vuol dire avere esattamente le mosse che servono per superarlo"): quante mosse in più del
   minimo possibile (`par`: chi conosce già tutti i pezzi che arrivano). Nei livelli che gli sono costati più di un tentativo erano da 5 a 11. */
const MARGINE = { F: 9, N: 7, D: 5 };
const tipo = L => (L.goals || []).map(g => g.make ? g.n + '×' + g.make : Object.keys(g)[0]).sort().join('+');
const med = a => a[a.length >> 1];

/* quanta parte del livello resta dopo che gli ostacoli sono finiti e ci sono solo pezzi da fare (l'utente sul 186: "con due mosse libero
   il tabellone, e poi devo fare solo un merge dietro l'altro noiosissimo") */
function coda(L, games) {
  const out = [];
  for (let k = 0; k < (games || 16); k++) {
    const s = V.newGame(Object.assign({}, L, { moves: 999 }), L.seed), rnd = V.rngOf((3000 + k) * 13 + 5);
    if (!s.goals.some(g => g.type === 'make')) return 0;
    let used = 0, tOst = null;
    while (!s.done && used < 120) { const c = GIO.scegli(s, 'attento', rnd, GIO.TEMP.attento); if (c < 0) break; V.drop(s, c); used++;
      if (tOst === null && s.goals.filter(g => g.type !== 'make').every(g => g.got >= g.n)) tOst = used; }
    if (s.done === 'win') out.push(Math.max(0, (used - tOst) / used));
  }
  out.sort((a, b) => a - b); return out.length ? med(out) : 1;
}

/* controlla e misura un tabellone: null se non va, altrimenti la scheda con le classi in cui può stare e le mosse di ciascuna */
function prova(L, idx) {
  delete L.hard; delete L.name; delete L.easy; delete L.moves; delete L.comp; delete L.dark;
  L.seed = 1000000 + idx * 7919;                                      /* la sequenza dei pezzi della prova */
  if (GEN.hasPairs(L) || !GEN.solidStart(L)) return null;
  const c = R.controlli3(L, TOP), st = c.st, ants = st.f.formiche > 0;
  if (c.no.length) return null;
  const classi = ants ? (st.f.nObj >= 2 ? ['D'] : []) : c.classi;     /* le formiche: solo come difficile di prova (lui: l'unica «difficile» aveva le formiche) */
  if (!classi.length) return null;
  /* misura di corsa per scartare i tabelloni troppo corti o troppo lunghi, poi quella vera */
  const q = { att: GIO.servono(L, 24, 'attento'), medio: GIO.servono(L, 24, 'medio') };
  const Nq = R.stima(med(q.att), med(q.medio), ants);
  if (!isFinite(Nq) || Nq < 8 || Nq > 34) return null;
  const mis = { att: GIO.servono(L, 160, 'attento'), medio: GIO.servono(L, 160, 'medio'), ist: GIO.servono(L, 100, 'istinto'), cas: GIO.servono(L, 80, 'caso'), par: GIO.par(L, 120) };
  const N = R.stima(med(mis.att), med(mis.medio), ants);
  if (!isFinite(N)) return null;
  const mai = mis.ist.filter(x => x === Infinity).length / mis.ist.length, cd = coda(L, 16), cls = {};
  for (const cl of classi) {
    const m = Math.round(R.MOSSE3[cl] * N), no = [];
    if (m < LUNGO[cl][0] || m > LUNGO[cl][1] + (ants ? 8 : 0)) no.push('lunghezza ' + m);
    if (!(mis.par + 2 <= m)) no.push('mosse quasi esatte (minimo ' + mis.par + ')');
    if (GIO.vince(mis.cas, m) > CASO[cl]) no.push('si vince a caso');
    if (mai > (ants ? 0.1 : 0.03)) no.push('valanga');
    if (GIO.vince(mis.att, m) < 0.15) no.push('quasi impossibile');
    if (cl === 'F' && GIO.vince(mis.ist, m) < 0.6) no.push('non facile per chi gioca d\'istinto');
    if (cd > 0.6) no.push('coda di soli pezzi ' + Math.round(cd * 100) + '%');
    if (!no.length) cls[cl] = { m, utente: R.pVince(m, N), att: GIO.vince(mis.att, m), ist: GIO.vince(mis.ist, m), cas: GIO.vince(mis.cas, m) };
  }
  if (!Object.keys(cls).length) return null;
  const x = { idx, L, tipo: tipo(L), N, par: mis.par, coda: cd, ants, serv: { att: med(mis.att), medio: med(mis.medio), ist: med(mis.ist) }, st: { piene: st.f.piene, righe: st.righe, sepolti: st.sepolti, lavoro: st.lavoro, peso: st.peso, colpi: st.f.colpi, zolle: st.f.zolle, massi: st.f.massi, vasi: st.f.vasi }, cls };
  console.log(String(idx).padStart(4), (L.ricetta || '').padEnd(16), tipo(L).padEnd(20), 'stima', N.toFixed(1).padStart(5), 'par', String(mis.par).padStart(2), '|', Object.keys(cls).map(cl => cl + ' ' + cls[cl].m + ' (lui ' + Math.round(cls[cl].utente * 100) + '% ist ' + Math.round(cls[cl].ist * 100) + '%)').join(' · '), '|', L.map.join(' / '));
  return x;
}

function cerca(resto, moduli, out, da, a, trMax) {                /* da, a: solo i tabelloni con quel numero d'ordine; trMax: meno prove per livello di genera.js */
  const res = [], fonti = [];
  for (const nome of RIC.NOMI3) for (let k = 0; k < PER[nome]; k++) fonti.push(() => RIC.crea(nome, 9000 + RIC.NOMI3.indexOf(nome) * 1000 + k, { blocco: 1 }));
  for (let n = 110; n <= 199; n++) for (let tr = 0; tr < 4; tr++) fonti.push(() => { if (trMax && tr >= trMax) return null; const L = GEN.make(n, n * 1000 + 300 + tr, {}); if (L.easy || L.hint) return null; L.ricetta = L.comp ? 'figura ' + L.comp : 'genera'; return L; });
  let idx = 0;
  for (const fonte of fonti) {
    idx++;
    if (idx % moduli !== resto || (da && idx < da) || (a && idx > a)) continue;
    let L; try { L = fonte(); } catch (e) { continue; }
    if (!L) continue;
    const x = prova(L, idx);
    if (x) { res.push(x); fs.writeFileSync(out, JSON.stringify(res)); }
  }
  fs.writeFileSync(out, JSON.stringify(res));
  console.log('fatto', res.length);
}

/* solo le figure di genera.js (le composizioni della serie 2, quelle che gli sono piaciute), con altri semi: tr da trDa a trA − 1 */
function figure(resto, moduli, out, trDa, trA) {
  const res = [];
  for (let n = 110; n <= 199; n++) for (let tr = trDa; tr < trA; tr++) {
    const idx = 2000 + (n - 110) * 40 + tr;
    if (idx % moduli !== resto) continue;
    let L; try { L = GEN.make(n, n * 1000 + 300 + tr, {}); } catch (e) { continue; }
    if (!L || L.easy || L.hint || !L.comp) continue;
    L.ricetta = 'figura ' + L.comp;
    const x = prova(L, idx);
    if (x) { res.push(x); fs.writeFileSync(out, JSON.stringify(res)); }
  }
  fs.writeFileSync(out, JSON.stringify(res));
  console.log('fatto', res.length);
}

/* sceglie le 10 prove: 3 difficili, 5 normali, 2 facili, il più possibile diverse fra loro. Le mosse si rifanno qui (stima × MOSSE3) e
   ogni prova scelta si ricontrolla con partite nuove. */
function scegli(files) {
  const visti = new Set(), all = [].concat(...files.map(f => JSON.parse(fs.readFileSync(f, 'utf8')))).filter(x => !visti.has(x.idx) && visti.add(x.idx))
    .filter(x => !R.controlli3(x.L, TOP).no.length);                 /* le regole possono essere cambiate dopo la ricerca: si ricontrollano */
  const presi = [], usati = new Set(), perRic = {}, perTipo = {};
  const figura = x => x.L.ricetta.startsWith('figura'), tipi = x => new Set(x.L.goals.map(g => g.make ? 'pezzi' : Object.keys(g)[0])).size;
  const mosseDi = (x, cl) => Math.round(R.MOSSE3[cl] * x.N), rapp = (x, cl) => mosseDi(x, cl) / x.serv.att;
  /* per quali classi va bene un tabellone. Dai 60 livelli giocati dall'utente: gli sono costati un altro tentativo soprattutto quelli
     con tanti colpi (12 o più: 45% contro 23%), con ostacoli sepolti (4 o più: 40% contro 23%) e con le mosse entro 1,1 volte la
     mediana dell'attento (45% contro 23%); dove l'attento vince 95 volte su 100 lui ha vinto al primo colpo 8 volte su 10.
     Difficile: o tre obiettivi diversi con ostacoli a strati, o un «muro» (16 colpi o più, 4 sepolti, come il 159 e la 3 della serie 2). */
  /* carico = lavoro per mossa: colpi, più 2 per ogni zolla, più metà delle mosse dei pezzi da fare, diviso le mosse date. È un freno che
     non dipende dai giocatori simulati, che coi tabelloni pieni di cespugli sono troppo ottimisti: il 159 (carico 0,95, due file di
     cespugli coi vasi sopra) gli è costato 5 tentativi mentre l'attento lo vinceva 9 volte su 10. I livelli che ha giocato con carico fra
     1,0 e 1,2 gli sono costati 2–3 tentativi. Quindi: difficile 0,9–1,15 (meglio vicino a 1, come il 159), normale 0,7–1,1, facile fino a 0,8. */
  const carico = (x, cl) => (x.st.colpi + 2 * x.st.zolle + 0.5 * (x.st.peso - x.st.lavoro)) / mosseDi(x, cl);
  const adatto = {
    D: x => !x.ants && x.st.sepolti >= 4 && ((x.L.goals.length === 3 && tipi(x) === 3 && x.st.colpi >= 12 && x.st.piene >= 15) || (x.L.goals.length >= 2 && x.st.colpi >= 16))
      && carico(x, 'D') >= 0.9 && carico(x, 'D') <= 1.15 && rapp(x, 'D') >= 0.85 && rapp(x, 'D') <= 1.12 && mosseDi(x, 'D') >= LUNGO.D[0] && mosseDi(x, 'D') <= LUNGO.D[1],
    N: x => !!x.cls.N && rapp(x, 'N') >= 1.08 && rapp(x, 'N') <= 1.32 && carico(x, 'N') >= 0.7 && carico(x, 'N') <= 1.1,
    F: x => !!x.cls.F && rapp(x, 'F') >= 1.33 && carico(x, 'F') <= 0.8 && !x.L.goals.some(g => g.make),   /* nei facili niente pezzo da fare: alla moglie le due «facili» col Cespuglietto sono costate un secondo tentativo */
  };
  /* tabelloni a specchio (l'utente, 7/12: "posizioni particolari che possono richiamare delle composizioni"): quante caselle hanno lo
     stesso tipo di cosa della casella specchiata; le figure di genera.js valgono come composizioni anche se non sono a specchio */
  const cosa = t => t === '.' ? '.' : /^\d+$/.test(t) ? 'p' : t[0].toLowerCase();
  const specchio = x => { if (figura(x)) return 1; let tot = 0, ok = 0; x.L.map.forEach(r => { const c = r.split(' '); for (let i = 0; i < 2; i++) { tot++; if (cosa(c[i]) === cosa(c[4 - i])) ok++; } }); return ok / tot; };
  const voto = { D: x => x.st.piene / 30 + x.st.sepolti / 12 + (figura(x) ? 0.25 : 0) - x.coda * 0.3 + (x.L.goals.length === 3 ? 0.2 : 0) + specchio(x) - 0.5 * Math.abs(carico(x, 'D') - 1),
    N: x => x.st.piene / 40 + x.st.sepolti / 12 + (figura(x) ? 0.3 : 0) - x.coda * 0.3 + (x.L.goals.some(g => g.make) ? 0.15 : 0) + (x.L.goals.some(g => g.zolla) ? 0.1 : 0) + specchio(x),
    F: x => x.st.piene / 40 + (figura(x) ? 0.3 : 0) + specchio(x) + x.cls.F.ist };   /* fra i facili, quello facile anche per chi gioca d'istinto (alla moglie i due «facili» delle regole nuove sono costati un secondo tentativo) */
  /* partite nuove (semi diversi da quelli della ricerca) con le mosse della classe: se i controlli non tornano il tabellone si scarta */
  const fresche = (L, n, kind) => { const a = []; for (let k = 0; k < n; k++) a.push(GIO.gioca(L, 5000 + k, kind)); return a; };
  function rifinisci(x, cl) {
    const m = mosseDi(x, cl), att = fresche(x.L, 200, 'attento'), ist = fresche(x.L, 150, 'istinto'), cas = fresche(x.L, 100, 'caso');
    const r = { m, utente: R.pVince(m, x.N), att: GIO.vince(att, m), ist: GIO.vince(ist, m), cas: GIO.vince(cas, m) };
    const mai = ist.filter(v => v === Infinity).length / ist.length;
    if (!(x.par + MARGINE[cl] <= m) || r.cas > CASO[cl] || mai > 0.03 || r.att < 0.15) return null;
    if (cl === 'N' && r.att > 0.95) return null;                      /* per lui sarebbe facile */
    if (cl === 'F' && (r.att < 0.93 || r.ist < 0.6)) return null;
    return r;
  }
  const prendi = (cl, quanti, filtro) => {
    for (let k = 0; k < quanti; k++) {
      const coda2 = all.filter(x => !usati.has(x.idx) && adatto[cl](x) && (!filtro || filtro(x)) && !(figura(x) && perRic[x.L.ricetta]))   /* ogni figura una volta sola */
        .map(x => ({ x, v: voto[cl](x) - 0.6 * (perRic[x.L.ricetta] || 0) - 0.25 * (perTipo[x.tipo] || 0) - (figura(x) ? 0.12 * (perRic.figura || 0) : 0) })).sort((a, b) => b.v - a.v);
      let fatto = false;
      for (const c of coda2) {
        const r = rifinisci(c.x, cl); usati.add(c.x.idx);
        if (!r) continue;
        perRic[c.x.L.ricetta] = (perRic[c.x.L.ricetta] || 0) + 1; perTipo[c.x.tipo] = (perTipo[c.x.tipo] || 0) + 1; if (figura(c.x)) perRic.figura = (perRic.figura || 0) + 1;
        presi.push({ cl, x: c.x, r }); fatto = true; break;
      }
      if (!fatto) { if (filtro) { prendi(cl, quanti - k); return; } console.log('mancano tabelloni per la classe', cl); return; }
    }
  };
  /* un posto per ogni tipo di tabellone, così le 10 prove non si somigliano (se un tipo manca, il posto va al migliore che resta).
     Sei figure di genera.js (le composizioni della serie 2, quella che gli è piaciuta) e quattro ricette nuove che la serie 2 non
     aveva: zolle chiuse sotto i cespugli (serra, chiave), due file di cespugli coi vasi sopra (come il 159), massi fra i cespugli. */
  const zolla = x => x.L.goals.some(g => g.zolla), fare = x => x.L.goals.some(g => g.make), vasi = x => x.L.goals.some(g => g.vase);
  prendi('D', 1, x => x.L.ricetta === 'serra3' && x.L.goals.length === 3);
  prendi('D', 1, x => x.L.ricetta === 'figura albero');
  prendi('D', 1, x => x.L.ricetta === 'siepe3' && x.L.goals.length === 3);
  prendi('N', 1, x => figura(x) && zolla(x));
  prendi('N', 1, x => x.L.ricetta === 'figura sorriso');
  prendi('N', 1, x => x.L.ricetta === 'figura farfalla');
  prendi('N', 1, x => x.L.ricetta === 'massi3');
  prendi('N', 1, x => x.L.ricetta === 'chiave3' && fare(x) && zolla(x));
  prendi('F', 1, x => figura(x) && vasi(x));
  prendi('F', 1, x => figura(x) && !vasi(x));
  /* ordine sparso (la posizione non deve dire la classe), ma si comincia da un normale e non ci sono due facili o due difficili di fila */
  let order = presi.map((_, i) => i);
  for (let seme = 9191; seme < 9691; seme++) {
    let sd = seme; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
    const o = presi.map((_, i) => [rnd(), i]).sort((a, b) => a[0] - b[0]).map(x => x[1]), c = o.map(i => presi[i].cl);
    if (c[0] === 'N' && c.every((x, k) => !k || x === 'N' || x !== c[k - 1])) { order = o; break; }
  }
  const levels = [], info = [];
  order.forEach((i, k) => {
    const { cl, x, r } = presi[i], L = x.L;
    levels.push({ name: 'Prova ' + (k + 1), sec: L.sec, moves: r.m, sp: 1, spawn: L.spawn, goals: L.goals, map: L.map, seed: L.seed });
    info.push({ prova: k + 1, classe: { F: 'facile', N: 'normale', D: 'difficile' }[cl], ricetta: L.ricetta, mosse: r.m, carico: Math.round(carico(x, cl) * 100) / 100, stimaMosseUtente: Math.round(x.N * 10) / 10, vinceUtente: Math.round(r.utente * 100), attento: Math.round(r.att * 100), istinto: Math.round(r.ist * 100), caso: Math.round(r.cas * 100),
      par: x.par, servono: x.serv, coda: Math.round(x.coda * 100), struttura: x.st, obiettivi: L.goals, mappa: L.map, spawn: L.spawn });
    console.log(String(k + 1).padStart(2), info[k].classe.padEnd(9), (L.ricetta || '').padEnd(16), 'mosse', String(r.m).padStart(2), ' lui', info[k].vinceUtente + '%', ' istinto', info[k].istinto + '%', ' attento', info[k].attento + '%', ' caso', info[k].caso + '%', ' par', x.par, ' colpi', x.st.colpi, ' sepolti', x.st.sepolti, ' carico', carico(x, cl).toFixed(2), ' ', x.tipo, ' | ', L.map.join(' / '));
  });
  fs.writeFileSync(path.join(__dirname, '..', 'prova_v3.js'),
    '/* Prove, versione 3 (8/12 sera): fatte da tools/prova3.js dopo i voti dell\'utente sulle prime due serie. 10 livelli; si giocano da\n' +
    '   ?prova=3. Classe e numeri previsti sono in tools/prova3_dati.json. */\n' +
    'window.V3_PROVA_V3 = ' + JSON.stringify(levels) + ';\n');
  fs.writeFileSync(path.join(__dirname, 'prova3_dati.json'), JSON.stringify(info, null, 1));
  console.log('scritte', levels.length, 'prove; tabelloni buoni in tutto:', all.length, '| adatti: D', all.filter(adatto.D).length, 'N', all.filter(adatto.N).length, 'F', all.filter(adatto.F).length);
}

module.exports = { cerca, figure, scegli, coda, tipo };
if (require.main !== module) return;                                 /* usato come modulo (prova4.js): niente comandi */
if (process.argv[2] === 'cerca') cerca(+process.argv[3], +process.argv[4], process.argv[5], +(process.argv[6] || 0), +(process.argv[7] || 0), +(process.argv[8] || 0));
else if (process.argv[2] === 'figure') figure(+process.argv[3], +process.argv[4], process.argv[5], +process.argv[6], +process.argv[7]);
else if (process.argv[2] === 'scegli') scegli(process.argv.slice(3));
