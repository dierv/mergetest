/* Generatore dei livelli del mondo Giardino (dal 25 all'800) — 5/12/2026, struttura a puzzle: mondo = 800 livelli, 8 blocchi da 100,
   un puzzle per blocco (l'utente: "royal match fa 100 livelli ogni 2 settimane, e lo terrei anche io come format"; "va bene 800 per mondo";
   "avevamo deciso 800 livelli per mondo").
   Ogni blocco porta un pezzo nuovo, quello che si scopre nella Scacchiera (blocco 1 la Pianta fiorita, 5º gradino; blocco 2 il
   Cespuglietto fiorito… blocco 8 l'Albero delle stelle, 12º): i pezzi che cadono salgono di un gradino a ogni blocco.
   Usa solo quello che c'è già: obiettivi "fai N pezzi" e "rompi i cespugli" (radi, fitti, con regali nascosti), pezzi già sul tabellone;
   le meccaniche nuove (una ogni 100 livelli) si aggiungeranno blocco per blocco.
   Ogni livello nasce da un seme fisso, quindi rifacendo il giro escono gli stessi livelli.
   Ritmo come Royal Match: un livello difficile ogni 6 (30, 36, …) più l'ultimo di ogni blocco, e subito dopo uno facile.
   Per ogni livello le mosse le sceglie il simulatore (taratura.js: il giocatore medio vince ~7 volte su 10, ~5 su 10 i difficili); se le
   mosse escono troppe o troppo poche, o se il giocatore bravo non vince quasi sempre (vuol dire che conta troppo la fortuna), il livello
   si rifà con un altro seme.
   Uso: node v3/tools/genera.js [primo=25] [ultimo=800] [--scrivi]   (--scrivi riscrive in livelli.js la parte dopo il livello 24;
   va fatto con primo=25) */
'use strict';
const fs = require('fs'), path = require('path');
const V = require('../logica.js');
const T = require('./taratura.js');
const OLD = require('../livelli.js').slice(0, 24);

const NAMES1 = ['Il sentiero dei sassi', 'Il vaso rotto', 'Le margherite', 'La siepe alta', 'Il ponticello', 'La fontana',
  'I tulipani', 'Il nido', 'La serra', 'Le lucciole', "L'aiuola tonda", 'Il labirinto',
  'I girasoli', 'Il roseto', 'La panchina', "L'orto", 'Le fragole', 'Il pozzo',
  'La lavanda in fiore', 'Il gazebo', 'Le ninfee', 'Il melo', 'Le farfalle', 'Il cancelletto',
  'La carriola', 'Il pergolato', 'Le zucche', 'Il vialetto fiorito', 'Le api', "Il muro d'edera",
  'La casetta degli attrezzi', 'Le peonie', 'Il laghetto', "L'altalena", 'I mirtilli', 'La grande aiuola',
  'Lo gnomo', 'I papaveri', 'La meridiana', 'Le ortensie', 'Il ciliegio', 'Il bosco di bambù',
  'Le violette', 'Il glicine', 'La rana', 'I lillà', 'La staccionata', "Il giardino d'erbe",
  'Le camelie', 'Il rampicante', 'Le coccinelle', 'La lanterna', 'Il mulino', 'Il grande prato',
  'Le orchidee', 'La voliera', 'I gelsomini', 'Lo stagno', 'Il vaso di terracotta', "Il giardino d'inverno",
  'Le dalie', 'Il riccio', 'Le campanule', 'La scalinata', 'Il fico', 'Il roseto antico',
  'Le calendule', 'Il gatto sul muretto', 'Le primule', 'La fontanella', 'Il limone', 'Il giardino incantato',
  'Le stelle alpine', 'La luna nel laghetto', "L'ultima aiuola", 'La festa del giardino'];
if (NAMES1.length !== 76) throw new Error('nomi: ' + NAMES1.length);
/* dal blocco 2: posto del giardino + tema del puzzle del blocco (orto, roseto, giardino giapponese, frutteto, serra delle farfalle,
   bosco incantato, stelle; 5/12 sera: 6 e 7 al posto di inverno e festa, che erano i temi di altri mondi) */
const PLACES = ['Il sentiero', 'Il vaso', "L'aiuola", 'La siepe', 'Il cancello', 'La fontana', 'Il ponticello', 'La panchina', 'Il cesto',
  "L'angolo", 'Il prato', 'La radura', 'Il muretto', 'La serra', 'Il vialetto', "L'arco", 'La pergola', 'Lo stagno', 'La terrazza', 'Il cortile'];
const THEMES = [null,
  ['dei pomodori', 'delle zucche', "dell'insalata", 'dei girasoli', 'delle melanzane', 'dei cavoli', 'delle carote', 'dei fagioli'],
  ['delle rose', 'del pavone', 'dei conigli', 'delle statue', 'dei petali', 'delle siepi', 'del labirinto', 'delle peonie'],
  ['dei ciliegi', 'delle carpe', 'delle lanterne', 'del bambù', 'dei bonsai', 'della gru', 'del tè', 'delle pietre'],
  ['delle mele', 'delle pere', 'degli scoiattoli', 'dei funghi', 'delle foglie', 'dei ricci', 'del mulino', 'delle castagne'],
  ['delle farfalle', 'delle orchidee', 'dei pesci rossi', 'delle felci', 'del pappagallo', 'delle palme', 'delle liane', 'dei cactus'],
  ['delle fate', 'del cerbiatto', 'del ruscello', 'delle querce', 'del muschio', 'del tramonto', 'delle more', 'dei mirtilli'],
  ['delle stelle', 'dei gufi', 'della luna', 'delle casette', 'delle comete', 'dei sogni', 'della notte', 'delle scalette']];
/* 6/12 sera: nomi corretti dall'utente (dove posto + tema non suonava bene) */
const RENAME = { 103: "Lo stagno vicino all'orto", 112: "La fontana dell'ortolano", 121: "Il ponticello tra gli orti", 158: "Il cesto di lattuga", 195: "L'orto in riva allo stagno", 234: "Il cesto tra le siepi", 243: "Le statuine nel cesto", 285: "La siepe del labirinto", 308: "L'aiuola accanto allo stagno", 314: "Il ponticello di bambù", 368: "Il nido della gru", 437: "Gli scoiattoli tra i vasi", 547: "Il prato in riva allo stagno", 556: "La siepe lungo lo stagno", 642: "Il giaciglio del cerbiatto", 684: "Il cesto di ghiande", 701: "Il vaso sui gradini", 729: "Il cesto sulla scala", 800: "L'aiuola in cima alla scala" };
function nameOf(n) {
  if (RENAME[n]) return RENAME[n];
  if (n <= 100) return NAMES1[n - 25];
  const b = Math.floor((n - 1) / 100), k = (n - 1) % 100;
  const all = []; PLACES.forEach(p => THEMES[b].forEach(t => all.push(p + ' ' + t)));
  const r = rngOf(777 + b); for (let i = all.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [all[i], all[j]] = [all[j], all[i]]; }
  return all[k];
}
const PIECES = ['Seme', 'Germoglio', 'Piantina', 'Fiore', 'Pianta fiorita', 'Cespuglietto fiorito', 'Cespuglio fiorito', 'Alberello in fiore',
  'Albero in fiore', 'Grande albero in fiore', "Casetta sull'albero", 'Albero delle stelle'];
const ART_F = ['il', 'il', 'la', 'il', 'la', 'il', 'il', "l'", "l'", 'il', 'la', "l'"];
const PLUR = ['Semi', 'Germogli', 'Piantine', 'Fiori', 'Piante fiorite', 'Cespuglietti fioriti', 'Cespugli fioriti', 'Alberelli in fiore',
  'Alberi in fiore', 'Grandi alberi in fiore', "Casette sull'albero"];
const FEM = [3, 5, 11];                                               /* gradini femminili: Piantina, Pianta fiorita, Casetta */
const argN = process.argv.filter(a => /^\d+$/.test(a)).map(Number);
const FIRST = argN[0] || 31, LAST = argN[1] || 800;   /* 5/12 sera: i livelli 1–30 sono scritti a mano */

function rngOf(seed) {
  let a = seed >>> 0;
  return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}
const kOf = n => (n - 1) % 100 + 1;                                   /* posto nel blocco: 1…100 */
const intro = n => n === 50 || n === 60 || n === 75 || (n > 100 && kOf(n) === 1);   /* livello che spiega una novità: facile (7/12: 50 zolle, 75 massi) */
/* 7/12, l'utente: "terrei 25 i vasi. 50 la zolla di terra … e al livello 75 i massi": dopo il loro livello restano in tutti i blocchi */
const EARLY = n => n >= 75 ? ['Z', 'M'] : n >= 50 ? ['Z'] : [];
const isHard = n => !intro(n) && (kOf(n) % 6 === 0 || kOf(n) === 100);
const easyAfter = n => kOf(n) > 1 && (kOf(n) - 1) % 6 === 0;                             /* subito dopo un difficile: respiro */

/* righe del tabellone dal basso: per ogni colonna le caselle piene stanno una sopra l'altra (niente buchi sotto) */
const ROWS = {
  b: ['b b b b b', 'b . b . b', '. b . b .', 'b . . . b', 'b b . b b', '. b b b .'],
  B: ['B B B B B', 'B . B . B', '. B . B .', 'B b B b B', 'b B b B b', 'B b b b B', 'b B B B b'],
  /* 8/12, l'utente (prova 7: "il livello è orribile, in poche mosse il tabellone è già vuoto"): righe di pezzi piene, senza colonne vuote */
  p: ['1 2 3 2 1', '3 1 2 1 3', '2 3 1 3 2', '1 3 2 3 1', '3 2 1 2 3', '2 1 3 1 2'],
  v: ['v . v . v', '. v . v .', 'v v . v v', 'v2 . v . v2', '. v2 . v2 .', 'v . v2 . v'],   /* vasi (dal 25): cadono, 1–3 strati */
  /* 6/12: ostacoli nuovi, uno per blocco: formiche (101), rovi (201), palude (301), fuoco (401) */
  q: ['1 2 3 2 1', '3 1 2 1 3', '2 3 1 3 2', '1 3 2 3 1', '3 2 1 2 3', '2 1 3 1 2'],          /* file piene (sotto le formiche) */
  r: ['r . r . r', '. r . r .', 'r . . . r', '. . r . .', '. r . . .', '. . . r .'],   /* 6/12: al massimo 3 (ora servono 2 colpi) */
  s: ['s . s . s', 's s . s s', '. s s s .', 's . . . s', 's s s s s', '. s . s .'],
  x: ['x . . . x', '. . x . .', 'x . . . .', '. . . . x', '. x . x .'],
  /* 6/12: farfalle (501), ragnatele (601), lanterne col buio (701) */
  w: ['. w . w .', 'w . . . w', '. . w . .', 'w . w . w', '. w . . .', '. . . w .', 'w . . w .'],
  l: ['. . l . .', '. l . l .', 'l . . . l', '. l . . .', '. . . l .'],
  /* 7/12: zolle (dal 50, col pezzo sepolto) e massi (dal 75) */
  z: ['z . z . z', '. z . z .', 'z . . . z', 'z z . z z', '. z z z .', 'z . z z .', '. z . . z'],
  m: ['m . . . m', '. m . m .', '. . m . .', 'm . . . .', '. . . . m', '. m . . .', '. . . m .']
};
const OBS = ['F', 'R', 'S', 'X', 'Y', 'W', 'L'];                      /* blocco 1 formiche, 2 rovi, 3 palude, 4 fuoco, 5 farfalle, 6 ragnatele, 7 buio e lanterne */
const OBS_HINT = {
  F: 'Novità: le <b>formiche</b>! Falle scendere fino in fondo al tabellone per salvarle.',
  R: 'Novità: i <b>rovi</b>! Per sfoltire un rovo, fai una fusione nella casella accanto.<br>Quando il rovo è sfoltito, unisci il pezzo che nasconde a uno uguale. Il rovo sparirà.<br>Se non colpisci rovi per una mossa, uno di quelli sfoltiti torna fitto. Se sono già tutti fitti, può spuntarne uno accanto.',
  S: 'Novità: la <b>palude</b>! A fine mossa, il pezzo sulla palude perde un gradino.<br>Per ripulirla, fai una fusione su quella casella o usa l\'Ape.',
  X: 'Novità: il <b>fuoco</b>! Brucia subito i pezzi che lo toccano.<br>Il numero indica quante mosse mancano prima che il fuoco si spenga.',
  Y: 'Novità: le <b>farfalle</b>! Per liberarne una, unisci il pezzo su cui si è posata.<br>Ogni due mosse si sposta su un altro pezzo.',
  W: 'Novità: le <b>ragnatele</b>! Trattengono i pezzi anche se sotto c\'è spazio.<br>Per strapparne una, fai una fusione sulla sua casella o in quella accanto.',
  L: 'Novità: il <b>buio</b>! Al buio i pezzi si vedono appena.<br>Fai una fusione accanto a una <b>lanterna</b> per accenderla e illuminare le caselle vicine.',
  Z: 'Novità: le <b>zolle di terra</b>! Dentro c\'è un pezzo sepolto.<br>Fai cadere accanto un pezzo uguale: la fusione avviene lì e la terra sparisce.',
  M: 'Novità: i <b>massi</b>! Non si muovono e non si rompono: né con le fusioni, né con l\'Ape, né con i poteri.<br>Gioca intorno a loro.'
};
function stack(rows) {
  /* toglie le caselle sospese: una casella piena deve avere sotto una casella piena */
  const g = rows.map(r => r.split(' '));
  const empty = t => t === '.' || t === 's' || t === 'w';            /* palude e ragnatela vuote sono solo il fondo: non reggono niente */
  for (let k = 1; k < g.length; k++) for (let c = 0; c < 5; c++) if (!empty(g[k][c]) && empty(g[k - 1][c]) && !/^[rbBxwl]/.test(g[k][c])) g[k][c] = '.';
  const out = g.map(r => r.join(' '));
  if (!out.some(r => /\bw|\bl\b/.test(r))) return out.filter(r => r !== '. . . . .');   /* come prima */
  while (out.length && out[out.length - 1] === '. . . . .') out.pop();   /* 6/12: con ragnatele e lanterne le righe vuote in mezzo restano (il buco sotto) */
  return out;
}
/* 7/12: righe di pezzi sotto quelle che ci sono (righe dal basso), senza due pezzi uguali uno sopra l'altro */
function fillUnder(rows, want, upRow, rnd) {
  for (let k = 0; rows.length < want && k < 6; k++) {
    let row = null;
    for (let tries = 0; tries < 25; tries++) {
      const cand = upRow(pick(ROWS.p, rnd)).split(' '), above = rows[0] ? rows[0].split(' ') : null;
      if (!above || cand.every((x, c) => x === '.' || parseInt(x) !== parseInt(above[c]))) { row = cand.join(' '); break; }
    }
    if (!row) return;
    rows.unshift(row);
  }
}
function hide(row, rnd, p, maxG) {                                   /* regali nascosti nei cespugli */
  return row.split(' ').map(t => /^[bB]$/.test(t) && rnd() < p ? t + (2 + Math.floor(rnd() * (maxG - 1))) : t).join(' ');
}
const pick = (a, rnd) => a[Math.floor(rnd() * a.length)];

/* un livello: tipo e misure crescono col numero dentro il blocco (t da 0 a 1), i difficili spingono di più, quelli dopo un difficile
   di meno. Blocco b (0 = livelli 1–100): pezzo nuovo = gradino 5 + b, i pezzi che cadono e quelli già sul tabellone salgono di b gradini. */
function make(n, seed, opt = {}) {
  const rnd = rngOf(seed), b = Math.floor((n - 1) / 100), t = ((n - 1) % 100) / 99;
  const top = 5 + b, sh = b;                                          /* gradino del pezzo nuovo, spostamento dei gradini */
  const hard = isHard(n), easy = easyAfter(n), first = b > 0 && n % 100 === 1;
  const push = hard ? 1 : easy ? -1 : 0;
  /* V = vasi, VM = vasi + pezzi, BV = cespugli + vasi (5/12 sera); F formiche, R rovi, S palude, X fuoco (6/12, dal blocco 1, 2, 3, 4) */
  const obs = EARLY(n).concat(OBS.filter((k, i) => b >= i + 1)), newObs = first ? OBS[b - 1] : n === 50 ? 'Z' : n === 75 ? 'M' : null;
  const kinds = newObs ? [newObs] : first ? ['M5'] : n === 60 ? ['M4'] : easy ? ['M3', 'M4', 'B', 'V'].concat(obs) : hard ? ['BM5', 'B', 'BM4', 'VM', 'BV'].concat(obs, obs) : ['M4', 'M5', 'B', 'BM4', 'BM5', 'MM', 'M3', 'V', 'VM', 'BV'].concat(obs, obs);
  let kind = pick(kinds, rnd);
  const L = { sec: b + 2, name: nameOf(n), moves: 0 };
  if (hard) L.hard = true;
  if (intro(n)) L.easy = true;
  L.sp = 1;                                                         /* l'Ape da subito (6/12) */
  L.spawn = Array(sh).fill(0).concat(rnd() < 0.25 + 0.2 * t ? [6, 3, 1] : [8, 4, 2, 1]);
  const up = tok => /^[vx]/.test(tok) ? tok : tok.replace(/\d+/, d => +d + sh);   /* vasi (strati) e fuoco (mosse) non salgono */
  const upRow = row => row.split(' ').map(up).join(' ');
  const goals = [];
  let rows = [];
  const lvl = Math.max(0, Math.min(4, Math.round(t * 2 + Math.min(b, 4) * 0.15 + push + rnd() * 1.5)));   /* 0…4: quanto è grosso */
  /* 7/12 sera: composizioni (figure) nei difficili sempre, negli altri spesso */
  const cp = !opt.noComp && !first && !intro(n) && (hard || rnd() < 0.6) ? compose(n, obs, lvl, hard, top, sh, rnd) : null;
  if (cp) { kind = 'C'; rows = cp.rows; goals.push(...cp.goals); L.comp = cp.name; }
  if (kind === 'C') { /* già fatto */ }
  else if (kind === 'F') {                                                 /* formiche sopra file piene di pezzi: si salvano arrivando giù */
    const nr = first ? 1 : 1 + (lvl >= 2 ? 1 : 0) + (lvl >= 4 ? 1 : 0);
    let prev = null;
    for (let k = 0; k < nr; k++) {
      let row; for (let tries = 0; tries < 20; tries++) { row = pick(ROWS.q, rnd); if (!prev || row.split(' ').every((x, c) => x !== prev.split(' ')[c])) break; }
      rows.push(upRow(row)); prev = row;
    }
    const na = first ? 2 : Math.min(3, 1 + Math.floor(lvl / 2) + (rnd() < 0.3 ? 1 : 0)), cols = [0, 1, 2, 3, 4].sort(() => rnd() - 0.5).slice(0, na);
    rows.push([0, 1, 2, 3, 4].map(c => cols.includes(c) ? 'f' : '.').join(' '));
    goals.push({ ant: true });
    if (!first && lvl >= 3) goals.push({ make: top - 1, n: 1 });
  } else if (kind === 'R') {                                          /* rovi: si rompono come i cespugli, crescono se non li colpisci */
    if (!first && rnd() < 0.5) rows.push(upRow(pick(ROWS.p, rnd)));
    const nr = first ? 1 : Math.min(2, 1 + Math.floor(lvl / 3));
    if (first) rows.push(upRow(pick(['1 2 r2 2 1', '2 1 r1 1 2'], rnd)));   /* il primo: un rovo fra i pezzi, si colpisce subito; dentro un pezzo uguale ai vicini */
    else for (let k = 0; k < nr; k++) rows.push(upRow(pick(ROWS.r, rnd).split(' ').map(t => t === 'r' ? 'r' + (1 + Math.floor(rnd() * 3)) : t).join(' ')));   /* 6/12: ogni rovo ha un pezzo dentro (il leggero si toglie unendolo) */
    goals.push({ rovo: true });
  } else if (kind === 'S') {                                          /* palude sul fondo, a volte con un pezzo sopra */
    rows.push(upRow(pick(first ? ['s . s . s', '. s . s .'] : ROWS.s, rnd).split(' ').map(t => t === 's' && rnd() < 0.35 ? 's' + (1 + Math.floor(rnd() * 3)) : t).join(' ')));
    if (!first && rnd() < 0.4) rows.push(upRow(pick(ROWS.p, rnd)));
    goals.push({ palude: true });
    if (!first && lvl >= 3) goals.push({ make: top - 1, n: 1 });
  } else if (kind === 'X') {                                          /* fuoco: si spegne da solo dopo qualche mossa */
    const life = 4 + Math.floor(lvl * 1.5) + Math.floor(rnd() * 3);
    rows.push(pick(first ? ['. . x . .'] : ROWS.x, rnd).split(' ').map(t => t === 'x' ? 'x' + life : t).join(' '));
    if (!first && rnd() < 0.5) { const br = pick(ROWS.b, rnd).split(' '), fr = rows[0].split(' '); rows.push(br.map((t, c) => /^x/.test(fr[c]) ? '.' : t).join(' ')); goals.push({ bush: true }); }
    goals.push({ make: top - 1, n: first ? 2 : 2 + Math.ceil(lvl * 0.7) });
  } else if (kind === 'Y') {                                          /* farfalle posate su alcuni pezzi */
    const nr = first ? 1 : 1 + (lvl >= 2 ? 1 : 0);
    for (let k = 0; k < nr; k++) rows.push(upRow(pick(ROWS.p, rnd)));
    const cells = []; rows.forEach((row, i) => row.split(' ').forEach((t, c) => { if (/^\d+$/.test(t)) cells.push([i, c]); }));
    cells.sort(() => rnd() - 0.5);
    const na = Math.min(cells.length, first ? 2 : 2 + Math.floor(lvl / 2) + (rnd() < 0.3 ? 1 : 0));
    const g = rows.map(r => r.split(' ')); cells.slice(0, na).forEach(([i, c]) => { g[i][c] += 'y'; }); rows = g.map(r => r.join(' '));
    goals.push({ farfalla: true });
    if (!first && lvl >= 3) goals.push({ make: top - 1, n: 1 });
  } else if (kind === 'W') {                                          /* ragnatele sospese sopra i pezzi: sotto resta un buco */
    rows.push(upRow(pick(ROWS.p, rnd)));
    if (!first && rnd() < 0.4) rows.push(upRow(pick(ROWS.p, rnd)));
    const gap = first ? 1 : 1 + Math.floor(rnd() * 2), nw = first ? 1 : 1 + (lvl >= 3 ? 1 : 0);
    for (let k = 0; k < gap; k++) rows.push('. . . . .');
    for (let k = 0; k < nw; k++) rows.push(pick(first ? ['. . w . .'] : ROWS.w, rnd).split(' ').map(t => t === 'w' && rnd() < 0.4 ? 'w' + (1 + Math.floor(rnd() * 3) + sh) : t).join(' '));
    goals.push({ ragnatela: true });
    if (!first && lvl >= 2) goals.push({ make: top - 1, n: 1 + Math.floor(lvl / 3) });
  } else if (kind === 'L') {                                          /* lanterne spente col buio intorno (il buio si calcola alla fine) */
    rows.push(upRow(pick(ROWS.p, rnd)));
    if (!first && rnd() < 0.5) rows.push(upRow(pick(ROWS.p, rnd)));
    const nl = first ? 1 : 1 + (lvl >= 2 ? 1 : 0);
    for (let k = 0; k < nl; k++) rows.push(pick(first ? ['. . l . .'] : ROWS.l, rnd));
    goals.push({ lanterna: true });
    if (!first && lvl >= 2) goals.push({ make: top - 1, n: 1 + Math.floor(lvl / 2) });
  } else if (kind === 'Z') {                                          /* zolle: pezzi sepolti nella terra, sopra una fila di pezzi (7/12) */
    const novel = n === 50;
    const nr = novel ? 1 : 1 + (lvl >= 3 ? 1 : 0);
    /* 8/12, l'utente (prova 8: "la terra è praticamente inutile, in una mossa viene rimossa"): le zolle stanno in basso, coperte da una fila
       di pezzi, e il pezzo sepolto è più alto (2–4 invece di 1–3): per toglierle bisogna scavare e portargli accanto il pezzo giusto */
    if (novel) { rows.push(upRow('1 2 3 2 1')); rows.push(upRow('z1 . z2 . z3')); }
    else {
      for (let k = 0; k < nr; k++) rows.push(upRow(pick(ROWS.z, rnd).split(' ').map(t => t === 'z' ? 'z' + (2 + Math.floor(rnd() * 3)) : String(1 + Math.floor(rnd() * 3))).join(' ')));
      rows.push(upRow(pick(ROWS.p, rnd)));
    }
    goals.push({ zolla: true });
    if (!novel && lvl >= 2) goals.push({ make: top - 1, n: 1 + Math.floor(lvl / 2) });
  } else if (kind === 'M') {                                          /* massi: fermi per sempre, si gioca intorno (7/12) */
    const novel = n === 75;
    rows.push(upRow(pick(ROWS.p, rnd)));
    if (!novel && rnd() < 0.5) rows.unshift(pick(ROWS.m, rnd));        /* a volte i massi stanno sul fondo, sotto i pezzi */
    else rows.push(pick(novel ? ['m . . . m', '. m . m .'] : ROWS.m, rnd));
    if (!novel && rnd() < 0.5) { rows.push(upRow(hide(pick(ROWS.b, rnd), rnd, 0.22, 4))); goals.push({ bush: true }); }
    goals.push({ make: top - 1, n: novel ? 3 : 2 + Math.ceil(lvl * 0.7) });
  } else if (first) rows.push(upRow('1 2 3 2 1'));
  else if (kind[0] === 'B') {
    const nr = Math.max(1, Math.min(4, (kind === 'B' ? 2 : 1) + Math.floor(lvl / 2)));
    for (let k = 0; k < nr; k++) rows.push(upRow(hide(pick(k === 0 || rnd() < 0.5 ? ROWS.B : ROWS.b, rnd), rnd, 0.22, 4)));
    if (rnd() < 0.3) rows.unshift(upRow(pick(ROWS.p, rnd)));      /* a volte una fila di pezzi sotto i cespugli */
    if (kind === 'BV') rows.push(pick(ROWS.v, rnd));
    goals.push({ bush: true });
    if (kind === 'BV') goals.push({ vase: true });
  } else if (kind[0] === 'V') {
    rows.push(upRow(pick(ROWS.p, rnd)));                              /* i vasi stanno su una fila di pezzi */
    const nv = Math.max(1, Math.min(3, 1 + Math.floor(lvl / 2)));
    for (let k = 0; k < nv; k++) rows.push(pick(ROWS.v, rnd));
    goals.push({ vase: true });
  } else if (rnd() < 0.45) rows.push(upRow(pick(ROWS.p, rnd)));
  /* 7/12, l'utente: "molti livelli mi sembrano ancora troppo semplici, ho provato il 31 e 32 e li ho vinti giocando praticamente
     casualmente. falli più complessi (non per forza con meno mosse) ma magari con un tabellone più pieno e obiettivi più complessi":
     tabellone mai vuoto (almeno 2 righe sotto, 3 da metà blocco, una in più nei difficili, una in meno dopo un difficile) e spesso un
     secondo obiettivo di pezzi; i livelli si tengono solo se giocando a caso si vince di rado (vedi CASO_MAX) */
  if (!first && !intro(n) && !['S', 'X', 'C'].includes(kind)) fillUnder(rows, Math.min(4, 2 + (t > 0.3 ? 1 : 0) + (hard ? 1 : 0) - (easy ? 1 : 0)), upRow, rnd);
  if (kind === 'M3') goals.push({ make: top - 2, n: 6 + lvl + Math.floor(rnd() * 3) });
  if (kind === 'M4' || kind === 'BM4' || kind === 'VM') goals.push({ make: top - 1, n: (kind === 'M4' ? 3 : 1) + Math.ceil(lvl * 0.8) });
  if (kind === 'M5' || kind === 'BM5') goals.push({ make: top, n: first ? 1 : 1 + Math.floor(lvl / (kind === 'M5' ? 1.4 : 2.5)) });
  if (kind === 'MM') { goals.push({ make: top - 1, n: 1 + Math.floor(lvl / 2) }); goals.push({ make: top, n: 1 + Math.floor(lvl / 3) }); }
  if (kind !== 'C' && !first && !intro(n) && !easy && goals.length === 1 && rnd() < 0.45 + 0.3 * t) {   /* 7/12: un secondo obiettivo di pezzi */
    const g0 = goals[0];
    if (g0.make === top) goals.push({ make: top - 2, n: 4 + lvl });
    else if (g0.make) goals.push(g0.make === top - 1 ? { make: top - 2, n: 3 + lvl } : { make: top - 1, n: 1 + Math.ceil(lvl / 2) });
    else goals.push({ make: top - 1, n: 1 + Math.ceil(lvl / 2) });
  }
  /* 6/12: livelli misti (l'utente: "i livelli successivi al nuovo ostacolo possono contenere anche gli altri ostacoli") */
  if (kind !== 'C' && !first && !intro(n) && rnd() < (b > 0 ? Math.min(0.6, 0.3 + 0.07 * b) : 0.35 + 0.3 * t)) rows = mix(rows, goals, obs, sh, lvl, rnd);   /* 7/12: anche nel blocco 1 (cespugli o vasi) */
  L.goals = goals;
  rows = stack(rows);
  if (rows.length) L.map = rows.slice().reverse();                     /* in livelli.js le righe vanno dall'alto */
  capGoal(L);
  darkOf(L);
  if (newObs) L.hint = OBS_HINT[newObs] + (first ? '<br>' : '');
  if (first) L.hint = (L.hint || '') + `Nuovo pezzo: ${ART_F[top - 1] === "l'" ? "l'" : ART_F[top - 1] + ' '}<b>${PIECES[top - 1]}</b>!<br>Per ottener${FEM.includes(top) ? 'la' : 'lo'}, unisci due ${PLUR[top - 2][0].toLowerCase() + PLUR[top - 2].slice(1)}.`;
  return L;
}


/* ---- composizioni (7/12 sera, l'utente: "vorrei livelli anche più belli, magari con posizioni particolari che possono richiamare delle
   composizioni. inoltre un livello difficile non deve essere solo lungo (merge del seme 10 volte con solo 11 mosse disponibili) deve
   essere intricato con 2/3 obiettivi non ripetitivi") ----
   Figure disegnate dall'alto: O = ostacolo principale, Q = secondo ostacolo, p = pezzo, . = vuoto (solo sopra la figura: sotto ogni
   casella piena non restano buchi, li riempiono i pezzi). Le figure storte si specchiano a caso. */
const COMP = {
  cuore: ['. O . O .', 'O p O p O', 'O p p p O', 'p O p O p', 'p p O p p'],
  rombo: ['. . O . .', '. O p O .', 'O p Q p O', 'p O p O p', 'p p O p p'],
  sorriso: ['p O p O p', 'p p p p p', 'O p Q p O', 'p O O O p'],
  fiore: ['. . Q . .', '. Q O Q .', 'p p Q p p', 'p p p p p'],
  albero: ['. . O . .', '. O O O .', 'O O O O O', 'p p Q p p', 'p p Q p p'],
  scala: ['O . . . .', 'p O . . .', 'p p O . .', 'p p p O .', 'p p p p Q'],
  coppa: ['O . . . O', 'p O . O p', 'p p O p p', 'p Q p Q p'],
  torri: ['O . . . O', 'O . . . O', 'Q p . p Q', 'O p p p O'],
  croce: ['. . O . .', '. O Q O .', 'p p O p p', 'p p p p p'],
  scacchi: ['O p O p O', 'p O p O p', 'O p O p O'],
  onda: ['. O . . .', 'O p O . O', 'p p p O p', 'Q p p p Q'],
  cancello: ['O . O . O', 'O p p p O', 'O Q p Q O'],
  piramide: ['. . O . .', '. O p O .', 'O p Q p O', 'p p p p p'],
  ics: ['O . . . O', 'p O . O p', 'p p Q p p', 'p O p O p', 'O p p p O'],
  ponte: ['Q . . . Q', 'O O O O O', 'p p p p p'],
  fontana: ['. . O . .', '. . Q . .', 'O p Q p O', 'O O p O O'],
  occhi: ['. O . O .', 'O Q O Q O', 'p O p O p'],
  farfalla: ['O . . . O', 'O O Q O O', 'p O p O p', 'O p p p O']
};
/* che ostacolo può disegnare una figura: cespugli, rovi, zolle, vasi, palude (pezzo sulla palude), farfalle (sui pezzi); i massi solo come Q */
const COMP_OK = ['B', 'R', 'Z', 'V', 'S', 'Y'];
const GOAL_OF = { B: 'bush', R: 'rovo', Z: 'zolla', V: 'vase', S: 'palude', Y: 'farfalla' };
function compose(n, obs, lvl, hard, top, sh, rnd) {
  const names = Object.keys(COMP), name = pick(names, rnd);
  let g = COMP[name].map(r => r.split(' '));
  if (rnd() < 0.5) g = g.map(r => r.slice().reverse());                /* specchiata */
  /* la figura la disegnano gli ostacoli fermi (cespugli, rovi, zolle, palude); vasi (cadono), farfalle e massi solo come secondo ostacolo */
  const kinds = ['B', 'V'].concat(obs).filter(k => COMP_OK.includes(k));
  const A = pick(kinds.filter(k => ['B', 'R', 'Z', 'S'].includes(k)), rnd);
  const rest = kinds.filter(k => k !== A).concat(obs.includes('M') ? ['M', 'M'] : []);
  /* nei difficili il secondo ostacolo c'è sempre (anche dove la figura non ha Q: si alternano le caselle O), negli altri a volte */
  const hasQ = g.some(r => r.includes('Q'));
  let Bk = hard || rnd() < 0.45 ? pick(rest.length ? rest : ['B'], rnd) : null;
  if (Bk === A) Bk = null;
  if (hard && Bk && !hasQ) g = g.map((r, i) => r.map((t, c) => t === 'O' && (i + c) % 2 ? 'Q' : t));
  if (!Bk) g = g.map(r => r.map(t => t === 'Q' ? 'O' : t));
  const H = g.length, C = 5;
  /* niente buchi sotto le caselle piene */
  for (let c = 0; c < C; c++) { let on = false; for (let i = 0; i < H; i++) { if (g[i][c] !== '.') on = true; else if (on) g[i][c] = 'p'; } }
  const thick = Math.min(0.85, 0.25 + lvl * 0.12 + (hard ? 0.2 : 0));
  const pc = () => 1 + Math.floor(rnd() * 3);
  const bt = { O: rnd() < thick ? 'B' : 'b', Q: rnd() < thick ? 'B' : 'b' };   /* cespugli della figura tutti uguali: la figura si legge meglio */
  const tok = (k, i, c, w) => {
    if (k === 'B') return bt[w] + (rnd() < 0.15 ? String(2 + Math.floor(rnd() * 3)) : '');
    if (k === 'R') return 'r' + pc();
    if (k === 'Z') return 'z' + (2 + Math.floor(rnd() * 3));                /* 8/12: sepolto 2–4, non si toglie con la prima mossa */
    if (k === 'V') return 'v' + (rnd() < thick * 0.6 ? (rnd() < 0.4 ? '3' : '2') : '');
    if (k === 'S') return 's' + pc();
    if (k === 'Y') return pc() + 'y';
    if (k === 'M') return 'm';
    return 'p';
  };
  g = g.map((r, i) => r.map((t, c) => t === 'O' ? tok(A, i, c, 'O') : t === 'Q' ? tok(Bk, i, c, 'Q') : t));
  /* pezzi: mai due uguali vicini (anche coi pezzi nascosti nelle zolle e nei rovi) */
  const val = t => { const m = /^[zrs]?(\d+)y?$/.exec(t); return m ? +m[1] : 0; };
  for (let i = 0; i < H; i++) for (let c = 0; c < C; c++) {
    if (g[i][c] !== 'p') continue;
    const near = [[i - 1, c], [i + 1, c], [i, c - 1], [i, c + 1]].map(([a, b2]) => g[a] && val(g[a][b2] || '')).filter(Boolean);
    const opts = [1, 2, 3].filter(v => !near.includes(v));
    g[i][c] = String(opts.length ? pick(opts, rnd) : pc());
  }
  /* le farfalle si posano sui pezzi che ci sono: gli Y diventano pezzi con la farfalla (già fatti da tok) */
  const rows = g.map(r => r.map(t => /^[vxm]/.test(t) ? t : t.replace(/\d+/, d => +d + sh)).join(' ')).reverse();   /* righe dal basso, gradini del blocco */
  const goals = [];
  if (GOAL_OF[A]) goals.push({ [GOAL_OF[A]]: true });
  if (Bk && GOAL_OF[Bk]) goals.push({ [GOAL_OF[Bk]]: true });
  /* un solo obiettivo di pezzi, mai lungo e ripetitivo: il pezzo nuovo (pochi) o quello prima (qualcuno di più) */
  if (hard || goals.length < 2 && rnd() < 0.7) goals.push(rnd() < 0.5 ? { make: top, n: 1 + (hard && rnd() < 0.4 ? 1 : 0) } : { make: top - 1, n: 2 + Math.floor(lvl / 2) });
  if (!goals.length) goals.push({ make: top - 1, n: 2 + Math.floor(lvl / 2) });
  return { rows, goals, name };
}

/* buio (6/12): le caselle fino a 2 passi da una lanterna (tutte si possono illuminare), su un tabellone 7 × 5 */
function darkOf(L) {
  if (!L.map || !L.map.some(r => /\bl\b/.test(r))) return;
  const R = 7, C = 5, off = R - L.map.length, lamps = [];
  L.map.forEach((row, k) => row.split(' ').forEach((t, c) => { if (t === 'l') lamps.push([off + k, c]); }));
  const d = [];
  for (let r = 0; r < R; r++) { let s2 = ''; for (let c = 0; c < C; c++) s2 += lamps.some(([a, b]) => Math.abs(a - r) + Math.abs(b - c) <= 2) ? '#' : '.'; d.push(s2); }
  L.dark = d;
}

/* ---- livelli misti (6/12) ---- righe dal basso, 5 colonne. Aggiunge un secondo ostacolo diverso da quelli che ci sono già:
   cespugli e rovi in una fila sopra a tutto (stanno fermi), vasi e formiche in cima alle colonne (cadono), palude come nuovo fondo,
   fuoco dove non tocca pezzi. */
const isPc = t => /^\d+y?$/.test(t) || /^[sw]\d+$/.test(t);
function famsOf(g, goals) {
  const f = new Set();
  goals.forEach(q => { if (q.zolla) f.add('Z'); if (q.bush) f.add('B'); if (q.vase) f.add('V'); if (q.ant) f.add('F'); if (q.rovo) f.add('R'); if (q.palude) f.add('S'); if (q.farfalla) f.add('Y'); if (q.ragnatela) f.add('W'); if (q.lanterna) f.add('L'); });
  g.forEach(r => r.forEach(t => { if (/^z\d/.test(t)) f.add('Z'); if (t === 'm') f.add('M'); if (/^x/.test(t)) f.add('X'); if (/^[bB]/.test(t)) f.add('B'); if (/^r/.test(t)) f.add('R'); if (/y$/.test(t)) f.add('Y'); if (/^w/.test(t)) f.add('W'); if (t === 'l') f.add('L'); }));
  return f;
}
function mix(rows, goals, obs, sh, lvl, rnd) {
  const g = rows.map(r => r.split(' ')), fam = famsOf(g, goals);
  const pool = ['B', 'V'].concat(obs, obs).filter(k => !fam.has(k));
  if (!pool.length) return rows;
  const k = pick(pool, rnd), C = 5;
  const blank = () => ['.', '.', '.', '.', '.'];
  const height = c => { let h = 0; g.forEach((r, i) => { if (r[c] !== '.' && r[c] !== 's') h = i + 1; }); return h; };
  const put = (i, c, t) => { while (g.length <= i) g.push(blank()); g[i][c] = t; };
  const pc = () => String(1 + Math.floor(rnd() * 3) + sh);
  if ((k === 'B' || k === 'R') && g.length >= 4) return rows;
  if (k === 'Y') {                                                    /* una o due farfalle sui pezzi che ci sono */
    const cells = []; g.forEach((r, i) => r.forEach((t, c) => { if (/^\d+$/.test(t)) cells.push([i, c]); }));
    if (!cells.length) return rows;
    cells.sort(() => rnd() - 0.5).slice(0, 1 + (lvl >= 2 ? 1 : 0)).forEach(([i, c]) => { g[i][c] += 'y'; });
    goals.push({ farfalla: true });
  }
  if (k === 'W') {                                                    /* una o due ragnatele sospese */
    const cols = [0, 1, 2, 3, 4].filter(c => height(c) <= 4).sort(() => rnd() - 0.5).slice(0, 1 + (lvl >= 3 ? 1 : 0));
    if (!cols.length) return rows;
    cols.forEach(c => put(Math.min(5, height(c) + 1), c, 'w'));
    goals.push({ ragnatela: true });
  }
  if (k === 'L') {                                                    /* una lanterna in cima a una colonna (il buio lo fa darkOf) */
    const cols = [0, 1, 2, 3, 4].filter(c => height(c) <= 4);
    if (!cols.length) return rows;
    const c = pick(cols, rnd); put(height(c), c, 'l');
    goals.push({ lanterna: true });
  }
  if (k === 'Z') {                                                    /* 7/12: una o due zolle in cima alle colonne */
    const cols = [0, 1, 2, 3, 4].filter(c => height(c) >= 1 && height(c) < 5).sort(() => rnd() - 0.5).slice(0, 1 + (lvl >= 2 ? 1 : 0));
    if (!cols.length) return rows;
    cols.forEach(c => put(height(c), c, 'z' + (2 + Math.floor(rnd() * 3) + sh)));   /* 8/12: sepolto un gradino più su (2–4) */
    goals.push({ zolla: true });
  }
  if (k === 'M') {                                                    /* 7/12: uno o due massi in cima alle colonne basse */
    const cols = [0, 1, 2, 3, 4].filter(c => height(c) <= 3 && !(g[height(c)] && g[height(c)][c] === 's')).sort(() => rnd() - 0.5).slice(0, 1 + (rnd() < 0.4 ? 1 : 0));
    if (!cols.length) return rows;
    cols.forEach(c => put(height(c), c, 'm'));
  }
  if (k === 'B') { g.push(hide(pick(ROWS.b, rnd), rnd, 0.22, 4).split(' ').map(t => t.replace(/\d+/, d => +d + sh))); goals.push({ bush: true }); }
  if (k === 'R') { g.push(pick(ROWS.r, rnd).split(' ').map(t => t === 'r' ? 'r' + (1 + Math.floor(rnd() * 3) + sh) : t)); goals.push({ rovo: true }); }
  if (k === 'V') {
    const pat = pick(ROWS.v, rnd).split(' '); let any = 0;
    pat.forEach((t, c) => { if (t === '.') return; const h = height(c); if (h >= 5 || (g[h] && g[h][c] === 's')) return; put(h, c, t); any++; });
    if (!any) return rows;
    goals.push({ vase: true });
  }
  if (k === 'F') {
    const cols = [0, 1, 2, 3, 4].filter(c => height(c) >= 1 && height(c) < 5).sort(() => rnd() - 0.5).slice(0, 1 + (lvl >= 2 ? 1 : 0) + (rnd() < 0.3 ? 1 : 0));
    if (!cols.length) return rows;
    cols.forEach(c => put(height(c), c, 'f'));
    goals.push({ ant: true });
  }
  if (k === 'S') {
    if (g.length >= 5) return rows;
    const pat = pick(ROWS.s, rnd).split(' '), above = g[0] || blank();
    g.unshift(pat.map((t, c) => { const full = above[c] !== '.' && above[c] !== 's' && !/^x/.test(above[c]);
      return t === 's' ? (full || rnd() < 0.35 ? 's' + pc() : 's') : full ? pc() : '.'; }));
    goals.push({ palude: true });
  }
  if (k === 'X') {
    const life = 4 + Math.floor(lvl * 1.5) + Math.floor(rnd() * 3), want = 1 + (rnd() < 0.4 ? 1 : 0);
    const free = [];
    for (let c = 0; c < C; c++) { const h = height(c); if (h < 5) free.push([h, c]); }
    free.sort(() => rnd() - 0.5);
    let n = 0;
    for (const [i, c] of free) {
      if (n >= want) break;
      const nb = [[i - 1, c], [i + 1, c], [i, c - 1], [i, c + 1]].map(([a, b2]) => g[a] && g[a][b2]).filter(Boolean);
      if (nb.some(isPc)) continue;
      put(i, c, 'x' + life); n++;
    }
    if (!n) return rows;
  }
  /* nessun pezzo tocca il fuoco: brucerebbe alla prima mossa */
  for (let i = 0; i < g.length; i++) for (let c = 0; c < C; c++) if (/^x/.test(g[i][c]))
    [[i - 1, c], [i + 1, c], [i, c - 1], [i, c + 1]].forEach(([a, b2]) => { if (g[a] && isPc(g[a][b2] || '')) g[a][b2] = /^s/.test(g[a][b2]) ? 's' : '.'; });
  return g.map(r => r.join(' '));
}
/* 6/12, l'utente: "solo pezzi minori di quelli che chiede" — né i pezzi che cadono né quelli sul tabellone (anche nascosti)
   arrivano al gradino della missione: il pezzo della missione si fa solo con le fusioni */
function capGoal(L) {
  const mk = L.goals.filter(q => q.make).map(q => q.make);
  if (!mk.length) return;
  const m = Math.min(...mk);
  const sp = (L.spawn || [1]).slice(0, m - 1);
  if (sp.some(x => x > 0)) L.spawn = sp;
  if (!L.map) return;
  const g = L.map.map(r => r.split(' ')), R = g.length;
  const val = t => /^\d+y?$/.test(t) ? parseInt(t) : /^[sw]\d+$/.test(t) ? +t.slice(1) : 0;
  for (let r = 0; r < R; r++) for (let c = 0; c < 5; c++) {
    const t = g[r][c];
    const hid = /^([bBrz])(\d+)$/.exec(t);
    if (hid && +hid[2] >= m) { g[r][c] = hid[1] + (hid[1] === 'r' || hid[1] === 'z' ? Math.max(1, m - 1) : m - 1 >= 2 ? m - 1 : ''); continue; }   /* il rovo tiene sempre un pezzo dentro */
    const v = val(t);
    if (!v || v < m) continue;
    const nb = [[r - 1, c], [r + 1, c], [r, c - 1], [r, c + 1]].map(([a, b2]) => g[a] && val(g[a][b2] || '')).filter(Boolean);
    let w = m - 1; while (w >= 1 && nb.includes(w)) w--;
    const nv = w >= 1 ? w : m - 1;
    g[r][c] = (/^[sw]/.test(t) ? t[0] : '') + nv + (/y$/.test(t) ? 'y' : '');
  }
  L.map = g.map(r => r.join(' '));
}
/* 8/12, l'utente (prove 7 e 8): "in poche mosse il tabellone è già vuoto", "la terra è praticamente inutile, in una mossa viene rimossa".
   Si scartano i livelli in cui, con i pezzi veri del livello, le prime mosse dei giocatori simulati tolgono metà degli ostacoli (in 2
   mosse) o svuotano il tabellone (in 4 mosse restano meno di 3 pezzi su 4). */
function hpOf(s) {                                                    /* colpi che restano, per tipo di ostacolo */
  const o = { bush: 0, zolla: 0, vase: 0, sw: 0, web: 0 };
  s.grid.forEach(x => { if (!x) return; if (x.vase) o.vase += x.vase; else if (x.bush) o[x.zolla ? 'zolla' : 'bush'] += x.bush; });
  if (s.sw) o.sw = s.sw.filter(Boolean).length; if (s.web) o.web = s.web.filter(Boolean).length;
  return o;
}
const pcsOf = s => s.grid.filter(x => x && x.g).length;
function earlyBad(L, kind, k) {
  const s = V.newGame(Object.assign({}, L, { moves: 99 }), L.seed !== undefined ? L.seed : 7), rnd = V.rngOf(900 + k * 37);
  const hp0 = hpOf(s), p0 = pcsOf(s);
  let hp2 = hp0;
  for (let m = 0; m < 4 && !s.done; m++) { const c = T.choose(s, kind, rnd); if (c < 0) break; V.drop(s, c); if (m === 1) hp2 = hpOf(s); }
  return Object.keys(hp0).some(t => hp0[t] >= 1 && hp2[t] <= hp0[t] * 0.5) || (p0 >= 4 && pcsOf(s) < p0 * 0.75);   /* un tipo di ostacolo dimezzato in 2 mosse */
}
function solidStart(L) {
  if (earlyBad(L, 'bravo', 0)) return false;
  let bad = 0; for (let k = 0; k < 4; k++) if (earlyBad(L, 'medio', k + 1)) bad++;
  return bad <= 1;
}
function hasPairs(L) {
  const VV = require('../logica.js'), t = VV.newGame(Object.assign({}, L, { moves: 9 }), 3);
  for (let r = 0; r < t.R; r++) for (let c = 0; c < t.C; c++) { const x = VV.at(t, r, c); if (!x || !x.g) continue;
    for (const [a, b] of [[0, 1], [1, 0]]) { const y = VV.at(t, r + a, c + b); if (y && y.g === x.g) return true; } }
  for (let r = 0; r < t.R; r++) for (let c = 0; c < t.C; c++) { const x = VV.at(t, r, c); if (!x || !x.zolla) continue;   /* 7/12: zolla che tocca già un uguale */
    for (const [a, b] of [[0, 1], [1, 0], [0, -1], [-1, 0]]) { const y = VV.at(t, r + a, c + b); if (y && y.g === x.hide) return true; } }
  return false;
}
const GAMES = 80, GAMES_B = 24;   /* 7/12: un po' meno (c'è anche il giocatore a caso) */                                     /* 6/12: meno partite, con gli ostacoli nuovi il simulatore è più lento */
/* 7/12: giocando a caso si deve vincere di rado (al massimo il 6% delle volte, 3% nei difficili, 15% nei livelli facili) */
const casoMax = L => L.hard ? 0.03 : L.easy || easyAfter(L.n) ? 0.12 : 0.06;
function tune(L, prev) {
  const med = T.need(L, GAMES, 'medio'), bra = T.need(L, GAMES_B, 'bravo');
  const target = T.targetOf(L, prev);
  /* 7/12: se a caso con quelle mosse si vince troppo spesso, si tolgono mosse; dall'8/12 solo finché il medio resta entro 8 punti
     dall'obiettivo (prima senza freno: i normali finivano fra il 10% e il 69%) */
  const cas = T.need(L, 100, 'caso'), m = T.movesFor(L, prev, med, cas);
  return { m, bravo: T.winRate(bra, m), medio: T.winRate(med, m), medio5: T.winRate(med, m + 5), bmed: bra[bra.length >> 1], caso: T.winRate(cas, m), target };
}
/* 6/12, l'utente: "i livelli son troppo semplici, non posso finire in 2 o 1 mossa. anche quelli semplici devono avere almeno una decina
   di mosse": anche il giocatore bravo (simulato) deve metterci almeno MIN_BRAVO mosse (mediana) */
const MIN_BRAVO = 10;
const okMoves = (L, m) => L.hard ? m >= 18 && m <= 50 : L.easy || easyAfter(L.n) ? m >= 10 && m <= 32 : m >= 12 && m <= 45;   /* 7/12: un po' più larghe, coi tabelloni pieni */
/* livello troppo corto: più pezzi da fare (o un obiettivo di pezzi in più se non ce n'erano) */
function rinforza(L, n, bmed) {
  const top = 5 + Math.floor((n - 1) / 100), k = Math.min(2.2, Math.max(1.3, MIN_BRAVO / Math.max(1, bmed)));   /* a passi, per non allungare troppo */
  const mk = L.goals.filter(g => g.make);
  /* 7/12 sera: mai «fai 10 semi» (l'utente: "un livello difficile non deve essere solo lungo"): i pezzi da fare crescono poco e restano pochi */
  const cap = g => g.make >= top ? 3 : g.make === top - 1 ? 6 : 8;
  if (mk.length) mk.forEach(g => { g.n = Math.min(cap(g), Math.max(g.n + 1, Math.round(g.n * k))); });
  else L.goals.push({ make: top - 1, n: 2 });
  capGoal(L);
}

const gk = g => g.zolla ? 'z' : g.bush ? 'b' : g.vase ? 'v' : g.ant ? 'f' : g.rovo ? 'r' : g.palude ? 's' : g.farfalla ? 'y' : g.ragnatela ? 'w' : g.lanterna ? 'l' : g.make;
const sameKind = (a, b) => JSON.stringify(a.goals.map(gk)) === JSON.stringify(b.goals.map(gk));
function gen(n, prev, prev2) {                                      /* un livello: prova i semi finché uno va bene */
  let best = null, best2 = null;
  for (let tr = 0; tr < 28; tr++) {
    if (tr >= 14 && (best || best2)) break;                           /* 7/12 sera: se nessuna delle 14 prove va, altre 14 senza figura */
    const L = make(n, n * 1000 + tr, { noComp: tr >= 14 });
    L.seed = 1000 + n * 7919;                                         /* 6/12: si tara con la stessa sequenza di pezzi del gioco */
    if (prev && prev2 && sameKind(L, prev) && sameKind(L, prev2)) continue;   /* mai tre di fila uguali */
    if (hasPairs(L)) continue;                                        /* niente coppie già pronte nella mappa */
    if (!solidStart(L)) continue;                                     /* 8/12: niente tabelloni che si svuotano o ostacoli tolti subito */
    if (L.goals.some(g => g.zolla) && !(L.map || []).some(r => /\bz\d/.test(r))) continue;   /* 7/12: obiettivo zolle con le zolle tolte da stack */
    let qb;                                                           /* prima, di corsa: quante mosse servono al bravo */
    try { qb = T.need(L, 12, 'bravo')[6]; } catch (e) { continue; }
    for (let k = 0; k < 3 && qb < MIN_BRAVO; k++) {                   /* troppo corto: più pezzi da fare */
      rinforza(L, n, qb); if (hasPairs(L)) break;
      try { qb = T.need(L, 12, 'bravo')[6]; } catch (e) { break; }
    }
    if (qb < MIN_BRAVO || hasPairs(L)) continue;
    let r;
    try { r = tune(L, prev); } catch (e) { continue; }
    L.n = n;
    if (r.bmed < MIN_BRAVO - 1) continue;
    const fine = x => okMoves(x.L, x.r.m) && x.r.bravo >= 0.87 && x.r.caso <= casoMax(x.L) && x.r.medio >= x.r.target - 0.08;
    if (fine({ L, r })) { best = { L, r }; break; }
    const bad = x => (okMoves(x.L, x.r.m) ? 0 : Math.abs(x.r.m - 27) / 10) + Math.max(0, x.r.caso - casoMax(x.L)) * 20 + Math.max(0, 0.9 - x.r.bravo) * 5 + Math.max(0, x.r.target - 0.27 - x.r.medio) * 5;
    if (r.bravo >= 0.7 && (!best2 || bad({ L, r }) < bad(best2))) best2 = { L, r };
  }
  if (!best && best2) { best = best2; console.log('   (livello ' + n + ': il migliore fra quelli provati, a caso ' + Math.round(best2.r.caso * 100) + '%)'); }
  if (!best) return null;
  best.L.moves = Math.max(10, best.L.dark ? Math.round(best.r.m * 1.15) : best.r.m); delete best.L.n; delete best.L.seed;   /* al buio il simulatore vede tutto, il giocatore no: +15% */
  return best;
}
if (require.main !== module) { module.exports = { nameOf, make, capGoal, hasPairs, solidStart, tune, okMoves, rinforza, MIN_BRAVO, gen }; return; }
if (process.argv.includes('--unisci')) {                              /* scrive i pezzi già fatti, in ordine */
  const parts = process.argv.slice(process.argv.indexOf('--unisci') + 1).filter(x => x.endsWith('.json'));
  writeLevels([].concat(...parts.map(f => JSON.parse(fs.readFileSync(f, 'utf8')))));
  return;
}
const out = [];
const t0 = Date.now();
for (let n = FIRST; n <= LAST; n++) {
  const best = gen(n, out[out.length - 1], out[out.length - 2]);
  if (!best) throw new Error('livello ' + n + ': nessuna prova va bene');
  out.push(best.L);
  const jA = process.argv.find(x => x.startsWith('--json='));         /* 7/12: si salva a ogni livello (se si ferma, il fatto resta) */
  if (jA) fs.writeFileSync(jA.slice(7), JSON.stringify(out));
  const g = best.L.goals.map(x => x.zolla ? 'zolle' : x.bush ? 'cespugli' : x.vase ? 'vasi' : x.ant ? 'formiche' : x.rovo ? 'rovi' : x.palude ? 'palude' : x.farfalla ? 'farfalle' : x.ragnatela ? 'ragnatele' : x.lanterna ? 'lanterne' : x.n + '×' + x.make).join(' + ');
  console.log(String(n).padStart(3), (best.L.hard ? '★ ' : '  ') + best.L.name.padEnd(26), 'mosse', String(best.r.m).padStart(2),
    ' bravo', Math.round(best.r.bravo * 100) + '%', ' medio', Math.round(best.r.medio * 100) + '%', ' a caso', Math.round(best.r.caso * 100) + '%', ' +5:', Math.round(best.r.medio5 * 100) + '%', ' ', g, best.L.map ? '[' + best.L.map.length + ' righe]' : '');
}

/* uscita: --json=file (un pezzo, per farne due insieme) oppure --scrivi (in livelli.js); --unisci a.json b.json … scrive i pezzi già fatti */
const jsonArg = process.argv.find(x => x.startsWith('--json='));
if (jsonArg) { fs.writeFileSync(jsonArg.slice(7), JSON.stringify(out)); console.log('scritti', out.length, 'livelli in', jsonArg.slice(7)); }
if (process.argv.includes('--scrivi')) writeLevels(out);
function writeLevels(list) {
  const f = path.join(__dirname, '..', 'livelli.js');
  let src = fs.readFileSync(f, 'utf8');
  const MARK = '    /* ---- generati da tools/genera.js (dal 31 all\'800) ---- */';
  const q = t => t.includes("'") ? JSON.stringify(t) : `'${t}'`;
  const show = L => {
    const parts = [`sec: ${L.sec}`, `name: ${q(L.name)}`, `moves: ${L.moves}`];
    if (L.hard) parts.push('hard: true');
    if (L.easy) parts.push('easy: true');
    parts.push(`spawn: [${L.spawn.join(', ')}]`);
    if (L.hint) parts.push(`hint: '${L.hint.replace(/'/g, "\\'")}'`);
    parts.push('goals: [' + L.goals.map(g => g.zolla ? '{ zolla: true }' : g.bush ? '{ bush: true }' : g.vase ? '{ vase: true }' : g.ant ? '{ ant: true }' : g.rovo ? '{ rovo: true }' : g.palude ? '{ palude: true }'
      : g.farfalla ? '{ farfalla: true }' : g.ragnatela ? '{ ragnatela: true }' : g.lanterna ? '{ lanterna: true }' : `{ make: ${g.make}, n: ${g.n} }`).join(', ') + ']');
    if (L.map) parts.push('map: [' + L.map.map(r => `'${r}'`).join(', ') + ']');
    if (L.dark) parts.push('dark: [' + L.dark.map(r => `'${r}'`).join(', ') + ']');
    return '    { ' + parts.join(', ') + ' }';
  };
  const body = MARK + '\n' + list.map(show).join(',\n') + '\n';
  const a = src.indexOf(MARK); if (a < 0) throw new Error('segno dei livelli generati non trovato');
  const b = src.indexOf('  ];', a); src = src.slice(0, a) + body + src.slice(b);
  fs.writeFileSync(f, src);
  delete require.cache[require.resolve(f)];
  console.log('scritti in livelli.js:', require(f).length, 'livelli');
}
