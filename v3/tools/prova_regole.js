/* Prove «regole nuove» (8/12/2026). L'utente, sulle 7 regole proposte (claude/regole-livelli.md): "no, dammene 10 di prova".
   10 livelli fatti con le regole di regole.js, con le cose del blocco 101–200 (cespugli, vasi, zolle, massi; le formiche per ora no: i
   giocatori simulati non le sanno giudicare). I tabelloni vengono dalle ricette di ricette.js (fatte apposta per le regole) e, in più,
   da genera.js (make, figure comprese); si tengono solo quelli che passano i controlli di genera.js (niente coppie pronte, inizio solido)
   e di regole.js (tetti degli ostacoli, niente catene regalate, niente pezzi morti, pezzi da fare al massimo metà livello), e la classe
   la dà la misura coi giocatori «come una persona» (giocatori.js): 4 difficili, 4 normali, 2 facili, in ordine sparso. Le mosse sono
   quelle della classe, mai «esatte» (almeno 2 più del minimo possibile e di chi gioca bene).
   Uso: node v3/tools/prova_regole.js cerca <resto> <moduli> <out.json> [ricette] [da]   (prova i tabelloni; si può dividere in più processi;
        ricette = solo quelle, da = altri semi)
        node v3/tools/prova_regole.js scegli a.json b.json …   (sceglie i 10, scrive v3/prova_regole.js e tools/prova_regole_dati.json)
   Le 10 dell'8/12: cerca 0 2 / 1 2 (tutte le ricette), poi cerca … massi,formiche,vasi,giardino,zolle,sepolto 200, poi scegli sui 4 file. */
'use strict';
const fs = require('fs'), path = require('path');
const GEN = require('./genera.js'), R = require('./regole.js'), RIC = require('./ricette.js'), GIO = require('./giocatori.js');
const PER_RICETTA = { siepe: 70, sepolto: 40, zolle: 90, formiche: 60, massi: 80, vasi: 60, chiave: 120, giardino: 60 };

const tipo = L => (L.goals || []).map(g => g.make ? 'pezzi' : Object.keys(g)[0]).sort().join('+');
function cerca(resto, moduli, out, solo, da) {
  const res = [];
  let idx = da ? 2000 + da : 0;                                       /* da: altri tabelloni delle stesse ricette (semi diversi) */
  /* i tabelloni: le ricette di ricette.js (fatte apposta per le regole) e, in più, quelli di genera.js (figure comprese) */
  const fonti = [];
  for (const nome of RIC.NOMI) if (!solo || solo.includes(nome)) for (let k = 0; k < PER_RICETTA[nome]; k++) fonti.push(() => RIC.crea(nome, 4000 + RIC.NOMI.indexOf(nome) * 1000 + (da || 0) + k, { blocco: 1, raro: k % 3 === 0 }));
  if (!solo) for (let n = 120; n <= 199; n += 2) for (let tr = 0; tr < 2; tr++) fonti.push(() => { const L = GEN.make(n, n * 1000 + 800 + tr, {}); if (L.easy || L.hint) return null; L.ricetta = L.comp ? 'figura ' + L.comp : 'genera'; return L; });
  for (const fonte of fonti) {
    idx++;
    if (idx % moduli !== resto) continue;
    let L; try { L = fonte(); } catch (e) { continue; }
    if (!L) continue;
    delete L.hard; delete L.name; delete L.easy; delete L.moves; delete L.comp;
    L.seed = 700000 + idx * 7919;                                     /* la sequenza dei pezzi della prova */
    if (GEN.hasPairs(L) || !GEN.solidStart(L)) continue;
    if (L.goals.some(g => g.zolla) && !(L.map || []).some(r => /\bz\d/.test(r))) continue;
    /* controlli di struttura: per quali classi va bene? */
    const ok = {}; let f = null, any = false;
    for (const cl of ['F', 'N', 'D']) { const c = R.controlli(L, cl); f = c.f; ok[cl] = c.no; if (!c.no.length) any = true; }
    if (!any) continue;
    /* misura di corsa, poi quella vera solo se una classe è possibile */
    let mis = R.misura(L, { ist: 30, att: 24, esp: 10, cas: 24 });
    const poss = cl => !ok[cl].length && R.mosse(mis, cl, f).no.filter(x => !/fortuna|caso/.test(x)).length === 0;
    if (!['F', 'N', 'D'].some(poss)) continue;
    mis = R.misura(L, { ist: 160, att: 120, esp: 40, cas: 100 }); mis.par = GIO.par(L, 100);
    const cls = {};
    for (const cl of ['F', 'N', 'D']) { if (ok[cl].length) continue; const r = R.mosse(mis, cl, f); if (!r.no.length) cls[cl] = r; }
    if (!Object.keys(cls).length) continue;
    for (const cl of Object.keys(cls)) cls[cl].perPoco = R.perPoco(Object.assign({}, L), cls[cl].m, 30);
    const ff = Object.assign({}, f); delete ff.prob;
    res.push({ idx, L, f: ff, tipo: tipo(L), cls, serv: { ist: R.mediana(mis.ist), att: R.mediana(mis.att), esp: R.mediana(mis.esp), cas: R.mediana(mis.cas) } });
    fs.writeFileSync(out, JSON.stringify(res));
    console.log(String(idx).padStart(4), (L.ricetta || '').padEnd(16), tipo(L).padEnd(22), Object.keys(cls).map(cl => cl + ' ' + cls[cl].m + ' (ist ' + Math.round(cls[cl].ist * 100) + '% att ' + Math.round(cls[cl].att * 100) + '% caso ' + Math.round(cls[cl].cas * 100) + '%)').join(' · '), ' | ', L.map.join(' / '));
  }
  fs.writeFileSync(out, JSON.stringify(res));
  console.log('fatto', res.length);
}

/* sceglie le 10 prove: 4 difficili, 4 normali, 2 facili, il più possibile diverse fra loro (ricetta e obiettivi) */
function scegli(files) {
  const all = [].concat(...files.map(f => JSON.parse(fs.readFileSync(f, 'utf8'))));
  const voto = {
    D: x => (x.cls.D.att - x.cls.D.ist) + 0.3 * x.cls.D.perPoco - 0.5 * x.cls.D.cas,         /* dove pensare conta di più, e si perde per poco */
    N: x => -Math.abs(x.cls.N.ist - 0.68) + 0.3 * (x.cls.N.att - 0.85) + 0.2 * x.cls.N.perPoco - 0.5 * x.cls.N.cas,
    F: x => -Math.abs(x.cls.F.m - 16) / 20 - x.cls.F.cas,
  };
  const presi = [], usati = new Set(), perRic = {}, perTipo = {};
  const prendi = (cl, quanti) => {
    for (let k = 0; k < quanti; k++) {
      const c = all.filter(x => x.cls[cl] && !usati.has(x.idx))
        .map(x => ({ x, v: voto[cl](x) - 0.35 * (perRic[x.L.ricetta] || 0) - 0.2 * (perTipo[x.tipo] || 0) }))   /* meglio una ricetta e degli obiettivi non ancora usati */
        .sort((a, b) => b.v - a.v)[0];
      if (!c) { console.log('mancano tabelloni per la classe', cl); return; }
      usati.add(c.x.idx); perRic[c.x.L.ricetta] = (perRic[c.x.L.ricetta] || 0) + 1; perTipo[c.x.tipo] = (perTipo[c.x.tipo] || 0) + 1;
      presi.push({ cl, x: c.x });
    }
  };
  prendi('D', 4); prendi('N', 4); prendi('F', 2);
  /* ordine sparso ma fisso: dal numero della prova non si capisce la classe */
  let sd = 4242; const rnd = () => (sd = (sd * 16807) % 2147483647) / 2147483647;
  const order = presi.map((_, i) => i).sort(() => rnd() - 0.5);
  const levels = [], info = [];
  order.forEach((i, k) => {
    const { cl, x } = presi[i], r = x.cls[cl], L = x.L;
    levels.push({ name: 'Prova ' + (k + 1), sec: L.sec, moves: r.m, sp: 1, spawn: L.spawn, goals: L.goals, map: L.map, seed: L.seed });
    info.push({ prova: k + 1, classe: { F: 'facile', N: 'normale', D: 'difficile' }[cl], ricetta: L.ricetta, mosse: r.m, istinto: Math.round(r.ist * 100), attento: Math.round(r.att * 100), esperto: Math.round(r.esp * 100), caso: Math.round(r.cas * 100),
      servono: x.serv, par: r.par, persaPerPoco: Math.round(r.perPoco * 100), obiettivi: L.goals, mappa: L.map, spawn: L.spawn });
    console.log(String(k + 1).padStart(2), info[k].classe.padEnd(9), (L.ricetta || '').padEnd(14), 'mosse', String(r.m).padStart(2), ' istinto', info[k].istinto + '%', ' attento', info[k].attento + '%', ' a caso', info[k].caso + '%', ' par', r.par, ' per poco', info[k].persaPerPoco + '%', ' ', x.tipo, ' | ', L.map.join(' / '));
  });
  fs.writeFileSync(path.join(__dirname, '..', 'prova_regole.js'),
    '/* Prove «regole nuove» (8/12): fatte da tools/prova_regole.js con le regole di tools/regole.js. 10 livelli; l\'utente li gioca da\n' +
    '   ?prova=regole e dice com\'erano. Classe, ricetta e numeri dei giocatori simulati sono in tools/prova_regole_dati.json. */\n' +
    'window.V3_PROVA_R = ' + JSON.stringify(levels) + ';\n');
  fs.writeFileSync(path.join(__dirname, 'prova_regole_dati.json'), JSON.stringify(info, null, 1));
  console.log('scritte', levels.length, 'prove;', 'tabelloni buoni in tutto:', all.length, '(D ' + all.filter(x => x.cls.D).length + ', N ' + all.filter(x => x.cls.N).length + ', F ' + all.filter(x => x.cls.F).length + ')');
}

if (process.argv[2] === 'cerca') { cerca(+process.argv[3], +process.argv[4], process.argv[5], process.argv[6] ? process.argv[6].split(',') : null, +(process.argv[7] || 0)); return; }
if (process.argv[2] === 'scegli') { scegli(process.argv.slice(3)); return; }
module.exports = { cerca, scegli, tipo };
