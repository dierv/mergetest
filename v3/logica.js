/* Dal seme alle stelle — prova V3 (3/12/2026): tabellone "a caduta".
   L'utente: "manca quel «che» che hanno i giochi tipo Gardenscapes e Royal Match"; "il nostro è matematico, sappiamo già quante mosse
   servono". Prova proposta da Claude e accettata ("SI PREPARALO SU UNA PAGINA A PARTE V3"): i pezzi cadono in colonna, si uniscono con
   gli uguali che toccano, partono le catene di fusioni; mosse contate, prossimo pezzo a caso, si può perdere.

   Regole:
   - Tocchi una colonna: il pezzo cade fino al primo pezzo (o cespuglio) sotto. Colonna piena: entra solo se il pezzo in cima è uguale.
   - Un pezzo che arriva (o si muove) si unisce con TUTTI gli uguali che tocca (sopra, sotto, ai lati): 2 uguali → gradino dopo,
     3 uguali → due gradini dopo (premio per averli messi bene). Poi cade tutto quello che sta sopra un buco e può partire un'altra fusione.
   - Il cespuglio non cade. Ogni fusione accanto a lui lo colpisce una volta: fitto (2 colpi) → rado (1 colpo, si vede il pezzo nascosto)
     → sparito (il pezzo nascosto resta lì e cade).
   - Obiettivi: "crea N pezzi di quel gradino" (appena ne nasce uno, o uno più alto, vola all'obiettivo e lascia il posto) e/o "libera
     il cespuglio". Vinci quando li hai fatti tutti; perdi se finiscono le mosse o se il pezzo non entra in nessuna colonna.
   - 5/12 sera (l'utente: "le combo non mi soddisfano ancora… dobbiamo inserire gli oggetti speciali con le loro funzionalità ogni tot
     livelli"; proposta di Claude accettata: "va bene, procedi così"):
     · 6/12, l'utente: "é molto difficile fare l'ape. più combo sono praticamente impossibili. inoltre io toglierei le fusioni di più
       oggetti, o genererei lì i poteri, con 2 merge, con 3 merge più ape, con 4 bomba e con 5 (ma credo sia impossibile) arcobaleno":
       gli SPECIALI non nascono più dalle catene ma dalle fusioni di più pezzi insieme, e il pezzo sale sempre di UN solo gradino.
       3 pezzi insieme → Ape, 4 o più → Bomba di semi (se il livello la ha; altrimenti l'Ape).
       6/12, l'utente: "se arcobaleno é impossibile togliamolo. anche la bomba cosa serve se non ci sono ostacoli?": l'Arcobaleno non
       c'è più; la Bomba nasce solo se in campo ci sono cespugli o vasi (altrimenti arriva l'Ape) e toglie del tutto gli ostacoli della
       sua riga e della sua colonna, SENZA toccare i pezzi. Diventa il pezzo da lasciare subito dopo (il prossimo resta quello di prima).
     · 6/12, l'utente: "togliamo la bomba, è inutile. se trio un ape, se a quattro 2 api": niente più Bomba; 3 pezzi insieme → 1 Ape,
       4 → 2 Api (5 → 3), che partono da sole una dopo l'altra.
     · 6/12, l'utente: "se fai un pezzo più grande dell'oggetto richiesto, non deve andare in missione": l'obiettivo prende solo il
       gradino esatto (prima, dal 5/12, «vale quanto vale»).
       Prima (5/12): Bomba di semi (esplode a croce: riga e colonna intere), da 5 → Arcobaleno (tutti i pezzi del tipo su cui cade salgono di un
       gradino, e partono le fusioni). Quali speciali escono lo decide il livello (L.sp: 0 nessuno, 1 Ape, 2 anche Bomba, 3 tutti);
     · l'APE invece parte da sola, senza mossa (5/12, l'utente: "dovrebbe crearsi in automatico dalla combo e andare a
       rimuovere il pezzo più difficile e lungo da rimuovere"): toglie del tutto l'ostacolo più duro (quello degli obiettivi, con più
       colpi, più in basso). Senza ostacoli non toglie niente (l'utente: "se non ho pezzi da rimuovere, l'ape mi toglie pezzi che mi
       servirebbero per la fusione" → scelta: "Fa crescere un pezzo"): il pezzo rimasto da solo più in basso sale di un gradino;
     · il VASO: cade come un pezzo ma non si unisce, ha 1–3 strati, le fusioni accanto lo colpiscono (obiettivo «rompi i vasi»);
     · poteri più forti ("i poteri devono veramente servire e dare aiuto"): Martello 3×3, Scopa due righe, Jolly un gradino in più.
     · 6/12, nuovi ostacoli (l'utente: "la palude velenosa che ogni turno se c'é sopra una pianta scende di livello, i rovi che ogni
       livello crescono e funzionano come il cespuglio, inglobando ciô che gli sta intorno. le formiche da salvare che devono arrivare a
       terra per liberarsi. il fuoco che non ci si puo avvicinare, chi lo toccca viene bruciato all'istante"; sue scelte: palude tolta da
       «fusione o ape», rovi che crescono «se non li colpisci», fuoco che «si spegne da solo», «uno per blocco»):
       FORMICHE "f" cadono come i vasi e si salvano toccando il fondo (obiettivo { ant: true });
       ROVI "r"/"r3" sono cespugli da 2 colpi (pieno → leggero → via; 6/12, l'utente: "il rovo pieno non deve distruggersi, deve
       diventare un rovo leggero e poi sparire"), pezzo nascosto, obiettivo loro { rovo: true }; a fine mossa, se nessuno è stato colpito,
       uno cresce in una casella accanto e ingloba il pezzo che c'è;
       PALUDE "s"/"s3" è il fondo della casella (s.sw): a fine mossa il pezzo sopra scende di un gradino (il seme sparisce); una fusione
       sopra o l'Ape la puliscono (obiettivo { palude: true });
       FUOCO "x5" non cade, brucia subito i pezzi che lo toccano e si spegne dopo 5 mosse (il numero è il conto alla rovescia).
     · 6/12, tre ostacoli per gli ultimi blocchi (l'utente: "perfetti, fai farfalla, ragnatela, buio con la lanterna"):
       FARFALLE "3y" (501): una farfalla posata su un pezzo; unendo quel pezzo (o con l'Ape, i poteri, se il pezzo va via) vola libera
       (obiettivo { farfalla: true }); se in 2 mosse non la prendi, si sposta su un altro pezzo;
       RAGNATELE "w"/"w3" (601): stanno su una casella (s.web) e fermano quello che cade lì, anche se sotto è vuoto; la strappa solo il
       pezzo preso dentro che si unisce (8/12, l'utente: "ragnatela si rompe solo con il merge interno, non con quelli a fianco"; prima
       anche una fusione accanto), oltre ad Ape e poteri (obiettivo { ragnatela: true });
       BUIO e LANTERNE "l" (701): L.dark = righe dall'alto con "#" dove è buio (si vede poco, solo il disegno della pagina); la lanterna
       sta ferma come il fuoco; una fusione accanto (sopra, sotto, ai lati: 6/12, l'utente: "i merge devono aver effetto solo a + non a x") la accende: sparisce e illumina le caselle fino a 2 passi (obiettivo { lanterna: true }).
     · 7/12, due novità nei primi 100 livelli (l'utente: "50 la zolla di terra che funziona come il rovo leggero, ma non cresce mai. quindi
       a inizio livello ci sono x caselle con la terra che vanno pulite con il merge sopra. e al livello 75 i massi, oggetti fissi
       inamovibili e indistruttibili"):
       ZOLLE "z3" (50): un pezzo sepolto nella terra, fermo; quando tocca un uguale la fusione avviene lì e la terra sparisce (come il rovo
       leggero, ma non cresce e le fusioni accanto non la colpiscono); obiettivo { zolla: true };
       MASSI "m" (75): caselle occupate per sempre: non cadono, non si uniscono, niente li rompe (né fusioni, né Ape, né poteri).
   La stessa logica serve alla pagina (window.V3) e al simulatore (node). */
(function (root) {
  'use strict';

  function rngOf(seed) {                                              /* mulberry32: numeri a caso ripetibili */
    let a = seed >>> 0;
    const f = function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
    f.st = v => { if (v !== undefined) a = v >>> 0; return a; };      /* lo stato, per salvare e riprendere la partita */
    return f;
  }
  /* partita salvata e ripresa (6/12 notte, l'utente: "royal match se chiudi l'app, torna esattamente dov'eri rimasto") */
  function snap(s) { const o = Object.assign({}, s); delete o.L; o.rng = s.rng.st(); o.rng2 = s.rng2.st(); return JSON.parse(JSON.stringify(o)); }
  function unsnap(L, o) { const s = Object.assign({}, o, { L }); s.rng = rngOf(o.rng); s.rng2 = rngOf(o.rng2); return s; }

  /* map: righe dall'alto, gettoni separati da spazi: "." vuoto, "3" pezzo del 3º gradino, "b" cespuglio rado, "B" fitto,
     "b2"/"B4" cespuglio con un pezzo nascosto. Le righe che mancano in alto sono vuote. */
  function parseMap(map, R, C) {
    const cells = Array(R * C).fill(null);
    cells.sw = Array(R * C).fill(0);                                   /* la palude è il fondo della casella */
    cells.web = Array(R * C).fill(0);                                  /* la ragnatela anche (6/12) */
    const rows = (map || []).slice();
    const off = R - rows.length;
    rows.forEach((row, k) => {
      const t = row.trim().split(/\s+/);
      if (t.length !== C) throw new Error('riga ' + k + ': servono ' + C + ' caselle');
      t.forEach((tok, c) => {
        const i = (off + k) * C + c;
        if (tok === '.') return;
        const v = /^v(\d?)$/.exec(tok);                                 /* vaso: "v", "v2", "v3" = strati */
        if (v) { cells[i] = { vase: v[1] ? +v[1] : 1 }; return; }
        if (tok === 'f') { cells[i] = { ant: true }; return; }           /* formica */
        const ro = /^r(\d*)$/.exec(tok);                                /* rovo, col pezzo nascosto */
        if (ro) { cells[i] = { bush: 2, rovo: true, hide: ro[1] ? +ro[1] : 0 }; return; }
        const sw = /^s(\d*)$/.exec(tok);                                /* palude, col pezzo sopra */
        if (sw) { cells.sw[i] = 1; if (sw[1]) cells[i] = { g: +sw[1] }; return; }
        const fi = /^x(\d*)$/.exec(tok);                                /* fuoco: mosse prima di spegnersi */
        if (fi) { cells[i] = { fire: fi[1] ? +fi[1] : 5 }; return; }
        const fy = /^(\d+)y$/.exec(tok);                                /* pezzo con la farfalla */
        if (fy) { cells[i] = { g: +fy[1], fly: true }; return; }
        const wb = /^w(\d*)$/.exec(tok);                                /* ragnatela, col pezzo preso dentro */
        if (wb) { cells.web[i] = 1; if (wb[1]) cells[i] = { g: +wb[1] }; return; }
        if (tok === 'l') { cells[i] = { lamp: true }; return; }          /* lanterna spenta */
        const zo = /^z(\d+)$/.exec(tok);                                /* zolla di terra col pezzo sepolto (7/12) */
        if (zo) { cells[i] = { bush: 1, zolla: true, hide: +zo[1] }; return; }
        if (tok === 'm') { cells[i] = { rock: true }; return; }          /* masso (7/12) */
        const m = /^([bB]?)(\d*)$/.exec(tok);
        if (!m) throw new Error('gettone sconosciuto: ' + tok);
        if (m[1]) cells[i] = { bush: m[1] === 'B' ? 2 : 1, hide: m[2] ? +m[2] : 0 };
        else cells[i] = { g: +m[2] };
      });
    });
    return cells;
  }

  function newGame(L, seed) {
    const R = L.rows || 7, C = L.cols || 5;
    const sd = seed == null ? (Math.random() * 2 ** 31) | 0 : seed;
    const s = { L, R, C, rng: rngOf(sd), rng2: rngOf(sd + 99991), nid: 1, grid: null,   /* rng2: dove crescono i rovi (i pezzi restano gli stessi) */
      moves: L.moves, used: 0, extra: 0, goals: [], done: null, cur: 0, next: 0, best: 0 };
    const cells = parseMap(L.map, R, C);
    s.grid = cells.map(x => x ? Object.assign({ id: s.nid++ }, x) : null);
    s.sw = cells.sw;
    s.web = cells.web;
    s.dark = Array(R * C).fill(0);
    (L.dark || []).forEach((row, k) => { const off = R - L.dark.length; row.replace(/\s+/g, '').split('').forEach((ch, c) => { if (ch === '#' && c < C) s.dark[(off + k) * C + c] = 1; }); });
    let bushN = 0, vaseN = 0, rovoN = 0, antN = 0, lampN = 0, zolN = 0;
    s.flies = [];
    s.grid.forEach((x, i) => { if (x && x.bush && !x.rovo && !x.zolla) bushN++; if (x && x.zolla) zolN++; if (x && x.rovo) rovoN++; if (x && x.vase) vaseN++; if (x && x.ant) antN++; if (x && x.lamp) lampN++;
      if (x && x.fly) s.flies.push({ id: x.id, r: Math.floor(i / C), c: i % C, t: 0 }); });
    (L.goals || []).forEach(g => {
      if (g.make) s.goals.push({ type: 'make', g: g.make, n: g.n || 1, got: 0 });
      if (g.bush) s.goals.push({ type: 'bush', n: bushN, got: 0 });
      if (g.vase) s.goals.push({ type: 'vase', n: vaseN, got: 0 });
      if (g.ant) s.goals.push({ type: 'ant', n: antN, got: 0 });
      if (g.rovo) s.goals.push({ type: 'rovo', n: rovoN, got: 0 });
      if (g.palude) s.goals.push({ type: 'palude', n: s.sw.reduce((a, b) => a + b, 0), got: 0 });
      if (g.farfalla) s.goals.push({ type: 'fly', n: s.flies.length, got: 0 });
      if (g.ragnatela) s.goals.push({ type: 'web', n: s.web.reduce((a, b) => a + b, 0), got: 0 });
      if (g.lanterna) s.goals.push({ type: 'lamp', n: lampN, got: 0 });
      if (g.zolla) s.goals.push({ type: 'zolla', n: zolN, got: 0 });
    });
    s.sp = L.sp || 0;
    s.grid.forEach(x => { if (x && x.g) s.best = Math.max(s.best, x.g); });
    s.cur = spawn(s); s.next = spawn(s);
    return s;
  }

  function spawn(s) {
    const w = s.L.spawn || [1]; let tot = 0; w.forEach(x => tot += x);
    let r = s.rng() * tot;
    for (let k = 0; k < w.length; k++) { r -= w[k]; if (r < 0) return k + 1; }
    return w.length;
  }

  const at = (s, r, c) => (r < 0 || c < 0 || r >= s.R || c >= s.C) ? undefined : s.grid[r * s.C + c];
  const isPiece = x => !!(x && x.g);
  const SPECIALS = ['ape'];
  const isSpecial = x => typeof x === 'string';
  function posOf(s, id) { const i = s.grid.findIndex(x => x && x.id === id); return i < 0 ? null : [Math.floor(i / s.C), i % s.C]; }
  const NB = [[1, 0], [0, -1], [0, 1], [-1, 0]];

  /* dove si ferma un pezzo lasciato nella colonna c: la riga, -1 se la colonna è piena */
  function landRow(s, c) { let r = -1; while (r + 1 < s.R && !at(s, r + 1, c)) { r++; if (s.web && s.web[r * s.C + c]) break; } return r; }   /* la ragnatela ferma il pezzo */
  function canDrop(s, c, g, jolly) {
    g = g || s.cur; if (jolly === undefined) jolly = s.jolly;
    if (isSpecial(g)) return c >= 0 && c < s.C;                       /* gli speciali vanno in qualunque colonna */
    if (landRow(s, c) >= 0) return true;
    const top = at(s, 0, c); return isPiece(top) && (jolly || top.g === g);
  }
  const anyDrop = (s, g, jolly) => { for (let c = 0; c < s.C; c++) if (canDrop(s, c, g, jolly)) return true; return false; };

  /* il jolly prende il gradino del pezzo più alto che tocca dove si ferma (sotto o ai lati); se non tocca niente è un Seme */
  function jollyG(s, r, c) {
    let g = 0;
    [[1, 0], [0, -1], [0, 1]].forEach(([dr, dc]) => { const x = at(s, r + dr, c + dc); if (isPiece(x) && x.g > g) g = x.g; });
    return g || 1;
  }

  /* gravità: i pezzi (e i vasi) cadono nei buchi, il cespuglio no */
  function gravity(s) {
    const moves = [];
    for (let c = 0; c < s.C; c++) {
      let target = s.R - 1;
      for (let r = s.R - 1; r >= 0; r--) {
        const x = at(s, r, c), wb = s.web && s.web[r * s.C + c];
        if (!x) { if (wb && target > r) target = r; continue; }          /* ragnatela vuota: chi cade si ferma lì */
        if (x.bush || x.fire || x.lamp || x.rock || wb) { target = r - 1; continue; }   /* cespugli, rovi, zolle, fuoco, lanterne, massi e chi è nella ragnatela restano fermi */
        if (r !== target) { s.grid[target * s.C + c] = x; s.grid[r * s.C + c] = null; moves.push({ id: x.id, g: x.g, vase: x.vase, ant: x.ant, fr: r, tr: target, c }); }
        target--;
      }
    }
    return moves;
  }

  function makeGoal(s) { return s.goals.find(g => g.type === 'make' && g.got < g.n); }

  /* dopo ogni caduta: le formiche sul fondo si salvano, i pezzi che toccano il fuoco bruciano; si ripete finché tutto è fermo */
  function saveAnts(s, steps) {
    let n = 0;
    for (let c = 0; c < s.C; c++) {
      const x = at(s, s.R - 1, c);
      if (!x || !x.ant) continue;
      s.grid[(s.R - 1) * s.C + c] = null; n++;
      const ag = s.goals.find(g => g.type === 'ant'); if (ag) ag.got++;
      steps.push({ t: 'ant', id: x.id, r: s.R - 1, c, goal: s.goals.indexOf(ag) });
    }
    return n;
  }
  function burn(s, steps) {
    const items = [];
    s.grid.forEach((x, i) => {
      if (!isPiece(x)) return;
      const r = Math.floor(i / s.C), c = i % s.C;
      if (NB.some(([dr, dc]) => { const y = at(s, r + dr, c + dc); return y && y.fire; })) items.push({ id: x.id, r, c, g: x.g });
    });
    items.forEach(it => { s.grid[it.r * s.C + it.c] = null; });
    if (items.length) { steps.push({ t: 'burn', items }); flySweep(s, steps); }
    return items.length;
  }
  function settle(s, steps, act) {
    for (let guard = 0; guard < 60; guard++) {
      const mv = gravity(s);
      if (mv.length) { steps.push({ t: 'fall', moves: mv }); if (act) mv.forEach(m => act.add(m.id)); }
      const saved = saveAnts(s, steps), burned = burn(s, steps);
      if (!saved && !burned) return;
    }
  }
  const isObstacle = x => !!(x && (x.bush || x.vase || x.lamp));

  /* fusioni a catena a partire dai pezzi "attivi" (appena arrivati o mossi). Restituisce i passi da animare. */
  /* 6/12, l'utente: "il rovo leggero è spazio utile per la fusione, quindi se sotto c'è una pianta, posso fare la fusione. l'unico
     bloccante è il rovo spesso": il pezzo dentro un rovo leggero che tocca un uguale esce (il rovo sparisce e conta) e si unisce */
  function freeRovi(s, steps, act) {
    const hits = [];
    for (let i = 0; i < s.grid.length; i++) {
      const x = s.grid[i]; if (!x || !(x.rovo || x.zolla) || x.bush !== 1 || !x.hide) continue;   /* anche la zolla (7/12) */
      const r = Math.floor(i / s.C), c = i % s.C;
      if (!NB.some(([dr, dc]) => { const y = at(s, r + dr, c + dc); return isPiece(y) && y.g === x.hide; })) continue;
      /* 6/12, l'utente: "nei leggeri, prima si uniscono gli oggetti dentro il leggero e avviene la fusione e poi il leggero sparisce":
         qui il pezzo esce (il rovo resta intorno), la fusione avviene nella sua casella, poi il rovo sparisce (resolve) */
      const np = { id: s.nid++, g: x.hide, freed: true, rovoId: x.id, rovoAt: [r, c] }; if (x.zolla) np.zol = true; else s.rovoHit = true;
      s.grid[i] = np; if (act) act.add(np.id);
      hits.push({ id: x.id, r, c, pid: np.id, g: x.hide, zolla: !!x.zolla });
    }
    if (hits.length) steps.push({ t: 'rovofree', items: hits });
    return hits.length;
  }
  function resolve(s, active, steps, combo0) {
    let combo = combo0 || 0;
    const act = new Set(active);
    for (let guard = 0; guard < 500; guard++) {
      if (burn(s, steps)) settle(s, steps, act);                        /* chi tocca il fuoco brucia prima di unirsi */
      freeRovi(s, steps, act);
      /* il pezzo attivo più in basso (poi più a sinistra) che tocca un uguale */
      let pick = null;
      act.forEach(id => {
        const p = posOf(s, id); if (!p) { act.delete(id); return; }
        const me = at(s, p[0], p[1]);
        const nb = NB.map(([dr, dc]) => [p[0] + dr, p[1] + dc]).filter(([r, c]) => { const x = at(s, r, c); return isPiece(x) && x.g === me.g; });
        if (!nb.length) return;
        if (!pick || p[0] > pick.p[0] || (p[0] === pick.p[0] && p[1] < pick.p[1])) pick = { id, p, me, nb };
      });
      if (!pick) break;
      const { p, me } = pick;
      /* il GRUPPO: tutti gli uguali collegati, anche quelli che toccano solo un altro del gruppo (6/12, l'utente: "i merge a 3 piatti,
         si uniscono solo i due a sinistra e il destro rimane non unito": tre in fila arrivati insieme si uniscono tutti e tre) */
      const nb = [], seen = new Set([p[0] * s.C + p[1]]), q = [p];
      while (q.length) {
        const [r0, c0] = q.shift();
        NB.forEach(([dr, dc]) => {
          const r = r0 + dr, c = c0 + dc, x = at(s, r, c);
          if (!isPiece(x) || x.g !== me.g || seen.has(r * s.C + c)) return;
          seen.add(r * s.C + c); nb.push([r, c]); q.push([r, c]);
        });
      }
      /* la fusione avviene nella casella più bassa del gruppo (il pezzo "cade dentro" quello sotto); a pari altezza dove è arrivato il pezzo
         (o, se lui è più in alto, la casella più bassa più vicina alla sua colonna).
         3/12, l'utente: il cespuglio si rompe "vicino a dove avviene la fusione, non anche da dove proviene il pezzo" */
      let L = p;
      nb.forEach(q2 => { if (q2[0] > L[0] || (q2[0] === L[0] && L !== p && Math.abs(q2[1] - p[1]) < Math.abs(L[1] - p[1]))) L = q2; });
      /* 6/12, l'utente: "se merge dentro il leggero, quel leggero sparisce e gli eventuali vicini pesanti diventano leggeri": la fusione
         avviene nella casella del rovo leggero, così colpisce i rovi accanto a lui */
      const fr = [p].concat(nb).find(([r, c]) => { const x = at(s, r, c); return x && x.freed; });
      if (fr) L = fr;
      [p].concat(nb).forEach(([r, c]) => { const x = at(s, r, c); if (x && x.fly) flyFree(s, x, r, c, steps); });   /* la farfalla del pezzo unito vola via */
      const torn = [p].concat(nb).filter(([r, c]) => s.web && s.web[r * s.C + c]);   /* pezzi presi nella ragnatela che si uniscono: la strappano */
      const gone = [];                                                /* rovi leggeri da togliere dopo la fusione */
      [p].concat(nb).forEach(([r, c]) => { const x = at(s, r, c); if (x && x.rovoId) gone.push({ id: x.rovoId, at: x.rovoAt, z: !!x.zol }); if (x) { delete x.freed; delete x.rovoId; delete x.rovoAt; delete x.zol; } });
      const from = nb.map(([r, c]) => { const x = at(s, r, c); s.grid[r * s.C + c] = null; act.delete(x.id); return { id: x.id, r, c, g: x.g }; });
      s.grid[p[0] * s.C + p[1]] = null; s.grid[L[0] * s.C + L[1]] = me;   /* il pezzo che resta va nella casella della fusione */
      combo++;
      let waved = false;
      if (me.g >= 12) {                                               /* due Alberi delle stelle: esplodono */
        s.grid[L[0] * s.C + L[1]] = null; act.delete(me.id);
        steps.push({ t: 'stars', id: me.id, r: L[0], c: L[1], fr: p[0], fc: p[1], from, combo });
        starWave(s, L[0], L[1], steps, act); waved = true;              /* 9/12: e parte l'onda d'urto */
        flySweep(s, steps);
      } else {
        /* sempre un gradino (6/12: niente salti con più pezzi insieme; 8/12: anche col Jolly) */
        const g0 = me.g; me.g = Math.min(12, me.g + 1);
        if (me.g > s.best) s.best = me.g;
        const st = { t: 'merge', id: me.id, r: L[0], c: L[1], fr: p[0], fc: p[1], g0, g: me.g, k: from.length + 1, from, combo };
        const apes = s.sp ? Math.min(3, from.length - 1) : 0;           /* 3 pezzi insieme → 1 Ape, 4 → 2, 5 → 3 */
        if (apes > 0 && s.earn) { st.special = 'ape'; st.apes = apes; for (let k = 0; k < apes; k++) s.earn.push({ kind: 'ape', r: L[0], c: L[1], id: me.id }); }
        steps.push(st);
      }
      if (gone.length) rovoGone(s, steps, gone);
      const li = L[0] * s.C + L[1];
      if (s.sw && s.sw[li]) {                                         /* una fusione sopra la palude la pulisce */
        s.sw[li] = 0; const pg = s.goals.find(g => g.type === 'palude'); if (pg) pg.got++;
        steps.push({ t: 'swclean', r: L[0], c: L[1], goal: s.goals.indexOf(pg) });
      }
      tearWebs(s, torn, steps);
      if (!waved) hitBush(s, L[0], L[1], steps, act);                  /* dopo l'onda niente colpo in più accanto: un colpo solo */
      collect(s, steps, act);
      flySweep(s, steps);
      settle(s, steps, act);
      flySweep(s, steps);
    }
    /* pezzo uscito da un rovo leggero che alla fine non si è unito: il rovo sparisce lo stesso */
    const left = []; s.grid.forEach(x => { if (x && x.rovoId) { left.push({ id: x.rovoId, at: x.rovoAt, z: !!x.zol }); delete x.freed; delete x.rovoId; delete x.rovoAt; delete x.zol; } });
    if (left.length) rovoGone(s, steps, left);
    return combo;
  }
  function rovoGone(s, steps, list) {
    steps.push({ t: 'bush', hits: list.map(o => { const bg = s.goals.find(g => g.type === (o.z ? 'zolla' : 'rovo')); if (bg) bg.got++;
      return o.z ? { id: o.id, r: o.at[0], c: o.at[1], hp: 0, zolla: true } : { id: o.id, r: o.at[0], c: o.at[1], hp: 0, rovo: true }; }) });
  }

  /* ---- farfalle, ragnatele, lanterne (6/12) ---- */
  function flyFree(s, x, r, c, steps) {                               /* la farfalla del pezzo x vola libera */
    if (!x || !x.fly) return;
    delete x.fly; const k = s.flies.findIndex(f => f.id === x.id); if (k >= 0) s.flies.splice(k, 1);
    const fg = s.goals.find(g => g.type === 'fly'); if (fg) fg.got++;
    steps.push({ t: 'flyfree', id: x.id, r, c, goal: s.goals.indexOf(fg) });
  }
  function flySweep(s, steps) {                                       /* pezzo con la farfalla sparito (obiettivo, fuoco, poteri): vola libera */
    if (!s.flies || !s.flies.length) return;
    s.flies.slice().forEach(f => {
      const p = posOf(s, f.id), x = p && at(s, p[0], p[1]);
      if (x && x.fly) { f.r = p[0]; f.c = p[1]; return; }
      s.flies.splice(s.flies.indexOf(f), 1);
      const fg = s.goals.find(g => g.type === 'fly'); if (fg) fg.got++;
      steps.push({ t: 'flyfree', id: f.id, r: f.r, c: f.c, goal: s.goals.indexOf(fg), lost: true });
    });
  }
  function tearWebs(s, cells, steps) {
    if (!cells.length) return;
    const items = [], wg = s.goals.find(g => g.type === 'web');
    cells.forEach(([r, c]) => { const i = r * s.C + c; if (!s.web[i]) return; s.web[i] = 0; if (wg) wg.got++; items.push({ r, c }); });
    if (items.length) steps.push({ t: 'web', items, goal: s.goals.indexOf(wg) });
  }
  const LAMP_R = 2;                                                   /* la lanterna illumina fino a 2 passi (a croce e in diagonale contati come 2) */
  function lightLamps(s, list, steps) {
    if (!list.length) return;
    const lg = s.goals.find(g => g.type === 'lamp');
    list.forEach(([r, c, x]) => {
      if (at(s, r, c) !== x) return;
      s.grid[r * s.C + c] = null; if (lg) lg.got++;
      const lit = [];
      for (let rr = 0; rr < s.R; rr++) for (let cc = 0; cc < s.C; cc++) {
        const i = rr * s.C + cc; if (!s.dark[i] || Math.abs(rr - r) + Math.abs(cc - c) > LAMP_R) continue;
        s.dark[i] = 0; lit.push([rr, cc]);
      }
      steps.push({ t: 'lamp', id: x.id, r, c, lit, goal: s.goals.indexOf(lg) });
    });
  }
  /* farfalle non prese: ogni 2 mosse si spostano su un altro pezzo (6/12, l'utente: "perfetti") */
  const FLY_T = 2;
  function flyHop(s, steps) {
    (s.flies || []).forEach(f => {
      const p = posOf(s, f.id), x = p && at(s, p[0], p[1]); if (!x || !x.fly) return;
      if (++f.t < FLY_T) return;
      const opts = []; s.grid.forEach((y, i) => { if (isPiece(y) && !y.fly && y.id !== x.id) opts.push(i); });
      if (!opts.length) return;
      const i = opts[Math.floor(s.rng2() * opts.length)], y = s.grid[i];
      delete x.fly; y.fly = true; f.t = 0;
      steps.push({ t: 'flyhop', from: x.id, to: y.id, fr: p[0], fc: p[1], tr: Math.floor(i / s.C), tc: i % s.C });
      f.id = y.id; f.r = Math.floor(i / s.C); f.c = i % s.C;
    });
  }

  /* il cespuglio (e il vaso) accanto alla casella della fusione (sopra, sotto, ai lati) prende un colpo */
  function hitVases(s, list, hit, steps) {                           /* list: [r, c, x] dei vasi colpiti */
    if (!list.length) return;
    const st = { t: 'vase', hits: [] };
    list.forEach(([r, c, x]) => {
      x.vase = Math.max(0, x.vase - hit);
      st.hits.push({ id: x.id, r, c, hp: x.vase });
      if (x.vase <= 0) { s.grid[r * s.C + c] = null; const vg = s.goals.find(g => g.type === 'vase'); if (vg) vg.got++; }
    });
    steps.push(st);
  }
  function hitBush(s, r0, c0, steps, act) {
    const hits = [], vases = [], lamps = [];
    NB.forEach(([dr, dc]) => { const r = r0 + dr, c = c0 + dc, x = at(s, r, c); if (x && x.bush) hits.push([r, c, x]); if (x && x.vase) vases.push([r, c, x]); if (x && x.lamp) lamps.push([r, c, x]); });
    hitVases(s, vases, 1, steps);
    /* 8/12, l'utente: "ragnatela si rompe solo con il merge interno, non con quelli a fianco": la strappa solo la fusione nella sua casella
       (il pezzo preso dentro che si unisce); prima anche una fusione accanto */
    if (s.web && s.web[r0 * s.C + c0]) tearWebs(s, [[r0, c0]], steps);
    lightLamps(s, lamps, steps);
    /* 6/12, l'utente: "un merge vicino al leggero non toglie il leggero… il leggero viene rimosso solo se il merge avviene dentro il
       leggero": il rovo leggero col pezzo dentro non prende colpi dalle fusioni accanto (si toglie unendo il pezzo dentro, freeRovi) */
    const hits2 = hits.filter(([, , x]) => !((x.rovo || x.zolla) && x.bush === 1 && x.hide));   /* la zolla col pezzo sepolto nemmeno (7/12) */
    if (!hits2.length) return;
    const st = { t: 'bush', hits: [] };
    hits2.forEach(([r, c, x]) => {
      x.bush--; if (x.rovo) s.rovoHit = true;
      const h = { id: x.id, r, c, hp: x.bush, hide: x.hide, rovo: !!x.rovo }; if (x.zolla) h.zolla = true;
      if (x.bush <= 0) {
        const bg = s.goals.find(g => g.type === (x.zolla ? 'zolla' : x.rovo ? 'rovo' : 'bush')); if (bg) bg.got++;
        if (x.hide) { const np = { id: s.nid++, g: x.hide }; s.grid[r * s.C + c] = np; h.free = np.id; if (act) act.add(np.id); if (np.g > s.best) s.best = np.g; }
        else s.grid[r * s.C + c] = null;
      }
      st.hits.push(h);
    });
    steps.push(st);
  }

  /* 9/12, l'utente: "quando esce stella perché faccio il merge di due alberi stella vorrei che si crei una sorta di onda d'urto che pulisce
     tutto il tabellone dagli ostacoli (1 solo colpo, non deve toglierlo completamente) con un'animazione carina, come quando si fondono due
     palle colorate di royalmatch". Ogni ostacolo prende un colpo, come quello dell'Ape: cespuglio fitto → rado e rado via (il regalo resta),
     rovo spesso → leggero e leggero via (il pezzo dentro resta), zolla via (il pezzo sepolto resta), vaso un colpo, ragnatela strappata,
     palude pulita, lanterna accesa, farfalla libera. Formiche, fuoco e massi restano. Davanti ai colpi un passo 'wave' (n = quanti passi
     dopo sono dell'onda): la pagina li fa partire insieme, ognuno quando l'onda arriva alla sua casella (wd = distanza in caselle). */
  function starWave(s, r0, c0, steps, act) {
    const k0 = steps.length, cells = [];
    s.grid.forEach((x, i) => { if (x && (x.bush || x.vase || x.lamp || (isPiece(x) && x.fly))) cells.push(i); });
    [s.web, s.sw].forEach(m => (m || []).forEach((w, i) => { if (w && !isObstacle(s.grid[i]) && !cells.includes(i)) cells.push(i); }));
    cells.forEach(i => {
      const r = Math.floor(i / s.C), c = i % s.C, x = s.grid[i], k = steps.length;
      if (x && x.bush) {
        x.bush--; if (x.rovo) s.rovoHit = true;
        const h = { id: x.id, r, c, hp: x.bush, hide: x.hide, rovo: !!x.rovo }; if (x.zolla) h.zolla = true;
        if (x.bush <= 0) {
          const bg = s.goals.find(g => g.type === (x.zolla ? 'zolla' : x.rovo ? 'rovo' : 'bush')); if (bg) bg.got++;
          if (x.hide) { const np = { id: s.nid++, g: x.hide }; s.grid[i] = np; h.free = np.id; if (act) act.add(np.id); if (np.g > s.best) s.best = np.g; }
          else s.grid[i] = null;
        }
        steps.push({ t: 'bush', hits: [h] });
      } else if (x && x.vase) hitVases(s, [[r, c, x]], 1, steps);
      else if (x && x.lamp) lightLamps(s, [[r, c, x]], steps);
      else {
        if (s.web && s.web[i]) tearWebs(s, [[r, c]], steps);
        if (s.sw && s.sw[i]) { s.sw[i] = 0; const pg = s.goals.find(g => g.type === 'palude'); if (pg) pg.got++; steps.push({ t: 'swclean', r, c, goal: s.goals.indexOf(pg) }); }
        const y = s.grid[i]; if (isPiece(y) && y.fly) flyFree(s, y, r, c, steps);
      }
      for (let j = k; j < steps.length; j++) steps[j].wd = Math.round(Math.hypot(r - r0, c - c0) * 100) / 100;
    });
    steps.splice(k0, 0, { t: 'wave', r: r0, c: c0, n: steps.length - k0 });
  }

  /* i pezzi che fanno un obiettivo volano via. 5/12, l'utente sceglie «vale quanto vale» (prima un pezzo più grande contava 1, anche per
     l'obiettivo più piccolo): il pezzo va prima all'obiettivo del suo gradino esatto; se non c'è, a quello più alto fra i più piccoli e
     conta per quanti ne contiene (Pianta fiorita = 2 Fiori, il gradino dopo = 4), fino a quanti ne mancano. Più grande di nessun obiettivo
     aperto? Resta sul tabellone. */
  function goalFor(s, g) {
    const open = s.goals.filter(q => q.type === 'make' && q.got < q.n);
    return open.find(q => q.g === g) || null;                          /* solo il gradino esatto (6/12) */
  }
  function collect(s, steps, act) {
    if (!makeGoal(s)) return;
    for (let i = 0; i < s.grid.length; i++) {
      const x = s.grid[i];
      if (!isPiece(x)) continue;
      const mg = goalFor(s, x.g); if (!mg) continue;
      const n = Math.min(2 ** (x.g - mg.g), mg.n - mg.got);
      mg.got += n; s.grid[i] = null; if (act) act.delete(x.id);
      steps.push({ t: 'collect', id: x.id, r: Math.floor(i / s.C), c: i % s.C, g: x.g, goal: s.goals.indexOf(mg), n });
    }
    flySweep(s, steps);
  }

  /* mette il pezzo g nella colonna c e risolve tutto (senza consumare mosse né pescare il pezzo dopo) */
  function place(s, c, g, jolly) {
    const steps = []; let combo = 0;
    const r = landRow(s, c);
    if (r >= 0) {
      if (jolly) g = jollyG(s, r, c);
      /* 8/12, l'utente: "la palla colorata nel livello è un jolly per fare un merge con chi tocca, non ti deve portare l'oggetto al livello più alto":
         il Jolly diventa uguale al pezzo che tocca e si unisce come un pezzo normale (prima saliva di un gradino in più) */
      const x = { id: s.nid++, g, t: s.used }; s.grid[r * s.C + c] = x;   /* t: mossa in cui è arrivato (i rovi aspettano una mossa) */
      steps.push({ t: 'drop', id: x.id, r, c, g, jolly: !!jolly });
      combo = resolve(s, [x.id], steps, 0);
    } else {
      const top = at(s, 0, c);                                        /* colonna piena: entra solo sull'uguale (il jolly su qualunque pezzo) */
      if (jolly) g = top.g;
      const id = s.nid++;
      steps.push({ t: 'drop', id, r: -1, c, g, jolly: !!jolly });
      if (top.fly) flyFree(s, top, 0, c, steps);                     /* la farfalla del pezzo in cima vola via */
      top.g = Math.min(12, top.g + 1); combo = 1;
      if (top.g > s.best) s.best = top.g;
      steps.push({ t: 'merge', id: top.id, r: 0, c, fr: 0, fc: c, g0: g, g: top.g, k: 2, from: [{ id, r: -1, c, g }], combo: 1 });
      const act = new Set([top.id]);
      hitBush(s, 0, c, steps, act);
      collect(s, steps, act);
      settle(s, steps, act);
      combo = resolve(s, [...act], steps, 1);
    }
    if (!combo) { collect(s, steps, null); const a2 = new Set(); settle(s, steps, a2); if (a2.size) combo = resolve(s, [...a2], steps, 0); }   /* un pezzo dell'obiettivo lasciato giù (la metà delle Cesoie) vola via */
    return { steps, combo };
  }

  const won = s => s.goals.length > 0 && s.goals.every(g => g.got >= g.n);

  /* una mossa vera: pezzo in colonna, fusioni, mossa contata, pezzo dopo, vinto o perso */
  function drop(s, c) {
    if (s.done || !canDrop(s, c)) return null;
    s.earn = [];                                                       /* speciali guadagnati in questa mossa (li riempie resolve) */
    const free = !!s.free; s.free = false;                             /* la metà tagliata con le Cesoie non costa una mossa */
    s.rovoHit = false;
    const res = act(s, c, s.cur);
    s.jolly = false;
    if (!free) { s.used++; s.moves--; }
    res.free = free;
    /* le Api partono subito, ognuna dalla casella della sua fusione (anche quelle nate dalle fusioni delle Api). 8/12, l'utente: "quando faccio
       un'unione di quattro pezzi, le due api devono essere generate insieme e andare insieme ai propri obiettivi, non generarne una alla volta" e
       "se devono nascere 3, 4 api e oltre, sono tutte comunque generate nello stesso istante e vanno agli obiettivi insieme": tutte le Api nate
       nella stessa ondata (la mossa, poi le fusioni fatte dalle Api) scelgono bersagli diversi sullo stesso tabellone e volano insieme (passo
       'ape' con `more` = [{ from, to }]); poi colpiscono una dopo l'altra (passi 'ape' con `landed`: l'Ape è già sul bersaglio, e se il
       bersaglio è caduto lo segue) */
    for (let k = 0; k < s.earn.length && k < 30;) {
      const wave = s.earn.slice(k, 30); k += wave.length;
      if (won(s)) break;
      const skip = new Set(), aims = wave.map(e => {                  /* bersagli scelti tutti adesso, diversi fra loro */
        const t = apeTarget(s, e.id, skip); if (!t) return null;
        const i = t[0] * s.C + t[1], x = s.grid[i]; skip.add(i);
        return { t, i, x: x && !(s.web && s.web[i] && !isObstacle(x)) && !(s.sw && s.sw[i] && !isObstacle(x)) ? x : null };
      });
      for (let j = 0; j < wave.length; j++) {
        const e = wave[j], a = aims[j];
        if (j === 0) {
          const ap = apeFly(s, [e.r, e.c], e.id, a && a.t);
          if (wave.length > 1) ap.steps[0].more = wave.slice(1).map((e2, q) => ({ from: [e2.r, e2.c], to: aims[q + 1] ? aims[q + 1].t : null }));
          res.steps.push(...ap.steps); res.ape = (res.ape || 0) + 1; continue;
        }
        if (!a) continue;                                              /* niente bersaglio: è volata via insieme alle altre */
        if (won(s)) break;
        let t = null;                                                  /* dov'è adesso il suo bersaglio (le altre Api possono averlo spostato o tolto) */
        if (a.x) { const i = s.grid.indexOf(a.x); if (i >= 0) t = [Math.floor(i / s.C), i % s.C]; }
        else if ((s.web && s.web[a.i]) || (s.sw && s.sw[a.i])) t = a.t;
        const ap = apeFly(s, a.t, e.id, t || undefined); Object.assign(ap.steps[0], { from: a.t, landed: true });
        res.steps.push(...ap.steps); res.ape = (res.ape || 0) + 1;
      }
    }
    delete s.earn;
    if (!free && !won(s)) turnEnd(s, res.steps);                       /* fine mossa: fuoco, rovi, palude */
    if (free) { s.cur = s.next; s.next = s.back; delete s.back; }      /* torna il pezzo che avevi in mano, e il prossimo di prima */
    else { s.cur = s.next; s.next = spawn(s); }
    endCheck(s);
    res.done = s.done;
    return res;
  }
  /* una mossa qualunque: pezzo normale (col Jolly se attivo) o speciale */
  function act(s, c, x) { return isSpecial(x) ? special(s, c, x) : place(s, c, x, s.jolly); }

  /* ---- speciali ---- */
  /* il bersaglio dell'Ape: l'ostacolo più duro da togliere (prima quelli degli obiettivi, poi più colpi, poi più in basso, poi col regalo);
     senza ostacoli il pezzo più in basso che non tocca uguali (da far crescere), mai il pezzo `keep` appena fatto dalla catena */
  function apeTarget(s, keep, skip) {
    const want = t => s.goals.some(q => q.type === t && q.got < q.n);
    let best = -1, bv = -1;
    s.grid.forEach((x, i) => {
      if (!x || (skip && skip.has(i))) return; let v = -1; const r = Math.floor(i / s.C);
      if (x.bush) v = (want(x.zolla ? 'zolla' : x.rovo ? 'rovo' : 'bush') ? 10000 : 5000) + x.bush * 1000 + r * 10 + (x.hide ? 5 : 0);
      else if (x.vase) v = (want('vase') ? 10000 : 5000) + x.vase * 1000 + r * 10;
      else if (x.lamp) v = (want('lamp') ? 10000 : 5000) + 1000 + r * 10;
      else if (x.fly) v = (want('fly') ? 10000 : 4000) + 1000 + r * 10;   /* l'Ape libera la farfalla */
      if (v > bv) { bv = v; best = i; }
    });
    if (s.web) s.web.forEach((w, i) => {                               /* la ragnatela conta come un ostacolo da un colpo */
      if (!w || isObstacle(s.grid[i]) || (skip && skip.has(i))) return;
      const v = (want('web') ? 10000 : 5000) + 1000 + Math.floor(i / s.C) * 10 + (s.grid[i] ? 5 : 0);
      if (v > bv) { bv = v; best = i; }
    });
    if (s.sw) s.sw.forEach((w, i) => {                                 /* la palude conta come un ostacolo da un colpo */
      if (!w || isObstacle(s.grid[i]) || (skip && skip.has(i))) return;
      const v = (want('palude') ? 10000 : 5000) + 1000 + Math.floor(i / s.C) * 10;
      if (v > bv) { bv = v; best = i; }
    });
    if (best < 0) s.grid.forEach((x, i) => {
      if (!isPiece(x) || x.id === keep || x.g >= 12 || (skip && skip.has(i))) return;
      const r = Math.floor(i / s.C), c = i % s.C;
      const alone = !NB.some(([dr, dc]) => { const y = at(s, r + dr, c + dc); return isPiece(y) && y.g === x.g; });
      const v = (alone ? 1000 : 0) + r * 10 + (12 - x.g);
      if (v > bv) { bv = v; best = i; }
    });
    return best < 0 ? null : [Math.floor(best / s.C), best % s.C];
  }
  /* l'Ape che parte da sola: vola dalla casella `from` al bersaglio; l'ostacolo lo toglie del tutto, il pezzo lo fa crescere */
  function apeFly(s, from, keep, force) {
    const t = force || apeTarget(s, keep);
    if (!t) return { steps: [{ t: 'ape', from, to: null }], combo: 0 };
    const x = at(s, t[0], t[1]), ti = t[0] * s.C + t[1];
    if (!isObstacle(x) && s.web && s.web[ti]) {                        /* l'Ape strappa la ragnatela (il pezzo dentro cade) */
      const steps = [{ t: 'ape', from, to: t }]; tearWebs(s, [t], steps);
      const act0 = new Set(); settle(s, steps, act0); flySweep(s, steps);
      return { steps, combo: resolve(s, [...act0], steps, 0) };
    }
    if (x && x.lamp) { const steps = [{ t: 'ape', from, to: t }]; lightLamps(s, [[t[0], t[1], x]], steps); const act0 = new Set(); settle(s, steps, act0); return { steps, combo: resolve(s, [...act0], steps, 0) }; }
    if (isPiece(x) && x.fly) { const steps = [{ t: 'ape', from, to: t }]; flyFree(s, x, t[0], t[1], steps); return { steps, combo: 0 }; }
    if (!isObstacle(x) && s.sw && s.sw[ti]) {                          /* l'Ape pulisce la palude (il pezzo sopra resta) */
      s.sw[ti] = 0; const pg = s.goals.find(g => g.type === 'palude'); if (pg) pg.got++;
      return { steps: [{ t: 'ape', from, to: t }, { t: 'swclean', r: t[0], c: t[1], goal: s.goals.indexOf(pg) }], combo: 0 };
    }
    if (isPiece(x)) {
      const st = { t: 'ape', from, to: t, grow: true, id: x.id, g0: x.g };
      x.g = Math.min(12, x.g + 1); st.g = x.g; if (x.g > s.best) s.best = x.g;
      const steps = [st], act0 = new Set([x.id]);
      collect(s, steps, act0);
      settle(s, steps, act0);
      return { steps, combo: resolve(s, [...act0], steps, 0) };
    }
    /* 6/12, l'utente: "l'ape non toglie il rovo spesso. toglie quello leggero o fa diventare il pesante leggero"; 8/12, per tutti: "l'ape deve
       togliere solo un livello degli ostacoli. se cespuglio pesante o rovo pesante devono farli leggeri, non toglierli del tutto, li tolgono
       solo se già leggeri" (anche il vaso: un colpo) */
    const res = blast(s, [t], 1);
    res.steps.unshift({ t: 'ape', from, to: t });
    return res;
  }
  function special(s, c, kind) {
    const r0 = landRow(s, c), r = r0 >= 0 ? r0 : 0;
    if (kind === 'ape') {                                              /* (l'Ape ora parte da sola: qui solo per le prove) */
      const t = apeTarget(s);
      if (!t) return { steps: [{ t: 'ape', c, r, to: null }], combo: 0 };
      const res = blast(s, [t], 2);
      res.steps.unshift({ t: 'ape', c, r, to: t });
      return res;
    }
    return { steps: [], combo: 0 };                                    /* (la Bomba è stata tolta il 6/12) */
  }
  /* fine di una mossa vera: il fuoco cala (e a zero si spegne), i rovi crescono se nessuno è stato colpito, la palude affonda i pezzi */
  let ROVO_MISS = 1;                                                 /* 6/12, l'utente: "terrei il rovo come prima": crescono a ogni mossa a vuoto */
  function turnEnd(s, steps) {
    flyHop(s, steps);
    const fires = [];
    s.grid.forEach((x, i) => { if (x && x.fire) { x.fire--; fires.push({ id: x.id, r: Math.floor(i / s.C), c: i % s.C, n: x.fire }); if (x.fire <= 0) s.grid[i] = null; } });
    if (fires.length) steps.push({ t: 'fire', items: fires });
    /* i rovi crescono quando per ROVO_MISS mosse di fila non ne colpisci nessuno (o non ne liberi uno) */
    if (s.rovoHit) s.rovoMiss = 0; else s.rovoMiss = (s.rovoMiss || 0) + 1;
    /* 6/12, l'utente: "pesante / nessuna mossa / leggero cresce in parte al pesante" e "leggero / nessuna mossa / leggero diventa pesante":
       se c'è un rovo leggero, torna spesso; se sono tutti spessi, accanto a uno spesso ne spunta uno leggero (ingloba un pezzo) */
    if (s.rovoMiss >= ROVO_MISS && s.grid.some(x => x && x.rovo)) {
      const lights = []; s.grid.forEach((x, i) => { if (x && x.rovo && x.bush === 1) lights.push(i); });
      if (lights.length) {
        const i = lights[Math.floor(s.rng2() * lights.length)], x = s.grid[i];
        x.bush = 2; s.rovoMiss = 0;
        steps.push({ t: 'thick', id: x.id, r: Math.floor(i / s.C), c: i % s.C });
      } else {
        const opts = [];
        s.grid.forEach((x, i) => {
          if (!x || !x.rovo) return;
          const r = Math.floor(i / s.C), c = i % s.C;
          NB.forEach(([dr, dc]) => {
            const rr = r + dr, cc = c + dc; if (rr < 0 || cc < 0 || rr >= s.R || cc >= s.C) return;
            const y = at(s, rr, cc);
            if (isPiece(y) && !(y.t >= s.used - 1)) opts.push({ from: [r, c], r: rr, c: cc });   /* inglobano solo un pezzo che li tocca da almeno una mossa */
          });
        });
        if (opts.length) {
          s.rovoMiss = 0;
          const o = opts[Math.floor(s.rng2() * opts.length)], y = at(s, o.r, o.c);
          const nr = { id: s.nid++, bush: 1, rovo: true, hide: y.g };    /* il rovo nuovo è leggero: il pezzo dentro si può ancora unire */
          s.grid[o.r * s.C + o.c] = nr;
          const rg = s.goals.find(g => g.type === 'rovo'); if (rg) rg.n++;
          steps.push({ t: 'grow', id: nr.id, r: o.r, c: o.c, from: o.from, pid: y.id, hide: nr.hide, bush: 1 });
        }
      }
    }
    if (ROVO_MISS > 1 && s.rovoMiss === ROVO_MISS - 1 && s.grid.some(x => x && x.rovo)) steps.push({ t: 'rovowarn' });   /* alla prossima mossa a vuoto crescono */
    const sink = [];
    if (s.sw) s.sw.forEach((w, i) => {
      const x = s.grid[i]; if (!w || !isPiece(x)) return;
      x.g--; sink.push({ id: x.id, r: Math.floor(i / s.C), c: i % s.C, g: x.g });
      if (x.g <= 0) s.grid[i] = null;
    });
    if (sink.length) { steps.push({ t: 'sink', items: sink }); collect(s, steps, null); flySweep(s, steps); }
    const act = new Set(sink.filter(it => it.g > 0).map(it => it.id));  /* il pezzo affondato che ora tocca un uguale si unisce */
    settle(s, steps, act);
    if (act.size) resolve(s, [...act], steps, 0);
    flySweep(s, steps);                                                /* farfalla su un pezzo inglobato dai rovi o affondato: vola via */
  }

  /* Cesoie (6/12, l'utente: "aggiungerei il potere cesoie per dividerlo"; scelta: "in mano, ma non contarlo come mossa quando viene
     riposizionato"): il pezzo toccato scende di un gradino e resta lì (se è quello dell'obiettivo vola via); l'altra metà diventa il pezzo
     in mano e lasciarla non costa una mossa. Il pezzo che avevi in mano diventa il prossimo; il prossimo di prima aspetta e torna dopo. */
  function cesoie(s, r, c) {
    const x = at(s, r, c);
    if (s.done || !isPiece(x) || x.g < 2 || s.jolly || s.free || isSpecial(s.cur)) return null;
    x.g--;
    const steps = [{ t: 'cut', id: x.id, r, c, g: x.g }];
    s.back = s.next; s.next = s.cur; s.cur = x.g; s.free = true;
    collect(s, steps, null);
    endCheck(s);
    return { steps, combo: 0 };
  }
  function endCheck(s) {
    if (won(s)) s.done = 'win';
    else if (s.moves <= 0) s.done = 'moves';
    else if (!anyDrop(s, s.cur)) s.done = 'full';
  }

  /* ---- poteri dei livelli (non consumano mosse) ---- */
  /* toglie dal tabellone le caselle date: i pezzi spariscono, il cespuglio prende `hit` colpi (Infinity = sparisce del tutto) */
  function blast(s, cells, hit) {
    const steps = [], zap = [], act = [];
    const st = { t: 'bush', hits: [] };
    const vases = [];
    tearWebs(s, cells.filter(([r, c]) => s.web && s.web[r * s.C + c]), steps);   /* i poteri strappano le ragnatele */
    lightLamps(s, cells.map(([r, c]) => [r, c, at(s, r, c)]).filter(([, , x]) => x && x.lamp), steps);
    cells.forEach(([r, c]) => {
      const x = at(s, r, c); if (!x) return;
      if (x.g) { s.grid[r * s.C + c] = null; zap.push({ id: x.id, r, c, g: x.g, fly: !!x.fly }); return; }
      if (x.vase) { vases.push([r, c, x]); return; }
      if (!x.bush) return;                                              /* formiche e fuoco: i poteri non li toccano */
      x.bush = Math.max(0, x.bush - hit); if (x.rovo) s.rovoHit = true;
      const h = { id: x.id, r, c, hp: x.bush, hide: x.hide, rovo: !!x.rovo }; if (x.zolla) h.zolla = true;
      if (x.bush <= 0) {
        const bg = s.goals.find(g => g.type === (x.zolla ? 'zolla' : x.rovo ? 'rovo' : 'bush')); if (bg) bg.got++;
        if (x.hide) { const np = { id: s.nid++, g: x.hide }; s.grid[r * s.C + c] = np; h.free = np.id; act.push(np.id); if (np.g > s.best) s.best = np.g; }
        else s.grid[r * s.C + c] = null;
      }
      st.hits.push(h);
    });
    if (zap.length) { steps.push({ t: 'zap', items: zap }); flySweep(s, steps); }
    if (st.hits.length) steps.push(st);
    hitVases(s, vases, hit, steps);
    collect(s, steps, null);
    const a2 = new Set(act); settle(s, steps, a2);
    const combo = resolve(s, [...a2], steps, 0);
    if (!s.done && won(s)) s.done = 'win';
    else if (s.done === 'full' && anyDrop(s, s.cur)) s.done = null;
    return { steps, done: s.done, combo };
  }
  /* Martello: un quadrato 3×3 intorno alla casella toccata (pezzi, cespugli e vasi tutti interi) */
  function hammer(s, r, c) {
    const has = (rr, cc) => at(s, rr, cc) || (s.web && rr >= 0 && cc >= 0 && rr < s.R && cc < s.C && s.web[rr * s.C + cc]);
    if (!has(r, c)) return null;
    const cells = []; for (let dr = -1; dr <= 1; dr++) for (let dc = -1; dc <= 1; dc++) if (has(r + dr, c + dc)) cells.push([r + dr, c + dc]);
    return blast(s, cells, Infinity);
  }
  /* Scopa: due righe intere, quella toccata e quella sopra (i pezzi spariscono, cespugli e vasi prendono 2 colpi) */
  function broom(s, r) {
    const cells = []; for (const rr of [r, r - 1]) for (let c = 0; c < s.C; c++) if (at(s, rr, c) || (s.web && rr >= 0 && s.web[rr * s.C + c])) cells.push([rr, c]);
    if (!cells.length) return null; return blast(s, cells, 2);
  }
  /* Jolly: il prossimo pezzo che lasci si unisce a tutto e sale di un gradino in più (non sugli speciali) */
  function useJolly(s) { if (s.done || s.jolly || isSpecial(s.cur)) return false; s.jolly = true; return true; }

  /* +5 mosse dopo aver perso per le mosse (una volta per partita) */
  function addMoves(s, n) { if (s.done !== 'moves') return false; s.moves += n; s.extra++; s.done = null; if (!anyDrop(s, s.cur)) s.done = 'full'; return true; }
  /* tabellone pieno: un potere può liberarlo (la partita riprende) */

  function clone(s) {
    const t = Object.assign({}, s);
    t.grid = s.grid.map(x => x ? Object.assign({}, x) : null);
    t.goals = s.goals.map(g => Object.assign({}, g));
    t.sw = s.sw ? s.sw.slice() : s.sw;
    t.web = s.web ? s.web.slice() : s.web;
    t.dark = s.dark ? s.dark.slice() : s.dark;
    t.flies = s.flies ? s.flies.map(f => Object.assign({}, f)) : s.flies;
    return t;
  }

  const api = { rngOf, snap, unsnap, parseMap, newGame, spawn, at, landRow, canDrop, anyDrop, gravity, place, drop, act, special, isSpecial, SPECIALS, apeTarget, apeFly, resolve, addMoves, clone, won, posOf, hammer, broom, cesoie, useJolly, jollyG, endCheck, turnEnd, setRovoMiss: n => { ROVO_MISS = n; } };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.V3 = api;
})(typeof window !== 'undefined' ? window : globalThis);
