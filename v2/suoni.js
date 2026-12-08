/* Suoni del gioco, generati dal codice con Web Audio (niente file audio). 30/11, l'utente: "i suoni riesci a farli te da codice?
   proponimeli e poi li scelgo". Per ogni momento del gioco 3 versioni (A, B, C): si ascoltano in v2/suoni.html.
   Uso: SUONI.play('merge', 'B', { g: 5 }); SUONI.volume(0.7); */
(() => {
  let ctx = null, master = null, vol = 0.7, noiseBuf = null, stuckAt = 0;
  const onNew = [];                                                    /* chi usa lo stesso AudioContext (la musica): avvisati quando cambia */
  function make() {
    const C = window.AudioContext || window.webkitAudioContext; if (!C) return null;
    const c = ctx = new C(); master = c.createGain(); master.gain.value = vol; master.connect(c.destination);
    /* 8/12, l'utente: "a volte quando cambio schermata, spariscono anche i suoni": sull'iPhone l'audio si può fermare da solo (interrupted:
       una notifica, una chiamata, un'altra app). Appena succede si riprova a ripartire, e di nuovo a ogni suono e a ogni tocco. */
    c.onstatechange = () => {
      if (c !== ctx) return;
      if (c.state === 'running') { stuckAt = 0; return; }
      if ((c.state === 'suspended' || c.state === 'interrupted') && !document.hidden) setTimeout(() => { if (c === ctx) wake(); }, 300);
    };
    noiseBuf = c.createBuffer(1, c.sampleRate * 2, c.sampleRate);
    const d = noiseBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    return c;
  }
  function wake() {                                                    /* prova a far ripartire l'audio fermo */
    if (!ctx || ctx.state === 'running' || ctx.state === 'closed' || document.hidden) return;
    if (!stuckAt) stuckAt = Date.now();
    try { ctx.resume().then(() => { if (ctx && ctx.state === 'running') stuckAt = 0; }).catch(() => {}); } catch (e) { /* ci riprova al prossimo tocco */ }
  }
  /* 8/12, l'utente: "musica e suono funzionano solo se apro l'app, appena non è in primo piano si ferma e non riparte" e "il suono si ferma
     ancora e non riparte mai più se cambio schermata". Sull'iPhone, tornando all'app, l'audio può restare fermo (interrupted o suspended) e
     resume() non lo fa più ripartire. Al primo tocco, se è fermo da più di mezzo secondo, se ne fa uno nuovo: creato dentro un tocco, iOS lo
     fa partire. Chi lo usa (la musica) viene avvisato e riparte su quello nuovo. */
  function revive() {
    if (!ctx || ctx.state === 'running' || document.hidden) return;
    if (ctx.state !== 'closed' && !(stuckAt && Date.now() - stuckAt > 500)) { wake(); return; }
    const old = ctx; ctx = null; master = null; stuckAt = 0;
    try { old.onstatechange = null; old.close().catch(() => {}); } catch (e) { /* già chiuso */ }
    const c = make(); if (!c) return;
    if (c.state !== 'running') { try { c.resume().catch(() => {}); } catch (e) {} }
    onNew.forEach(f => { try { f(c); } catch (e) { /* niente */ } });
  }
  ['touchend', 'pointerup', 'click', 'keydown'].forEach(ev => document.addEventListener(ev, revive, { capture: true, passive: true }));
  document.addEventListener('visibilitychange', () => { if (!document.hidden) wake(); });
  window.addEventListener('pageshow', () => wake());
  function ac() {
    if (!ctx && !make()) return null;
    if (ctx.state === 'suspended' || ctx.state === 'interrupted') wake();   /* interrupted: iPhone dopo una chiamata o un'altra app */
    return ctx;
  }
  function env(g, t0, a, d, v) { g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(v, t0 + a); g.gain.exponentialRampToValueAtTime(0.0001, t0 + a + d); }
  /* nota con l'inviluppo: f → f2 in a + d secondi; vib = vibrato (Hz); lp = filtro passa-basso */
  function tone({ f = 440, f2, type = 'sine', at = 0, a = 0.005, d = 0.15, v = 0.3, vib = 0, lp, out }) {
    const c = ac(); if (!c) return;
    const t0 = c.currentTime + at, o = c.createOscillator(), g = c.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t0); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t0 + a + d);
    if (vib) { const l = c.createOscillator(), lg = c.createGain(); l.frequency.value = vib; lg.gain.value = f * 0.04; l.connect(lg); lg.connect(o.frequency); l.start(t0); l.stop(t0 + a + d + 0.05); }
    o.connect(g); const dst = out; out = g;
    if (lp) { const fl = c.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.value = lp; g.connect(fl); out = fl; }
    out.connect(dst || master); env(g, t0, a, d, v); o.start(t0); o.stop(t0 + a + d + 0.05);
  }
  /* rumore filtrato (fruscii, schiocchi, soffi) */
  function noise({ at = 0, a = 0.005, d = 0.15, v = 0.3, type = 'bandpass', f = 2000, f2, q = 1, out }) {
    const c = ac(); if (!c) return;
    const t0 = c.currentTime + at, s = c.createBufferSource(), fl = c.createBiquadFilter(), g = c.createGain();
    s.buffer = noiseBuf; fl.type = type; fl.frequency.setValueAtTime(f, t0); if (f2) fl.frequency.exponentialRampToValueAtTime(f2, t0 + a + d); fl.Q.value = q;
    s.connect(fl); fl.connect(g); g.connect(out || master); env(g, t0, a, d, v); s.start(t0, Math.random() * 0.8); s.stop(t0 + a + d + 0.05);
  }
  const N = n => 440 * Math.pow(2, (n - 69) / 12);                     /* nota MIDI → Hz (60 = Do centrale) */
  const arp = (notes, step, o, at0 = 0) => notes.forEach((n, k) => tone(Object.assign({}, o, { f: N(n), at: at0 + k * step })));
  const rr = (a, b) => a + Math.random() * (b - a);                    /* un numero a caso fra a e b */

  const S = {
    spawn: {
      A: () => tone({ f: 620, f2: 940, d: 0.07, v: 0.25 }),
      B: () => { tone({ f: 260, f2: 720, d: 0.09, v: 0.3 }); noise({ f: 3000, d: 0.03, v: 0.05 }); },
      C: () => { tone({ f: 900, type: 'triangle', d: 0.04, v: 0.25 }); noise({ f: 2200, q: 3, d: 0.03, v: 0.12 }); }
    },
    merge: {                                                          /* g = gradino del pezzo nuovo: più alto, più acuto */
      A: ({ g = 3 }) => { const f = N(57 + g * 2); tone({ f: f * 0.6, f2: f * 1.2, d: 0.14, v: 0.35 }); tone({ f: f * 2, at: 0.03, d: 0.12, v: 0.08 }); },
      B: ({ g = 3 }) => { const n = 64 + g; arp([n, n + 7], 0.06, { type: 'triangle', d: 0.22, v: 0.22 }); },
      C: ({ g = 3 }) => { noise({ f: 1800, q: 0.8, d: 0.06, v: 0.18 }); tone({ f: N(72 + g), f2: N(79 + g), type: 'triangle', at: 0.02, d: 0.16, v: 0.16 }); }
    },
    nuovo: {
      A: () => arp([72, 76, 79, 84], 0.09, { type: 'triangle', d: 0.25, v: 0.2 }),
      B: () => [84, 88, 91].forEach((n, k) => tone({ f: N(n), at: k * 0.12, d: 0.9, v: 0.14 })),
      C: () => { tone({ f: N(67), type: 'sawtooth', d: 0.12, v: 0.12, lp: 1800 }); [72, 76, 79].forEach(n => tone({ f: N(n), type: 'sawtooth', at: 0.14, a: 0.02, d: 0.5, v: 0.08, lp: 2200 })); }
    },
    cespuglio: {
      A: () => { for (let k = 0; k < 5; k++) noise({ at: k * 0.05, f: 2500 + k * 300, q: 2, d: 0.09, v: 0.12 }); },
      B: () => { noise({ type: 'lowpass', f: 1400, d: 0.12, v: 0.3 }); noise({ type: 'lowpass', f: 900, at: 0.1, d: 0.18, v: 0.25 }); },
      C: () => noise({ type: 'highpass', f: 800, f2: 5000, a: 0.05, d: 0.35, v: 0.18 })
    },
    missione: {
      A: () => arp([76, 79, 84], 0.12, { d: 0.5, v: 0.16 }),
      B: () => arp([72, 74, 76, 79, 81, 84, 86, 88], 0.045, { type: 'triangle', d: 0.2, v: 0.12 }),
      C: () => [60, 64, 67, 72].forEach(n => tone({ f: N(n), a: 0.15, d: 0.9, v: 0.08 }))
    },
    tabellone: {
      A: () => noise({ type: 'lowpass', f: 300, f2: 4000, a: 0.25, d: 0.35, v: 0.25, q: 2 }),
      B: () => { tone({ f: 200, f2: 800, a: 0.2, d: 0.25, v: 0.12 }); noise({ f: 600, f2: 3000, a: 0.2, d: 0.25, v: 0.12 }); },
      C: () => { noise({ f: 3000, f2: 500, a: 0.05, d: 0.25, v: 0.18 }); noise({ f: 500, f2: 3000, at: 0.35, a: 0.05, d: 0.25, v: 0.18 }); }
    },
    monete: {
      A: () => { tone({ f: N(83), type: 'square', d: 0.06, v: 0.08 }); tone({ f: N(88), type: 'square', at: 0.07, d: 0.3, v: 0.08 }); },
      B: () => { for (let k = 0; k < 3; k++) tone({ f: 2000 + Math.random() * 1500, at: k * 0.06, d: 0.12, v: 0.1 }); },
      C: () => { noise({ type: 'highpass', f: 5000, d: 0.08, v: 0.12 }); tone({ f: N(86), type: 'triangle', at: 0.03, d: 0.2, v: 0.14 }); tone({ f: N(91), type: 'triangle', at: 0.1, d: 0.3, v: 0.12 }); }
    },
    potere: {
      A: () => tone({ f: 400, f2: 1600, a: 0.02, d: 0.35, v: 0.18, vib: 12 }),
      B: () => arp([96, 91, 88, 84, 79], 0.05, { type: 'triangle', d: 0.25, v: 0.1 }),
      C: () => { tone({ f: 140, f2: 60, d: 0.3, v: 0.4 }); noise({ type: 'lowpass', f: 600, d: 0.25, v: 0.2 }); }
    },
    errore: {
      A: () => tone({ f: 170, f2: 120, type: 'square', d: 0.14, v: 0.1, lp: 900 }),
      B: () => { tone({ f: 220, type: 'triangle', d: 0.08, v: 0.2 }); tone({ f: 180, type: 'triangle', at: 0.12, d: 0.12, v: 0.2 }); },
      C: () => { tone({ f: 95, f2: 55, d: 0.2, v: 0.5 }); noise({ type: 'lowpass', f: 400, d: 0.12, v: 0.25 }); }
    },
    compost: {
      A: () => { tone({ f: 220, f2: 120, d: 0.12, v: 0.3 }); tone({ f: 200, f2: 100, at: 0.13, d: 0.14, v: 0.3 }); },
      B: () => noise({ type: 'lowpass', f: 700, f2: 200, a: 0.02, d: 0.3, v: 0.3 }),
      C: () => { tone({ f: 300, f2: 150, d: 0.1, v: 0.25 }); noise({ f: 500, q: 3, at: 0.05, d: 0.2, v: 0.2 }); }
    },
    taglio: {
      A: () => { noise({ f: 1500, f2: 6000, q: 1.5, d: 0.11, v: 0.22 }); noise({ type: 'lowpass', f: 900, at: 0.08, d: 0.09, v: 0.25 }); },
      B: () => { noise({ type: 'highpass', f: 3000, d: 0.1, v: 0.25 }); tone({ f: 700, f2: 500, type: 'triangle', at: 0.04, d: 0.08, v: 0.12 }); },
      C: () => { noise({ f: 2000, f2: 5000, d: 0.1, v: 0.2 }); tone({ f: 220, f2: 120, at: 0.06, d: 0.12, v: 0.3, vib: 30 }); }
    },
    combo: {                                                          /* k = frutti tagliati insieme */
      A: ({ k = 2 }) => arp([...Array(Math.min(k, 6)).keys()].map(j => 74 + j * 3), 0.05, { type: 'triangle', d: 0.2, v: 0.15 }),
      B: ({ k = 2 }) => [79, 83, 86].forEach(n => tone({ f: N(n + k), d: 0.6, v: 0.1 })),
      C: ({ k = 2 }) => { noise({ f: 800, f2: 3000, a: 0.08, d: 0.15, v: 0.15 }); tone({ f: N(84 + k), at: 0.15, d: 0.4, v: 0.16 }); }
    },
    vespa: {
      A: () => { tone({ f: 180, type: 'sawtooth', d: 0.4, v: 0.12, vib: 28, lp: 1200 }); tone({ f: 120, f2: 90, type: 'square', at: 0.3, d: 0.2, v: 0.1, lp: 700 }); },
      B: () => tone({ f: 150, f2: 320, type: 'sawtooth', a: 0.05, d: 0.45, v: 0.12, vib: 35, lp: 1500 }),
      C: () => { tone({ f: 200, type: 'sawtooth', d: 0.25, v: 0.1, vib: 30, lp: 1200 }); arp([62, 61, 60, 55], 0.14, { type: 'triangle', d: 0.18, v: 0.14 }, 0.25); }
    },
    cesoie: {
      A: () => { tone({ f: 1800, type: 'triangle', d: 0.25, v: 0.12 }); tone({ f: 2730, d: 0.2, v: 0.08 }); tone({ f: 4100, d: 0.12, v: 0.05 }); },
      B: () => { noise({ type: 'highpass', f: 4000, d: 0.03, v: 0.3 }); noise({ type: 'highpass', f: 4500, at: 0.09, d: 0.03, v: 0.3 }); },
      C: () => { tone({ f: 1500, f2: 1400, type: 'triangle', d: 0.2, v: 0.12 }); tone({ f: 150, f2: 100, type: 'square', at: 0.12, d: 0.15, v: 0.1, lp: 700 }); }
    },
    fine: {
      A: () => { arp([67, 72, 76, 79], 0.1, { type: 'triangle', d: 0.2, v: 0.15 }); [72, 76, 79, 84].forEach(n => tone({ f: N(n), at: 0.42, a: 0.02, d: 0.8, v: 0.07 })); },
      B: () => arp([84, 79, 76, 72, 76, 79, 84, 88], 0.07, { d: 0.25, v: 0.12 }),
      C: () => { tone({ f: N(72), type: 'sawtooth', d: 0.15, v: 0.1, lp: 2000 }); tone({ f: N(72), type: 'sawtooth', at: 0.17, d: 0.15, v: 0.1, lp: 2000 }); [72, 76, 79].forEach(n => tone({ f: N(n), type: 'sawtooth', at: 0.34, a: 0.02, d: 0.7, v: 0.06, lp: 2400 })); }
    },
    /* 1/12, l'utente: "inserisci il suono, prima proponimeli, di: quando clicco su uno scrigno; quando compro qualcosa (o più generico,
       ad ogni click su un pulsante); quando sulla mappa compare il nuvolone di polvere; una musichetta che duri i 30 secondi dei
       minigiochi" (la musica è più sotto: MUSICA) */
    forziere: {
      A: () => { noise({ type: 'lowpass', f: 500, f2: 900, d: 0.1, v: 0.28 }); tone({ f: 190, f2: 120, type: 'triangle', d: 0.1, v: 0.25 });               /* il coperchio di legno, poi le scintille */
        arp([79, 84, 88, 91], 0.06, { type: 'triangle', d: 0.3, v: 0.14 }, 0.12); },
      B: () => { noise({ type: 'highpass', f: 4000, d: 0.03, v: 0.3 }); tone({ f: 320, f2: 210, type: 'triangle', at: 0.07, d: 0.07, v: 0.25 });             /* il lucchetto che scatta, poi le monete */
        for (let k = 0; k < 6; k++) tone({ f: 2000 + Math.random() * 1600, at: 0.16 + k * 0.05, d: 0.13, v: 0.09 }); },
      C: () => { [67, 72, 76].forEach(n => tone({ f: N(n), type: 'sawtooth', d: 0.13, v: 0.045, lp: 2200 }));                                               /* "ta-da!" */
        [72, 76, 79, 84].forEach(n => tone({ f: N(n), type: 'sawtooth', at: 0.16, a: 0.02, d: 0.6, v: 0.04, lp: 2600 })); noise({ type: 'highpass', f: 6000, at: 0.16, d: 0.25, v: 0.05 }); }
    },
    tasto: {                                                          /* a ogni tasto: corto e leggero */
      A: () => { tone({ f: 880, type: 'triangle', d: 0.035, v: 0.16 }); noise({ f: 3000, d: 0.015, v: 0.05 }); },                                            /* tic */
      B: () => tone({ f: 420, f2: 760, d: 0.06, v: 0.2 }),                                                                                               /* bollicina */
      C: () => { tone({ f: 520, f2: 380, type: 'triangle', d: 0.05, v: 0.24 }); noise({ type: 'lowpass', f: 1200, d: 0.02, v: 0.12 }); }                    /* toc di legno */
    },
    acquisto: {
      A: () => { noise({ type: 'highpass', f: 5000, d: 0.04, v: 0.18 }); tone({ f: N(88), type: 'square', at: 0.05, d: 0.08, v: 0.06, lp: 5000 });          /* la cassa: "ca-cin!" */
        tone({ f: N(95), type: 'triangle', at: 0.12, d: 0.5, v: 0.14 }); tone({ f: N(100), at: 0.12, d: 0.4, v: 0.06 }); },
      B: () => { for (let k = 0; k < 4; k++) tone({ f: 2200 + Math.random() * 1400, at: k * 0.045, d: 0.1, v: 0.08 });                                      /* monetine, poi la scaletta che sale */
        arp([76, 79, 83, 88], 0.07, { type: 'triangle', d: 0.25, v: 0.14 }, 0.2); },
      C: () => { tone({ f: N(72), d: 0.12, v: 0.2 }); tone({ f: N(79), at: 0.11, d: 0.35, v: 0.2 }); noise({ type: 'highpass', f: 6000, at: 0.11, d: 0.2, v: 0.05 }); }   /* due note: "fatto!" */
    },
    nuvola: {                                                         /* dura quanto il nuvolone, circa un secondo */
      A: () => { noise({ type: 'lowpass', f: 400, f2: 1800, a: 0.15, d: 0.75, v: 0.22 });                                                                 /* polvere e martellate */
        [0.12, 0.32, 0.52, 0.72].forEach(at => { tone({ f: 300, f2: 180, type: 'triangle', at, d: 0.05, v: 0.3 }); noise({ f: 2000, at, d: 0.02, v: 0.15 }); }); },
      B: () => { noise({ f: 1500, f2: 6000, a: 0.3, d: 0.6, v: 0.17 }); arp([84, 88, 91, 96, 100], 0.14, { d: 0.35, v: 0.13 }, 0.1); },                      /* magia: un soffio e i campanellini */
      C: () => { [0, 0.28, 0.56].forEach(at => noise({ f: 2500, f2: 900, at, a: 0.03, d: 0.2, v: 0.22, q: 0.8 })); tone({ f: N(91), at: 0.85, d: 0.4, v: 0.12 }); }   /* tre spazzate e un "pling" */
    },
    stelle: {
      A: () => { noise({ type: 'lowpass', f: 2500, f2: 300, d: 0.6, v: 0.4 }); for (let k = 0; k < 14; k++) tone({ f: 1500 + Math.random() * 2500, at: 0.15 + k * 0.05, d: 0.12, v: 0.07 }); },
      B: () => { tone({ f: 300, f2: 1500, a: 0.3, d: 0.1, v: 0.12 }); noise({ at: 0.4, type: 'lowpass', f: 3000, f2: 200, d: 0.8, v: 0.45 }); for (let k = 0; k < 10; k++) noise({ at: 0.5 + k * 0.07, type: 'highpass', f: 5000, d: 0.03, v: 0.15 }); },
      C: () => { arp([72, 76, 79, 84, 88, 91], 0.06, { type: 'triangle', d: 0.3, v: 0.12 }); for (let k = 0; k < 12; k++) tone({ f: N(96 + (k % 5)), at: 0.4 + k * 0.06, d: 0.1, v: 0.06, type: 'square', lp: 4000 }); }
    },
    /* Villaggio (3/12, l'utente: "il suono del muro che si rompe… anche i suoni del minigioco se mancano (mattone che cade, vaso che si
       rompe, mattone infuocato)"): nel mondo 3 prendono il posto di cespuglio, taglio, cesoie e vespa (ART[3].sounds) */
    muro: {                                                           /* una casella di muro si rompe. Rifatti il 3/12 (l'utente sui primi: "una merda, deve essere più cupo e spezzato"):
                                                                         niente pezzetti acuti, un colpo basso e la crepa; il corpo resta sopra i 150 Hz, se no il telefono non lo fa sentire */
      A: () => { noise({ f: 1100, q: 1.5, d: 0.03, v: 0.35 }); tone({ f: 180, f2: 55, type: 'triangle', d: 0.22, v: 0.4 }); tone({ f: 360, f2: 110, d: 0.15, v: 0.12 });   /* crac e colpo sordo, la crepa che corre */
        for (let k = 0; k < 4; k++) noise({ f: rr(600, 1300), q: 3, at: 0.02 + k * 0.018, d: 0.012, v: 0.25 });
        noise({ f: 500, f2: 200, q: 0.8, a: 0.01, d: 0.3, v: 0.3 }); },
      B: () => { [0, 0.12].forEach((at, k) => { noise({ type: 'lowpass', f: 2000 - k * 600, at, d: 0.035, v: 0.42 - k * 0.06 });                       /* si spacca in due colpi */
        tone({ f: 200 - k * 50, f2: 60 - k * 10, type: 'triangle', at, d: 0.14 + k * 0.06, v: 0.32 }); noise({ f: 600 - k * 150, q: 1, at, d: 0.14, v: 0.42 }); tone({ f: 400 - k * 100, f2: 120, at, d: 0.12, v: 0.14 }); });
        noise({ type: 'lowpass', f: 450, f2: 150, at: 0.05, a: 0.02, d: 0.3, v: 0.2 }); },
      C: () => { tone({ f: 150, f2: 40, type: 'triangle', d: 0.35, v: 0.42 }); noise({ f: 700, f2: 200, q: 0.7, a: 0.01, d: 0.45, v: 0.5 }); tone({ f: 300, f2: 90, d: 0.2, v: 0.12 });                        /* crollo pesante: il blocco si sbriciola */
        for (let k = 0; k < 6; k++) noise({ f: rr(500, 1200), q: 2, at: rr(0, 0.1), d: 0.012, v: 0.22 });
        [0.2, 0.3].forEach((at, k) => tone({ f: 160 - k * 30, f2: 70, type: 'triangle', at, d: 0.08, v: 0.22 - k * 0.06, lp: 800 })); }                    /* e due pezzi che cadono */
    },
    mattone: {                                                        /* minigioco: un mattone cade nella carriola (un po' diverso ogni volta) */
      A: () => { const p = rr(0.94, 1.06); tone({ f: 170 * p, f2: 85 * p, d: 0.1, v: 0.3 }); noise({ type: 'lowpass', f: 900, d: 0.07, v: 0.22 });     /* tonf nella carriola */
        tone({ f: 410 * p, type: 'triangle', at: 0.01, d: 0.18, v: 0.06 }); },
      B: () => { const p = rr(0.94, 1.06); noise({ type: 'highpass', f: 3000, d: 0.02, v: 0.12 }); tone({ f: 110 * p, f2: 70 * p, d: 0.08, v: 0.2 });      /* clang: la carriola di ferro */
        tone({ f: 340 * p, type: 'triangle', d: 0.3, v: 0.14 }); tone({ f: 551 * p, d: 0.25, v: 0.08 }); tone({ f: 893 * p, d: 0.15, v: 0.05 }); },
      C: () => { const p = rr(0.94, 1.06); tone({ f: 520 * p, f2: 360 * p, type: 'triangle', d: 0.05, v: 0.32 });                                         /* toc e sbuffo di polvere */
        noise({ type: 'lowpass', f: 1800, f2: 400, at: 0.03, a: 0.02, d: 0.18, v: 0.14 }); }
    },
    vaso: {                                                           /* minigioco: il vaso cade nella carriola e si rompe. Rifatti il 3/12 (l'utente sui primi: "è un vaso
                                                                         non una fatina, deve fare crack e basta"): un colpo solo, niente tintinnii né note */
      A: () => { noise({ f: 2600, q: 1.2, d: 0.07, v: 0.4 }); noise({ type: 'highpass', f: 4000, d: 0.025, v: 0.15 }); tone({ f: 600, f2: 300, type: 'triangle', d: 0.06, v: 0.15 }); },   /* crack secco */
      B: () => { noise({ f: 1800, q: 0.8, d: 0.1, v: 0.45 }); noise({ f: 700, q: 1, d: 0.08, v: 0.25 }); },                                                                  /* crack pieno */
      C: () => { noise({ f: 3000, q: 1.5, d: 0.04, v: 0.35 }); tone({ f: 500, f2: 250, type: 'triangle', d: 0.06, v: 0.15 });                                                /* crack doppio: si spacca */
        noise({ f: 1800, q: 1.2, at: 0.05, d: 0.08, v: 0.35 }); }
    },
    rovente: {                                                        /* minigioco: il mattone infuocato cade nella carriola */
      A: () => { tone({ f: 140, f2: 70, d: 0.1, v: 0.3 }); noise({ type: 'highpass', f: 3500, f2: 6000, a: 0.02, d: 0.55, v: 0.22 });                   /* sfrigolio: tsss e scoppiettii */
        for (let k = 0; k < 12; k++) noise({ type: 'highpass', f: 5000, at: rr(0, 0.55), d: 0.008, v: rr(0.1, 0.22) }); },
      B: () => { noise({ f: 350, f2: 2600, q: 0.7, a: 0.08, d: 0.3, v: 0.45 }); noise({ type: 'lowpass', f: 600, a: 0.03, d: 0.35, v: 0.32 });             /* fiammata: vampata e coda che soffia */
        noise({ type: 'highpass', f: 4500, at: 0.15, a: 0.03, d: 0.4, v: 0.12 }); },
      C: () => { noise({ type: 'highpass', f: 4000, a: 0.01, d: 0.35, v: 0.2 }); for (let k = 0; k < 6; k++) noise({ type: 'highpass', f: 5500, at: rr(0, 0.3), d: 0.008, v: 0.18 });   /* «scotta!»: */
        tone({ f: N(76), f2: N(74), type: 'square', at: 0.05, d: 0.12, v: 0.07, lp: 2500 }); tone({ f: N(71), f2: N(64), type: 'square', at: 0.2, d: 0.28, v: 0.07, lp: 2000 }); }   /* sfrigola e due note che scendono */
    }
  };
  /* Musichetta dei minigiochi (1/12, l'utente: "una musichetta che duri i 30 secondi dei minigiochi, che da calma diventa super agitata
     nell'avanzare con il tempo/difficoltà"). Si suona a passi di un ottavo; x = quanto è passato (0 → 1) decide tutto:
     - la velocità: da 96 a 208 battiti al minuto, sempre più in fretta;
     - quante cose suonano (5 gradi): 0 calma (poche note lunghe, niente batteria) · 1 melodia piena e piattini · 2 cassa, rullante e
       basso su ogni battito · 3 un tono più su, melodia raddoppiata all'ottava, basso e piattini a ogni passo · 4 (ultimi secondi)
       ancora un tono più su, rullata continua e allarme acuto.
     3 versioni: A allegra (marimba, Do maggiore) · B inseguimento (La minore, suono da videogioco) · C carillon con l'orologio che
     ticchetta sempre più in fretta (Re maggiore). */
  /* Porto di legno (3/12, l'utente: "si prepara i suoni"): nel mondo 4 prendono il posto di cespuglio, taglio, vespa e cesoie
     (ART[4].sounds). 3 versioni ciascuno, da scegliere in suoni.html. */
  Object.assign(S, {
    rete: {                                                           /* una casella di rete si strappa */
      A: () => { for (let k = 0; k < 7; k++) noise({ f: rr(1200, 2600), q: 1.5, at: k * 0.028 - k * k * 0.0012, d: 0.02, v: 0.42 });                 /* strappo: le fibre che cedono, sempre più svelte */
        tone({ f: 230, f2: 120, type: 'triangle', at: 0.16, d: 0.09, v: 0.26 }); },                                                                 /* e lo strappo finale */
      B: () => { noise({ type: 'highpass', f: 2500, d: 0.03, v: 0.25 }); tone({ f: 320, f2: 120, type: 'triangle', d: 0.13, v: 0.3 });              /* la corda che si spezza (twang) */
        noise({ f: 900, q: 0.8, at: 0.03, d: 0.16, v: 0.16 }); },
      C: () => { noise({ f: 600, f2: 1800, q: 1.2, a: 0.03, d: 0.25, v: 0.55 });                                                                    /* fruscio di corde che scivolano */
        [0.05, 0.11, 0.17].forEach(at => noise({ f: 2500, q: 4, at, d: 0.02, v: 0.32 })); }                                                         /* e i nodi che saltano */
    },
    pesce: {                                                          /* minigioco: prendi un pesce (le goccioline) */
      A: () => { const p = rr(0.9, 1.12); [0, 0.05, 0.11, 0.16].forEach((at, k) => tone({ f: (650 + k * 140) * p, f2: (1300 + k * 200) * p, at: at + rr(0, 0.02), d: 0.045, v: 0.16 }));   /* goccioline: plip plip */
        noise({ type: 'highpass', f: 3000, d: 0.08, v: 0.1 }); },
      B: () => { const p = rr(0.9, 1.12); noise({ f: 1800, f2: 800, q: 0.8, a: 0.01, d: 0.14, v: 0.26 });                                           /* splash leggero */
        tone({ f: 800 * p, f2: 1500 * p, at: 0.06, d: 0.05, v: 0.14 }); tone({ f: 950 * p, f2: 1800 * p, at: 0.12, d: 0.05, v: 0.11 }); },
      C: () => { const p = rr(0.9, 1.12); tone({ f: 400 * p, f2: 900 * p, d: 0.07, v: 0.26 }); tone({ f: 700 * p, f2: 1600 * p, at: 0.06, d: 0.06, v: 0.16 });   /* plop allegro */
        noise({ type: 'highpass', f: 4000, d: 0.05, v: 0.08 }); }
    },
    granchio: {                                                       /* minigioco: tocchi il granchio (−5) */
      A: () => { [0, 0.09].forEach(at => { noise({ type: 'highpass', f: 3500, at, d: 0.02, v: 0.32 }); tone({ f: 1200, type: 'triangle', at, d: 0.03, v: 0.12 }); });   /* chela: clac clac */
        tone({ f: N(70), f2: N(62), type: 'square', at: 0.18, d: 0.2, v: 0.07, lp: 1500 }); },                                                       /* e «ahi» */
      B: () => [0, 0.07, 0.14].forEach(at => { tone({ f: 900, f2: 700, type: 'triangle', at, d: 0.035, v: 0.22 }); noise({ f: 2500, q: 3, at, d: 0.02, v: 0.2 }); }),   /* clac clac clac */
      C: () => { noise({ type: 'highpass', f: 3500, d: 0.02, v: 0.32 }); tone({ f: 1100, type: 'triangle', d: 0.03, v: 0.14 });                       /* pizzico e «boing» */
        tone({ f: 300, f2: 150, at: 0.06, d: 0.3, v: 0.15, vib: 25 }); }
    },
    scarpone: {                                                       /* minigioco: tocchi lo scarpone (−2) */
      A: () => { tone({ f: 150, f2: 60, d: 0.14, v: 0.36 }); tone({ f: 300, f2: 140, d: 0.1, v: 0.14 }); noise({ type: 'lowpass', f: 900, f2: 300, d: 0.18, v: 0.3 });                           /* «ciof»: tonfo bagnato */
        tone({ f: 300, f2: 500, at: 0.08, d: 0.06, v: 0.1 }); },
      B: () => { noise({ type: 'lowpass', f: 600, d: 0.12, v: 0.4 }); noise({ f: 500, q: 1, d: 0.1, v: 0.3 }); tone({ f: 110, f2: 55, d: 0.12, v: 0.35 });                                   /* tonfo e gocce che cadono */
        [0.1, 0.16, 0.21].forEach(at => tone({ f: rr(700, 1000), f2: rr(1300, 1700), at, d: 0.04, v: 0.16 })); },
      C: () => { tone({ f: 700, f2: 400, type: 'sawtooth', d: 0.18, v: 0.14, lp: 1800, vib: 18 }); tone({ f: 130, f2: 60, at: 0.12, d: 0.1, v: 0.3 }); tone({ f: 260, f2: 120, at: 0.12, d: 0.08, v: 0.12 }); }   /* cigolio di gomma e tonfo */
    }
  });
  const MUSICA = {
    A: { bars: [[48, [72, 76, 79, 76, 84, 79, 76, 79]], [43, [71, 74, 79, 74, 83, 79, 74, 79]], [45, [72, 76, 81, 76, 84, 81, 76, 81]], [41, [72, 77, 81, 77, 84, 81, 77, 79]]],
         lead: { type: 'triangle' }, bass: { type: 'sine' } },
    B: { bars: [[45, [69, 72, 76, 72, 69, 72, 76, 81]], [41, [69, 72, 77, 72, 69, 72, 77, 81]], [43, [71, 74, 79, 74, 71, 74, 79, 83]], [40, [68, 71, 76, 71, 68, 71, 76, 80]]],
         lead: { type: 'square', lp: 2200, v: 0.55 }, bass: { type: 'sawtooth', lp: 500 } },
    C: { bars: [[50, [74, 78, 81, 78, 86, 81, 78, 81]], [47, [74, 78, 83, 78, 86, 83, 78, 83]], [43, [74, 79, 83, 79, 86, 83, 79, 83]], [45, [73, 76, 81, 76, 85, 81, 76, 81]]],
         lead: { type: 'sine', long: 1.8 }, bass: { type: 'sine' }, clock: true }
  };
  const LEVELS = [0.2, 0.45, 0.7, 0.88];                               /* dove cambia il grado (frazione del tempo) */
  let mus = null;
  function musicStop() {
    if (!mus) return; const m = mus; mus = null; clearInterval(m.timer);
    try { m.out.gain.setTargetAtTime(0.0001, ctx.currentTime, 0.04); setTimeout(() => { try { m.out.disconnect(); } catch (e) {} }, 400); } catch (e) {}
  }
  function musicStep(m, k, t, x) {                                     /* il passo k (un ottavo) all'istante t */
    const c = ctx, at = Math.max(0, t - c.currentTime), out = m.out, V = MUSICA[m.v], st = k % 8, bar = V.bars[Math.floor(k / 8) % V.bars.length];
    const L = LEVELS.filter(v => x >= v).length, sd = m.step;
    if (st === 0) m.tr = L >= 4 ? 4 : L >= 3 ? 2 : 0;                  /* il tono sale solo a inizio battuta */
    const tr = m.tr, root = bar[0] + tr, note = bar[1][st] + tr, lv = V.lead.v || 1;
    /* melodia */
    if (L >= 1 || st % 2 === 0) {
      const d = L === 0 ? sd * 1.7 * (V.lead.long || 1) : Math.max(0.09, sd * (L >= 3 ? 0.8 : 1.1) * (V.lead.long && L < 2 ? V.lead.long : 1));
      tone({ f: N(note), type: V.lead.type, lp: V.lead.lp, at, d, v: (L === 0 ? 0.16 : 0.2) * lv, out });
      if (L >= 3) tone({ f: N(note + 12), type: V.lead.type, lp: V.lead.lp, at, d: d * 0.8, v: 0.08 * lv, out });
    }
    /* basso */
    if (L >= 3 || (L >= 2 && st % 2 === 0) || (L === 1 && st % 4 === 0) || (L === 0 && st === 0))
      tone({ f: N(root + (L >= 3 && st % 2 ? 12 : 0)), type: V.bass.type, lp: V.bass.lp, at, d: L === 0 ? sd * 3.5 : Math.max(0.1, sd * 1.2), v: 0.26, out });
    /* orologio (solo C): tic sui passi pari, tac sui dispari, dall'inizio */
    if (V.clock) tone({ f: st % 2 ? 1000 : 1500, type: 'triangle', at, d: 0.03, v: 0.1, out });
    /* batteria */
    if (L >= 1 && (st % 2 === 1 || L >= 3)) noise({ type: 'highpass', f: 7000, at, d: 0.03, v: st % 2 ? 0.1 : 0.06, out });      /* piattino */
    if (L >= 2 && (st % 4 === 0 || (L >= 3 && st % 2 === 0))) tone({ f: 130, f2: 50, at, d: 0.11, v: 0.42, out });                 /* cassa */
    if (L >= 2 && (st === 2 || st === 6)) noise({ f: 1800, q: 0.7, at, d: 0.09, v: 0.22, out });                                  /* rullante */
    if (L >= 4) { if (st % 2 === 1) noise({ f: 1800, q: 0.7, at, d: 0.05, v: 0.14, out });                                        /* rullata e allarme */
      tone({ f: N(root + (st % 2 ? 31 : 36)), type: 'square', lp: 5000, at, d: Math.max(0.05, sd * 0.6), v: 0.05, out }); }
    m.level = L;
  }
  /* x0 = da che punto partire (0 → 1): serve alla pagina di ascolto. hold = finito il tempo la musica resta al massimo finché non la
     fermi (nel gioco: a tempo scaduto gli ultimi oggetti volano ancora per un secondo e mezzo, e la musica li accompagna; 1/12, l'utente:
     "mi sembra che la musichetta termina prima della fine del gioco"); al massimo altri 6 secondi. */
  function musicStart(v, { dur = 30, x0 = 0, hold = false, onEnd } = {}) {
    const c = ac(); if (!c || !MUSICA[v]) return; musicStop();
    const out = c.createGain(); out.gain.value = 0.45; out.connect(master);   /* sotto i suoni del gioco: i tagli si devono sentire */
    const m = mus = { v, out, dur, t0: c.currentTime + 0.06 - x0 * dur, next: c.currentTime + 0.06, k: 0, tr: 0, level: 0, bpm: 96, step: 0.3, x: x0 };
    const tick = () => {
      if (mus !== m) return;
      while (m.next < c.currentTime + 0.2) {
        const el = m.next - m.t0;
        if (el >= m.dur && !(hold && el < m.dur + 6)) {                  /* finita: le ultime note suonano fino in fondo, poi si ferma */
          clearInterval(m.timer); setTimeout(() => { if (mus === m) { musicStop(); if (onEnd) onEnd(); } }, Math.max(0, m.next - c.currentTime) * 1000); return;
        }
        const x = Math.min(1, Math.max(0, el / m.dur));
        m.x = x; m.bpm = 96 + 112 * Math.pow(x, 1.3); m.step = 30 / m.bpm;
        musicStep(m, m.k, m.next, x); m.next += m.step; m.k++;
      }
    };
    m.timer = setInterval(tick, 40); tick();
  }
  const LIST = [                                                      /* il terzo numero: 3 = Porto, 2 = Villaggio (scelti il 3/12), 1 = scelti l'1/12 */
    ['rete', 'Porto: una casella di rete si strappa', 3], ['pesce', 'Minigioco del Porto: prendi un pesce (tre di fila)', 3],
    ['granchio', 'Minigioco del Porto: tocchi il granchio', 3], ['scarpone', 'Minigioco del Porto: tocchi lo scarpone', 3],
    ['muro', 'Villaggio: una casella di muro si rompe', 2], ['mattone', 'Minigioco del Villaggio: un mattone cade nella carriola (tre di fila)', 2],
    ['vaso', 'Minigioco del Villaggio: il vaso si rompe nella carriola', 2], ['rovente', 'Minigioco del Villaggio: il mattone infuocato nella carriola', 2],
    ['forziere', 'Tocchi uno scrigno e si apre', 1], ['tasto', 'Ogni tasto (Gioca, chiudi, apri, le schede in basso…)', 1], ['acquisto', 'Hai comprato qualcosa nello shop', 1],
    ['nuvola', 'Sulla mappa: il nuvolone mentre la missione sistema il suo pezzo', 1],
    ['spawn', 'Pulsante: esce un oggetto'], ['merge', 'Fusione (più alto il pezzo, più acuto)'], ['nuovo', 'Oggetto nuovo scoperto'],
    ['cespuglio', 'Il cespuglio si rompe'], ['missione', 'Missione fatta'], ['tabellone', 'Cambio tabellone'], ['monete', 'Monete e cariche che arrivano'],
    ['potere', 'Potere usato'], ['errore', 'Sbaglio o tabellone pieno'], ['compost', 'Cestino'], ['taglio', 'Minigioco: frutto tagliato'],
    ['combo', 'Minigioco: combo (più frutti, più acuto)'], ['vespa', 'Minigioco: vespa'], ['cesoie', 'Minigioco: cesoie'], ['fine', 'Minigioco: fine del giro'],
    ['stelle', "L'Albero delle stelle esplode"]
  ];
  window.SUONI = {
    play(ev, v = 'A', p) { const s = S[ev] && S[ev][v]; if (s) try { s(p || {}); } catch (e) { /* niente audio: si gioca lo stesso */ } },
    volume(x) { vol = x; if (master) master.gain.value = x; },
    unlock: ac, list: LIST, variants: ['A', 'B', 'C'],
    onNewCtx: f => onNew.push(f), ctxState: () => ctx ? ctx.state : null,   /* l'audio rifatto dopo un blocco dell'iPhone (8/12) */
    /* musica del minigioco: start('A', { dur: 30 }) parte, stop() la ferma subito; info() dice a che punto è (per le prove) */
    music: { start: (v, o) => { try { musicStart(v, o); } catch (e) { /* niente audio: si gioca lo stesso */ } }, stop: musicStop, playing: () => !!mus,
      info: () => mus ? { v: mus.v, x: +mus.x.toFixed(3), bpm: Math.round(mus.bpm), level: mus.level, steps: mus.k } : null, variants: Object.keys(MUSICA) }
  };
})();
