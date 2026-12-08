/* Musiche di fondo (6/12/2026). L'utente ha scelto fra 9 musiche composte da Claude: "1c 2a 3c" (le altre 6 in archivio, fuori dal gioco):
   - menu      = 1C «Prato al tramonto»     (Home, schede, Scacchiera)   90 BPM, Sol maggiore
   - gioco     = 2A «Bottega allegra»       (livelli)                   110 BPM, Do maggiore
   - difficile = 3C «Ponte che scricchiola» (livelli difficili)         125 BPM, Do minore
   Strumenti campionati FluidR3 GM (licenza MIT): si possono usare liberamente.

   Giro senza stacchi: ogni brano è un loop chiuso (le code della fine sono già sommate all'inizio). Il file mp3 ha in più 43.776
   campioni della fine prima dell'inizio e altrettanti dell'inizio dopo la fine, così il ritardo dei decodificatori mp3 non conta:
   si suona con Web Audio, loop = true, loopStart = PRE, loopEnd = PRE + durata. Non usare <audio loop>: salterebbe la coda.

   Memoria (iPhone vecchi): si tiene decodificato solo il brano che suona (~50 MB); gli mp3 compressi (2 MB) restano in memoria.
   Uso: MUSICA.want('menu'|'gioco'|'difficile'|null), MUSICA.setOn(bool), MUSICA.hold(bool) (minigioco), MUSICA.state() (prove). */
(function () {
  'use strict';
  const PRE = 43776 / 44100, VOL = 0.5, FADE_IN = 1.2, FADE_OUT = 0.8, VER = '20261206';
  const T = {
    menu: { f: 'musica/menu.mp3', len: 5644800 / 44100 },
    gioco: { f: 'musica/gioco.mp3', len: 5003136 / 44100 },
    difficile: { f: 'musica/difficile.mp3', len: 4741632 / 44100 },
  };
  let ctx = null, on = true, silent = false, held = false, want = null, cur = null, token = 0, lastErr = '';
  const raw = {}, pos = {};
  let dec = null;                                                      /* { name, buf }: l'unico brano decodificato */

  function ac() {
    if (!ctx) {
      if (window.SUONI && SUONI.unlock) ctx = SUONI.unlock();         /* stesso AudioContext dei suoni */
      if (!ctx) { const C = window.AudioContext || window.webkitAudioContext; if (!C) return null; ctx = new C(); }
    }
    if (ctx.state !== 'running' && ctx.state !== 'closed' && !document.hidden) { try { ctx.resume().catch(() => {}); } catch (e) { /* ci riprova al prossimo tocco */ } }
    return ctx;
  }
  const active = () => on && !silent && !held && !document.hidden && !!want;

  async function bytes(name) {
    /* 8/12, l'utente: "non mi parte la musica quando si apre l'app, solo i suoni". Nell'app per iPhone e iPad i file audio arrivano dal gestore
       dei file di Capacitor senza risposta HTTP (WebViewAssetHandler, file multimediali): fetch dà status 0 e ok = false, ma il file c'è tutto.
       Prima qui si fermava («http 0») e la musica non partiva mai; i suoni, fatti dal codice, sì. */
    if (!raw[name]) raw[name] = fetch(T[name].f + '?v=' + VER).then(async r => {
      if (!r.ok && r.status !== 0) throw new Error('http ' + r.status);
      const b = await r.arrayBuffer(); if (!b.byteLength) throw new Error('file vuoto'); return b;
    });
    try { return await raw[name]; } catch (e) { delete raw[name]; throw e; }
  }
  async function buffer(name) {
    if (dec && dec.name === name) return dec.buf;
    const c = ac(), data = (await bytes(name)).slice(0);              /* decodeAudioData consuma l'ArrayBuffer: si passa una copia */
    const buf = await new Promise((ok, ko) => { const p = c.decodeAudioData(data, ok, ko); if (p && p.then) p.then(ok, ko); });
    dec = { name, buf };
    return buf;
  }
  function stopCur(fade) {
    const m = cur; if (!m) return; cur = null;
    pos[m.name] = ((ctx.currentTime - m.t0) % T[m.name].len + T[m.name].len) % T[m.name].len;
    try {
      m.g.gain.cancelScheduledValues(ctx.currentTime);
      m.g.gain.setValueAtTime(m.g.gain.value, ctx.currentTime);
      m.g.gain.linearRampToValueAtTime(0.0001, ctx.currentTime + fade);
      m.src.stop(ctx.currentTime + fade + 0.05);
    } catch (e) { /* già fermo */ }
    setTimeout(() => { try { m.src.disconnect(); m.g.disconnect(); } catch (e) {} }, (fade + 0.2) * 1000);
  }
  async function sync() {
    const my = ++token;
    if (!active()) { if (ctx) stopCur(document.hidden ? 0.05 : FADE_OUT); return; }
    if (cur && cur.name === want) return;
    const name = want, c = ac(); if (!c) return;
    let buf;
    try { buf = await buffer(name); } catch (e) { lastErr = String(e && e.message || e); return; }
    if (my !== token || !active() || want !== name || (cur && cur.name === name)) return;
    stopCur(FADE_OUT);
    const g = c.createGain(), src = c.createBufferSource();
    src.buffer = buf; src.loop = true; src.loopStart = PRE; src.loopEnd = PRE + T[name].len;
    src.connect(g); g.connect(c.destination);
    const p = pos[name] || 0, t = c.currentTime;
    g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(VOL, t + FADE_IN);
    src.start(t, PRE + p);
    cur = { name, src, g, t0: t - p };
  }

  /* 8/12: se i suoni rifanno l'AudioContext (iPhone fermo dopo essere uscito dall'app), la musica riparte su quello nuovo, da dove era */
  if (window.SUONI && SUONI.onNewCtx) SUONI.onNewCtx(c => {
    if (cur) { const m = cur; try { pos[m.name] = ((ctx.currentTime - m.t0) % T[m.name].len + T[m.name].len) % T[m.name].len; } catch (e) {} }
    ctx = c; cur = null; dec = null; token++; sync();
  });
  /* l'audio si sblocca col primo tocco (iPhone: serve un tocco vero, non basta il pointerdown) */
  const kick = () => { if (on && !silent && want) { const c = ac(); if (c && c.state === 'running' && !cur) sync(); } };
  ['pointerdown', 'pointerup', 'touchend', 'click', 'keydown'].forEach(ev => document.addEventListener(ev, kick, { capture: true, passive: true }));
  document.addEventListener('visibilitychange', () => { if (!document.hidden && ctx) { try { ctx.resume(); } catch (e) {} } sync(); });

  window.MUSICA = {
    want(name) { want = T[name] ? name : null; sync(); },
    setOn(v) { on = !!v; sync(); },
    hold(v) { held = !!v; sync(); },
    silent(v) { silent = !!v; sync(); },                               /* prove automatiche veloci: niente audio */
    state: () => ({ want, on, held, playing: cur ? cur.name : null, ctx: ctx ? ctx.state : null, decoded: dec ? dec.name : null, err: lastErr,
      pos: cur ? ((ctx.currentTime - cur.t0) % T[cur.name].len) : null }),
    tracks: T, PRE,
  };
})();
