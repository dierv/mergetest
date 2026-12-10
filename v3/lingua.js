/* Stelladrop — lingue (6/12/2026, l'utente: "prepara anche la versione inglese"). Italiano per chi ha il telefono in italiano,
   inglese per tutti gli altri; si cambia in Impostazioni (salvato in localStorage 'semeV3.lingua'), o con ?lang=en / ?lang=it.
   Nel codice: T('testo') per le stringhe, tl`testo ${x}` per i modelli (la chiave è il testo con {0}, {1} al posto dei valori).
   Il vocabolario inglese è in lingua_en.js (V3_EN_DICT); qui ci sono anche i nomi dei livelli e i suggerimenti. */
(function (root) {
  'use strict';
  let q = null, saved = null;
  try { q = new URLSearchParams(location.search).get('lang'); } catch (e) { /* senza location */ }
  try { saved = localStorage.getItem('semeV3.lingua'); } catch (e) { /* niente storage */ }
  /* 10/12, l'utente: "se telefono italiano la lingua predefinita è italiano, altrimenti inglese". Nell'app per iPhone navigator.language
     segue le lingue dichiarate dall'app (fino alla build 31 solo «it»: anche i telefoni in inglese vedevano l'italiano), quindi l'app
     passa le lingue vere del telefono in window.__natLangs (SceneDelegate.swift); sul sito e su Android vale navigator. Senza niente: inglese. */
  const natL = typeof window !== 'undefined' && Array.isArray(window.__natLangs) && window.__natLangs[0];
  const nav = natL || (typeof navigator !== 'undefined' && ((navigator.languages && navigator.languages[0]) || navigator.language)) || 'en';
  const LANG = String(q || saved || nav).slice(0, 2).toLowerCase() === 'it' ? 'it' : 'en';
  const EN = root.V3_EN_DICT || {};
  const MISS = new Set();
  const looksIt = s => /[àèéìòù]|\b(il|la|le|di|del|della|con|per|che|non|una|ogni|vite|monete|livello|mosse|pezzi|pezzo|Tocca|Serve|Prendi|nuovo|cariche|stelle|premio)\b/.test(s);
  const fill = (t, a) => a.length ? t.replace(/\{(\d+)\}/g, (m, i) => a[+i] !== undefined ? a[+i] : m) : t;
  function look(key) {
    if (LANG !== 'en') return key;
    if (Object.prototype.hasOwnProperty.call(EN, key)) return EN[key];
    if (looksIt(key)) MISS.add(key);
    return key;
  }
  function T(s, ...a) { return fill(look(String(s)), a); }
  function tl(str, ...v) {
    let key = str[0]; for (let i = 1; i < str.length; i++) key += '{' + (i - 1) + '}' + str[i];
    const t = look(key);
    return t === key ? v.reduce((acc, x, i) => acc + x + str[i + 1], str[0]) : fill(t, v);
  }
  /* testi fissi della pagina (HTML): si traducono una volta all'avvio */
  function trDom(rootEl) {
    if (LANG !== 'en' || !rootEl) return;
    const w = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT);
    const todo = [];
    for (let n = w.nextNode(); n; n = w.nextNode()) { const t = n.nodeValue.trim(); if (t && Object.prototype.hasOwnProperty.call(EN, t)) todo.push([n, t]); }
    todo.forEach(([n, t]) => { n.nodeValue = n.nodeValue.replace(t, EN[t]); });
    rootEl.querySelectorAll('[aria-label],[placeholder],[title]').forEach(e => ['aria-label', 'placeholder', 'title'].forEach(a => {
      const v = e.getAttribute(a); if (v && Object.prototype.hasOwnProperty.call(EN, v)) e.setAttribute(a, EN[v]); }));
  }
  /* livelli: i nomi 1–100 dal vocabolario, dal 101 «posto + tema» (The Path of Tomatoes); i suggerimenti a pezzi fra <br> */
  function enLevelName(n) {
    if (LANG !== 'en' || !n) return n;
    const N = root.V3_EN_NAMES || {}, PL = root.V3_EN_PLACES || {}, TH = root.V3_EN_THEMES || {};
    if (N[n]) return N[n];
    for (const p in PL) if (n.startsWith(p + ' ')) { const t = n.slice(p.length + 1); if (TH[t]) return 'The ' + PL[p] + ' of ' + TH[t]; }
    return n;
  }
  function enHint(h) {
    if (LANG !== 'en' || !h) return h;
    const H = root.V3_EN_HINTS || {}, PC = root.V3_EN_PIECES || {}, PLU = root.V3_EN_PLUR || {};
    return h.split('<br>').map(seg => {
      if (H[seg]) return H[seg];
      let m = /^Nuovo pezzo: (?:la |il |lo |l')?<b>(.+)<\/b>!$/.exec(seg); if (m && PC[m[1]]) return 'New piece: the <b>' + PC[m[1]] + '</b>!';
      m = /^Per ottenerl[ao], unisci due (.+)\.$/.exec(seg); const pu = m && m[1][0].toUpperCase() + m[1].slice(1);
      if (m && PLU[pu]) return 'To get it, merge two ' + PLU[pu].toLowerCase() + '.';
      if (seg && looksIt(seg)) MISS.add(seg);
      return seg;
    }).join('<br>');
  }
  root.LANG = LANG; root.T = T; root.tl = tl; root.trDom = trDom; root.V3_MISS = MISS; root.enLevelName = enLevelName; root.enHint = enHint;
  root.setLang = l => { try { localStorage.setItem('semeV3.lingua', l); } catch (e) { /* niente */ } };
})(typeof window !== 'undefined' ? window : globalThis);
