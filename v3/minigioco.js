/* V3 — minigioco «Taglia la frutta» (3/12/2026), preso dal gioco v2 (stesse regole e stessi disegni dell'utente) e reso a sé.
   L'utente: il minigioco dà "cariche per la Serra"; "il punteggio del minigioco si divide per dieci (52 frutte diventano 5 energie)".
   Regole (dalla v2): 30 secondi; si taglia strisciando (il solo tocco non taglia); +1 per frutto; k frutti di fila, a meno di 0,3 s
   l'uno dall'altro, valgono 2k − 1; la vespa (passa di traverso) toglie 5, le cesoie (lanciate come i frutti) tolgono 2; sempre più difficile.
   Uso: MINIGIOCO.open({ free, wait, price, onPay() → true se pagato, onPlay(pagato), onTake(cariche, punti), snd(ev, p), music(on, dur) }) */
(function (root) {
  'use strict';
  const D = '../v2/art/mondo1/minigioco/', CESOIE = '../v2/art/ui/cesoie.webp';
  const COMBO_MS = 300, TIME = 30, FRUIT = 1, WASP = 5, SHEARS = 2, DIV = 10;
  const css = `
  #mg { position: fixed; inset: 0; z-index: 90; display: none; background: #cfeaf5 url("${D}sfondo.webp") center / cover no-repeat; touch-action: none; user-select: none; -webkit-user-select: none; }
  #mg.on { display: block; }
  #mgCv { position: absolute; inset: 0; width: 100%; height: 100%; }
  #mgTitle { position: absolute; top: calc(env(safe-area-inset-top) + 56px); left: 8px; right: 8px; text-align: center; font-size: clamp(24px, 7.6vw, 40px); font-weight: 900; line-height: 1.05;
    color: #fff; text-shadow: 0 2px 0 rgba(40,60,20,.28), 0 0 16px rgba(20,40,10,.35); pointer-events: none; }
  #mgFlash { position: absolute; inset: 0; background: #e0221a; opacity: 0; pointer-events: none; z-index: 1; }
  .mgTop { position: absolute; top: calc(env(safe-area-inset-top) + 10px); left: 10px; right: 10px; display: flex; justify-content: space-between; align-items: center; gap: 8px; z-index: 2; pointer-events: none; }
  .mgTop span, .mgTop b { background: rgba(255,255,255,.92); border-radius: 999px; padding: 4px 14px; font-size: 20px; font-weight: 900; box-shadow: 0 1px 4px rgba(0,0,0,.15); }
  #mgX { pointer-events: auto; width: 42px; height: 42px; border-radius: 50%; border: 3px solid #fff; font-size: 0; color: transparent;   /* 7/12 notte: X più visibile, come nelle altre schermate */
    background: var(--xIc, none) center / 68% no-repeat, radial-gradient(circle at 40% 30%, #ff6f5e, #d11f12); box-shadow: 0 3px 0 rgba(70,0,0,.45), 0 0 0 1.5px rgba(120,15,0,.6); }
  .mgCard { position: absolute; inset: 0; display: none; place-items: center; z-index: 3; background: rgba(30,20,10,.35); }
  .mgCard.on { display: grid; }
  .mgCard .box { background: #fffdf7; border-radius: 24px; padding: 18px 22px 16px; text-align: center; width: min(86vw, 330px); }
  .mgCard h3 { margin: 2px 0 6px; font-size: 22px; } .mgCard .sub { color: #7a6a5c; font-size: 15px; margin: 6px 0; } .mgCard .gift { margin: 8px 0; font-weight: 900; font-size: 26px; display: flex; align-items: center; justify-content: center; gap: 6px; }
  .mgCard .gift img { width: 34px; height: 34px; }
  .mgCard .btn { display: block; width: 100%; margin-top: 8px; padding: 13px; border: 0; border-radius: 16px; font: inherit; font-size: 19px; font-weight: 900; background: #e9e3d8; box-shadow: 0 4px 0 #c8bfae; }
  .mgCard .btn.go { background: #3f9b2c; color: #fff; box-shadow: 0 4px 0 #2a6b1d; }
  .mgCard img.bigImg { width: 96px; height: 96px; display: block; margin: -6px auto 0; } .mgCard img.inl { width: 26px; height: 26px; vertical-align: -7px; }`;
  let ready = false;
  function setup() {
    if (ready) return; ready = true;
    const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
    const d = document.createElement('div'); d.id = 'mg';
    d.innerHTML = T('<div id="mgTitle">Taglia la frutta</div><canvas id="mgCv"></canvas><div id="mgFlash"></div><div class="mgTop"><span id="mgTime">0:30</span><b id="mgCount">0</b><button id="mgX" aria-label="Chiudi">✕</button></div><div class="mgCard" id="mgCard"></div>');
    document.body.appendChild(d);
    const cv = $('mgCv');
    cv.addEventListener('pointerdown', ev => { if (!mg) return; comboEnd(); mg.down = true; mg.trail.push({ x: ev.clientX, y: ev.clientY, t: performance.now(), te: ev.timeStamp || performance.now() }); try { cv.setPointerCapture(ev.pointerId); } catch (e) { /* vecchi browser */ } });
    cv.addEventListener('pointermove', ev => { if (mg && mg.down) point(ev); });
    ['pointerup', 'pointercancel'].forEach(e => cv.addEventListener(e, () => { comboEnd(); if (mg) mg.down = false; }));
    $('mgX').addEventListener('click', () => { if (mg) { mg.over = true; mg.endAt = -1e9; mg.obj = []; } else if (!prize) close(); });
    $('mgCard').addEventListener('click', ev => { const b = ev.target.closest('[data-mg]'); if (!b) return; const a = b.dataset.mg;
      if (a === 'play') start(false); else if (a === 'pay') { if (O.onPay && O.onPay()) start(true); } else if (a === 'close') close(); else if (a === 'take') take(); });
    addEventListener('resize', () => { if ($('mg').classList.contains('on')) size(); });
  }
  const $ = id => document.getElementById(id);
  const img = u => { const im = new Image(); im.src = u; if (im.decode) im.decode().catch(() => {}); return im; };
  const ok = im => im && im.complete && im.naturalWidth > 0;
  const mmss = s => Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0');
  let IM = null;
  const COLS = ['#ffb07c', '#ff5a4e', '#c8e66a', '#ffa53a', '#ffe55a', '#d8203a', '#8bc34a', '#ff4d6d'];
  let O = {}, mg = null, prize = 0, score = 0, W = 0, H = 0, ctx = null, dur = TIME;
  /* 7/12 sera: nelle sfide fra amici la frutta arriva uguale per tutti e due (numeri a caso dal seme della sfida) */
  let R = Math.random;
  const rngOf = seed => { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; };
  function size() { const cv = $('mgCv'), d = Math.min(2, devicePixelRatio || 1); W = innerWidth; H = innerHeight; cv.width = Math.round(W * d); cv.height = Math.round(H * d); ctx = cv.getContext('2d'); ctx.setTransform(d, 0, 0, d, 0, 0); }
  function card(html) { const c = $('mgCard'); c.innerHTML = html ? `<div class="box">${html}</div>` : ''; c.classList.toggle('on', !!html); }
  const snd = (e, p) => { if (O.snd) O.snd(e, p); };

  function open(opts) {
    setup(); O = opts || {}; dur = O.dur || TIME;
    if (!IM) IM = { whole: [...Array(8).keys()].map(k => img(`${D}frutto${k + 1}.webp`)), half: [...Array(8).keys()].map(k => img(`${D}meta${k + 1}.webp`)), wasp: img(`${D}vespa.webp`), shears: img(CESOIE) };
    $('mg').classList.add('on'); size(); ctx.clearRect(0, 0, W, H);
    $('mgTime').textContent = mmss(dur); $('mgCount').textContent = '0';
    card(tl`<img class="bigImg" src="${D}frutto1.webp" alt=""><h3>Taglia la frutta</h3>
      <div class="rules"><span><img src="${D}frutto2.webp" alt="">+1</span><span><img src="${D}vespa.webp" alt="">−${WASP}</span><span><img src="${CESOIE}" alt="">−${SHEARS}</span></div>
      <p class="sub"><b>10 punti = 1 <img class="inl" src="../v2/art/ui/fulmine.webp" alt=""></b></p>` +
      (O.sfida ? `<p class="sub"><b>${T('Sfida: stessa frutta per tutti e due')}</b></p>` + T('<button class="btn go" data-mg="play">VIA!</button>') : O.free ? T('<button class="btn go" data-mg="play">GRATIS</button>') : `<p class="sub"><b>⏱ ${O.wait || ''}</b></p>` +
        (O.price ? tl`<button class="btn pay" data-mg="pay">Gioca · ${O.price} <img class="inl" src="../v2/art/ui/moneta.webp" alt=""></button>` : '')) +
      T('<button class="btn" data-mg="close">Esci</button>'));   /* 3/12, l'utente: "qui metti Esci invece della X" */
  }
  function close() { mg = null; if (O.music) O.music(false); card(''); $('mg').classList.remove('on'); if (O.onClose) O.onClose(); }
  function start(paid) {
    if (mg) return; if (O.onPlay) O.onPlay(!!paid); card('');   /* paid: rigiocato subito con le monete (il giro gratis resta dov'era) */
    const t = performance.now(); R = O.seed ? rngOf(O.seed) : Math.random;
    mg = { t0: t, last: t, obj: [], bits: [], trail: [], n: 0, cut: 0, stroke: 0, lastCut: 0, spawnAt: .3, over: false, endAt: 0, down: false };
    if (O.music) O.music(true, dur);
    requestAnimationFrame(loop);
  }
  const G = () => H * .62;
  function diff(el) { const d = Math.max(0, Math.min(1, el / dur)), e = d * d;
    return { gap: .95 - .7 * e, k: 1 + Math.round(3 * e), wasp: el < 3 ? 0 : .1 + .6 * e, shears: el < 5 ? 0 : .08 + .5 * e, g: 1 + 1.1 * e, size: 1 - .3 * e, fly: 1 + 1.5 * e }; }
  function spawn(el) {
    const Df = diff(el), base = Math.max(36, Math.min(64, Math.min(W, H) * .1)) * Df.size;
    const launch = o => { const g = G() * Df.g, x0 = W * (.15 + .7 * R()), h = H * (.45 + .25 * R());
      const vy = -Math.sqrt(2 * g * h), tf = 2 * -vy / g, x1 = W * (.2 + .6 * R());
      mg.obj.push(Object.assign({ x: x0, y: H + base, vx: (x1 - x0) / tf, vy, g, r: base, rot: 0, vr: (R() - .5) * 2, f: Math.floor(R() * 8) }, o)); };
    const k = 1 + Math.floor(R() * Df.k);
    for (let q = 0; q < k; q++) launch({});
    if (R() < Df.shears) launch({ shears: true, r: base * .9, vr: (R() < .5 ? -1 : 1) * (5 + 4 * R()) });
    if (R() < Df.wasp) { const r = base * .9, sd = R() < .5 ? -1 : 1, y0 = H * (.25 + .4 * R());
      mg.obj.push({ wasp: true, x: sd < 0 ? -r : W + r, y: y0, y0, vx: -sd * W / (4 + R() * 1.5) * Df.fly, vy: 0, t: 0, amp: H * (.035 + .025 * R()), w: (3 + R() * 1.5) * Math.sqrt(Df.fly), r, rot: 0, vr: 0, f: 0 }); }
  }
  function ouch(o, n) {
    mg.n = Math.max(0, mg.n - n);
    mg.bits.push({ txt: `−${n}`, col: '#d8203a', x: o.x, y: o.y - o.r * .3, vy: -50, life: 1.3, big: true });
    try { $('mg').animate([{ transform: 'translate(0,0)' }, { transform: 'translate(-14px,4px)' }, { transform: 'translate(12px,-4px)' }, { transform: 'translate(-9px,3px)' }, { transform: 'translate(0,0)' }], { duration: 420 });
      $('mgFlash').animate([{ opacity: .5 }, { opacity: 0 }], { duration: 480, easing: 'ease-out' }); } catch (e) { /* senza animazioni */ }
    if (navigator.vibrate) try { navigator.vibrate([90, 50, 120]); } catch (e) { /* niente vibrazione */ }
  }
  function cut(o, ang, at) {
    mg.obj.splice(mg.obj.indexOf(o), 1);
    if (o.wasp) { ouch(o, WASP); snd('vespa'); }
    else if (o.shears) { ouch(o, SHEARS); snd('cesoie'); }
    else {
      const tc = at === undefined ? performance.now() : at; if (mg.stroke && tc - mg.lastCut > COMBO_MS) comboEnd();
      mg.lastCut = tc; mg.lastP = { x: o.x, y: o.y }; mg.n += FRUIT; mg.cut++; snd('taglio'); mg.stroke++;
      mg.bits.push({ txt: `+${FRUIT}`, col: '#2e7d1f', x: o.x, y: o.y - o.r, vy: -70, life: .8 });
      const nx = -Math.sin(ang), ny = Math.cos(ang);
      [1, -1].forEach(sd => mg.bits.push({ half: sd, ang, f: o.f, r: o.r, x: o.x, y: o.y, vx: o.vx * .4 + nx * sd * 90, vy: Math.min(o.vy, 0) * .3 - 80 + ny * sd * 90, rot: o.rot, vr: sd * 3, life: 1.4 }));
      for (let q = 0; q < 9; q++) { const a = Math.random() * Math.PI * 2, v = 80 + Math.random() * 180; mg.bits.push({ drop: COLS[o.f], x: o.x, y: o.y, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 60, s: 3 + Math.random() * 4, life: .7 }); }
    }
    $('mgCount').textContent = mg.n;
  }
  function comboEnd() {
    if (mg && mg.stroke >= 2) { const k = mg.stroke; snd('combo', { k }); const t = mg.trail[mg.trail.length - 1] || mg.lastP || { x: W / 2, y: H / 2 };
      mg.n += k - 1; mg.bits.push({ txt: tl`Combo ×${k}! +${2 * k - 1}`, col: '#2e7d1f', x: Math.min(W - 110, Math.max(110, t.x)), y: t.y, vy: -50, life: 1.3, big: true }); $('mgCount').textContent = mg.n; }
    if (mg) mg.stroke = 0;
  }
  function point(ev) {
    const x = ev.clientX, y = ev.clientY, te = ev.timeStamp || performance.now(), p = mg.trail[mg.trail.length - 1]; mg.trail.push({ x, y, t: performance.now(), te });
    if (!p) return;
    const dx = x - p.x, dy = y - p.y, L2 = dx * dx + dy * dy; if (L2 < 1) return; const ang = Math.atan2(dy, dx), t0 = p.te || te;
    const hit = [];
    mg.obj.forEach(o => { const u = Math.max(0, Math.min(1, ((o.x - p.x) * dx + (o.y - p.y) * dy) / L2)), qx = p.x + u * dx - o.x, qy = p.y + u * dy - o.y; if (qx * qx + qy * qy <= o.r * o.r * 1.21) hit.push([u, o]); });
    hit.sort((a, b) => a[0] - b[0]).forEach(([u, o]) => cut(o, ang, t0 + u * (te - t0)));
  }
  function draw(c, o, r) {
    const im = o.shears ? IM.shears : o.wasp ? IM.wasp : IM.whole[o.f];
    if (o.wasp && o.vx * -1 < 0) c.scale(-1, 1);
    if (ok(im)) { const z = r * 2.3; c.drawImage(im, -z / 2, -z / 2, z, z); return; }
    c.font = `${Math.round(r * 2)}px sans-serif`; c.textAlign = 'center'; c.textBaseline = 'middle'; c.fillText(o.shears ? '✂️' : o.wasp ? '🐝' : '🍑', 0, r * .08);
  }
  function loop(ts) {
    if (!mg) return;
    const dt = Math.min(.05, (ts - mg.last) / 1000), el = (ts - mg.t0) / 1000; mg.last = ts;
    const left = Math.max(0, dur - el); $('mgTime').textContent = mmss(Math.ceil(left));
    if (!mg.over && left <= 0) { mg.over = true; mg.endAt = ts; }
    if (!mg.over && el >= mg.spawnAt) { spawn(el); mg.spawnAt = el + diff(el).gap * (.85 + .3 * R()); }
    const g = G();
    mg.obj.forEach(o => {
      if (o.wasp) { o.t += dt; o.x += o.vx * dt; o.y = o.y0 + o.amp * Math.sin(o.t * o.w); o.rot = .14 * Math.sin(o.t * o.w * 1.3); return; }
      o.vy += (o.g || g) * dt; o.x += o.vx * dt; o.y += o.vy * dt; o.rot += o.vr * dt; });
    mg.obj = mg.obj.filter(o => o.wasp ? !((o.vx < 0 && o.x < -o.r * 2) || (o.vx > 0 && o.x > W + o.r * 2)) : !(o.vy > 0 && o.y > H + o.r * 1.5));
    mg.bits.forEach(b => { b.life -= dt; if (b.txt) b.y += b.vy * dt; else { b.vy += g * (b.drop ? .6 : 1) * dt; b.x += b.vx * dt; b.y += b.vy * dt; if (b.vr) b.rot += b.vr * dt; } });
    mg.bits = mg.bits.filter(b => b.life > 0 && b.y < H + 80);
    const c = ctx; c.clearRect(0, 0, W, H);
    mg.bits.forEach(b => { if (!b.drop) return; c.globalAlpha = Math.min(1, b.life * 2); c.fillStyle = b.drop; c.beginPath(); c.arc(b.x, b.y, b.s, 0, Math.PI * 2); c.fill(); }); c.globalAlpha = 1;
    mg.obj.forEach(o => { c.save(); c.translate(o.x, o.y); c.rotate(o.rot); draw(c, o, o.r * (o.wasp ? .85 : 1)); c.restore(); });
    mg.bits.forEach(b => { if (!b.half) return; c.save(); c.globalAlpha = Math.min(1, b.life); c.translate(b.x, b.y); c.rotate(b.rot);
      const hi = IM.half[b.f]; if (ok(hi)) { const z = b.r * 2.2; if (b.half < 0) c.scale(-1, 1); c.drawImage(hi, -z / 2, -z / 2, z, z); } c.restore(); });
    const tr = mg.trail.filter(p => ts - p.t < 140); mg.trail = tr;
    if (tr.length > 1) { c.lineCap = 'round'; c.lineJoin = 'round';
      for (let q = 1; q < tr.length; q++) { c.strokeStyle = `rgba(255,255,255,${q / tr.length})`; c.lineWidth = 2 + 8 * q / tr.length; c.beginPath(); c.moveTo(tr[q - 1].x, tr[q - 1].y); c.lineTo(tr[q].x, tr[q].y); c.stroke(); } }
    mg.bits.forEach(b => { if (!b.txt) return; c.globalAlpha = Math.min(1, b.life * 2); c.font = `900 ${b.big ? 32 : 24}px system-ui, sans-serif`; c.textAlign = 'center'; c.lineWidth = 5; c.strokeStyle = '#fff'; c.strokeText(b.txt, b.x, b.y); c.fillStyle = b.col; c.fillText(b.txt, b.x, b.y); }); c.globalAlpha = 1;
    if (mg.stroke && performance.now() - mg.lastCut > COMBO_MS + 60) comboEnd();
    if (mg.over && (!mg.obj.length || ts - mg.endAt > 1600)) return finish();
    requestAnimationFrame(loop);
  }
  function finish() {
    if (!mg) return; comboEnd(); if (O.music) O.music(false); snd('fine');
    const n = mg.n, cuts = mg.cut; mg = null; score = n; prize = O.sfida ? 0 : Math.floor(n / DIV);
    card(tl`<img class="bigImg" src="${D}${n ? 'cesto' : 'frutto1'}.webp" alt=""><h3>${n === 1 ? T('1 punto') : tl`${n} punti`}</h3>
      ${O.sfida ? '' : `<div class="gift">+${prize} <img src="../v2/art/ui/fulmine.webp" alt=""></div>`}` +
      `<button class="btn go" data-mg="take">${prize ? T('Prendi') : 'OK'}</button>`);
  }
  function take() { const n = prize, s = score; prize = 0; close(); if (O.onTake) O.onTake(n, s); }

  /* per le prove: fine subito con un punteggio dato */
  const test = { score: n => { if (!mg) return; mg.n = n; mg.cut = n; mg.over = true; mg.endAt = -1e9; mg.obj = []; }, playing: () => !!mg, prize: () => prize };
  root.MINIGIOCO = { open, close, test, DIV };
})(window);
