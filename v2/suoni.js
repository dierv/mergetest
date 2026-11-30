/* Suoni del gioco, generati dal codice con Web Audio (niente file audio). 30/11, l'utente: "i suoni riesci a farli te da codice?
   proponimeli e poi li scelgo". Per ogni momento del gioco 3 versioni (A, B, C): si ascoltano in v2/suoni.html.
   Uso: SUONI.play('merge', 'B', { g: 5 }); SUONI.volume(0.7); */
(() => {
  let ctx = null, master = null, vol = 0.7, noiseBuf = null;
  function ac() {
    if (!ctx) {
      const C = window.AudioContext || window.webkitAudioContext; if (!C) return null;
      ctx = new C(); master = ctx.createGain(); master.gain.value = vol; master.connect(ctx.destination);
      noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
      const d = noiseBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    }
    if (ctx.state === 'suspended') ctx.resume();
    return ctx;
  }
  function env(g, t0, a, d, v) { g.gain.setValueAtTime(0.0001, t0); g.gain.exponentialRampToValueAtTime(v, t0 + a); g.gain.exponentialRampToValueAtTime(0.0001, t0 + a + d); }
  /* nota con l'inviluppo: f → f2 in a + d secondi; vib = vibrato (Hz); lp = filtro passa-basso */
  function tone({ f = 440, f2, type = 'sine', at = 0, a = 0.005, d = 0.15, v = 0.3, vib = 0, lp }) {
    const c = ac(); if (!c) return;
    const t0 = c.currentTime + at, o = c.createOscillator(), g = c.createGain();
    o.type = type; o.frequency.setValueAtTime(f, t0); if (f2) o.frequency.exponentialRampToValueAtTime(f2, t0 + a + d);
    if (vib) { const l = c.createOscillator(), lg = c.createGain(); l.frequency.value = vib; lg.gain.value = f * 0.04; l.connect(lg); lg.connect(o.frequency); l.start(t0); l.stop(t0 + a + d + 0.05); }
    o.connect(g); let out = g;
    if (lp) { const fl = c.createBiquadFilter(); fl.type = 'lowpass'; fl.frequency.value = lp; g.connect(fl); out = fl; }
    out.connect(master); env(g, t0, a, d, v); o.start(t0); o.stop(t0 + a + d + 0.05);
  }
  /* rumore filtrato (fruscii, schiocchi, soffi) */
  function noise({ at = 0, a = 0.005, d = 0.15, v = 0.3, type = 'bandpass', f = 2000, f2, q = 1 }) {
    const c = ac(); if (!c) return;
    const t0 = c.currentTime + at, s = c.createBufferSource(), fl = c.createBiquadFilter(), g = c.createGain();
    s.buffer = noiseBuf; fl.type = type; fl.frequency.setValueAtTime(f, t0); if (f2) fl.frequency.exponentialRampToValueAtTime(f2, t0 + a + d); fl.Q.value = q;
    s.connect(fl); fl.connect(g); g.connect(master); env(g, t0, a, d, v); s.start(t0, Math.random() * 0.8); s.stop(t0 + a + d + 0.05);
  }
  const N = n => 440 * Math.pow(2, (n - 69) / 12);                     /* nota MIDI → Hz (60 = Do centrale) */
  const arp = (notes, step, o, at0 = 0) => notes.forEach((n, k) => tone(Object.assign({}, o, { f: N(n), at: at0 + k * step })));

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
    stelle: {
      A: () => { noise({ type: 'lowpass', f: 2500, f2: 300, d: 0.6, v: 0.4 }); for (let k = 0; k < 14; k++) tone({ f: 1500 + Math.random() * 2500, at: 0.15 + k * 0.05, d: 0.12, v: 0.07 }); },
      B: () => { tone({ f: 300, f2: 1500, a: 0.3, d: 0.1, v: 0.12 }); noise({ at: 0.4, type: 'lowpass', f: 3000, f2: 200, d: 0.8, v: 0.45 }); for (let k = 0; k < 10; k++) noise({ at: 0.5 + k * 0.07, type: 'highpass', f: 5000, d: 0.03, v: 0.15 }); },
      C: () => { arp([72, 76, 79, 84, 88, 91], 0.06, { type: 'triangle', d: 0.3, v: 0.12 }); for (let k = 0; k < 12; k++) tone({ f: N(96 + (k % 5)), at: 0.4 + k * 0.06, d: 0.1, v: 0.06, type: 'square', lp: 4000 }); }
    }
  };
  const LIST = [
    ['spawn', 'Pulsante: esce un oggetto'], ['merge', 'Fusione (più alto il pezzo, più acuto)'], ['nuovo', 'Oggetto nuovo scoperto'],
    ['cespuglio', 'Il cespuglio si rompe'], ['missione', 'Missione fatta'], ['tabellone', 'Cambio tabellone'], ['monete', 'Monete e cariche che arrivano'],
    ['potere', 'Potere usato'], ['errore', 'Sbaglio o tabellone pieno'], ['compost', 'Compostiera'], ['taglio', 'Minigioco: frutto tagliato'],
    ['combo', 'Minigioco: combo (più frutti, più acuto)'], ['vespa', 'Minigioco: vespa'], ['cesoie', 'Minigioco: cesoie'], ['fine', 'Minigioco: fine del giro'],
    ['stelle', "L'Albero delle stelle esplode"]
  ];
  window.SUONI = {
    play(ev, v = 'A', p) { const s = S[ev] && S[ev][v]; if (s) try { s(p || {}); } catch (e) { /* niente audio: si gioca lo stesso */ } },
    volume(x) { vol = x; if (master) master.gain.value = x; },
    unlock: ac, list: LIST, variants: ['A', 'B', 'C']
  };
})();
