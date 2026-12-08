/* Stelladrop V3 — il puzzle della Home (5/12/2026), portato dalla demo v3/demo/puzzle.html (l'utente: "perfetto. sviluppa il gioco vero cosi").
   Struttura (4–5/12): mondo = 800 livelli, un puzzle ogni 100 livelli, un pacchetto ogni 10 stelle. Dal 5/12 sera 4 × 6 = 24 pezzi
   (l'utente: "i puzzle fammeli 6x4 cosi risultano piu grandi", poi fra 24 e 32 sceglie 24; pacchetti "2-3 pezzi ogni 10 stelle": 6 da 2
   e gli ultimi 4 da 3); immagine intera, il puzzle ne prende le proporzioni (1024×1536 → pezzi quadrati, 1536×2048 → quasi quadrati);
   i pezzi li mette a posto il giocatore. Home: pacchetto appeso che penzola sopra il puzzle ("non fa niente se il pacchetto penzola sopra
   il puzzle"), sotto il vassoio coi pezzi sparpagliati ("NON tutti in colonna a destra"), quando escono i pezzi lo sfondo si oscura.
   Qui c'è solo il puzzle: stato, stelle, salvataggio e premi li dà il gioco (index.html) con cfg. */
(function (root) {
  'use strict';
  const COLS = 4, ROWS = 6, N = COLS * ROWS, PACKS = 10, COST = 10, PILE_SCALE = .72;
  const BASE = Math.floor(N / PACKS), EXTRA = N - BASE * PACKS;       /* 2 pezzi a pacchetto, gli ultimi 4 pacchetti uno in più */
  const packSize = left => Math.min(left, left <= (BASE + 1) * EXTRA ? BASE + 1 : BASE);

  function Puzzle(cfg) {
    const $ = id => document.getElementById(id);
    const SPD = cfg.spd || 1, DPR = Math.min(2.5, window.devicePixelRatio || 1);
    const wait = ms => new Promise(r => setTimeout(r, ms * SPD));
    const st = () => cfg.state();
    const pic = () => cfg.puzzles[st().k];                              /* immagine del puzzle di adesso (undefined: non ancora disegnato) */

    /* ---------- numeri a caso ripetibili: stesse forme dei pezzi per ogni puzzle ---------- */
    const rng = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    let HOR, VER, cutK = -1;
    function cuts() {
      const k = st().k; if (k === cutK) return; cutK = k;
      const R = rng(11 + k * 101);
      HOR = [...Array(ROWS - 1)].map(() => [...Array(COLS)].map(() => R() < .5 ? 1 : -1));   /* incastro sotto la riga r */
      VER = [...Array(ROWS)].map(() => [...Array(COLS - 1)].map(() => R() < .5 ? 1 : -1));   /* incastro a destra della colonna c */
    }

    /* ---------- suoni (sintetizzati come nella demo, niente file) ---------- */
    let AC = null;
    function audio() {
      if (cfg.muted() || SPD < 1) return null;
      if (window.SUONI && SUONI.unlock) return SUONI.unlock();          /* 8/12: lo stesso audio dei suoni, che riparte da solo dopo un blocco dell'iPhone */
      if (!AC) { try { AC = new (window.AudioContext || window.webkitAudioContext)(); } catch (e) { AC = null; } } if (AC && AC.state === 'suspended') AC.resume(); return AC;
    }
    function tone(f0, f1, dur, type = 'sine', vol = .18, when = 0) {
      const a = audio(); if (!a) return; const t = a.currentTime + when, o = a.createOscillator(), g = a.createGain();
      o.type = type; o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
      g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + .012); g.gain.exponentialRampToValueAtTime(.0001, t + dur);
      o.connect(g).connect(a.destination); o.start(t); o.stop(t + dur + .02);
    }
    function noise(dur, f0, f1, vol = .2, when = 0) {
      const a = audio(); if (!a) return; const t = a.currentTime + when, n = a.sampleRate * dur, b = a.createBuffer(1, n, a.sampleRate), d = b.getChannelData(0);
      for (let i = 0; i < n; i++) d[i] = Math.random() * 2 - 1;
      const s = a.createBufferSource(), f = a.createBiquadFilter(), g = a.createGain(); s.buffer = b; f.type = 'bandpass'; f.Q.value = 1.2;
      f.frequency.setValueAtTime(f0, t); f.frequency.exponentialRampToValueAtTime(f1, t + dur);
      g.gain.setValueAtTime(.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + dur * .3); g.gain.exponentialRampToValueAtTime(.0001, t + dur);
      s.connect(f).connect(g).connect(a.destination); s.start(t);
    }
    const SFX = {
      pop: () => { tone(420, 900, .12, 'sine', .22); },
      clic: () => { tone(1700, 1200, .05, 'square', .08); tone(260, 140, .09, 'sine', .25); },
      whoosh: () => noise(.28, 500, 2600, .16),
      burst: () => { noise(.35, 2600, 300, .3); tone(200, 60, .3, 'sine', .3); },
      star: () => { tone(880, 1320, .1, 'triangle', .12); },
      ding: (k = 0) => tone(660 * Math.pow(1.122, k), 990 * Math.pow(1.122, k), .14, 'triangle', .14),
      nope: () => { tone(300, 220, .09, 'square', .07); tone(240, 180, .12, 'square', .07, .1); },
      lift: () => tone(500, 700, .07, 'sine', .1),
      tada: () => [523, 659, 784, 1046, 1318].forEach((f, i) => tone(f, f * 1.01, .22, 'triangle', .16, i * .09)),
      ready: () => [784, 988, 1318].forEach((f, i) => tone(f, f, .14, 'triangle', .13, i * .08))
    };

    /* ---------- animazioni ---------- */
    const E = {
      out: t => 1 - Math.pow(1 - t, 3), inOut: t => t < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2,
      back: t => { const c1 = 1.9, c3 = c1 + 1; return 1 + c3 * Math.pow(t - 1, 3) + c1 * Math.pow(t - 1, 2); }
    };
    function anim(dur, fn, ease = E.out) {
      dur *= SPD;
      return new Promise(res => { const t0 = performance.now(); (function step(now) { const t = Math.min(1, dur ? (now - t0) / dur : 1); fn(ease(t), t); if (t < 1) requestAnimationFrame(step); else res(); })(t0); });
    }
    function put(el, x, y, s = 1, r = 0) { el.style.transform = `translate(${x - el._w / 2}px, ${y - el._h / 2}px) rotate(${r}deg) scale(${s})`; el._x = x; el._y = y; el._s = s; el._r = r; }
    /* animazione breve con una classe, che poi si toglie: se restasse, ripartirebbe ogni volta che la Home torna visibile (5/12 sera,
       l'utente: "non far vibrare la home quando ci torno") */
    function popCls(el, c = 'pop') {
      if (!el) return;
      el.classList.remove(c); void el.offsetWidth; el.classList.add(c);
      const off = e => { if (e.target === el) { el.classList.remove(c); el.removeEventListener('animationend', off); } };
      el.addEventListener('animationend', off);
      clearTimeout(el['_pc' + c]); el['_pc' + c] = setTimeout(() => el.classList.remove(c), 4000);   /* anche se l'animazione è su un figlio (il luccichio) */
    }

    /* ---------- particelle e oscuramento (su strati suoi, sopra barra e schede) ---------- */
    const fx = document.createElement('canvas'); fx.id = 'pzFx'; document.body.appendChild(fx);
    const dim = document.createElement('div'); dim.id = 'pzDim'; document.body.appendChild(dim);
    const fc = fx.getContext('2d'); let parts = [], fxOn = false;
    function fxSize() { fx.width = innerWidth * DPR; fx.height = innerHeight * DPR; fx.style.width = innerWidth + 'px'; fx.style.height = innerHeight + 'px'; }
    const COLS_C = ['#ffd23f', '#ff6b6b', '#4ecdc4', '#ffffff', '#a66cff', '#7bd389', '#ff9f1c'];
    function burst(x, y, n, o = {}) {
      if (SPD < 1) return;
      for (let i = 0; i < n; i++) {
        const a = (o.dir != null ? o.dir : -Math.PI / 2) + (Math.random() - .5) * (o.spread != null ? o.spread : Math.PI * 2), v = (o.v || 7) * (.4 + Math.random() * .8);
        parts.push({ x, y, vx: Math.cos(a) * v, vy: Math.sin(a) * v, g: o.g != null ? o.g : .25, life: 1, dec: .012 + Math.random() * .02, s: (o.size || 7) * (.6 + Math.random() * .8),
          c: o.color || COLS_C[i % COLS_C.length], kind: o.kind || (i % 3 ? 'conf' : 'star'), rot: Math.random() * 6, vr: (Math.random() - .5) * .4 });
      }
      if (!fxOn) { fxOn = true; requestAnimationFrame(fxLoop); }
    }
    function star5(c, r) { c.beginPath(); for (let i = 0; i < 10; i++) { const a = -Math.PI / 2 + i * Math.PI / 5, rr = i % 2 ? r * .45 : r; c.lineTo(Math.cos(a) * rr, Math.sin(a) * rr); } c.closePath(); c.fill(); }
    function fxLoop() {
      fc.setTransform(DPR, 0, 0, DPR, 0, 0); fc.clearRect(0, 0, innerWidth, innerHeight);
      parts = parts.filter(p => p.life > 0);
      for (const p of parts) {
        p.vy += p.g; p.vx *= .985; p.x += p.vx; p.y += p.vy; p.rot += p.vr; p.life -= p.dec;
        fc.save(); fc.globalAlpha = Math.max(0, Math.min(1, p.life * 1.5)); fc.translate(p.x, p.y); fc.rotate(p.rot); fc.fillStyle = p.c;
        if (p.kind === 'star') star5(fc, p.s); else fc.fillRect(-p.s / 2, -p.s / 4, p.s, p.s / 2);
        fc.restore();
      }
      if (parts.length) requestAnimationFrame(fxLoop); else { fxOn = false; fc.clearRect(0, 0, innerWidth, innerHeight); }
    }
    function flash(x, y) { if (SPD < 1) return; const f = document.createElement('div'); f.className = 'pzflash'; f.style.left = x + 'px'; f.style.top = y + 'px'; document.body.appendChild(f); setTimeout(() => f.remove(), 500); }

    /* ---------- immagine e forme dei pezzi ---------- */
    const IMGS = {};
    function loadImg(src) { if (!IMGS[src]) IMGS[src] = new Promise(res => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = src; }); return IMGS[src]; }
    let img = null, CW = 0, CH = 0, CS = 0, BW = 0, BH = 0, full = null, ghost = null, laidK = -1, laidSz = '', retry = 0;   /* CW × CH: un posto; CS: il lato più corto */
    function edge(pts, x0, y0, x1, y1, tab, S) {                       /* S: grandezza dell'incastro (uguale su tutti i lati) */
      if (!tab) { pts.push([x1, y1]); return; }
      const L = Math.hypot(x1 - x0, y1 - y0), ux = (x1 - x0) / L, uy = (y1 - y0) / L, nx = uy, ny = -ux;
      const mx = (x0 + x1) / 2, my = (y0 + y1) / 2;
      const ax = mx - ux * S * .12, ay = my - uy * S * .12, bx = mx + ux * S * .12, by = my + uy * S * .12;
      const r = .13 * S, cx = mx + nx * tab * .16 * S, cy = my + ny * tab * .16 * S;
      const a0 = Math.atan2(ay - cy, ax - cx), a1 = Math.atan2(by - cy, bx - cx);
      let sw = ((a1 - a0) % (2 * Math.PI) + 2 * Math.PI) % (2 * Math.PI); if (sw > 0) sw -= 2 * Math.PI;
      const far = a => (Math.cos(a) * nx + Math.sin(a) * ny) * tab;
      if (far(a0 + (sw + 2 * Math.PI) / 2) > far(a0 + sw / 2)) sw += 2 * Math.PI;
      pts.push([ax, ay]);
      for (let i = 1; i < 28; i++) { const a = a0 + sw * i / 28; pts.push([cx + r * Math.cos(a), cy + r * Math.sin(a)]); }
      pts.push([bx, by], [x1, y1]);
    }
    function shape(i, cw, ch) {
      const r = Math.floor(i / COLS), c = i % COLS, x0 = c * cw, y0 = r * ch, x1 = x0 + cw, y1 = y0 + ch, S = Math.min(cw, ch);
      const t = r === 0 ? 0 : -HOR[r - 1][c], b = r === ROWS - 1 ? 0 : HOR[r][c], l = c === 0 ? 0 : -VER[r][c - 1], g = c === COLS - 1 ? 0 : VER[r][c];
      const pts = [[x0, y0]]; edge(pts, x0, y0, x1, y0, t, S); edge(pts, x1, y0, x1, y1, g, S); edge(pts, x1, y1, x0, y1, b, S); edge(pts, x0, y1, x0, y0, l, S);
      const p = new Path2D(); pts.forEach(([x, y], k) => k ? p.lineTo(x, y) : p.moveTo(x, y)); p.closePath(); return p;
    }
    /* il puzzle prende lo spazio fra il pacchetto in alto e il vassoio; si rifà solo se cambiano misure o puzzle */
    async function layout(force) {
      const box = $('boardBox').getBoundingClientRect();
      if (!box.width || !box.height) return;
      const k = st().k, P0 = pic() || cfg.puzzles[Math.min(k, cfg.puzzles.length) - 1];   /* puzzle non ancora disegnato: si vede l'ultimo finito */
      if (!P0) return;
      const sz = Math.round(box.width) + 'x' + Math.round(box.height);
      if (!force && laidK === k && laidSz === sz && full) { drawBoard(); renderPile(); packUI(); return; }
      const im = await loadImg(P0.img); if (!im) return;
      try { if (im.decode) await im.decode(); } catch (e) { /* vecchi Safari */ }   /* disegnata solo quando è pronta davvero */
      img = im; cuts(); laidK = k; laidSz = sz;
      const cr = P0.crop || [0, 0, img.naturalWidth, img.naturalHeight], A = cr[2] / cr[3];   /* il puzzle ha le proporzioni dell'immagine */
      BW = Math.max(40, Math.floor(Math.min(Math.min(box.width, 540) - 18, (box.height - 18) * A))); BH = Math.round(BW / A);
      CW = BW / COLS; CH = BH / ROWS; CS = Math.min(CW, CH);
      full = document.createElement('canvas'); full.width = BW * DPR; full.height = BH * DPR;
      full.getContext('2d').drawImage(img, cr[0], cr[1], cr[2], cr[3], 0, 0, full.width, full.height);
      ghost = document.createElement('canvas'); ghost.width = full.width; ghost.height = full.height;
      const gx = ghost.getContext('2d'); gx.drawImage(full, 0, 0);
      let blank = false;
      try {
        const d = gx.getImageData(0, 0, ghost.width, ghost.height), a = d.data; let seen = 0;
        for (let q = 0; q < a.length; q += 4) { seen |= a[q + 3]; const l = (a[q] * .3 + a[q + 1] * .59 + a[q + 2] * .11) / 255; a[q] = 150 + l * 92; a[q + 1] = 172 + l * 74; a[q + 2] = 200 + l * 50; }
        gx.putImageData(d, 0, 0); blank = !seen;
      } catch (e) { gx.fillStyle = 'rgba(225,238,250,.8)'; gx.fillRect(0, 0, ghost.width, ghost.height); }
      /* 6/12, sull'iPhone dell'utente il puzzle era tutto blu: l'immagine disegnata vuota. Se succede si riprova poco dopo (al massimo 4 volte) */
      if (blank && retry < 4) { retry++; laidK = -1; setTimeout(() => layout(true), 300 * retry); }
      else if (!blank) retry = 0;
      const b = $('board'); b.width = BW * DPR; b.height = BH * DPR; b.style.width = BW + 'px'; b.style.height = BH + 'px';
      fxSize(); drawBoard(); renderPile(); packUI();
    }
    const doneAll = () => st().placed.length >= N;
    function drawBoard() {
      if (!full) return;
      const c = $('board').getContext('2d'), S = st(), clean = !pic() || doneAll();   /* finito: immagine pulita, senza righe */
      c.setTransform(1, 0, 0, 1, 0, 0); c.clearRect(0, 0, BW * DPR, BH * DPR);
      if (clean) { c.drawImage(full, 0, 0); return; }
      c.drawImage(ghost, 0, 0); c.setTransform(DPR, 0, 0, DPR, 0, 0);
      const on = new Set(S.placed);
      c.lineWidth = 1.3; c.strokeStyle = 'rgba(40,80,140,.28)'; for (let i = 0; i < N; i++) if (!on.has(i)) c.stroke(shape(i, CW, CH));
      /* i pezzi messi: un solo ritaglio per tutti, sennò resta il filo fra un pezzo e l'altro */
      if (S.placed.length) {
        const all = new Path2D(); S.placed.forEach(i => all.addPath(shape(i, CW, CH)));
        c.save(); c.clip(all); c.drawImage(full, 0, 0, full.width, full.height, 0, 0, BW, BH); c.restore();
      }
    }
    /* un pezzo come tela a sé (per il vassoio e per il volo); margine per gli incastri */
    function pieceCanvas(i, scale) {
      const cw = CW * scale, ch = CH * scale, m = Math.ceil(Math.min(cw, ch) * .32), r = Math.floor(i / COLS), c = i % COLS, w = cw + m * 2, h = ch + m * 2;
      const cv = document.createElement('canvas'); cv.width = Math.ceil(w * DPR); cv.height = Math.ceil(h * DPR); cv.style.width = w + 'px'; cv.style.height = h + 'px';
      const x = cv.getContext('2d'); x.setTransform(DPR, 0, 0, DPR, 0, 0); x.translate(m - c * cw, m - r * ch);
      const p = shape(i, cw, ch);
      x.save(); x.clip(p); x.drawImage(full, 0, 0, full.width, full.height, 0, 0, cw * COLS, ch * ROWS);
      x.lineWidth = 3; x.strokeStyle = 'rgba(255,255,255,.55)'; x.stroke(p); x.restore();
      x.lineWidth = 1.2; x.strokeStyle = 'rgba(60,40,20,.55)'; x.stroke(p);
      cv._w = w; cv._h = h; cv._id = i; return cv;
    }

    /* ---------- pacchetto ---------- */
    let pend = 0, busy = false;                                         /* pend: stelle appena vinte ancora in volo verso il pacchetto */
    function packUI() {
      const S = st(), stars = cfg.stars() - pend, has = !!pic() && S.order.length > 0, ready = stars >= COST && has;
      const w = $('packWrap'), h = $('pzHead');
      w.classList.toggle('ready', ready);
      w.style.display = has ? '' : 'none';
      $('packTag').textContent = ready ? T('Apri!') : `⭐ ${Math.max(0, stars)}/${COST}`;
      if (h) {                                                          /* fascia sopra il puzzle: nome, barra delle stelle */
        h.classList.toggle('ready', ready); h.classList.toggle('nobar', !has);
        $('pzName').textContent = pic() ? pic().name || '' : T('Nuovo puzzle in arrivo!');
        $('pzFill').style.width = Math.min(100, Math.max(0, stars) / COST * 100) + '%';
      }
      const nEl = $('packN'); if (nEl && S.order.length) nEl.textContent = '×' + packSize(S.order.length);   /* pezzi nel pacchetto */
    }
    async function openPack() {
      if (busy || (cfg.blocked && cfg.blocked())) return;
      const S = st(), pk = $('pack');
      if (!pic() || !S.order.length) return;
      if (cfg.stars() < COST) { popCls(pk, 'wiggle'); SFX.nope(); { const k = COST - cfg.stars(); cfg.toast(k === 1 ? T('Serve ancora 1 ⭐.') : tl`Servono ancora ${k} ⭐. Supera i livelli!`); }; return; }
      busy = true;
      cfg.spend(COST);
      /* i posti nel vassoio si scelgono prima del volo (ognuno vede quelli dei pezzi già scelti) e tutto va subito nel salvataggio:
         se l'app si chiude a metà, i pezzi non si perdono */
      const ids = S.order.splice(0, packSize(S.order.length)), pendIds = [];
      ids.forEach(id => { spotFor(id, pendIds); pendIds.push(id); });
      S.pile.push(...ids); cfg.save();
      const hidden = new Set(ids); renderPile(hidden);
      try {
        /* 1. si carica */
        $('packWrap').style.animation = 'none'; pk.classList.add('charge'); SFX.whoosh();
        await wait(480);
        /* 2. scoppia, lo sfondo si oscura */
        const r = pk.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
        pk.classList.remove('charge'); pk.classList.add('gone'); $('packWrap').classList.add('opening'); dim.classList.add('on'); flash(cx, cy); SFX.burst(); popCls($('home'), 'pzshake');
        burst(cx, cy, 70, { v: 11, g: .3, size: 9 });
        /* 3. i pezzi saltano fuori a ventaglio, su due file */
        const els = ids.map(i => { const e = pieceCanvas(i, 1); e.classList.add('pzfly'); document.body.appendChild(e); put(e, cx, cy, .2, 0); return e; });
        const big = Math.min(1.25, (innerWidth - 24) / 3 / (CW + CS * .64)), gx = (CW + CS * .64) * big * .98, gy = (CH + CS * .64) * big * .9;
        const n0 = Math.min(3, els.length), y0 = Math.min(cy + 120, innerHeight / 2 - gy / 2);
        await Promise.all(els.map((e, k) => wait(k * 45).then(() => {
          const row = k < n0 ? 0 : 1, col = row ? k - n0 - (els.length - n0 - 1) / 2 : k - (n0 - 1) / 2;
          const tx = innerWidth / 2 + col * gx, ty = y0 + row * gy, rot = (Math.random() - .5) * 16, h = 120 + Math.random() * 40;
          SFX.pop();
          return anim(560, (t, raw) => { put(e, cx + (tx - cx) * t, cy + (ty - cy) * t - Math.sin(raw * Math.PI) * h, .2 + (big - .2) * E.back(raw), rot * t + (1 - t) * 180); }, E.out);
        })));
        els.forEach(e => burst(e._x, e._y, 6, { v: 3, g: .05, kind: 'star', color: '#ffe066', size: 8 }));
        await wait(650);
        /* 4. lo sfondo torna chiaro e volano giù, ognuno nel suo posto del vassoio */
        dim.classList.remove('on');
        const tr = $('tray').getBoundingClientRect();
        await Promise.all(els.map((e, k) => wait(k * 130).then(async () => {
          const id = ids[k], sp = S.spot[id], tx = tr.left + sp.x * tr.width, ty = tr.top + sp.y * tr.height;
          const x0 = e._x, yy0 = e._y, r0 = e._r, s0 = e._s, qx = (x0 + tx) / 2 + (k - 2) * 20, qy = Math.min(yy0, ty) - 120;
          SFX.whoosh();
          await anim(520, t => { const u = 1 - t; put(e, u * u * x0 + 2 * u * t * qx + t * t * tx, u * u * yy0 + 2 * u * t * qy + t * t * ty, s0 - (s0 - PILE_SCALE) * t, r0 + (360 + sp.r - r0) * t); }, E.inOut);
          e.remove(); hidden.delete(id); renderPile(hidden); SFX.ding(k); popCls($('tray'), 'bump');
          burst(tx, ty - 10, 10, { v: 4, g: .12, kind: 'star', color: '#ffe066', size: 7 });
        })));
        /* 5. arriva il pacchetto nuovo */
        await wait(250);
        pk.classList.remove('gone'); const w = $('packWrap'); w.style.animation = ''; w.classList.remove('opening'); w.classList.add('drop'); packUI();
        if (S.order.length) SFX.whoosh();
        await wait(900); w.classList.remove('drop');
      } finally {
        dim.classList.remove('on'); pk.classList.remove('gone', 'charge'); $('packWrap').classList.remove('opening'); $('packWrap').style.animation = '';
        document.querySelectorAll('.pzfly').forEach(e => e.remove());
        busy = false; renderPile(); packUI();
      }
    }

    /* ---------- la stella del livello vinto vola nel pacchetto ---------- */
    async function flyStar(fromEl, n = 1) {
      const w = $('packWrap');
      if (!fromEl || w.style.display === 'none' || !w.offsetParent) return;
      pend += n; packUI();
      const b = fromEl.getBoundingClientRect(), t = $('packTag').getBoundingClientRect();
      const s = document.createElement('img'); s.src = cfg.starImg; s.className = 'pzfly'; s.style.width = s.style.height = '48px'; s._w = s._h = 48;
      document.body.appendChild(s); const x0 = b.left + b.width / 2, y0 = b.top, x1 = t.left + t.width / 2, y1 = t.top + t.height / 2;
      await wait(250); SFX.star();
      await anim(650, tt => { const u = 1 - tt, qx = x0 - 120, qy = (y0 + y1) / 2; put(s, u * u * x0 + 2 * u * tt * qx + tt * tt * x1, u * u * y0 + 2 * u * tt * qy + tt * tt * y1, 1 - .4 * tt, 360 * tt); }, E.inOut);
      s.remove(); burst(x1, y1, 12, { v: 4, g: .1, kind: 'star', color: '#ffe066', size: 8 });
      const was = cfg.stars() - pend >= COST; pend = Math.max(0, pend - n); packUI(); popCls($('pzBar') || $('packTag'));
      if (!was && cfg.stars() >= COST && st().order.length) { SFX.ready(); cfg.toast(T('Pacchetto pronto!')); }
    }

    /* ---------- pezzi nel vassoio e trascinamento ---------- */
    const rotOf = i => (st().spot[i] ? st().spot[i].r : 0);
    /* posto nel vassoio: a caso, ma lontano dagli altri pezzi (5/12, l'utente: "devono andare in posizioni casuali, distanziate, invece adesso
       vanno sempre nelle stesse posizioni"). Si prova un punto a caso alla volta e si tiene il primo abbastanza lontano da tutti; con il
       vassoio affollato la distanza chiesta scende. extra: pezzi dello stesso pacchetto ancora in volo (hanno già il loro posto) */
    function spotFor(id, extra = []) {
      const S = st(), t = $('tray'), W = t.clientWidth || 300, H = t.clientHeight || 90, pw = Math.max(20, CW + CS * .64) * PILE_SCALE;
      const x0 = pw * .45, x1 = Math.max(x0 + 1, W - pw * .45);
      const others = S.pile.concat(extra).filter(j => j !== id && S.spot[j]).map(j => S.spot[j].x * W);
      const minD = Math.min(pw * .9, (x1 - x0) / (others.length + 1));
      let x = 0, bd = -1;
      for (let tr = 0; tr < 40; tr++) {
        const cx = x0 + Math.random() * (x1 - x0), d = others.length ? Math.min(...others.map(o => Math.abs(o - cx))) : Infinity;
        if (d > bd) { bd = d; x = cx; }
        if (d >= minD) break;
      }
      const y = H * (.5 + (Math.random() - .5) * .3);
      return (S.spot[id] = { k: 0, x: +(x / W).toFixed(4), y: +(y / H).toFixed(4), r: Math.round((Math.random() - .5) * 36) });
    }
    function renderPile(hidden) {
      const S = st(), pile = $('pile'), t = $('tray'), W = t.clientWidth, H = t.clientHeight; pile.innerHTML = '';
      if (full && pic()) S.pile.forEach((id, k) => {
        const sp = S.spot[id] || spotFor(id), e = pieceCanvas(id, PILE_SCALE);
        e.style.left = sp.x * W - e._w / 2 + 'px'; e.style.top = sp.y * H - e._h / 2 + 'px'; e.style.transform = `rotate(${sp.r}deg)`; e.style.zIndex = k + 1; e.dataset.id = id;
        if (hidden && hidden.has(id)) e.style.visibility = 'hidden';
        e.addEventListener('pointerdown', ev => grab(ev, e, id)); pile.appendChild(e);
      });
      t.classList.toggle('empty', !S.pile.length || !pic());
      const ic = cfg.pieceImg ? `<img src="${cfg.pieceImg}" alt="">` : '🧩';   /* icona del pezzo disegnata dall'utente (5/12) */
      $('trayHint').innerHTML = !pic() ? tl`<b>${ic}</b>Nuovo puzzle in arrivo!` : doneAll() ? '<b>🏆</b>Completato!' : T('<b>⭐</b>Supera i livelli per aprire i pacchetti.');
      $('pzCnt').innerHTML = pic() ? `${ic}${S.placed.length}/${N}` : '';
    }
    function place(id) {                                                /* il pezzo va al suo posto (anche dalle prove) */
      const S = st(), k = S.pile.indexOf(id); if (k < 0) return false;
      S.pile.splice(k, 1); delete S.spot[id]; S.placed.push(id); cfg.save();
      drawBoard(); renderPile();
      if (doneAll()) finale();
      return true;
    }
    function grab(ev, el, id) {
      if (busy) return;
      ev.preventDefault(); audio();
      const S = st();
      S.pile.splice(S.pile.indexOf(id), 1); S.pile.push(id); el.style.zIndex = 800;   /* quello toccato va sopra gli altri */
      const x0 = ev.clientX, y0 = ev.clientY; let fly = null;
      const lift = CH * .55;   /* il pezzo sta sopra il dito, non sotto */
      function mv(e) {
        if (!fly) {
          if (Math.hypot(e.clientX - x0, e.clientY - y0) < 7) return;
          fly = pieceCanvas(id, 1); fly.classList.add('pzfly'); document.body.appendChild(fly); el.style.visibility = 'hidden'; SFX.lift(); $('packWrap').classList.add('faded');
          const r = el.getBoundingClientRect(); put(fly, r.left + r.width / 2, r.top + r.height / 2, PILE_SCALE, rotOf(id));
          anim(140, t => put(fly, fly._x, fly._y, PILE_SCALE + (1.12 - PILE_SCALE) * t, rotOf(id) * (1 - t)));
        }
        put(fly, e.clientX, e.clientY - lift, fly._s, fly._r);
      }
      async function up() {
        removeEventListener('pointermove', mv); removeEventListener('pointerup', up); removeEventListener('pointercancel', up);
        if (!fly) { SFX.pop(); popCls(el, 'wig'); return; }
        $('packWrap').classList.remove('faded');
        const br = $('board').getBoundingClientRect(), r = Math.floor(id / COLS), c = id % COLS;
        const tx = br.left + (c + .5) * CW, ty = br.top + (r + .5) * CH;
        if (Math.hypot(fly._x - tx, fly._y - ty) < CS * .5) {
          const fx0 = fly._x, fy0 = fly._y;
          await anim(170, t => put(fly, fx0 + (tx - fx0) * t, fy0 + (ty - fy0) * t, 1.12 - .12 * t, 0), E.back);
          fly.remove(); SFX.clic(); popCls($('boardWrap'), 'bump');
          burst(tx, ty, 16, { v: 4.5, g: .08, kind: 'star', color: '#fff3a0', size: 8 });
          place(id);
        } else {
          SFX.nope(); const r0 = el.getBoundingClientRect(), bx = r0.left + r0.width / 2, by = r0.top + r0.height / 2, fx0 = fly._x, fy0 = fly._y;
          await anim(330, t => put(fly, fx0 + (bx - fx0) * t, fy0 + (by - fy0) * t, 1.12 - (1.12 - PILE_SCALE) * t, rotOf(id) * t), E.back);
          fly.remove(); el.style.visibility = ''; popCls($('tray'), 'bump'); cfg.save();
        }
      }
      addEventListener('pointermove', mv); addEventListener('pointerup', up); addEventListener('pointercancel', up);
    }

    /* ---------- puzzle finito ---------- */
    async function finale() {
      busy = true;
      await wait(250); drawBoard(); popCls($('boardWrap'), 'done'); SFX.tada();
      const br = $('board').getBoundingClientRect();
      for (let k = 0; k < 4; k++) { burst(br.left + br.width * (k + .5) / 4, br.top + br.height * .4, 40, { v: 10, g: .25, size: 9 }); await wait(160); }
      await wait(500); busy = false;
      cfg.onDone(st().k);
    }

    /* ---------- dalle prove: tutto a posto tranne gli ultimi n ---------- */
    function fill(left = 3) {
      const S = st(), rest = []; for (let i = 0; i < N; i++) if (!S.placed.includes(i)) rest.push(i);
      const keep = rest.slice(-left);
      rest.slice(0, -left).forEach(i => S.placed.push(i));
      S.pile = []; S.spot = {}; keep.forEach(i => { spotFor(i); S.pile.push(i); }); S.order = [];
      cfg.save(); drawBoard(); renderPile(); packUI();
    }

    ($('pzHead') || $('packWrap')).addEventListener('click', openPack);   /* si tocca tutta la fascia */
    addEventListener('resize', fxSize);
    /* lo spazio del puzzle può cambiare senza «resize» (nell'app i bordi sicuri dell'iPhone arrivano dopo l'apertura, la barra si stringe…):
       5/12 sera, l'utente: "sul mio max pro il puzzle è troppo grande, va sotto tutto!" → si rifà a ogni cambio di misura */
    if (window.ResizeObserver) { let rq = 0; new ResizeObserver(() => { if (!rq) rq = requestAnimationFrame(() => { rq = 0; if (!busy) layout(); }); }).observe($('boardBox')); }
    return { layout, render: () => { drawBoard(); renderPile(); packUI(); }, packUI, openPack, flyStar, place, fill, busy: () => busy, cell: () => [CW, CH] };
  }
  /* stato nuovo del puzzle k: ordine dei pezzi nei pacchetti a caso (ma ripetibile) */
  Puzzle.fresh = function (k) {
    let s = 5 + k * 7919; const R = () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
    const order = []; for (let i = 0; i < N; i++) order.push(i);
    for (let i = order.length - 1; i > 0; i--) { const j = Math.floor(R() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
    return { k, n: N, placed: [], pile: [], order, spot: {} };
  };
  Puzzle.N = N; Puzzle.COST = COST; Puzzle.packSize = packSize;
  root.PUZZLE = Puzzle;
})(window);
